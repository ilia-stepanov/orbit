# 152 · Stacking and blending

`ML` · `Lab` · [Phase 13: Trees, forests and boosting](README.md) · 30 minutes

**Goal:** combine models that make different mistakes, and find out whether the mix keeps the best of each. Take five late-delivery models the phase has already built (the course's logistic regression, the logistic regression with the slack, LightGBM, your own random forest and 147's richest XGBoost), measure how differently they rank the orders, then combine them in three ways: a plain average (of chances and of ranks), a weighted average with weights chosen on a held-out block of time (blending), and a small logistic regression trained on their predictions (stacking). Build the predictions the meta-model learns from the right way for orders that arrive in time, build them the wrong way on purpose, and see how much the wrong way flatters itself. Check scikit-learn's `StackingClassifier` and its defaults. Choose on the rolling backtest, open the exam once. The result, said honestly: on the backtest every mix beats every single model (the best stack 0.6550 against 0.6179 for the course model), and on the exam every mix loses to the course model (the best, an average of the course model with XGBoost, 0.6752 against 0.7343): no hedge.

**You will learn:** what an ensemble of different models is and why it helps only when their mistakes differ; three ways to measure how alike two models are (the correlation of their chances, of their ranks, and of their misses), and why the correlation of their errors says almost nothing when late orders are rare; how many late orders only one model finds; averaging chances against averaging ranks, with the rank formula worked; blending, with 1,001 sets of weights tried on a holdout; stacking, the meta-model read as a formula, and out-of-fold predictions built forward in time; why a meta-model with free weights bet against two of its models and fell below a coin on one fold, and how weights that may not go below 0 fixed it; leakage in stacking, measured twice (in-sample, AUC 0.7090 believed against 0.6454 real; a shuffled split); scikit-learn's `StackingClassifier`: its defaults in version 1.10, why its default split lets the base models see the future, why `TimeSeriesSplit` is refused, and what `cv="prefit"` does; the spring and the exam with paired bootstrap ranges; why an average that holds the course model still lost the summer; what a stack costs to train and to run; and the answer to "what is stacking, and how do you avoid leakage when you build it?".

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Logistic regression, log-odds:** the course's model: a score z = b + w₁x₁ + w₂x₂ + w₃x₃ turned into a chance by the sigmoid p = 1 ÷ (1 + e^(−z)); z is the **log-odds**, ln(p ÷ (1 − p)) ('Logistic regression by hand').
- **Random forest, gradient boosting, LightGBM, XGBoost:** a **random forest** averages many trees grown on random samples of the rows ('A forest of random trees'); **gradient boosting** adds small trees one after another, each fit to what is still wrong; **LightGBM** and **XGBoost** are two fast libraries for it ('XGBoost, LightGBM and CatBoost').
- **Ensemble, correlation:** an **ensemble** is a group of models whose predictions are combined; the **correlation** ρ (rho) of two models' predictions goes from 0 (unrelated) to 1 (always the same), and what they have in common stays in the average ('A forest of random trees').
- **The late-delivery orders:** 96,470 delivered orders with a label `late` (1 = arrived after the promised day) and three inputs, `distance_km`, `weight_kg` and `promised_days`. The **exam** is June to August 2018 (18,603 orders, 3.61% late), trained on the 77,867 orders before it and opened once per decision.
- **Rolling backtest, fold:** four **folds**; each trains on every order bought before a block of three months and tests on the block (June 2017 to May 2018); the protocol of the phase chooses on the backtest, never on the exam ('XGBoost, LightGBM and CatBoost').
- **The slack, XGBoost rich:** the **slack** is `promised_days` minus the usual delivery days for the order's distance, learned on the training orders only; **XGBoost rich** is 147's backtest winner: XGBoost with the slack, the extra numbers of an order, the seller's past late rate and three categories (states and product category).
- **AUC, Leo's list, fair count, ECE:** **AUC** is the chance that a random late order gets a higher score than a random on-time order (0.5 = a coin); **Leo's list** is the riskiest 5% of the orders, whom Leo's team calls, and "caught" is how many were late; the **fair count** shares tied scores out evenly; the **ECE** (expected calibration error) is the average gap between the predicted and the real share of late orders, bin by bin.
- **Leakage, paired bootstrap range:** **leakage** is a model seeing information it would not have at the moment of the prediction ('Leakage: when the answer hides in the data'); a **paired bootstrap range** draws the same orders again with replacement many times, scores both models on each draw and keeps the middle 95% of the differences ('Is the difference real?').

> **From Ravi, head of ads:** In ads, the click models that win are never one model: they are blends of many, and every competition I have seen was won by a stack. You now have a forest and boosting that win the spring and a plain model that wins the summer. Why not run them together, so that each covers for the others? Show me whether a mix keeps the best of each, and how you build it without the cheating that I know makes blends look better than they are.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Measure how different the models are, combine them, break the stack on purpose, open the exam | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Four come from 'XGBoost, LightGBM and CatBoost', whose lab this page reuses (early stopping inside a fold, the seller's history, the slack, why trees lose the summer); one from 'A forest of random trees' (what averaging cannot fix); one from 'Gradient boosting for any loss' (what each kind of ensemble fixes); one from 'Leakage: when the answer hides in the data' (the moment of prediction). Three come from further back: 'What the weights mean' and 'Regularization: L1 and L2' (correlated inputs, which come back as correlated models) and 'ROC-AUC by hand' (an AUC below 0.5). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 152` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **fold** of the backtest trains on every order before a block of three months and tests on the block; the **exam** is June to August 2018; a **tree** asks yes-or-no questions about the inputs and gives every order of one leaf the same prediction.

**1.** *(review: 'XGBoost, LightGBM and CatBoost')* With early stopping, how did that lab choose the number of trees for a fold without looking at the fold's test block?

- A. It tried every number of trees on the test block and kept the best
- B. It held back the last three months of the fold's own training orders (the inner holdout), trained on the orders before them until 50 trees brought no lower log loss there, then trained again on all the fold's training orders with that number of trees
- C. It used a random 10% of the test block
- D. It always used 100 trees

**Your answer:**

**2.** *(review: 'XGBoost, LightGBM and CatBoost')* The seller's past late rate was built from the seller's orders **delivered** before the purchase (pandas' `merge_asof` with `allow_exact_matches=False`), not from the orders **bought** before it. Why?

- A. Delivered orders are fewer, so the code runs faster
- B. Bought orders have no seller
- C. Whether an order was late is only known when it is delivered; an order bought earlier but delivered after the purchase was still on its way at the moment of the prediction, so its lateness would be an answer from the future
- D. The delivery date is the one the model predicts

**Your answer:**

**3.** *(review: 'XGBoost, LightGBM and CatBoost')* 21.3% of the exam orders had promises shorter than 13 days, the 5th percentile of the training orders. Why does that hurt the trees and not the logistic regression?

- A. A tree is a step function: beyond the last threshold it saw, its prediction stays flat, while the logistic regression's line keeps leaning, and its weight on `promised_days` carried on into the short promises
- B. Trees cannot read whole numbers
- C. The logistic regression was trained on the exam
- D. Trees drop the orders with short promises

**Your answer:**

**4.** *(review: 'XGBoost, LightGBM and CatBoost')* The slack is `promised_days` minus the median delivery days of the order's distance band. Why were the 20 bands and their medians learned inside each fold, on its training orders only?

- A. To make the code shorter
- B. Because the test block has no distances
- C. Because the medians change every day
- D. The medians are made of delivery days, which are answers; learned on all orders, they would carry information from the test block (and the future) into the inputs of the training orders

**Your answer:**

**5.** *(review: 'A forest of random trees')* That page found that averaging 100 trees could not fix the summer. What did it say averaging removes, and what does it leave?

- A. It removes the bias and leaves the variance
- B. It removes nothing on data with three inputs
- C. It removes the error on the exam and leaves the error on validation
- D. It removes the differences between the trees (the variance: which orders each one happened to see) and leaves what all of them share (the ρσ² part): every tree learned "far means late", so the average learned it too

**Your answer:**

**6.** *(review: 'Gradient boosting for any loss')* In that page's comparison table, what does each kind of ensemble fix?

- A. Both fix the bias
- B. A forest fixes variance (averaging cancels the trees' different mistakes); boosting fixes bias (every tree fixes part of what is still wrong)
- C. A forest fixes bias; boosting fixes variance
- D. Neither fixes anything; they only run faster

**Your answer:**

**7.** *(review: 'Leakage: when the answer hides in the data')* What is the "no-time-machine requirement", and when is the moment of prediction for the late-delivery model?

- A. A legitimate model uses only information from before the moment it is asked; for this model that moment is the purchase
- B. A model must be trained in less than a minute; the moment is the training
- C. A model may not use dates; the moment is the delivery
- D. A model must predict the future exactly; the moment is the promised day

**Your answer:**

**8.** *(review: 'What the weights mean')* The delivery fee, correlated 0.654 with the parcel's weight, was added as a fourth input. What happened to the weight of `weight_kg`, and what did it teach about correlated inputs?

- A. Nothing changed
- B. The model got much better
- C. Its odds ratio per 10 kg fell from 1.19 to 1.11 while the predictions hardly moved: correlated inputs share the credit, so one weight alone means "with the others held fixed" and changes when a correlated input is added
- D. The weight became exactly 0

**Your answer:**

**9.** *(review: 'Regularization: L1 and L2')* A plain line gave the distance in km +107.8 and its near-copy in miles −105.0. What did ridge (L2, the price λ × sum of squared weights) do with the two copies?

- A. It dropped the miles column
- B. It made both weights negative
- C. It doubled both weights
- D. It shared the weight equally (1.401 and 1.399 already at λ = 0.001), because for a fixed total a + b the price a² + b² is smallest at a = b; the predictions stayed the same

**Your answer:**

**10.** *(review: 'ROC-AUC by hand')* A model scores an AUC of 0.36 on one month. If you turned its scores around (used −score), what AUC would you get, and what does 0.36 say?

- A. 0.64: an AUC below 0.5 means the scores point the wrong way, ranking on-time orders above late ones more often than not
- B. 0.36: turning the scores around changes nothing
- C. 0.5: turning them around makes a coin
- D. 1.0: turning them around makes a perfect model

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Why combine models, the five base models, how alike they are, averaging, blending, stacking, leakage on purpose, scikit-learn's stack, the spring, the exam, and the cost. Every new word is explained the first time it appears. Every number about the shop comes from the four scripts of [`labs/152-stacking-and-blending/`](../../labs/152-stacking-and-blending/) (practice steps 1 to 4), run on this server; their full output is in [`results.md`](../../labs/152-stacking-and-blending/results.md).

### 1. Why combine models, and when it helps

A forest averages trees of one kind. This page averages **different kinds** of models: a straight line, a forest, boosting with three inputs, boosting with many. The hope is the same as the forest's: where one model is wrong, the others are right, and the mistakes cancel. 'A forest of random trees' gave the formula for how much an average of B models keeps of one model's variance σ², when every pair is correlated ρ: ρσ² + (1 − ρ)σ² ÷ B. The part ρσ² never goes away. So a mix of models only helps if they are **not** alike (small ρ) **and** each of them is good on its own. An everyday picture: a panel of judges is useful if they notice different things; five judges who copied each other's notes are one judge.

Three ways to combine, from the simplest:

- **Averaging:** add the predictions and divide by their number. Nothing is learned, so nothing can leak.
- **Blending:** a weighted average; the weights are chosen on a **holdout**, a block of orders kept apart for this purpose, that the base models did not learn from.
- **Stacking** (stacked generalization, David Wolpert, 1992): a second model, the **meta-model**, learns how to combine the **base models** (the models being combined) from their predictions on rows they did not learn from.

### 2. The five base models

All five were fixed before this page, from what the phase found; none was tuned here. Each makes **forward predictions**: a block is always predicted by a model trained on every order bought before the block, the way it would have been at the time ([`stack.py`](../../labs/152-stacking-and-blending/stack.py)).

| Base model | What it is | Fold 1 | Fold 2 | Fold 3 | Fold 4 (spring) | Mean AUC | Leo (fair) |
|---|---|---|---|---|---|---|---|
| logistic (course) | the course's logistic regression, three inputs | **0.6145** | 0.6031 | 0.5935 | 0.6604 | 0.6179 | 151.5 |
| logistic + slack | the same with the slack | 0.6175 | **0.6093** | 0.6339 | **0.7042** | 0.6412 | **164.8** |
| LightGBM | 147's best setting (15 leaves, rate 0.05, leaves of 1,000 orders, early stopping), three inputs | 0.5997 | 0.5713 | 0.6285 | 0.6894 | 0.6222 | 156.0 |
| forest (ours) | our `ClassificationForest` from `src/scratch`, 100 trees, all three inputs at every question, leaves of 5.58% of the training orders | 0.5889 | 0.5788 | 0.6129 | 0.6926 | 0.6183 | 151.8 |
| XGBoost rich | 147's backtest winner (slack, extra numbers, seller history, categories) | 0.5952 | 0.5925 | **0.6854** | 0.7018 | **0.6437** | 157.3 |

The first four numbers of each row repeat 147's lab exactly (the same code, `labs/147-xgboost-lightgbm-and-catboost/common.py`). The forest is new here: 'A forest of random trees' chose leaves of 3,200 of its 57,317 orders; this page keeps the same **share**, 5.58%, because fold 1 trains on 11,064 orders, and the first inner block of part 6 on only 2,670, fewer than one leaf of 3,200.

Already in this table the models win different folds: the course model the first, the slack the second and the spring, XGBoost rich the third. That is the reason to try a mix.

### 3. How alike are they? Three correlations and Leo's lists

[`diversity.py`](../../labs/152-stacking-and-blending/diversity.py) compares the forward predictions of the five on the four test blocks (every number below is a mean over the blocks). The **Pearson correlation** of two lists x and y:

> r = Σ (x − x̄)(y − ȳ) ÷ √( Σ (x − x̄)² × Σ (y − ȳ)² )

Read it as "add up, over the orders, how far x is from its average times how far y is from its average, then divide by the square root of the two sums of squared distances". x̄ (x bar) is the average of x. **Worked:** x = 1, 2, 3 and y = 2, 4, 5. x̄ = 2, ȳ = 3.667; the distances are −1, 0, +1 and −1.667, +0.333, +1.333; the top is 1.667 + 0 + 1.333 = 3.0; the sums of squares are 2 and 4.667; r = 3.0 ÷ √(2 × 4.667) = 3.0 ÷ 3.055 = **0.982**: almost in step. The **Spearman correlation** is the same formula on the **ranks** (each order's place in the sorted list): it asks whether two models put the orders in the same order, whatever their scales.

| Pair | Chances (Pearson) | Ranks (Spearman) | Errors y − p | Ranks of the late orders only |
|---|---|---|---|---|
| logistic vs logistic + slack | 0.951 | 0.929 | 0.999 | 0.951 |
| logistic vs LightGBM | 0.706 | 0.676 | 0.998 | 0.711 |
| logistic vs forest | 0.693 | 0.705 | 0.998 | 0.759 |
| logistic vs XGBoost rich | 0.427 | 0.545 | 0.991 | 0.553 |
| LightGBM vs forest | 0.911 | 0.919 | 0.999 | 0.926 |
| LightGBM vs XGBoost rich | 0.530 | 0.600 | 0.993 | 0.615 |

How to read it:

- **The two logistic regressions are near-twins** (0.93 to 0.95), and so are **LightGBM and the forest** (0.91 to 0.93): two trees of the same three inputs learn the same steps. **XGBoost rich is the most different** from everyone (0.43 to 0.62): it reads inputs the others do not have.
- **The correlation of the errors is a trap.** It is 0.991 or more for every pair. The error y − p is about +0.93 for a late order and about −0.07 for an on-time one, whichever model you ask, because the chances are small and the label decides almost everything. With 7% late orders this number says "both models saw the same labels", not "both made the same mistakes". The last column asks the right question: among the **late** orders only (where a low rank is a miss), do two models miss the same ones? The answers follow the ranks.

**Where each one is right when the others are wrong.** Every model gets its own Leo's list, the riskiest 5% of each block (3,341 calls over the four blocks, with 5,415 late orders in them; a tie at the cut is broken by a random draw, seed 0):

| Model | Late orders caught | Caught by no other model |
|---|---|---|
| logistic (course) | 606 | 40 |
| logistic + slack | 659 | 62 |
| LightGBM | 627 | 39 |
| forest (ours) | 610 | 20 |
| XGBoost rich | 628 | **355** |

1,260 late orders were on at least one list, only 168 on all five. 84.0% of the course model's calls were also on the list of the logistic with the slack, and only 26.8% on XGBoost rich's. The forest found almost nothing on its own (20): LightGBM had found the same orders (79.6% of the same calls). In the language of the forest's formula: XGBoost rich brings a small ρ; the forest, next to LightGBM, brings a ρ near 1.

### 4. Averaging: chances or ranks

The plain average of the chances, (p₁ + p₂ + … + p₅) ÷ 5, has one weakness: models speak on different scales. A model whose chances spread from 0.01 to 0.60 shouts over one whose chances stay between 0.05 and 0.12. The **mean of ranks** removes the scale. Each model's score is replaced by its rank among the orders of the block, scaled to 0..1:

> rank01 = (rank − 1) ÷ (n − 1)

Read it as "the place from the bottom minus one, divided by the number of orders minus one". **Worked**, four orders: model A gives 0.02, 0.10, 0.05, 0.30, so its ranks are 1, 3, 2, 4 and rank01 = 0, 0.667, 0.333, 1. Model B gives 0.20, 0.15, 0.40, 0.35 (another scale), ranks 2, 1, 4, 3, rank01 = 0.333, 0, 1, 0.667. The mean of ranks: 0.167, 0.333, 0.667, 0.833: the fourth order is the riskiest for the pair, the third next. A mean of ranks is a score for **ordering** (enough for AUC and Leo's list), not a chance: it has no calibration. This lab ranks within each test block of three months; a service that scores one order at a time would rank against stored scores, for example last month's.

[`combine.py`](../../labs/152-stacking-and-blending/combine.py), on the four folds:

| Combination | Fold 1 | Fold 2 | Fold 3 | Fold 4 | **Mean AUC** | Leo (fair) |
|---|---|---|---|---|---|---|
| logistic (course), alone | 0.6145 | 0.6031 | 0.5935 | 0.6604 | 0.6179 | 151.5 |
| mean of chances, all five | 0.6164 | 0.5965 | 0.6489 | **0.7261** | 0.6470 | 172.8 |
| mean of ranks, all five | 0.6162 | 0.5985 | 0.6462 | 0.7159 | 0.6442 | 169.2 |
| mean of ranks, logistic + LightGBM | 0.6160 | 0.5912 | 0.6169 | 0.6925 | 0.6291 | 162.5 |
| mean of ranks, logistic + XGBoost rich | 0.6163 | 0.6068 | 0.6569 | 0.7099 | 0.6475 | 171.8 |

Every average beat the course model and almost every single model, with nothing learned. The pair logistic + XGBoost rich, the least alike pair of part 3, did as well as all five together (0.6475 against 0.6442); the pair logistic + LightGBM, more alike, gained less (0.6291). Here the mean of chances did a little better than the mean of ranks (0.6470 against 0.6442): the five chances were on similar scales (every ECE between 0.025 and 0.036).

### 5. Blending: weights chosen on a holdout

A weighted mean of ranks, w₁ × rank₁ + … + w₅ × rank₅, with weights that add up to 1. The weights are chosen on the **holdout**: the block of three months right before the test block, predicted by base models trained on the orders before the holdout. The script tries every set of weights in steps of 0.1: with five models that is 1,001 sets (the number of ways to share 10 tenths among 5 models, (10 + 4)! ÷ (10! × 4!) = 1,001), and keeps the set with the best AUC on the holdout. Then the same weights are used, unchanged, on the test block.

| Fold | Weights (logistic, logistic + slack, LightGBM, forest, XGBoost rich) | AUC on the holdout | AUC on the test block |
|---|---|---|---|
| 1 | 0.8, 0, 0, 0, 0.2 | 0.5554 | 0.6184 |
| 2 | 0, 0.6, 0.2, 0, 0.2 | 0.6227 | 0.6063 |
| 3 | 0, 0.7, 0, 0, 0.3 | 0.6116 | 0.6633 |
| 4 | 0, 0.2, 0, 0, 0.8 | 0.6883 | 0.7159 |

Mean AUC **0.6510**, Leo's list 178.5: better than every plain average. Two things to see: the weights jump from fold to fold, following whichever model happened to win the block before; and after fold 1 the course model never gets a weight, because the logistic with the slack, its near-twin, did the same job better on every holdout.

### 6. Stacking: a model on top of the models

The **meta-model** here is a small logistic regression. Its inputs are the base models' chances, each turned into a log-odds (logit) and **scaled** (minus its average, divided by its spread), so that the weights can be compared:

> p = 1 ÷ (1 + e^(−(b + w₁z₁ + w₂z₂ + w₃z₃ + w₄z₄ + w₅z₅))),  z_j = (logit(p_j) − average_j) ÷ spread_j

Read it as "the stack's chance is the sigmoid of a starting number b plus each base model's weight times its scaled log-odds". The **logit** of a chance is ln(p ÷ (1 − p)): 0.07 becomes ln(0.07 ÷ 0.93) = −2.587. The weights are found as in 'Logistic regression by hand', by making the log loss small, plus the price 0.5 × α × (sum of the squared weights) of 'Regularization: L1 and L2', with α = 1: scikit-learn 1.10's `LogisticRegression` with its defaults. The script checks it: our meta-model and scikit-learn's give weights that differ by at most 0.0023.

**The rows it learns from must be out-of-fold.** An **out-of-fold prediction** is a prediction for a row made by a model that did not learn from that row. If the meta-model learned from the base models' predictions on their own training rows, it would learn to trust whichever model memorized them best (part 7). For orders that arrive in time, "did not learn from that row" is not enough: the model must also not have learned from **later** rows. So the out-of-fold predictions are built **forward**, block by block:

```
fold 4 (test: March-May 2018)

   ...  Jun-Aug 2017   Sep-Nov 2017   Dec 2017-Feb 2018 | Mar-May 2018
        predicted by   predicted by   predicted by      | predicted by models
        models trained models trained models trained    | trained before March 2018,
        before June    before Sep     before Dec        | combined by the meta-model
        \___________ the meta-model learns here ______/ |
```

The meta-model of a fold learns from the forward predictions of up to three blocks before its test block (46,253 orders for fold 4); then the base models trained on every order before the test block predict it, and the meta-model combines them. Fold 1 has only one block before it (March to May 2017, predicted by models trained on 2,670 orders). Each block is predicted once and reused by every fold that needs it.

**The first stack, with free weights, failed** (mean AUC 0.6041; fold 1: **0.4125**, below a coin). Its weights tell why:

| Fold | Free weights (logistic, + slack, LightGBM, forest, XGBoost rich) | Weights at least 0 |
|---|---|---|
| 1 | +0.551, −0.091, **−0.351**, +0.003, +0.092 | +0.249, 0, 0, 0, +0.018 |
| 3 | **−1.133, +1.406**, +0.065, −0.123, +0.080 | 0, +0.203, 0, 0, +0.093 |
| 4 | **−0.897, +1.151**, −0.006, −0.059, +0.302 | 0, +0.209, 0, 0, +0.295 |

In fold 1 the meta-model learned from one small block that LightGBM pointed the wrong way, and bet **against** it; on the test block LightGBM was right, and the bet turned the stack around. In folds 3 and 4 it gave the two near-twin logistic regressions (correlated 0.95) big weights of opposite signs: the near-copies of 'Regularization: L1 and L2' again, now as models instead of columns. The fix used here: **weights that may not go below 0** (the starting number b stays free). The meta-model may lean on a base model or ignore it, but never bet against it. SciPy's minimizer L-BFGS-B (a method that walks downhill on the loss and accepts limits on each weight) finds them. A quick comparison in a scratch copy also tried ranks instead of logits and one block instead of three; neither did better on the backtest, so the stack keeps logits, three blocks and weights at least 0.

| Stack | Fold 1 | Fold 2 | Fold 3 | Fold 4 | **Mean AUC** | Leo (fair) | ECE |
|---|---|---|---|---|---|---|---|
| free weights | 0.4125 | 0.6147 | 0.6751 | 0.7139 | 0.6041 | 175.8 | 0.0392 |
| **weights at least 0** | **0.6194** | 0.6078 | 0.6695 | **0.7233** | **0.6550** | **182.8** | 0.0360 |
| weights at least 0 + `promised_days` | 0.6075 | 0.6119 | 0.6727 | 0.7218 | 0.6535 | 179.8 | 0.0340 |

The stack with weights at least 0 is the best of the whole backtest. Read its fold 4 weights out loud: an order one spread above average on both the slack model's and XGBoost rich's log-odds gets 0.209 + 0.295 = 0.504 more log-odds, its odds multiplied by e^0.504 = 1.66; the other three models get nothing. Adding one raw input, `promised_days`, next to the base models (weight free) did not help (0.6535).

### 7. Leakage on purpose: what a wrong stack believes

[`combine.py`](../../labs/152-stacking-and-blending/combine.py) part 4 builds the same stack (weights at least 0, the same rows) twice more, with the meta-model's training rows predicted in two wrong ways:

- **In-sample:** by the base models trained on all of the fold's orders, those rows included: each model predicts rows it learned from.
- **Random 5-fold:** the fold's orders shuffled into five parts (scikit-learn's `KFold(5, shuffle=True)`); each part predicted by models trained on the other four, which hold orders from **after** it. Out-of-fold, but not forward.

| Way the meta rows were predicted | AUC of the base models on those rows: logistic, + slack, LightGBM, forest, XGBoost rich | Meta-model on its own rows | Meta-model on the test block |
|---|---|---|---|
| forward (honest) | 0.5830, 0.5871, 0.5421, 0.5594, 0.5631 | 0.5930 | **0.6550** |
| in-sample | 0.6114, 0.6146, 0.6453, 0.6395, **0.7070** | **0.7090** | 0.6454 |
| random 5-fold | 0.6088, 0.6116, 0.5955, 0.6001, 0.6495 | 0.6531 | 0.6521 |

(AUCs are means over the inner blocks and the four folds.) The in-sample stack believed its base models were much better than they are, most of all XGBoost rich (0.7070 against 0.5631 forward), the model with the most inputs and so the most to memorize. So the meta-model gave XGBoost rich almost everything (weight 0.887 in fold 4, nothing to the others) and reported **0.7090** on its own rows, then scored **0.6454** on the test block. The shuffled split flattered the trees less, but still (LightGBM 0.5955 against 0.5421, XGBoost rich 0.6495 against 0.5631) and also tilted the weights to XGBoost rich. Both wrong stacks scored **below** the honest one on the test blocks (0.6454 and 0.6521 against 0.6550).

The honest stack reports less than it then scores (0.5930 against 0.6550): its inner blocks were predicted by models trained on fewer orders than the final ones, and the later blocks were easier to rank. An honest estimate on drifting data can be too low; a leaky one is too high and also picks the wrong weights.

### 8. scikit-learn's `StackingClassifier`

[`sklearn_stacking.py`](../../labs/152-stacking-and-blending/sklearn_stacking.py) reads the defaults from the installed scikit-learn 1.10.0 (its documentation says the same):

- `final_estimator=None`: the meta-model is a `LogisticRegression`;
- `cv=None`: "the default 5-fold cross validation"; for a classifier with a yes/no label it becomes `StratifiedKFold(n_splits=5, shuffle=False)`: five parts, each keeping the share of late orders, the rows **not** shuffled;
- `stack_method="auto"`: each base model's `predict_proba` (for a yes/no label, one column per base model);
- `passthrough=False`: the meta-model sees only the base predictions, not the raw inputs;
- and, in its own words, "`estimators_` are fitted on the full `X` while `final_estimator_` is trained using cross-validated predictions of the base estimators using `cross_val_predict`".

**What the default split does to orders in time.** On the 57,317 orders before March 2018, sorted by purchase time, each of the five parts is a stretch of consecutive orders. Part 1 holds the orders of September 2016 to August 2017, and **77.4%** of the orders its models learned from were bought after the last of them; part 2 48.3%, part 3 37.2%, part 4 9.2%, part 5 0%. Four of the five parts are predicted by models that know the future. (Unsorted rows would be worse: then every part mixes all months.)

**`TimeSeriesSplit` is refused.** `TimeSeriesSplit(5)`, scikit-learn's split for time (part j predicted by models trained only on the parts before it), raised `ValueError: cross_val_predict only works for partitions`. `StackingClassifier` needs every training row predicted exactly once, and a forward split never predicts the first part. Two ways out: build the forward predictions yourself (this page's stack), or train the base models yourself and pass `cv="prefit"`, "to assume the `estimators` are prefit", so that `fit()` trains only the meta-model on the rows you give it.

The backtest with three scikit-learn style base models (the course's pipeline, LightGBM with 100 fixed trees, scikit-learn's `RandomForestClassifier` with the forest's settings), the same final estimator each time:

| Way | Fold 1 | Fold 2 | Fold 3 | Fold 4 | Mean AUC | Leo (fair) |
|---|---|---|---|---|---|---|
| logistic alone | 0.6145 | 0.6031 | 0.5935 | 0.6604 | 0.6179 | 151.5 |
| LightGBM alone | 0.5881 | 0.5783 | 0.6314 | 0.6859 | 0.6209 | 160.1 |
| a. `StackingClassifier`, default cv | 0.6073 | 0.5877 | 0.6171 | 0.6952 | 0.6268 | 160.0 |
| b. `cv=KFold(5, shuffle=True)` | 0.6051 | 0.5866 | 0.6188 | 0.6970 | 0.6269 | 161.8 |
| c. `cv="prefit"`, meta on the last 3 months | 0.5389 | 0.5745 | 0.5788 | 0.6745 | 0.5917 | 153.8 |
| d. forward stack (ours) | 0.6019 | 0.5928 | 0.6173 | 0.6971 | 0.6273 | 160.2 |

Here the leak of the default split cost almost nothing on the test blocks (0.6268 against 0.6273): with three base models whose weights all came out positive, the wrong beliefs (LightGBM's out-of-fold AUC on the inner blocks: shuffled 0.5978, default 0.5478, forward 0.5382) moved the weights but not the order of the orders much. Do not count on that: part 7 showed a leak picking the wrong weights. Way c is blending done with scikit-learn: the base models are trained before the holdout and **not** trained again, so they miss the last three months, and the meta-model learns from one block; it was the worst (0.5917).

### 9. The spring, with ranges

`combine.py` part 5 compares every candidate with the course model on fold 4, the spring (20,550 orders, 1,000 paired draws, seed 0):

| Candidate | AUC − course (95% range) | Leo − course (95% range) |
|---|---|---|
| LightGBM | +0.0290 (+0.0196 to +0.0386) | +7.8 (−10.4 to +24.9) |
| mean of chances, all five | **+0.0658** (+0.0567 to +0.0744) | +37.0 (+16.0 to +57.0) |
| mean of ranks, logistic + LightGBM | +0.0321 (+0.0271 to +0.0373) | +12.0 (−4.0 to +26.0) |
| mean of ranks, logistic + XGBoost rich | +0.0496 (+0.0416 to +0.0567) | +37.0 (+14.0 to +56.5) |
| blend (weights on the holdout) | +0.0555 (+0.0432 to +0.0670) | +61.0 (+30.0 to +90.0) |
| stack, weights at least 0 | +0.0629 (+0.0517 to +0.0735) | +66.0 (+38.0 to +97.0) |

Every candidate's AUC range lies above 0 in the spring (the full list is in `results.md`). The mixes gain more than any single model.

### 10. The exam, once: is a mix a hedge?

**The rule, written in [`exam.py`](../../labs/152-stacking-and-blending/exam.py) before it ran:** the candidates are the five base models and the nine combinations of `combine.py`, unchanged; the backtest winner is the combination with the highest mean AUC (the stack with weights at least 0, 0.6550); a candidate beats the course model only if its paired exam AUC range does not lie entirely below 0 **and** its Leo's list is not below 76 by more than the range (the rule of 'XGBoost, LightGBM and CatBoost'). A combination is a **hedge** (a bet that limits the loss of another bet) if it gains on the spring (its range there lies above 0) **and** does not lose the exam. For the exam, the blend's weights are chosen on March to May 2018 and the meta-model learns from September 2017 to May 2018.

| Candidate | Backtest mean AUC | Exam AUC | Exam − course (95% range) | Leo (of 930) | Leo − 76 (95% range) | ECE |
|---|---|---|---|---|---|---|
| logistic (course) | 0.6179 | **0.7343** | | 76.0 | | 0.0535 |
| logistic + slack | 0.6412 | 0.6420 | −0.0923 (−0.1055 to −0.0801) | **95.0** | +19.0 (+6.0 to +32.0) | 0.0579 |
| LightGBM | 0.6222 | 0.5702 | −0.1641 (−0.1842 to −0.1450) | 79.0 | +3.0 (−9.0 to +14.0) | 0.0518 |
| forest (ours) | 0.6183 | 0.4882 | −0.2461 (−0.2712 to −0.2209) | 75.0 | −1.0 (−12.0 to +9.2) | 0.0533 |
| XGBoost rich | 0.6437 | 0.5796 | −0.1547 (−0.1750 to −0.1339) | 67.0 | −9.0 (−23.0 to +8.0) | 0.0698 |
| mean of chances, all five | 0.6470 | 0.6101 | −0.1242 (−0.1402 to −0.1076) | 84.0 | +8.0 (−2.0 to +20.0) | 0.0556 |
| mean of ranks, all five | 0.6442 | 0.6132 | −0.1211 (−0.1370 to −0.1055) | 79.0 | +3.0 (−6.0 to +13.0) | |
| mean of ranks, logistic + LightGBM | 0.6291 | 0.6652 | −0.0691 (−0.0793 to −0.0593) | 70.0 | −6.0 (−13.0 to +3.3) | |
| mean of ranks, logistic + XGBoost rich | 0.6475 | **0.6752** | −0.0591 (−0.0694 to −0.0483) | 86.0 | +10.0 (−1.0 to +24.0) | |
| blend (weights on the holdout) | 0.6510 | 0.6019 | −0.1324 (−0.1503 to −0.1148) | 85.0 | +9.0 (−5.0 to +22.0) | |
| stack, free weights | 0.6041 | 0.5717 | −0.1626 (−0.1830 to −0.1432) | 76.0 | +0.0 (−18.0 to +17.0) | 0.1056 |
| **stack, weights at least 0** (backtest winner) | **0.6550** | 0.6151 | −0.1192 (−0.1357 to −0.1024) | 86.0 | +10.0 (−2.0 to +23.0) | 0.1156 |
| stack at least 0 + `promised_days` | 0.6535 | 0.6005 | −0.1338 (−0.1517 to −0.1159) | 80.0 | +4.0 (−8.0 to +17.0) | 0.1137 |

1,000 paired draws, seed 0. **No candidate passes the rule, and none is a hedge**: every exam AUC range lies below 0. The backtest winner, the stack, scored 0.6151. The best mix on the exam, the mean of ranks of the course model and XGBoost rich (0.6752), still lost by 0.059.

**Why the summer.** The earlier pages found it: in June to August 2018 the shop cut its promises, most of all for near orders, and the trees, step functions that stay flat beyond the promises they saw, kept reading "near means safe" ('A decision tree: the best question', 'A forest of random trees', 'XGBoost, LightGBM and CatBoost'). What this page adds is what a mix does with that. By month:

| | June | July | August |
|---|---|---|---|
| logistic (course) | 0.7218 | **0.6630** | **0.6567** |
| LightGBM | 0.6992 | 0.5808 | 0.4130 |
| forest (ours) | 0.6899 | 0.5487 | **0.3582** |
| mean of ranks, logistic + LightGBM | 0.7251 | 0.6216 | 0.5159 |
| mean of ranks, logistic + XGBoost rich | **0.7649** | 0.6271 | 0.5324 |
| stack, weights at least 0 | 0.7480 | 0.5923 | 0.4546 |

- **In June the mixes won** (0.7649 against 0.7218): the trees were still right, and the mix added what they knew.
- **In August the trees pointed the wrong way** (0.4130, 0.3582: below a coin). An average gives a backwards model a vote: half of a 0.6567 ranking and half of a 0.4130 one landed between them (0.5159). A hedge works when one model is noisy, not when it is confidently wrong.
- **The stack could not know.** Its meta-model learned from September 2017 to May 2018, when the logistic with the slack and XGBoost rich did best; it gave the course model a weight of **0** (exam weights: 0, 0.297, 0, 0, 0.309). Nothing in the past said that the course model would be the one to hold. A meta-model learns which model was right **before**; a change of regime is exactly when that stops being true.
- **And it lost its calibration** (ECE 0.1156 against 0.0535): it learned its starting number b on blocks with 8% to 10% late orders, and the exam had 3.61%.

### 11. What a stack costs

`combine.py` part 6: train on the 57,317 orders before March 2018 and score the 20,550 of the spring, medians of 3 runs; LightGBM and XGBoost with 8 threads, our forest with 8 processes, the logistic regressions on one thread (`OPENBLAS_NUM_THREADS=1`):

| Step | Time |
|---|---|
| logistic (course), train once and score | 0.058 s |
| logistic + slack | 0.072 s |
| LightGBM | 0.151 s |
| forest (ours) | 3.032 s |
| XGBoost rich | 0.443 s |
| all five once | 3.756 s |
| meta-model: train on 46,253 rows / score 20,550 | 32.8 ms / 2.1 ms |

A stack with three inner blocks trains every base model **four** times (once per block, once on everything): about 15 s against 0.058 s for the course model, 260 times more. The meta-model itself is cheap; the cost is in the base models. In a service, every prediction would need all five models, the slack and the seller's history computed at the moment of the purchase, five things to keep in step through `features.py` ('One feature, two codes: training-serving skew') and five things that can break.

### 12. When stacking pays, and when it does not

- **It pays** when the models are good and different (small ρ), and the relation between inputs and label stays the same from the rows the meta-model learns from to the rows it scores: a competition with a random test set, a stable business. Here: every mix beat every single model on the backtest, and the spring gain of the stack was +0.0629.
- **It does not pay** when the world changes: the meta-model trusts whoever was right before, and an average gives a model that has turned backwards half the say. Then a mix inherits the failure of its worst member.
- **It must be built without leakage:** out-of-fold predictions for the meta-model, built forward for data in time; any statistic learned from labels (the slack, a seller's history) learned inside each training part; the blend's weights and the meta-model chosen on rows the base models did not see; and the whole construction scored on a later period it never touched.

### Key terms

| Term | Meaning |
|---|---|
| **Stacking** | Combining base models with a second model, the meta-model, trained on their out-of-fold predictions (stacked generalization, Wolpert 1992) |
| **Blending** | Combining base models with weights (or a small model) chosen on one holdout that the base models did not learn from |
| **Meta-model** | The model on top in stacking; here a logistic regression on the base models' scaled log-odds, with weights at least 0 |
| **Base model** | One of the models whose predictions are combined |
| **Out-of-fold prediction** | A prediction for a row made by a model that did not learn from that row; for data in time it must also come from a model trained only on earlier rows (forward) |
| **Forward prediction** | A prediction for a block from a model trained only on the rows before the block |
| **Model diversity** | How differently models predict; measured by the correlation of their ranks, of their misses, and by how many cases only one model gets right |
| **Mean of ranks** | Averaging each model's rank of a case, scaled to 0..1, instead of its score; removes differences of scale; gives an order, not a chance |
| **Non-negative weights** | A limit on the meta-model: it may ignore a base model but never bet against it; protects against near-twin models with opposite weights |
| **StackingClassifier** | scikit-learn's ready-made stack; `cv=None` means `StratifiedKFold(5)` without shuffling, which lets base models see later rows on data in time |
| **Hedge** | A combination meant to limit a loss: here, a mix that gains on the spring and does not lose the summer exam |

### Common mistakes

- Training the meta-model on the base models' predictions for their own training rows: the in-sample stack believed an AUC of 0.7090 and scored 0.6454, after giving almost all its weight to the model that memorized most.
- Building out-of-fold predictions with a random split on data in time: every row is predicted by models that saw later rows (LightGBM's out-of-fold AUC rose from 0.5421 forward to 0.5955 shuffled).
- Using `StackingClassifier`'s default `cv` on orders sorted by time: four of its five parts are predicted by models that learned from the future (77.4% of the training orders for part 1). `TimeSeriesSplit` is refused; build the predictions forward or use `cv="prefit"`.
- Judging diversity by the correlation of the errors y − p on a rare label: it was 0.991 or more for every pair. Use ranks, misses among the positives, and who catches what.
- Free weights in the meta-model with near-twin base models: −1.133 and +1.406 for the two logistic regressions, and a bet against LightGBM that put fold 1 at 0.4125.
- Choosing the blend's weights, or the meta-model, on the test block itself: then the test score measures the choice, not the model.
- Expecting an average to hedge a change of regime: half of a backwards model (August AUC 0.4130) pulled the mix with the course model down to 0.5159.
- Trusting a stack's calibration after the share of positives moves: ECE 0.1156 on the exam.
- Forgetting the cost: the stack trains every base model four times and needs every input of every model at serving time.

### Read more

- David H. Wolpert, *Stacked generalization*, Neural Networks 5(2), 241–259, 1992: the paper that named stacking.
- Leo Breiman, *Stacked regressions*, Machine Learning 24(1), 49–64, 1996: stacking for numbers, with linear combinations of the base models.
- scikit-learn's user guide, [*Stacked generalization*](https://scikit-learn.org/stable/modules/ensemble.html#stacking), and the reference pages of [`StackingClassifier`](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.StackingClassifier.html) (the defaults of part 8, version 1.10.0) and [`TimeSeriesSplit`](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html).

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. Every step reads the shop's database (the PostgreSQL container `orbit-postgres` must be running); nothing is written to it. No graphics card is needed.

This is a **Lab** iteration: you run experiments and read what they say. The scripts are in [`labs/152-stacking-and-blending/`](../../labs/152-stacking-and-blending/) (the folder of this page's experiments); each one explains itself at its top. [`stack.py`](../../labs/152-stacking-and-blending/stack.py) holds what they share: the blocks of time, the five base models, the forward predictions, the mean of ranks, the weight grid of blending and the meta-model. It reuses the lab of 'XGBoost, LightGBM and CatBoost' (its folds, scores and training of each library). A few words used below: a **base model** is one of the five models being combined; the **meta-model** is the small logistic regression on top that combines them; a **forward prediction** for a block of three months comes from a model trained only on the orders bought before the block; the **holdout** is the block right before the test block, where the blend's weights are chosen; an **out-of-fold prediction** comes from a model that did not learn from that row. Two environment variables (settings handed to a program when it starts) come first in every command: `OPENBLAS_NUM_THREADS=1` keeps NumPy on one thread, and `OMP_NUM_THREADS=8` lets XGBoost, LightGBM and scikit-learn use 8 threads (lines of work that run at the same time).

### 1. How different are the five? (2 min)

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/152-stacking-and-blending/diversity.py
```

[`diversity.py`](../../labs/152-stacking-and-blending/diversity.py) trains the five base models on four blocks (about 15 seconds) and prints (shortened):

```
   correlation of the ranks (Spearman)
                     LR  LR+slack      LGBM    forest  XGB rich
   LR             1.000     0.929     0.676     0.705     0.545
   LGBM           0.676     0.738     1.000     0.919     0.600
   correlation of the errors y - p
   LR             1.000     0.999     0.998     0.998     0.991
   model                 late caught   caught by no other model
   logistic (course)             606                         40
   forest (ours)                 610                         20
   XGBoost rich                  628                        355
```

What to look at: the near-twins (the two logistic regressions; LightGBM and the forest), XGBoost rich far from everyone, the useless 0.99 of the errors, and the 355 late orders only XGBoost rich found.

### 2. Average, blend, stack, and break it on purpose (3 min)

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/152-stacking-and-blending/combine.py
```

It takes about two and a half minutes (part 4 trains 100 extra models for the leaky stack). Start it, and while it runs open [`stack.py`](../../labs/152-stacking-and-blending/stack.py) and read three functions: `forward_predictions()` (every block predicted by models trained only before it), `choose_blend_weights()` (1,001 sets of weights tried on the holdout) and `MetaModel.fit()` (the log loss, the price on the weights, and the limits `(0.0, None)` that keep the base models' weights at least 0). What it printed on our server (shortened; the full output is in [`results.md`](../../labs/152-stacking-and-blending/results.md)):

```
   blend (weights on the holdout)     0.6184  0.6063  0.6633  0.7159   mean 0.6510  Leo  178.5
   stack, free weights                0.4125  0.6147  0.6751  0.7139   mean 0.6041  Leo  175.8  ECE 0.0392
   stack, weights >= 0                0.6194  0.6078  0.6695  0.7233   mean 0.6550  Leo  182.8  ECE 0.0360
   fold 3 stack, free weights          -1.133 +1.406 +0.065 -0.123 +0.080
   time-ordered (honest)  0.5830  0.5871  0.5421  0.5594  0.5631               0.5930      0.6550
   in-sample              0.6114  0.6146  0.6453  0.6395  0.7070               0.7090      0.6454
   random 5-fold          0.6088  0.6116  0.5955  0.6001  0.6495               0.6531      0.6521
```

What to look at: the blend's weights jumping from fold to fold; the free weights of opposite signs; in part 4, the last two columns (what each stack believes about itself, and what it then scores); in part 5, every range above 0 in the spring; in part 6, where the time goes.

### 3. scikit-learn's stack and its default split (2 min)

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/152-stacking-and-blending/sklearn_stacking.py
```

[`sklearn_stacking.py`](../../labs/152-stacking-and-blending/sklearn_stacking.py) takes about a minute and prints (shortened):

```
   cv=None for a classifier with a yes/no label becomes: StratifiedKFold(n_splits=5, random_state=None, shuffle=False)
   part 1: predicts orders of 2016-09-15 to 2017-08-29; 77.4% of its training orders come after them
3. cv=TimeSeriesSplit(5)
   ValueError: cross_val_predict only works for partitions
   a. default cv (5 parts, in order)  0.6073  0.5877  0.6171  0.6952   mean 0.6268  Leo  160.0
   c. prefit on the last 3 months     0.5389  0.5745  0.5788  0.6745   mean 0.5917  Leo  153.8
   d. time-ordered stack (ours)       0.6019  0.5928  0.6173  0.6971   mean 0.6273  Leo  160.2
```

What to look at: the default turned into an unshuffled split, the share of future orders behind each part, the error of `TimeSeriesSplit`, and `cv="prefit"` used for blending.

### 4. The exam, once (2 min)

Read the rule and the list `SPRING_GAIN` at the top of [`exam.py`](../../labs/152-stacking-and-blending/exam.py) first: both were written before it ran. Then:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/152-stacking-and-blending/exam.py
```

It takes about a minute and a half. What it printed on our server (shortened):

```
   stack, weights >= 0          meta weights +0.000 +0.297 +0.000 +0.000 +0.309
   logistic (course)                    0.6179  151.5 |   0.7343   76.0  0.0535
   mean of ranks, LR + XGBoost rich     0.6475  171.8 |   0.6752   86.0     -
   stack, weights >= 0                  0.6550  182.8 |   0.6151   86.0  0.1156
   backtest winner among the combinations (highest mean AUC): stack, weights >= 0
   mean of ranks, LR + XGBoost rich   AUC -0.0591 (-0.0694 to -0.0483)   Leo  +10.0 (  -1.0 to  +24.0)   fails the rule; no hedge
5a. AUC by month of the exam
                                          June     July   August
   logistic (course)                    0.7218   0.6630   0.6567
   forest (ours)                        0.6899   0.5487   0.3582
```

What to look at: the course model's weight of 0 in the stack; the backtest column against the exam column; every range below 0; June against August.

### 5. Read the forward stack in ten lines (1 min)

Open `combine_fold()` in [`combine.py`](../../labs/152-stacking-and-blending/combine.py), part d (shortened here):

```python
meta_rows = [in_block(orders, b) for b in inner]  # the (up to three) blocks before the test block
y_meta = np.concatenate([labels_of(r) for r in meta_rows])  # their answers
oof = [np.concatenate([preds[(n, b)] for b in inner]) for n in BASE_NAMES]  # forward predictions
meta = MetaModel().fit(oof, y_meta)  # weights at least 0, learned on the past blocks only
stacked = meta.predict(test)  # test = the base models trained before the block, on the block
```

Every row the meta-model learns from was predicted by a model trained before that row's block, and the test block is touched only by `predict()`. Change `INNER_BLOCKS` in `stack.py` from 3 to 1 and run `combine.py` again if you want to see the stack learn from one block only (then set it back).

### What you built

- A measurement of how different five late-delivery models are, with the correlation of chances, ranks, errors and misses, and who catches which late orders: [`diversity.py`](../../labs/152-stacking-and-blending/diversity.py)
- Plain averages, a blend with weights chosen on a holdout, and a stack whose meta-model learns from forward out-of-fold predictions, with weights at least 0; the same stack built in two leaky ways, to see what it believes; the spring with ranges and the cost: [`combine.py`](../../labs/152-stacking-and-blending/combine.py) and [`stack.py`](../../labs/152-stacking-and-blending/stack.py)
- scikit-learn's `StackingClassifier` checked: its defaults, the future behind its default split, the refusal of `TimeSeriesSplit`, and `cv="prefit"`: [`sklearn_stacking.py`](../../labs/152-stacking-and-blending/sklearn_stacking.py)
- The exam opened once for every candidate, with a rule and a hedge test written before: [`exam.py`](../../labs/152-stacking-and-blending/exam.py); every number in [`results.md`](../../labs/152-stacking-and-blending/results.md)
- An answer for Ravi: "On our backtest every mix beat every single model: the best stack reached 0.6550 against 0.6179 for today's model, and +0.0629 in the spring, built without leakage (the meta-model learns from predictions made forward in time; built the leaky way, it believed 0.7090 and scored 0.6454). But on the summer exam every mix lost to today's model; the best, today's model averaged with XGBoost, scored 0.6752 against 0.7343. When the trees turn backwards, as in August, an average gives them half the say, and the stack had learned from the past to give today's model no weight at all. A blend is a hedge against noise, not against a changed world. We keep today's model, and a stack would also cost five models at serving time."

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **base model** is one of the models being combined; the **meta-model** is the model on top that combines them; an **out-of-fold prediction** comes from a model that did not learn from that row; a **forward prediction** comes from a model trained only on orders bought before the row's block; **AUC** is the chance that a random late order scores above a random on-time one (0.5 = a coin).

**1.** The correlation of the errors y − p was 0.991 or more for every pair of the five models. Why does that number say so little?

- A. The models were trained on the same orders
- B. Correlations above 0.99 are rounding errors
- C. The script computed it on the training orders
- D. With about 7% late orders the chances are small, so y − p is about +0.93 for every late order and −0.07 for every on-time one whichever model you ask: the label dominates, and the number says "same labels", not "same mistakes"

**Your answer:**

**2.** XGBoost rich caught 355 late orders that no other model caught; the forest caught 20. What explains the difference?

- A. The forest was trained on fewer orders
- B. XGBoost rich reads inputs the others do not have (the seller's history, states, category, the slack), so it ranks differently (rank correlation 0.55 to 0.60 with the others); the forest learned the same steps as LightGBM from the same three inputs (0.919), so LightGBM had already found its orders
- C. XGBoost rich is calibrated and the forest is not
- D. The forest's ties were broken at random

**Your answer:**

**3.** A block has 5 orders. An order has the 4th lowest score of a model. What is its rank01, (rank − 1) ÷ (n − 1)?

- A. 0.25
- B. 0.6
- C. 0.75
- D. 0.8

**Your answer:**

**4.** In blending, the weights are chosen on the holdout, the three months before the test block. Why must the base models that predict the holdout be trained only on orders before it?

- A. To save time
- B. Because the holdout has no labels
- C. Because the weights must add up to 1
- D. Otherwise the weights would be chosen on predictions for rows the models learned from, and would favor the model that memorized most instead of the one that predicts new months best

**Your answer:**

**5.** For fold 4 (test: March to May 2018), from which rows does the meta-model of the forward stack learn?

- A. From June 2017 to February 2018, three blocks, each predicted by base models trained only on the orders before that block
- B. From all orders before March 2018, predicted by models trained on all of them
- C. From the test block, with the labels hidden
- D. From a random fifth of the orders before March 2018

**Your answer:**

**6.** The stack with free weights gave the course model −1.133 and the logistic with the slack +1.406 in fold 3, and scored 0.4125 on fold 1. What went wrong, and what fixed it?

- A. The two logistic regressions are near-twins (correlated 0.95), so free weights trade off into big opposite signs, and on fold 1 the meta-model bet against LightGBM; weights that may not go below 0 (mean 0.6550 against 0.6041) fixed it
- B. The learning rate was too high
- C. The logits were not scaled; scaling fixed it
- D. The meta-model had too few rows; more rows fixed it

**Your answer:**

**7.** The stack trained on in-sample predictions reported an AUC of 0.7090 on its own rows and scored 0.6454 on the test blocks, with a weight of 0.887 on XGBoost rich in fold 4. Why?

- A. XGBoost rich is the best model on new months
- B. Each base model predicted rows it had learned from; XGBoost rich, with the most inputs, memorized most (0.7070 there against 0.5631 forward), so the meta-model trusted it too much and believed a score it could not reach
- C. The in-sample stack had more rows
- D. The weights at least 0 forced it

**Your answer:**

**8.** What does `StackingClassifier(cv=None)` do in scikit-learn 1.10 for a yes/no label, and what did it do to the 57,317 orders sorted by time?

- A. It uses `TimeSeriesSplit(5)`, so nothing leaks
- B. It uses a random 20% holdout
- C. It uses `StratifiedKFold(n_splits=5, shuffle=False)`: five stretches of consecutive orders; part 1 (September 2016 to August 2017) was predicted by models 77.4% of whose training orders came after it
- D. It trains the meta-model on in-sample predictions

**Your answer:**

**9.** `StackingClassifier` with `cv=TimeSeriesSplit(5)` raised "cross_val_predict only works for partitions". What does that mean, and what can you do instead?

- A. A forward split never predicts its first part, while `StackingClassifier` needs every training row predicted exactly once; build the forward predictions yourself, or train the base models yourself and use `cv="prefit"`, which only fits the meta-model on the rows you give it
- B. The data must be shuffled first
- C. TimeSeriesSplit needs more than five parts
- D. The base models must be regressors

**Your answer:**

**10.** On the exam, the mean of ranks of the course model and LightGBM scored 0.6652 against the course model's 0.7343 (range −0.0793 to −0.0593), and in August LightGBM's AUC was 0.4130. Was the mix a hedge, and why?

- A. Yes: it gained in the spring, so it is a hedge
- B. No: its exam range lies below 0; an average gives each model a say, and in August LightGBM ranked the orders the wrong way, so the mix landed between the two (0.5159); a hedge protects against a noisy model, not a confidently wrong one
- C. Yes: 0.6652 is above 0.5
- D. No: ranks cannot be averaged

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Base model, meta-model:** the models being combined, and the model on top that learns how to combine them.
- **Out-of-fold prediction:** a prediction for a row from a model that did not learn from that row.
- **Blending:** combining with weights chosen on one holdout.
- **Leakage:** a model seeing, during training, information it would not have at the moment of the prediction.

### Machine learning engineering

**1. What is stacking, and how do you avoid leakage when you build it?**

*Base models, meta-model, out-of-fold predictions, refit on all, what leaks (in-sample, random folds on time data, statistics learned from labels), how you check.*

**2. What is the difference between blending and stacking?**

*One holdout or out-of-fold predictions for every row, what the meta-model learns from, cost, data used.*

**3. Why do the models in an ensemble need to be diverse, and how do you measure it?**

*ρσ², correlation of predictions and of ranks, misses among the positives, who catches what, the trap of correlating errors on a rare label.*

**4. How do you stack models on data that arrive in time, and what is wrong with scikit-learn's default?**

*Forward out-of-fold predictions, StratifiedKFold without shuffling, TimeSeriesSplit refused, prefit.*

**5. Average the probabilities or the ranks?**

*Scales, calibration, what each gives, what the service needs.*

**6. When would you not put a stacked ensemble into production?**

*Drift, cost, latency, maintenance, calibration, what your exam said.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers one:

| Question | In our words | Where the answer is |
|---|---|---|
| ML 156 | Stacking and blending: what are they, how do they differ, and how do you build them without leakage? | Theory parts 1 and 4 to 8 (averaging, blending, stacking, the forward out-of-fold predictions, leakage measured, scikit-learn's stack), part 10 (what a mix did on the exam), and the model answers of interview questions 1, 2 and 4 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 152 | [Stacking and blending](phase-13-trees-and-boosting/152-stacking-and-blending.md) | Lab | 7/10 | 9/10 | 2027-07-20 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from steps 2 and 4 of the practice (put the next free number in the first column):

```
| N | 152 · Stacking and blending | Five base models (course logistic, logistic + slack, LightGBM, our forest, XGBoost rich) averaged, blended (weights on the holdout) and stacked (logistic meta-model on forward out-of-fold predictions, weights >= 0); rolling backtest of 4 folds, exam once | backtest mean AUC: stack 0.6550, blend 0.6510, mean of chances 0.6470 vs course 0.6179; spring stack +0.0629 (+0.0517 to +0.0735); exam: best mix (ranks, course + XGBoost rich) 0.6752, stack 0.6151 vs course 0.7343, every paired range below 0, no hedge | leaky in-sample stack believed 0.7090, scored 0.6454; StackingClassifier default cv: part 1 predicted with 77.4% future training orders; stack trains each base model 4x (about 15 s vs 0.058 s) | `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/152-stacking-and-blending/exam.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 152: Stacking and blending"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'XGBoost, LightGBM and CatBoost', theory part 7: "the last three months of the fold's own training orders are held back, the model learns from the orders before them and stops after 50 trees without a lower log loss on the held-back months; then it is trained again on all the fold's orders with that number of trees." This page's blend does the same with its weights: chosen on the block before the test block, never on the test block.
*Why not the others:* A: choosing on the test block would make the test a validation set. C: that is scikit-learn's histogram boosting default the lab turned off. D: the number came out between 3 and 147 depending on the fold and the rate.

**2. C.** Taught in 'XGBoost, LightGBM and CatBoost', theory part 9: "every delivered order becomes an event at its delivery time (when its lateness became known)", and `merge_asof` takes the last event strictly before the purchase. The same rule is behind this page's forward predictions: a model may only learn from what was known before the rows it predicts.
*Why not the others:* A: speed is not the reason. B: every order has a seller. D: the model predicts the label late, not the delivery date.

**3. A.** Taught in 'XGBoost, LightGBM and CatBoost', theory part 10: "A tree is a step function: beyond the last threshold it saw, its prediction stays flat, while the logistic regression's line keeps leaning, and its weight on `promised_days` carried the summer." On this page that is why the trees turned backwards in August, and why a mix with them lost.
*Why not the others:* B: trees read any number. C: the exam was opened once, after training. D: no orders are dropped.

**4. D.** Taught in 'XGBoost, LightGBM and CatBoost', theory part 9: the medians of 20 distance bands are "learned inside each fold on its training orders only". Delivery days are known only after delivery; computed on all orders, they would carry answers from the test block into the input. This page's `fit_predict_many()` learns the slack on the training part of every single fit, the inner ones included.
*Why not the others:* A: it makes the code longer, not shorter. B: the test block has distances. C: they change slowly; the point is which orders they are learned from.

**5. D.** Taught in 'A forest of random trees', theory part 8: "Averaging removes the differences between the trees ... (variance). It cannot remove an error that all the trees share. ... what the trees have in common (ρ) stays in the average." This page meets the same limit one level up: an average of models that learned "near means safe" keeps it.
*Why not the others:* A: averaging lowers variance, not bias. B: it removed a lot of variance on three inputs (a tree's wobble 0.0495, a forest's 0.0225). C: it did not remove the exam error.

**6. B.** Taught in 'Gradient boosting for any loss', theory part 8's table: the forest's "What the ensemble fixes: variance: averaging cancels the trees' different mistakes"; boosting's "bias: every tree fixes part of what is still wrong". A stack of different kinds of models is a third way: it combines models that are wrong in different places.
*Why not the others:* A and C: each fixes one of the two, and the other one each. D: both changed the scores, not only the speed.

**7. A.** Taught in 'Leakage: when the answer hides in the data', theory part 2: "a legitimate model only uses information from a time before the moment it is asked. For the late-delivery model, the moment of prediction is the purchase." A stack must obey it twice: in its inputs, and in the predictions its meta-model learns from.
*Why not the others:* B: training time has nothing to do with it. C: dates are allowed if known at the purchase. D: no model predicts exactly.

**8. C.** Taught in 'What the weights mean', theory part 6: "The odds ratio per 10 kg falls from 1.1929 to 1.1134 ... The model predicts as well as before", and a weight means "with the other inputs in this model held fixed". This page's free meta-model did the same with two near-twin models: weights of −1.133 and +1.406.
*Why not the others:* A: the weight changed. B: the training log loss hardly moved (0.259476 to 0.259426). D: no weight became 0.

**9. D.** Taught in 'Regularization: L1 and L2', theory part 3: "Two copies of a column with weights a and b pay a² + b², which for a fixed total a + b is smallest when a = b. So ridge shares the weight equally", 1.401 and 1.399 at λ = 0.001. This page's meta-model has the same price (α = 1) and still split the twins −1.133 and +1.406: the price was too small for that; the limit "at least 0" stopped the opposite signs.
*Why not the others:* A: dropping a copy is what the lasso did. B and C: ridge pulls weights toward 0 and shares them.

**10. A.** Taught in 'ROC-AUC by hand', theory part 4: AUC is "the chance that a random late order gets a higher score than a random on-time one ... below 0.5 the scores point the wrong way"; turning the scores around swaps every won pair for a lost one, 1 − 0.36 = 0.64. On this page the forest scored 0.3582 in August 2018: backwards.
*Why not the others:* B: turning the scores around changes every pair. C: a coin needs no information; turning a ranking around keeps all of it. D: only a model with AUC 0 turns into a perfect one.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** Theory part 3: y − p is about +0.93 for a late order and −0.07 for an on-time one whatever the model, so any two models' errors correlate 0.991 or more. The useful measure is the ranks among the late orders only (0.553 to 0.951 here).
*Why not the others:* A: they were trained on the same orders, but that does not make their rankings alike (0.545 for the course model and XGBoost rich). B: the numbers are real; they measure the wrong thing. C: they were computed on the test blocks.

**2. B.** Theory part 3: XGBoost rich ranks the orders differently from everyone (0.545 to 0.600) because it reads other inputs; LightGBM and the forest share 79.6% of their calls, so the forest found only 20 orders alone.
*Why not the others:* A: all five were trained on the same orders before each block. C: calibration does not change who is on the list. D: ties at the cut were few; LightGBM had found the same orders.

**3. C.** Theory part 4: rank01 = (4 − 1) ÷ (5 − 1) = 3 ÷ 4 = 0.75. The lowest order gets 0, the highest 1.
*Why not the others:* A: 0.25 is the 2nd lowest. B: 0.6 is 3 ÷ 5, dividing by n instead of n − 1. D: 0.8 is 4 ÷ 5, the rank divided by n.

**4. D.** Theory part 5 and part 7: weights chosen on rows the models learned from favor the model that memorized most; the in-sample stack gave XGBoost rich 0.887 and fell to 0.6454. Forward predictions on the holdout show how each model does on months it has not seen.
*Why not the others:* A: it costs an extra training per model. B: the holdout has labels; the weights are chosen with them. C: the weights add up to 1 either way.

**5. A.** Theory part 6: the meta-model of fold 4 learns from June to August 2017, September to November 2017 and December 2017 to February 2018 (46,253 orders), each block predicted by models trained before it; then the base models trained before March 2018 predict the spring.
*Why not the others:* B: that is the in-sample way of part 7. C: the test block is only predicted. D: a random fifth is the shuffled way, with later orders in training.

**6. A.** Theory part 6: correlated models trade off weights (the near-copies of 'Regularization: L1 and L2'), and on fold 1 the meta-model learned from one small block to bet against LightGBM, which was right on the test block. With weights at least 0: fold 1 0.6194, mean 0.6550.
*Why not the others:* B: a logistic regression found by L-BFGS-B has no learning rate here. C: the logits were scaled in both versions. D: fold 3 learned from 35,510 rows (three blocks) and still split the twins.

**7. B.** Theory part 7: in-sample predictions flatter every model, most of all the one with the most inputs (XGBoost rich 0.7070 against 0.5631 forward); the meta-model trusted it and believed 0.7090. The honest stack believed 0.5930 and scored 0.6550.
*Why not the others:* A: on new months XGBoost rich was not the best of the five every fold, and the honest stack weighed it less. C: both used the same rows. D: the honest stack had the same limit and chose other weights.

**8. C.** Theory part 8: printed by the script, `StratifiedKFold(n_splits=5, random_state=None, shuffle=False)`; on sorted orders the parts are stretches of time, and parts 1 to 4 were predicted by models with 77.4%, 48.3%, 37.2% and 9.2% of their training orders from after them.
*Why not the others:* A: `TimeSeriesSplit` is refused (question 9). B: there is no holdout in the default. D: it uses cross-validated predictions; in-sample is what `cv="prefit"` does if you pass the training rows.

**9. A.** Theory part 8: `StackingClassifier` uses `cross_val_predict`, which needs every row in exactly one test part; a forward split leaves the first part unpredicted. This page builds the forward predictions itself; `cv="prefit"` with base models trained before a holdout is blending in scikit-learn (0.5917 here, because the base models were not trained again on the last months).
*Why not the others:* B: shuffling would put the future back in. C: any number of parts leaves the first one out. D: the base models are classifiers.

**10. B.** Theory part 10: the exam range lies entirely below 0, so it is no hedge by the rule written before; by month, the mix fell from 0.7251 in June to 0.5159 in August, between the course model (0.6567) and a LightGBM that ranked backwards (0.4130).
*Why not the others:* A: the hedge test also needs the exam not to be lost. C: being above a coin is not the bar; the course model's 0.7343 is. D: ranks can be averaged; the mix worked in the spring and in June.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#answers-interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. What is stacking, and how do you avoid leakage when you build it?

- **Stacking (stacked generalization, Wolpert 1992):** train several **base models**; train a **meta-model** (often a regularized logistic or linear regression, sometimes a small GBM) on their predictions; at prediction time the base models predict and the meta-model combines.
- **The core rule:** the meta-model must learn from **out-of-fold (OOF) predictions**: for each training row, a prediction from a base model that did not see that row. Then the base models are **refit on all training data** for test-time predictions (scikit-learn: "`estimators_` are fitted on the full `X` while `final_estimator_` is trained using cross-validated predictions").
- **Leak 1, in-sample predictions:** the meta-model trusts the most overfit base model. Ours: believed AUC 0.7090, real 0.6454, weight 0.887 on the model with the most inputs.
- **Leak 2, the wrong folds:** for **time-ordered** data, KFold (shuffled or not) lets base models train on the future; build OOF predictions **forward** (expanding window: predict each block with models trained before it); for grouped data use **GroupKFold**.
- **Leak 3, everything else learned from labels:** target encodings, the slack, the seller's history: learned inside each training part, including inside the inner folds. And the meta-model's own choices (which bases, its regularization) are made on the validation scheme, not on the test.
- **Check:** compare what the stack reports on its own OOF rows with a later untouched period; ours: honest 0.5930 believed vs 0.6550 real, leaky 0.7090 vs 0.6454. Keep the meta-model simple, non-negative weights help with correlated bases (our free weights −1.13/+1.41 and a fold at 0.4125).

#### 2. What is the difference between blending and stacking?

- **Blending:** split off one **holdout**; train bases on the rest; fit the weights (or a meta-model) on the holdout predictions. Simple, no leakage by construction, but the meta-model sees only the holdout rows, and either the bases miss the holdout data or you refit them afterwards.
- **Stacking:** OOF predictions for **every** training row (k folds, or forward blocks in time), so the meta-model learns from much more data; costs k + 1 fits per base model.
- **Ours:** blend with 0.1-step weights on the previous block, mean AUC 0.6510; forward stack 0.6550; scikit-learn's `cv="prefit"` on the last 3 months (bases not refit) 0.5917.
- In competitions the words are often used loosely; in an interview, define them by what the second level learns from.

#### 3. Why do the models in an ensemble need to be diverse, and how do you measure it?

- **Why:** the variance of an average is ρσ² + (1 − ρ)σ²/B; the shared part ρσ² does not average out. Combining near-copies gains nothing; combining good **and** different models gains most.
- **Measure:** correlation of predictions (Pearson) and of **ranks** (Spearman) on held-out data; correlation among the positives only (do they miss the same ones?); disagreement and **unique catches** in the top-k (ours: XGBoost rich alone found 355 late orders, the forest 20).
- **Trap:** correlating **errors** y − p on a rare label is ~1 for any pair (ours ≥ 0.991): the label dominates.
- **How to get diversity:** different algorithms (linear vs trees), different inputs, different training windows or targets; not only different seeds.

#### 4. How do you stack models on data that arrive in time, and what is wrong with scikit-learn's default?

- **Forward OOF:** cut the training period into blocks; predict each block with base models trained only before it; train the meta-model on the last few blocks; refit the bases on everything; evaluate on a later period (a rolling backtest for choices, an untouched exam once).
- **scikit-learn 1.10:** `StackingClassifier(cv=None)` = `StratifiedKFold(5, shuffle=False)`; on time-sorted rows parts are time stretches, and earlier parts are predicted by models trained on later data (ours: 77.4% of the training rows of part 1 were from the future). On unsorted rows it is worse.
- **`TimeSeriesSplit` is refused** ("cross_val_predict only works for partitions"): every row must be predicted once. Options: hand-built forward OOF plus your own meta-model, or base models trained up to a cutoff and `cv="prefit"` on the later holdout (blending).
- **Mind the mismatch:** early blocks are predicted by models trained on less data, so OOF predictions are weaker and differently calibrated than final ones (our honest stack under-reported its test score).

#### 5. Average the probabilities or the ranks?

- **Probabilities:** keep a calibrated output if the bases are calibrated; but a model with a wider spread dominates.
- **Ranks (or percentiles):** remove scale differences; good for AUC- or top-k-based decisions; the result is a score, not a probability (recalibrate if needed, for example with a logistic regression on the averaged rank); a service needs reference scores to rank one request at a time.
- **Logits** as meta-model inputs are a middle way (our stack).
- **Ours:** mean of chances 0.6470, mean of ranks 0.6442, the bases already similarly calibrated; the difference was small.

#### 6. When would you not put a stacked ensemble into production?

- **When the gain does not survive the right test:** our stack won the backtest (0.6550 vs 0.6179) and lost the exam (0.6151 vs 0.7343, range −0.1357 to −0.1024). Under drift the meta-model trusts whoever was right before; averages give a model that turned backwards a vote.
- **Cost and latency:** every request runs all base models and computes every input of every model (ours: training each base 4 times, about 15 s against 0.058 s; five feature pipelines to keep in step with serving).
- **Maintenance and debugging:** more things to monitor, retrain and explain; harder **calibration** (our stack's exam ECE 0.1156) and explanations.
- **When a simpler fix exists:** a better input or a single model with the same gain. Use stacking when the gain is large, measured on a later period with paired ranges, and worth the operational cost.

---

<!-- nav:start -->
**Previous:** [151 · A model that must explain itself](151-a-model-that-must-explain-itself.md) · **Next:** [153 · Drill: ancestors and trees as text](153-drill-ancestors-and-trees-as-text.md) · [Phase 13: Trees, forests and boosting](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 11 iterations)
<!-- nav:end -->
