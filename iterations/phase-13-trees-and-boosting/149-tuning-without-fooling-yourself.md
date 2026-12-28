# 149 · Tuning without fooling yourself

`ML` · `Lab` · [Phase 13: Trees, forests and boosting](README.md) · 30 minutes

**Goal:** choose the settings of the LightGBM challenger by searching, four ways, with the same budget: try every point of a grid, try settings at random, let the Bayesian optimization of Optuna (a Python library for searching settings) learn where to look, and stop bad settings early with successive halving. Score every try on the rolling backtest, record every try in MLflow, then find out how much of the winner's score is luck: search too long on one block and watch the winner's score run away from its score on fresh orders, and measure the whole tuning procedure honestly with nested validation. Then do what the plan says: if the tuned model wins the same exam, it becomes the next version in the registry. The result, said honestly: the best search found settings that beat the challenger's recipe on the backtest (mean AUC 0.6284 against 0.6222), but nested validation shows that the lead was the luck of choosing: the tuning procedure, scored on blocks it never saw, gets 0.6262 against the recipe's 0.6297. On the summer exam the tuned model loses to the course's logistic regression (0.5866 against 0.7343), so the champion and the challenger stay, and no new version enters the registry.

**You will learn:** what a hyperparameter is, and what tuning searches; why the objective here is the mean AUC of the backtest and not the log loss; grid search and the number of points it needs; random search, and why it beats a grid when only a few settings matter (Bergstra and Bengio, 2012), checked on our trials with an importance measure; Bayesian optimization with Optuna's TPE sampler and its defaults in version 5.1, with its rule read out loud; successive halving and Hyperband with Optuna's pruners, the bet they make and how to check it, and why not scikit-learn's halving search here; the winner's curse, measured on 400 trials: how the best of many validation scores runs ahead of the truth, and why the gap grows with the number of trials; nested validation, an outer loop of time folds around the search, and what it said about each way to search; recording a search in MLflow as parent and child runs, and asking the server for the best trial; the exam once and the two rules that decide the registry; and the answer to "how do you tune hyperparameters without overfitting to the validation set?".

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **The late-delivery orders:** 96,470 delivered orders with a label `late` (1 = arrived after the promised day) and three inputs, `distance_km`, `weight_kg` and `promised_days`. The **exam** is June to August 2018 (18,603 orders, 3.61% late), trained on the 77,867 orders before it and opened once per decision ('An honest exam: validation').
- **LightGBM, early stopping:** **LightGBM** is a library for gradient boosting, a model made of many small trees added one after another, each fit to what the trees before it still get wrong ('XGBoost, LightGBM and CatBoost'); **early stopping** stops adding trees when the score on held-back orders stops improving ('Gradient boosting for any loss').
- **Rolling backtest, fold:** four **folds**; each trains on every order bought before a block of three months and tests on the block (June 2017 to May 2018); the protocol of the phase chooses on the backtest, never on the exam ('XGBoost, LightGBM and CatBoost').
- **AUC, Leo's list, log loss:** **AUC** is the chance that a random late order gets a higher score than a random on-time order (0.5 = a coin); **Leo's list** is the riskiest 5% of the orders, whom Leo's team calls, counted fairly when scores tie; the **log loss** punishes each order by −ln of the chance the model gave to what really happened ('Losses: how a model is punished').
- **MLflow, champion and challenger:** **MLflow** is the tool of 'Track every experiment' that records every training run (its settings, scores and files) on a tracking server. In its **model registry** (the catalog of numbered model versions of 'Which model is the real one? A registry'), `@champion` points at the version the service uses (the course's logistic regression, version 1) and `@challenger` at LightGBM with the recipe of 'A stronger model takes over' (version 2), which answers in the shadow.
- **Paired bootstrap range:** draw the same orders again with replacement many times, score both models on each draw, and keep the middle 95% of the differences ('Is the difference real?').

> **From Sam, finance:** Someone left a tuning job running all weekend on our servers: two thousand tries, and on Monday the model was "two percent better". I pay for those machines, so I want to know two things. Was the two percent real, or did we pay for a model that got lucky on the test it was tuned on? And how much searching is worth it: when do more tries stop buying anything except a more convincing illusion?

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Run the four searches, watch a long search fool itself, run nested validation, open the exam | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Seven come from the pages this lab stands on: 'An honest exam: validation' (choosing inside cross-validation, a win smaller than its noise), 'Track every experiment' (params stored as text, the spring winner of the sweep), 'XGBoost, LightGBM and CatBoost' (the learning rate under early stopping, what a one-at-a-time study can say) and 'A stronger model takes over' (the challenger in the shadow). Three come from further back: 'Gradient boosting for any loss' (the AUC and the log loss choose different numbers of trees), 'Overfitting, bias and variance' (reading two errors) and 'Regularization: L1 and L2' (the best strength depends on how much data there is). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 149` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

**1.** *(review: 'An honest exam: validation')* `GridSearchCV` (scikit-learn's tool that tries every value of a setting with k-fold cross-validation, where the data are cut into k parts and each part is scored once by a model trained on the others) reports the best cross-validated score. Why is that score optimistic, and what does nested cross-validation do about it?

- A. It is not optimistic: cross-validation scores every example once, so its best score is honest
- B. The best score is the winner of a contest among the settings, so part of its lead is luck; nested cross-validation puts the whole choice inside an outer loop, and the outer scores measure the recipe "choose, then train" honestly
- C. It is optimistic because the folds are too small; nested cross-validation uses bigger folds
- D. It is optimistic only for rare classes; nested cross-validation stratifies the folds

**Your answer:**

**2.** *(review: 'An honest exam: validation')* On the validation months, model B beat model A by +0.0036 in AUC, and the paired bootstrap range of the difference was −0.0054 to +0.0117. What did the page do, and why?

- A. It kept A, the simpler model: B's lead was smaller than its own noise (the range holds 0), and the rule is to keep the simpler model unless the more complex one wins by more than the noise
- B. It took B, because a higher validation AUC is always the better model
- C. It opened the exam to break the tie
- D. It averaged A and B

**Your answer:**

**3.** *(review: 'Track every experiment')* MLflow refused the filter `params.alpha > 100` when searching runs. Why, and what did the page advise?

- A. MLflow stores params as text, so a param can only be equal, unequal or match a pattern; a number you want to filter or sort by should be logged as a metric (or the table filtered after it comes back)
- B. The parameter alpha was never recorded
- C. The tracking server must be restarted after each run
- D. Filters work only in the browser UI, not in `mlflow.search_runs()`

**Your answer:**

**4.** *(review: 'Track every experiment')* The best run of the 20-run sweep on the spring months (alpha=100 without `weight_kg`) caught 271 late orders against 265 for the course model. On the exam, once, it caught 68 against 76. What was the lesson?

- A. The weight is the most important input
- B. The exam was badly chosen
- C. A lead of six orders on one stormy spring said nothing about a calm summer; the record kept the claim, the choice and the exam result side by side, and the product kept the course model
- D. The sweep should have been run on the exam

**Your answer:**

**5.** *(review: 'XGBoost, LightGBM and CatBoost')* In that page's settings study, the learning rate from 0.1 down to 0.01 moved LightGBM's mean backtest AUC only between 0.6056 and 0.6122. Why so little?

- A. Early stopping chose the number of trees each time: a smaller step took more trees (23 to 147 at rate 0.01) to reach about the same model
- B. LightGBM ignores the learning rate when it grows trees leaf by leaf
- C. The learning rate only changes the speed of training, never the model
- D. The backtest was too short to see a difference

**Your answer:**

**6.** *(review: 'XGBoost, LightGBM and CatBoost')* `settings_study.py` changed LightGBM's settings one at a time from a shared recipe. What can such a study tell you, and what can it not?

- A. It finds the best combination of all the settings
- B. It proves which setting causes the summer flip
- C. It tells nothing, because every change was scored on the same folds
- D. It shows which settings the score is sensitive to on these orders, not the best combination: settings act together, and searching combinations is a separate job

**Your answer:**

**7.** *(review: 'A stronger model takes over')* The service runs with `ORBIT_SHADOW_ALIAS=challenger`. What happens to version 2 of the late-delivery model (LightGBM, `@challenger`) on each request?

- A. It answers instead of the champion for half of the requests
- B. It is retrained on the request's order
- C. It gets the same inputs as the champion, its probability is written to the shadow log next to the champion's, and the customer only ever gets the champion's answer
- D. Nothing: the challenger is only stored in the registry

**Your answer:**

**8.** *(review: 'Gradient boosting for any loss')* For the chosen settings of our boosting, the validation AUC peaked after 5 trees, while the validation log loss kept falling until 74 trees. How can the two scores disagree?

- A. One of them was computed wrongly
- B. The log loss also rewards moving every probability towards the spring's higher share of late orders, which changes no order's rank; the AUC only judges the order of the scores
- C. The AUC is always maximized by fewer trees than the log loss
- D. The log loss counts only the late orders

**Your answer:**

**9.** *(review: 'Overfitting, bias and variance')* A model has a low training error and a much higher validation error. What is the diagnosis, and what helps?

- A. High bias: add capacity, such as more leaves or more inputs
- B. The validation set is broken: score on the training set instead
- C. High variance (overfitting): more training data, a price on the weights, a simpler model, early stopping, or averaging many models
- D. Nothing is wrong: the validation error is always higher

**Your answer:**

**10.** *(review: 'Regularization: L1 and L2')* With 30 training orders, the best lasso strength was λ = 3 (May RMSE 7.680 against 8.718 for the plain line); with 77,453 orders the price changed the test error by only 0.017 days. What does this say about choosing λ?

- A. λ should always be 3
- B. The price on the weights only matters for the lasso, not for ridge
- C. The more orders, the larger the best λ
- D. The fewer rows per column, the more the price helps and the larger the best λ: the best setting depends on the data, so it is chosen again on validation when the data change

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What tuning is and what it optimizes, the four ways to search with their numbers, how a long search fools you, nested validation, the record in MLflow, the exam and the registry, and the answer to the interview question. Every new word is explained the first time it appears. Every number comes from a run on this server: the commands are in the practice, and the full output in [`labs/149-tuning-without-fooling-yourself/results.md`](../../labs/149-tuning-without-fooling-yourself/results.md).

### 1. Settings you choose, and the number you choose them by

A **hyperparameter** is a setting of a model that you choose before training, as opposed to the **parameters** that training finds by itself. For LightGBM, the questions inside each tree and the values in its leaves are parameters: the data decide them. The most leaves a tree may have (`num_leaves`), the share of each tree's answer that is added (`learning_rate`), the fewest orders a leaf may hold (`min_child_samples`) are hyperparameters: you decide them, and the data cannot, because the training would always choose "more leaves, more trees" to fit its own orders better. A cooking picture: the recipe's oven temperature and baking time are hyperparameters; how the dough rises is the parameters. You find a good temperature by baking and tasting, never by asking the dough.

**Tuning** means searching for good hyperparameters: pick settings, train, score on orders the training did not see, remember, pick the next settings. One such try is a **trial**. The settings a search may change, each with its range, are the **search space**. Ours has seven settings of LightGBM:

| Setting | What it does | Range searched | LightGBM's default |
|---|---|---|---|
| `learning_rate` | the share of each new tree's answer that is added | 0.01 to 0.3, log scale | 0.1 |
| `num_leaves` | the most leaves a tree may have | 3 to 255, log scale | 31 |
| `min_child_samples` | the fewest training orders a leaf may hold | 5 to 5,000, log scale | 20 |
| `reg_lambda` | the lambda of the leaf formula: pulls every leaf value towards 0 | 0.001 to 1,000, log scale | 0 |
| `subsample` | the share of training orders each tree sees, drawn anew for every tree | 0.3 to 1.0 | 1.0 |
| `colsample_bytree` | the share of the three inputs each tree may ask about | 0.3 to 1.0 | 1.0 |
| `max_bin` | how many bins the histogram of each input has | 15 to 1,023, log scale | 255 |

A **log scale** reads a range by ratios, not by steps: on 0.01 to 0.3, as many tries fall between 0.01 and 0.03 as between 0.1 and 0.3. That is right for settings whose effect depends on their size in proportion: going from 5 to 10 orders per leaf matters as much as going from 500 to 1,000. The number of trees is not in the space. Early stopping chooses it in every fold, on the three months before the fold's block, exactly as in 'XGBoost, LightGBM and CatBoost': the most important hyperparameter of boosting is chosen by validation inside each trial.

**The objective** is the number a search tries to make as good as possible. Ours is the **mean AUC over the four folds of the rolling backtest**, each fold trained before its block with the procedure of 'XGBoost, LightGBM and CatBoost' (early stopping on the three months before the block, then a refit on every order before it). Why AUC and not the log loss, which boosting itself minimizes?

- **The decision is made on AUC.** The phase's replacement rule ranks models by AUC on the backtest and compares them by AUC on the exam. Tuning for another number than the one the decision reads would be tuning for something else.
- **The folds have very different shares of late orders**: 2.90%, 8.00%, 9.09% and 10.11%. The log loss of a fold depends on that share: a fold with more late orders has a higher log loss for any model, and a model that moves its probabilities closer to the share of a stormy fold wins log loss there without ranking one order better. A mean of log losses listens mostly to the stormy folds. AUC is on the same scale (0.5 is a coin, 1 is perfect) in every fold, whatever its share.
- **What the log loss would have picked** (Bayesian optimization, seed 0, the same 60 trials): the best trial by mean AUC has 0.6284 and log loss 0.26590; the best trial by mean log loss has log loss 0.26518 and AUC 0.6181, below the challenger's recipe. The two numbers point at different settings, and the log loss winner barely ranks better than the course model.

The log loss would be the right objective if the product sold the probability itself (as a calibrated chance shown to shoppers), and it is smoother: one order moves it a little, where the AUC moves in steps. Here the decision reads AUC, so the search does too, and the log loss is recorded with every trial.

### 2. Grid search: try every point

**Grid search** chooses a few values for each setting and tries every combination. The number of points is the product of the numbers of values:

points = n₁ × n₂ × … × n_k

Read it as "the number of points is the number of values of the first setting, times that of the second, and so on for all k settings". Our grid: `num_leaves` 7, 15, 31 or 63 (4 values), `min_child_samples` 20, 100, 300, 1,000 or 3,000 (5), `learning_rate` 0.02, 0.05 or 0.1 (3): 4 × 5 × 3 = **60 points**, the other four settings at LightGBM's defaults. Five values for each of our seven settings would be 5⁷ = 78,125 points: the grid grows exponentially with the number of settings (the **curse of dimensionality**). So a grid always covers few settings with few values, and someone must guess which.

Our grid holds the challenger's recipe (15 leaves, 1,000 orders per leaf, rate 0.05: mean AUC **0.6222**). Its best point is the same recipe with a smaller step, rate 0.02: **0.6227**. A grid can only find what it contains, and its 60 points tried only 4, 5 and 3 different values of the three settings it changes. Grid search needs no seed: the order of the points changes, the best does not (0.6227 with seeds 0, 1 and 2).

### 3. Random search, and why it beats a grid

**Random search** draws every setting at random from its range, for each trial. James Bergstra and Yoshua Bengio, [*Random Search for Hyper-Parameter Optimization*](https://www.jmlr.org/papers/v13/bergstra12a.html) (Journal of Machine Learning Research 13, 2012), showed that with the same budget it finds models at least as good as a grid, often better, and explained why: for most data sets **only a few hyperparameters matter**, and which ones matter changes from one data set to the next. A grid of 60 points over three settings tries 4, 5 and 3 values of them; 60 random trials try **60 different values of every setting**. If only one setting matters, the grid has tested 5 values of it and random search 60.

A picture: a treasure lies somewhere along a line under a field, and you can dig 9 holes. A 3 × 3 grid of holes crosses the treasure's direction at only 3 places; 9 random holes cross it at 9 places.

On our orders, which settings mattered? Over the 180 trials of random search (three seeds of 60), **fANOVA** (functional analysis of variance: a forest is fit to predict a trial's score from its settings, and the spread of the scores is split into a share for each setting; Hutter, Hoos and Leyton-Brown, ICML 2014) gave:

| Setting | Share of the spread of the scores |
|---|---|
| `colsample_bytree` | 64.6% |
| `min_child_samples` | 29.6% |
| `learning_rate` | 3.0% |
| `num_leaves` | 1.2% |
| `subsample` | 1.1% |
| `reg_lambda`, `max_bin` | 0.2% each |

Two settings out of seven explain 94% of what moves the score: Bergstra and Bengio's "few settings matter", measured. The first one is a trap of three inputs: with a small `colsample_bytree`, many trees are grown without the distance, and the score falls ('XGBoost, LightGBM and CatBoost' saw 0.5750 with one input of three per tree). The grid kept it at 1.0, which happened to be safe; it changed `num_leaves` and `learning_rate`, which matter little here, with 4 and 3 values, and the leaf brake with only 5.

Random search, best mean AUC after 60 trials: **0.6263, 0.6218 and 0.6249** for the seeds 0, 1 and 2 (median 0.6249), against the grid's 0.6227. Note seed 1: one random search can lose to the grid. One run of a search is one draw of luck too; compare searches over several seeds. (Optuna, the library used for every search here, needs `optuna.importance.FanovaImportanceEvaluator` to be named: its default evaluator in version 5.1 is another method, PED-ANOVA.)

### 4. Bayesian optimization: a search that learns where to look

Grid and random search ignore what earlier trials found. **Bayesian optimization** keeps a model of "how good is each region of the search space", updates it after every trial, and proposes the next trial where that model expects the most. The name comes from Bayes' rule: a belief before the trials, updated by what each trial shows.

**Optuna** (Akiba, Sano, Yanase, Ohta and Koyama, [*Optuna: A Next-generation Hyperparameter Optimization Framework*](https://arxiv.org/abs/1907.10902), KDD 2019; version 5.1 here) does this by default with the **TPE sampler** (Tree-structured Parzen Estimator; Bergstra, Bardenet, Bengio and Kégl, NeurIPS 2011). A **sampler** is the part of Optuna that decides which settings the next trial gets. TPE does not model the score directly. It models where good settings are:

1. Sort the finished trials by score and split them: the best ones are "good", the rest "bad". Optuna 5.1 calls ceil(10% of the trials) good, at most 25: after 40 trials, the best 4.
2. Fit a smooth density to the settings of the good trials, l(x), and one to the bad trials, g(x). A **density** here is a curve that is high where many trials sit (a smoothed histogram).
3. Draw 24 candidate settings from l(x) and keep the one with the highest ratio l(x) ÷ g(x).

Read the ratio as "how much more often do good trials than bad trials sit near x". Worked example with `min_child_samples` alone: suppose that near 30 orders per leaf l(x) = 0.6 and g(x) = 0.2, and near 1,000, l(x) = 0.3 and g(x) = 0.5. The ratios are 0.6 ÷ 0.2 = 3 and 0.3 ÷ 0.5 = 0.6, so TPE proposes 30: good trials sit there three times as often as bad ones. (Bergstra's paper shows that maximizing this ratio maximizes the **expected improvement**, the expected amount by which the next trial beats the best so far.)

Optuna 5.1's defaults, checked in the documentation of `TPESampler` and in the installed code: `n_startup_trials=10` (the first 10 trials are random, so that there is something to model), `n_ei_candidates=24` (the 24 candidates of step 3), `multivariate=None`, which means True for one objective (the seven settings are modeled together, so that "few leaves AND a strong lambda" can be learned as a pair), and `constant_liar=True` (trials running at the same time are treated as bad, so that two workers do not try the same spot). It is the default sampler of `optuna.create_study()`. Optuna also has `GPSampler`, Bayesian optimization with a Gaussian process (a model of the score itself with its uncertainty); TPE is cheap to run for many trials and handles integer and category settings naturally, which is why it is Optuna's default.

Results, best mean AUC after 60 trials: **0.6284, 0.6253 and 0.6264** (median 0.6264), the best of the four ways. The winner of seed 0 was trial 59, the very last: the search was still improving. Its settings are unlike the challenger's recipe: 7 leaves, leaves of only 28 orders, but `reg_lambda` 8.97 (a strong pull of every leaf value towards 0), learning rate 0.042, 53% of the orders per tree, `colsample_bytree` 0.952, 63 bins. Strong shrinkage of the leaves replaced the big leaf brake: two different ways to keep a model small, which a one-at-a-time study cannot find.

A warning about the searches that look at the scores (Bayesian optimization, and the pruners): their path depends on every earlier score. In a first run, seed 1 ended at 0.6244; in the run on this page, 0.6253. LightGBM with 8 threads adds numbers in a different order from run to run, and reading the database is not repeatable to the last digit ('Which model is the real one? A registry'); a change in the sixth decimal of one trial changes which trials count as "good", and the search goes elsewhere. Grid and random search do not look at the scores, so they repeated exactly; successive halving with seed 0 ran 122 trials in the first run and 126 in this one. Seed 0, the one the candidate comes from, repeated exactly (0.6284).

### 5. Successive halving and Hyperband: stop the bad trials early

Most trials are bad, and a bad trial is often visible early. **Successive halving** (Jamieson and Talwalkar, [AISTATS 2016](https://proceedings.mlr.press/v51/jamieson16.html)) gives many trials a small budget, keeps the best share, gives those more, and repeats. Its **resource** is whatever a trial can spend in parts: rows, trees, epochs. Ours is **folds**: a trial is scored fold by fold, oldest first, and after each fold it reports its running mean AUC.

With a **reduction factor** η (eta) = 2 and a first rung of 1 fold, a trial is checked after 1 fold and after 2 folds (the **rungs** at r × η^k folds: 1, 2, 4). At each rung it goes on only if it is in the better half of the trials that reached that rung. If n trials start, about n ÷ 2 run a second fold and n ÷ 4 all four, so the folds spent are about n + n ÷ 2 + 2 × n ÷ 4 = 2n instead of 4n: twice as many trials for the same budget. Read it as "every trial runs one fold, half of them a second, a quarter the last two". With n = 120: 120 + 60 + 2 × 30 = 240 fold-fits, the budget of a 60-trial search. We used Optuna's `SuccessiveHalvingPruner(min_resource=1, reduction_factor=2)` with a random sampler: a **pruner** is the part of Optuna that stops a trial halfway (`trial.report()` after each fold, then `trial.should_prune()`). It is the **asynchronous** version (Li and others, MLSys 2020): a trial is compared, when it reaches a rung, with the trials that reached it before, so no trial waits for the others.

**The bet** of successive halving is that an early score puts the trials in nearly the same order as the full score. Checked over the 180 random trials, with **Spearman's rank correlation** (the correlation of the two orders: 1 = the same order, 0 = no relation): after 1 fold **0.801**, after 2 folds **0.952**, after 3 folds **0.983**; and all 18 of the best 18 trials by the full mean were in the better half after one fold. The bet holds on our orders, so halving throws away few good trials.

**Results**, with a budget counted in **fold-fits** (one trial on one fold; a full trial costs four; every search had 240): successive halving ran **122 trials** (median of three seeds) instead of 60, and reached its best, **0.6249** (median), after 80 fold-fits, where random search needed all 240 for the same median. With seeds 0 and 2 it found the same winner as random search with the same seed (the same random draws come first), at a third of the cost; with seed 1, a slightly better one (0.6227 against 0.6218). It did not beat random search at the end: it saves compute, it does not search better.

**Hyperband** (Li, Jamieson, DeSalvo, Rostamizadeh and Talwalkar, [JMLR 18, 2018](https://jmlr.org/papers/v18/16-558.html)) runs several brackets of successive halving that start at different first rungs, from aggressive (judge after 1 fold) to patient (judge only at the end), as a hedge for the case where early scores mislead. Optuna's `HyperbandPruner(min_resource=1, max_resource=4, reduction_factor=2)` makes floor(log₂(4 ÷ 1)) + 1 = 3 brackets, and puts each trial into one by the study's name and the trial's number (so the study needs a fixed name for the run to repeat). It ran 79 trials (median) and reached 0.6249 too, after 120 fold-fits. With only four folds of resource and an early score that orders the trials well, the hedge costs more than it saves: plain successive halving is the better choice here. Hyperband pays when the resource has many steps (epochs of a neural network) and the early score is a weaker guide.

**Why not scikit-learn's `HalvingRandomSearchCV`?** It is still experimental in scikit-learn 1.10 (it needs `from sklearn.experimental import enable_halving_search_cv`), and its default resource is the number of training rows (`n_samples`), drawn at random. Our objective is the procedure of 'XGBoost, LightGBM and CatBoost': train before each block, choose the number of trees on the three months before it, score the block. A random share of rows would break the order in time inside the early stopping, and the search would optimize a different number from the other three. Optuna's pruner runs the very same objective and only stops it early, which keeps the four ways comparable.

**The four ways, side by side** (best mean AUC so far, median of the seeds 0, 1 and 2; 240 fold-fits each; trials run one after another with 8 threads):

| Search | after 40 fold-fits | 80 | 120 | 160 | 240 | trials | seconds |
|---|---|---|---|---|---|---|---|
| grid | 0.6214 | 0.6222 | 0.6227 | 0.6227 | 0.6227 | 60 | 34 |
| random | 0.6214 | 0.6215 | 0.6215 | 0.6218 | 0.6249 | 60 | 70 |
| Bayesian (TPE) | 0.6222 | 0.6245 | 0.6246 | 0.6246 | **0.6264** | 60 | 81 |
| successive halving | 0.6214 | **0.6249** | 0.6249 | 0.6249 | 0.6249 | 122 | 57 |
| Hyperband | 0.6214 | 0.6215 | 0.6249 | 0.6249 | 0.6249 | 79 | 60 |

The challenger's recipe: 0.6222. The seconds are the time the trials took, added up (median of the three seeds); they depend on the settings drawn, because a small learning rate needs many trees before early stopping ends it.

### 6. Search too long, and the winner fools you

Every search ends by picking the trial with the best validation score. That pick is a contest, and a contest is won partly by luck. The **winner's curse**: the winner of many noisy scores is, on average, worse than its score, because part of what made it win was noise in its favor. The bias this choice adds to the winner's score is called **selection bias** (here also "overfitting to the validation set"). 'An honest exam: validation' saw it with 20 coins on the exam; here it is measured on real settings, with [`overfit_validation.py`](../../labs/149-tuning-without-fooling-yourself/overfit_validation.py): 400 random settings, each trained before December 2017 and before March 2018 with the same procedure.

**Read the noise first, with a formula.** If n settings were all equally good and each one's score carried its own independent noise with a **standard deviation** σ (sigma: the typical size of the noise), the best of the n scores would sit, on average, a multiple of σ above the truth. Measured on 20,000 simulated draws (step 5 of the script):

| Trials n | 1 | 5 | 20 | 60 | 400 |
|---|---|---|---|---|---|
| best of n pure-noise scores, on average | 0 σ | 1.17 σ | 1.87 σ | 2.32 σ | 2.97 σ |

Read the row as "the best of 60 equally good trials looks 2.32 standard deviations better than it is". It grows with every trial, but slower and slower: from 1 to 60 trials it gains 2.32 σ, from 60 to 400 only 0.65 σ more. Worked example: one setting's AUC on a random half of March to May (10,275 orders) moves by about **0.0090** from one half to the other. If 60 equally good settings each had that much independent noise, the winner would look 2.32 × 0.0090 = 0.021 too good. The real curse is smaller, because most of the noise is shared: a half that happens to be easy is easy for every setting, and a shared piece of luck does not change who wins. Only the part of the noise that differs between trials is selected.

**Experiment A, pure luck.** The March to May orders are cut into two random halves of the same months. Half A is the validation set, half B the fresh one. For n trials (drawn 2,000 times from the 400 at random, over 20 different halvings), the winner on half A, and its score on half B:

| Trials n | 1 | 10 | 50 | 100 | 200 |
|---|---|---|---|---|---|
| winner on validation (half A) | 0.6669 | 0.6926 | 0.6958 | 0.6968 | 0.6977 |
| the same winner on fresh orders (half B) | 0.6669 | 0.6921 | 0.6949 | 0.6957 | 0.6968 |
| gap | 0.0000 | 0.0005 | 0.0009 | 0.0011 | 0.0010 |

The gap grows with the number of trials, as the formula says, but stays about a thousandth: on 10,000 orders of the same months, with similar models that share their luck, pure noise fools you little.

**Experiment B, the next block.** Now the validation set is December 2017 to February 2018 and the fresh orders are the next block, March to May 2018: how tuning is used in real life, choosing on the past and living in the next months.

| Trials n | 1 | 10 | 20 | 50 | 100 | 200 | 400 |
|---|---|---|---|---|---|---|---|
| winner on validation (Dec–Feb) | 0.6086 | 0.6300 | 0.6316 | 0.6332 | 0.6339 | 0.6344 | 0.6346 |
| the same winner on March–May | 0.6660 | 0.6858 | 0.6865 | 0.6877 | 0.6882 | 0.6879 | **0.6837** |
| gap beyond a random trial's | 0 | +0.0015 | +0.0024 | +0.0028 | +0.0030 | +0.0038 | +0.0082 |

Two things to read. The **gap** column is measured beyond a random trial's, because March to May is easier than December to February for every setting (a random trial scores 0.6086 there and 0.6660 here: −0.0573). And the gap **grows with the number of trials**: +0.0015 after 10, +0.0030 after 100, +0.0082 after 400. The validation score of the winner keeps rising to the end (0.6346), but its score on the next block rises only until about 100 trials (0.6882) and then **falls** (0.6837 for the winner of all 400, a single winner, so a noisy point). After about a hundred trials, searching longer bought a better-looking validation score and a worse model: the search started to pick the settings that fit the quirks of December to February, which the spring did not share. The two blocks agree on the order of the settings only so far: the correlation of their AUCs over the 400 settings is 0.825.

So most of the danger is not the luck of which orders fell into a set. It is that a validation block has its own character, and a long search learns it. This is Sam's weekend job: two thousand tries on one validation set, a winner that looks two percent better, and no way to know from that set alone how much of it is real.

### 7. Nested validation: measure the procedure, not the winner

The best trial's score is a biased measurement of the best trial. What can be measured honestly is the whole **procedure**: "search 60 trials with TPE on the folds before, take the winner, train it on everything before". **Nested validation** puts that procedure inside an outer loop ('An honest exam: validation' described nested cross-validation; here both loops are splits by time):

- the **outer folds** are blocks used only to score a winner, never to choose it: Sep–Nov 2017, Dec 2017–Feb 2018, Mar–May 2018 (Jun–Aug 2017 cannot be one: before June 2017 there are about 11,000 orders, too few for a search with early stopping inside it);
- for each outer fold, the search runs on the **inner folds**, the backtest blocks before it (1, 2 and then 3 blocks), and picks its winner there;
- the winner is trained on every order before the outer block and scored on it **once**.

The cost is outer folds × trials × inner folds: 60 × (1 + 2 + 3) = 360 fold-fits per way of searching, plus 3 to score the winners. [`nested.py`](../../labs/149-tuning-without-fooling-yourself/nested.py) ran it for grid, random and Bayesian search (60 trials each, seed 0), next to models that were not tuned there:

| On the outer blocks | Sep–Nov 2017 | Dec 2017–Feb 2018 | Mar–May 2018 | Mean AUC |
|---|---|---|---|---|
| course's logistic regression | 0.6031 | 0.5935 | 0.6604 | 0.6190 |
| LightGBM with its defaults (100 trees) | 0.5579 | 0.6193 | 0.6662 | 0.6144 |
| the challenger's recipe (`boosted.py`) | 0.5713 | 0.6285 | 0.6894 | 0.6297 |
| nested grid search | 0.5714 | 0.6218 | 0.6821 | 0.6251 |
| nested random search | 0.5703 | 0.6300 | 0.6905 | **0.6303** |
| nested Bayesian (TPE) | 0.5662 | 0.6230 | 0.6893 | 0.6262 |
| the TPE candidate of part 4 (chosen while looking at these blocks) | 0.5885 | 0.6299 | 0.6944 | 0.6376 |

Read it from the bottom up:

- **The candidate looks 0.0114 better than the procedure that made it** (0.6376 against 0.6262 on the same three blocks). That is the winner's curse of part 6 in our real search: the candidate's 0.6284 on the backtest was chosen while looking at these blocks, and about 0.011 of its lead on them is selection.
- **The procedure does not beat the challenger's recipe**: TPE 0.6262 against 0.6297, a paired bootstrap of the difference on the three outer blocks (1,000 draws, each draws every block's orders again with replacement and averages the three differences) gives −0.0036, range **−0.0068 to −0.0003**: entirely below 0. And the comparison is tilted in the challenger's favor, because its recipe was itself chosen on these blocks ('XGBoost, LightGBM and CatBoost' picked it as the best of 39 one-at-a-time changes of LightGBM on the same four folds): its 0.6297 is optimistic too.
- **The ranking of the ways to search changed.** In part 5's race on all four folds, TPE won (0.6264 median) and random search was third (0.6249). Nested, random search wins (0.6303) and TPE is second (0.6262). On the first outer block TPE had one inner fold to learn from, chased it hardest (inner best 0.6050) and did worst on the next block (0.5662). A search that learns where to look learns the quirks of what it looks at.
- **Tuning still beats no tuning**: LightGBM with its defaults scores 0.6144, every tuned procedure above 0.625.

Nested validation is how you answer "is tuning worth it, and how good will the tuned model be?" without fooling yourself: on our orders, tuning LightGBM's settings with 60 trials gives a model about as good as a sensible hand-made recipe, not better.

### 8. Every trial on the record

'Track every experiment' set up MLflow so that no run is lost and every comparison is asked from the server. A search is many runs, so the lab records it as a tree: one **parent run** per search (its name says the method and the seed; tags `method`, `seed`, `budget_fold_fits`; at the end the best mean AUC and the best settings as tags `best.*`), and under it one **child run** per trial (MLflow calls them nested runs: `mlflow.start_run(nested=True)` inside an open run), with the trial's settings as params, the AUC of every fold it finished, the mean AUC, the mean log loss and Leo's list as metrics, and a tag `state` = `complete` or `pruned`. The experiment is `late-delivery-tuning`, apart from the model's own `late-delivery`. The 15 searches of part 5 wrote 15 parent runs and 1,140 child runs; the nested validation 9 parent runs and 540 children.

Optuna calls a function after every trial (a **callback**, `study.optimize(..., callbacks=[...])`), which is where the child run is written. Optuna can also keep its own record in a database (`storage="sqlite:///..."`) to resume a search; MLflow is the course's one place for runs, so the lab writes there and keeps Optuna in memory.

Two habits from 'Track every experiment' matter more than ever with a thousand runs. The best trial is asked from the server, sorted by a metric, never read off a terminal:

```python
mlflow.search_runs(
    experiment_names=["late-delivery-tuning"],
    filter_string=f"tags.mlflow.parentRunId = '{parent_id}' AND tags.state = 'complete'",
    order_by=["metrics.mean_auc DESC"],
    max_results=3,
)
```

And a number to sort by is logged as a metric: the settings are params, stored as text, so `params.reg_lambda > 1` is refused. Above all, the record keeps the **number of trials** next to the winner. A winner of 60 trials and a winner of 2,000 are different claims (part 6), and without the record nobody can tell which one Sam was shown.

### 9. The exam, once, and what goes into the registry

The plan of this page says: *if the tuned model wins on the same exam, it becomes the next version in the registry.* The candidate was fixed by `four_ways.py` before anything else: the best trial of Bayesian optimization with seed 0, the procedure that nested validation measured. Two rules were written in [`exam.py`](../../labs/149-tuning-without-fooling-yourself/exam.py) before it was run, and it prints them first:

- **Rule A, the champion.** The phase's replacement rule of 'A stronger model takes over', unchanged: the tuned model becomes `@champion` only if, on the same exam against the logistic regression, (a) the paired range of the AUC difference is not entirely below 0, (b) the same for Leo's list, (c) the floors of `checks.py` hold (exam AUC ≥ 0.70, Leo's list ≥ 50), (d) the behavior checks hold for every exam order.
- **Rule B, the challenger,** if rule A says no. The tuned model replaces version 2 as `@challenger` only if both hold **before the exam**: (1) its mean backtest AUC is above the challenger's, and (2) nested validation says the gain is not only selection: the procedure that made it beats the challenger's recipe on the same outer blocks. The exam plays no part in rule B: it has been opened for rule A, and choosing a challenger by the exam would turn the exam into a validation set. A challenger costs no customer anything (it answers in the shadow), so rule B asks for the better honest estimate, not for a proof; but it must be honest, which is what part 7 is for.

The **summer exam** is special, and the phase has said why: 'A decision tree: the best question' found that the meaning of distance flipped in June to August 2018, and 'XGBoost, LightGBM and CatBoost' found the mechanism: the shop's promises shrank below anything in training (21.3% of exam orders were promised fewer than 13 days), and a tree is a step function that stays flat outside the values it learned, while the logistic line keeps its slope. Tuning cannot fix that: it chooses settings, not inputs. All three models trained on the 77,867 orders before 1 June 2018, scored once on the 18,603 exam orders:

| | champion (logistic) | challenger (`boosted.py`, 95 trees) | tuned candidate (175 trees) |
|---|---|---|---|
| backtest mean AUC (4 folds) | 0.6179 | 0.6222 | 0.6284 |
| exam AUC | **0.7343** | 0.5702 | 0.5866 |
| Leo's list, fair count (of 930) | 76 | 79 | 80 |
| ECE / Brier score | 0.0535 / 0.03729 | 0.0518 / 0.03942 | 0.0535 / 0.03959 |

**Rule A:** AUC candidate − champion = 0.5866 − 0.7343 = −0.1477, paired range **−0.1666 to −0.1295**, entirely below 0: (a) fails. Leo's list +4, range −6 to +15: (b) passes. The floor of 0.70 fails (c). Every behavior check is broken (d): 5 more promised days lowered the chance for only 96.7% of the orders, one gram more moved one order by 0.031. **The champion stays.**

**Rule B:** (1) passes, 0.6284 against 0.6222. (2) fails: nested, the procedure scores 0.6262 against the recipe's 0.6297, range −0.0068 to −0.0003. **The challenger stays: version 2.** No new version is registered, and the product's code does not change.

One more number, printed "for information only" and part of no rule: on the exam the candidate ranks better than the challenger, +0.0165 (range +0.0120 to +0.0211). It is tempting: the exam "says" the candidate is the better tree. But using it now would choose the challenger on the exam after the rule said otherwise, the mistake of every earlier page in a new costume. The way to settle it is new months: the challenger's shadow log, and the next season's backtest fold, where a rule fixed in advance can be applied again.

### 10. How to tune without overfitting to the validation set

This is the answer to the plan's question and to Sam's, in the order this page used:

1. **Keep a test set out of the search.** The exam is opened once per decision, after the candidate and the rule are fixed in code.
2. **Validate the way the model will be used.** For orders that arrive in time: a rolling backtest of several blocks, not one block and not a random split; the number of trees by early stopping on earlier months inside each fold.
3. **Choose the objective before the search**: the number the decision reads (here the mean AUC), with the others recorded.
4. **Prefer a sensible search over a long one.** Random search or Bayesian optimization over a grid; successive halving when early scores order trials well (check it); a budget fixed in advance; log scales for settings that act in proportion.
5. **Expect the winner to be optimistic,** and more so the longer you search: the best of n grows with n (part 6), and after about a hundred trials on one block our winner got worse on the next.
6. **Measure the procedure with nested validation,** or with a fresh block the search never saw: that, not the best trial's score, is the estimate to report.
7. **Compare with a range and a simple baseline**: a hand-made recipe, the defaults; keep the simpler one unless the tuned one wins by more than the noise.
8. **Record every trial** with its search and the number of trials, so that the claim can be checked.

### Key terms

| Term | Meaning |
|---|---|
| **Hyperparameter** | A setting of a model chosen before training (the number of leaves, the learning rate), as opposed to the parameters the training finds by itself |
| **Search space** | The hyperparameters a search may change, each with its range (and its scale, such as a log scale) |
| **Objective** | The number a search tries to make as good as possible; here the mean AUC over the four folds of the backtest |
| **Grid search** | Trying every combination of a few chosen values of each setting; the number of points is the product of the numbers of values |
| **Random search** | Drawing every setting at random from its range for each trial; with few settings that matter, it tries many more values of each than a grid with the same budget |
| **Bayesian optimization** | A search that keeps a model of where good settings are, updates it after every trial and proposes the next trial where that model expects the most |
| **TPE (Tree-structured Parzen Estimator)** | Optuna's default Bayesian sampler: it fits one density to the settings of the good trials, l(x), one to the rest, g(x), and proposes the candidate with the largest l(x) ÷ g(x) |
| **Optuna** | A Python library for hyperparameter search: a study is one search, a sampler chooses the next settings, a pruner stops a trial halfway |
| **Successive halving** | Give many trials a small budget, keep the best share (1 ÷ η), give those more, and repeat; here the budget is folds |
| **Hyperband** | Several brackets of successive halving that start judging at different budgets, as a hedge when early scores may mislead |
| **Pruner** | The part of Optuna that decides, from the scores a trial reports while it runs, whether to stop it early |
| **Winner's curse (selection bias)** | The winner of many noisy scores is on average worse than its score, because part of its win was luck; the longer the search, the larger the bias |
| **Nested validation** | An outer loop of folds used only to score, around a search that chooses on inner folds; it measures the whole procedure "search, then train" honestly |
| **fANOVA importance** | A measure of how much of the spread of the trials' scores each setting explains, from a forest fit to the trials |

### Common mistakes

- **Reporting the best trial's score as the model's score.** It is the winner of a contest: our candidate looked 0.0114 better on the outer blocks than the procedure that made it.
- **Tuning on the exam,** or "only checking" a few settings on it. Any choice made with the exam turns it into validation.
- **Searching on one validation block for as long as the budget allows.** After about a hundred trials, our winner on December to February got worse on March to May.
- **A grid over the settings you guessed matter.** Ours varied the leaves and the learning rate, which explained 4% of the spread, and fixed `colsample_bytree`, which explained 65%.
- **Linear ranges for settings that act in proportion** (learning rate, leaf sizes, lambda): most trials then land at the top of the range.
- **Comparing two searches with one seed each.** Random search with seed 1 lost to the grid; with seeds 0 and 2 it beat it.
- **Successive halving without checking its bet.** If an early score does not order trials like the full one, halving throws good trials away. Measure the rank correlation first.
- **A random split or random rows as the halving resource for data in time** (scikit-learn's halving search draws rows at random by default).
- **Using the exam to break a tie after a rule said no.** The candidate beat the challenger on the exam by +0.0165; the rule kept the challenger, and new months will decide.
- **Not recording the number of trials.** A winner of 60 and a winner of 2,000 are different claims.

### Read more

- James Bergstra and Yoshua Bengio, [*Random Search for Hyper-Parameter Optimization*](https://www.jmlr.org/papers/v13/bergstra12a.html), JMLR 13 (2012): why random beats grid when few settings matter.
- James Bergstra, Rémi Bardenet, Yoshua Bengio and Balázs Kégl, [*Algorithms for Hyper-Parameter Optimization*](https://papers.nips.cc/paper/4443-algorithms-for-hyper-parameter-optimization), NeurIPS 2011: the TPE sampler.
- Takuya Akiba and others, [*Optuna: A Next-generation Hyperparameter Optimization Framework*](https://arxiv.org/abs/1907.10902), KDD 2019; Optuna's documentation of [`TPESampler`](https://optuna.readthedocs.io/en/stable/reference/samplers/generated/optuna.samplers.TPESampler.html), [`SuccessiveHalvingPruner`](https://optuna.readthedocs.io/en/stable/reference/generated/optuna.pruners.SuccessiveHalvingPruner.html) and [`HyperbandPruner`](https://optuna.readthedocs.io/en/stable/reference/generated/optuna.pruners.HyperbandPruner.html).
- Kevin Jamieson and Ameet Talwalkar, [*Non-stochastic Best Arm Identification and Hyperparameter Optimization*](https://proceedings.mlr.press/v51/jamieson16.html), AISTATS 2016 (successive halving); Lisha Li and others, [*Hyperband*](https://jmlr.org/papers/v18/16-558.html), JMLR 18 (2018).
- Gavin Cawley and Nicola Talbot, [*On Over-fitting in Model Selection and Subsequent Selection Bias in Performance Evaluation*](https://www.jmlr.org/papers/v11/cawley10a.html), JMLR 11 (2010): why a long search overfits the validation set, and why the best score is not the model's score.
- scikit-learn's guide [*Tuning the hyper-parameters of an estimator*](https://scikit-learn.org/stable/modules/grid_search.html): grid, random and successive halving searches in version 1.10.

## Practice

Run the searches, write a small one yourself, watch a long search fool itself, run nested validation, and open the exam once. The **database container** (the program that runs the shop's PostgreSQL database) must be running; nothing here writes to it. The two long scripts record their trials in the **MLflow tracking server** (the program that keeps runs, from 'Track every experiment'), so start it first in a terminal of its own:

```bash
MLFLOW_DISABLE_AGENT_HINT=1 uvx --from 'mlflow==3.19.0' mlflow server \
    --backend-store-uri sqlite:///data/mlflow/mlflow.db --artifacts-destination data/mlflow/artifacts \
    --host 127.0.0.1 --port 5050
```

A **trial** is one choice of settings scored on the rolling backtest (four blocks of three months before the exam), and a **fold-fit** is one trial trained and scored on one block: every search gets 240. In every command below, `OPENBLAS_NUM_THREADS=1` keeps NumPy's linear algebra on one thread, and `OMP_NUM_THREADS=8` lets LightGBM use its 8 threads (the same as the lab of 'XGBoost, LightGBM and CatBoost'; the server's 80 are shared).

### 1. Start the long searches (1 min)

`four_ways.py` runs the five searches of theory part 5 with three seeds each (about 25 minutes), and `nested.py` the nested validation of part 7 (about 10 minutes, and it reads the candidate that `four_ways.py` fixes). Start them one after the other in a second terminal, and go on with the next steps while they run:

```bash
export MLFLOW_TRACKING_URI=http://127.0.0.1:5050
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/149-tuning-without-fooling-yourself/four_ways.py \
  && OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/149-tuning-without-fooling-yourself/nested.py
```

`&&` starts the second command only if the first one ended without an error. Their full output, as it came out on this server, is in [`results.md`](../../labs/149-tuning-without-fooling-yourself/results.md). The shared pieces are in [`tuning.py`](../../labs/149-tuning-without-fooling-yourself/tuning.py): the search space `suggest()`, the grid, `Backtest.run()` (one trial, fold by fold, reporting to Optuna after each fold) and `TrialLog` (the parent and child runs in MLflow).

### 2. Your own search in fifteen lines (3 min)

Read [`mini_search.py`](../../labs/149-tuning-without-fooling-yourself/mini_search.py): it is the whole of Optuna (the Python library for hyperparameter search) in one screen, with its TPE sampler (Bayesian optimization: it proposes settings where the good trials were) and its successive halving pruner (it stops a trial after one or two folds if it is in the worse half). The core:

```python
backtest = Backtest.cut(load_examples())  # the four folds, cut once
study = optuna.create_study(
    direction="maximize",  # a higher mean AUC is better
    sampler=optuna.samplers.TPESampler(seed=0),  # Bayesian optimization, Optuna's defaults
    pruner=optuna.pruners.SuccessiveHalvingPruner(min_resource=1, reduction_factor=2),
)
study.optimize(objective(backtest), n_trials=20)  # each trial reports after every fold
```

`objective(backtest)` makes the function Optuna calls for every trial: it asks the trial for the seven settings (`trial.suggest_float("learning_rate", 0.01, 0.3, log=True)` and so on), runs the folds, calls `trial.report(running mean AUC, folds done)` after each one, and stops with `optuna.TrialPruned` when `trial.should_prune()` says so. Run it:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/149-tuning-without-fooling-yourself/mini_search.py
```

About 20 seconds (median of 3 runs: 19.7 s). It prints:

```
6 complete, 14 pruned, 50 fold-fits
best mean AUC 0.6234 in trial 11
{'learning_rate': 0.012, 'num_leaves': 5, 'min_child_samples': 12, 'reg_lambda': 5.113, 'subsample': 0.559, 'colsample_bytree': 0.938, 'max_bin': 134}
```

TPE and successive halving together, close to the pairing of BOHB (Falkner, Klein and Hutter, ICML 2018, which joins a TPE-like Bayesian search with Hyperband): 20 trials for 50 fold-fits instead of 80, and already above the challenger's 0.6222. Try `n_trials=60`, or remove the `pruner=` line and count the fold-fits again.

### 3. Watch a long search fool itself (2 min)

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/149-tuning-without-fooling-yourself/overfit_validation.py
```

About five minutes (or read its output in `results.md`). Find the two tables of theory part 6. In experiment A (two random halves of March to May) the gap between the winner's validation and fresh scores stays near 0.001. In experiment B (validation December to February, fresh March to May), the column `gap beyond n=1` grows from +0.0015 at 10 trials to +0.0082 at 400, and the winner's fresh score peaks at 100 trials (0.6882) and falls to 0.6837. Step 5 prints the best of n pure-noise draws: 2.32 standard deviations for 60.

### 4. Ask the server for the best trial (2 min)

When `four_ways.py` has finished, open `http://127.0.0.1:5050` in a browser: the experiment `late-delivery-tuning` lists one parent run per search, each with its trials nested under it. Or ask from Python, as 'Track every experiment' taught:

```bash
MLFLOW_DISABLE_AGENT_HINT=1 MLFLOW_TRACKING_URI=http://127.0.0.1:5050 uv run python -c "
import mlflow
parent = mlflow.search_runs(experiment_names=['late-delivery-tuning'],
    filter_string=\"tags.method = 'bayesian (TPE)' AND tags.seed = '0'\").run_id[0]
best = mlflow.search_runs(experiment_names=['late-delivery-tuning'],
    filter_string=f\"tags.mlflow.parentRunId = '{parent}' AND tags.state = 'complete'\",
    order_by=['metrics.mean_auc DESC'], max_results=3)
print(best[['tags.mlflow.runName', 'metrics.mean_auc', 'params.num_leaves',
            'params.min_child_samples', 'params.reg_lambda']].to_string())
"
```

On this server:

```
  tags.mlflow.runName  metrics.mean_auc params.num_leaves params.min_child_samples   params.reg_lambda
0            trial 59          0.628440                 7                       28   8.974872607789719
1            trial 50          0.626804                 6                       26  19.000896957794424
2            trial 56          0.625611                 6                       16  10.481517126934676
```

The three best trials sit together (6 or 7 leaves, small leaves, a strong lambda): TPE was proposing near its good trials. `tags.mlflow.parentRunId` is the tag MLflow gives every child run.

### 5. The exam, once (2 min)

When `nested.py` has finished too:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/149-tuning-without-fooling-yourself/exam.py
```

About 20 seconds. It prints the two rules first, then the backtest, the exam, rule A and rule B:

```
4. Rule A: the candidate against the champion
   a. AUC -0.1477 (95% range -0.1666 to -0.1295) -> FAILS
   b. Leo +4.0 (95% range -6.0 to +15.0) -> passes
   c. floors: AUC 0.5866 >= 0.7, Leo 80.0 >= 50 -> FAILS
   ...
   -> rule A: NO, the champion stays

5. Rule B: the candidate against the challenger, before the exam
   1. backtest mean AUC 0.6284 vs 0.6222 -> passes
   2. nested outer AUC 0.6262 vs the challenger's recipe 0.6297 (paired range -0.0068 to -0.0003) -> FAILS
   -> rule B: NO, the challenger stays (version 2)
```

Check the registry: nothing changed.

```bash
MLFLOW_TRACKING_URI=http://127.0.0.1:5050 uv run python -m orbit.models.delivery.registry list
```

Version 1 `@champion` (logistic) and version 2 `@challenger` (LightGBM). Press Ctrl+C in the server's terminal when you are done. To undo what this practice wrote: the summaries in `data/labs/149-tuning/`, and, if you do not want them, the experiment `late-delivery-tuning` (delete it in the MLflow UI).

### What you built

- Four ways to search the seven settings of the LightGBM challenger with one budget, in [`four_ways.py`](../../labs/149-tuning-without-fooling-yourself/four_ways.py): grid 0.6227, random 0.6249, Bayesian (TPE) 0.6264, successive halving 0.6249 at a third of the budget (medians of three seeds), against the recipe's 0.6222
- The checks behind them: two settings explain 94% of the spread of the scores (random beats grid); one fold already orders the trials like four (Spearman 0.801: halving is safe here)
- A measurement of the winner's curse on 400 settings, in [`overfit_validation.py`](../../labs/149-tuning-without-fooling-yourself/overfit_validation.py): the gap grows with the number of trials, and after about 100 trials the winner gets worse on the next block
- Nested validation by time, in [`nested.py`](../../labs/149-tuning-without-fooling-yourself/nested.py): the candidate looks 0.0114 better than its procedure; the procedure does not beat the hand-made recipe
- 24 parent runs and 1,680 trials on the record in MLflow (`late-delivery-tuning`)
- The exam once and two rules written first, in [`exam.py`](../../labs/149-tuning-without-fooling-yourself/exam.py): champion and challenger unchanged, no new version
- An answer for Sam: "A winner of two thousand tries on one validation set always looks better than it is, and on our orders, after about a hundred tries, it became worse on the next months while its own score kept rising. We measured our own tuning honestly: the tuned model's lead over the hand-made recipe was luck of the choice, and on the summer exam it loses to the model in use like every tree before it. So we keep what we have. Next time: a fixed budget of about sixty tries, a search that stops bad tries early, and a score from months the search never saw."

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **hyperparameter** is a setting chosen before training; a **trial** is one try of a search, scored on the **rolling backtest** (four blocks of three months before the exam); a **fold-fit** is one trial on one block; **AUC** is the chance that a random late order is ranked above a random on-time order.

**1.** Why does this lab search for the best mean AUC over the folds and not the best mean log loss (−ln of the chance given to what happened, averaged)?

- A. The log loss cannot be computed for LightGBM
- B. The AUC is always smoother than the log loss
- C. The replacement decision reads AUC, and the folds have very different shares of late orders (2.90% to 10.11%): the log loss of a fold depends on its share, so a mean of log losses listens mostly to the stormy folds, while AUC is on the same scale in every fold
- D. The log loss and the AUC always pick the same settings, so it does not matter

**Your answer:**

**2.** With the same 60 trials, random search (median 0.6249) beat the grid of 4 × 5 × 3 points (0.6227). Which explanation did our trials support?

- A. Random search uses more fold-fits
- B. Few settings matter (fANOVA: `colsample_bytree` 64.6% and `min_child_samples` 29.6% of the spread of the scores), and 60 random trials try 60 different values of each setting, where the grid tried 5 values of the leaf brake and kept `colsample_bytree` fixed
- C. The grid had a bug in its learning rates
- D. Random search was lucky with every seed

**Your answer:**

**3.** TPE (Optuna's sampler for Bayesian optimization) has fit a density l(x) to the settings of its good trials and g(x) to the rest. For one candidate, l(x) = 0.5 and g(x) = 0.1; for another, l(x) = 0.4 and g(x) = 0.4. Which one does it propose, and why?

- A. The first: its ratio l(x) ÷ g(x) is 5 against 1, so good trials sit near it five times as often as bad ones
- B. The second: its g(x) is higher, so it explores more
- C. Either: TPE draws at random after the first 10 trials
- D. The first, because its l(x) + g(x) is larger

**Your answer:**

**4.** Successive halving (give many trials a small budget and keep only the better ones) with Optuna's `SuccessiveHalvingPruner(min_resource=1, reduction_factor=2)` and one fold as the unit. Which trials run all four folds?

- A. Every trial: the pruner only records the scores
- B. Those in the better half, after fold 1 and again after fold 2, of the trials that had reached that point
- C. Only the first trial
- D. The trials with the highest score after the last fold

**Your answer:**

**5.** Over 180 random trials, the AUC after the first fold had a Spearman rank correlation (how alike two orderings are: 1 = the same order, 0 = no relation) of 0.801 with the mean of all four, and all 18 of the best 18 trials were in the better half after one fold. What does this tell you?

- A. That the first fold is the most important block of the backtest
- B. That successive halving finds better settings than random search
- C. That the folds are too similar to be useful
- D. That the bet of successive halving holds here: an early score orders the trials nearly like the full score, so halving stops few good trials

**Your answer:**

**6.** In experiment B (choose on December to February, look at March to May), the winner's validation score rose to the end (0.6339 at 100 trials, 0.6346 at 400), while its March to May score peaked at 100 trials (0.6882) and fell to 0.6837 for the winner of all 400. What is happening?

- A. March to May is easier than December to February
- B. The 400th trial was broken
- C. Overfitting to the validation set: a long search starts to pick settings that fit the quirks of the validation block, which the next block does not share, so the winner's lead grows while its real worth stops growing and falls
- D. The search ran out of settings to try

**Your answer:**

**7.** In experiment A (two random halves of the same months), one setting's AUC moved by about 0.0090 from one half to the other, yet the winner of 100 trials looked only 0.0011 better than it was. Why so small?

- A. Most of the noise is shared: a half that happens to be easy is easy for every setting, and shared luck does not change who wins; only the part of the noise that differs between trials is selected
- B. 100 trials are too few for any winner's curse
- C. Random halves remove all noise
- D. The AUC cannot be lucky

**Your answer:**

**8.** On the three outer blocks, the TPE candidate (chosen while looking at them) scored 0.6376, and the same procedure run nested (choosing only on earlier blocks) scored 0.6262. What do the two numbers mean?

- A. The nested run had a bug
- B. The candidate is 0.0114 better than the procedure, so it should be shipped
- C. The two numbers measure the same thing, with noise
- D. 0.6376 is the winner of a contest on those blocks, optimistic by about 0.011; 0.6262 is the honest estimate of the procedure "search 60 trials, then train", the number to report

**Your answer:**

**9.** Rule B kept version 2 as the challenger, yet on the exam the candidate ranked better than the challenger (+0.0165, range +0.0120 to +0.0211). Why does the exam not decide?

- A. Because the difference is too small to matter
- B. Because the challenger is newer
- C. Because the exam's range holds 0
- D. Because rule B was written before the exam and decides on the backtest and nested validation; choosing the challenger by the exam after the rule said no would turn the exam into a validation set; new months (the shadow log, the next backtest fold) will settle it

**Your answer:**

**10.** Why did this lab use Optuna's pruner with folds as the resource, and not scikit-learn's `HalvingRandomSearchCV`?

- A. scikit-learn has no successive halving
- B. scikit-learn's halving search is still experimental, and its default resource is training rows drawn at random, which would break the order in time and change the objective; the pruner runs the very same objective as the other searches (the same folds and early stopping) and only stops it early
- C. Optuna's pruner always finds better settings
- D. `HalvingRandomSearchCV` cannot use LightGBM

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Hyperparameter:** a setting chosen before training (the number of leaves, the learning rate), not learned from the data.
- **Validation set:** data used to choose; the **test set** (our exam) is used once, at the end.
- **Trial:** one try of a search: one choice of settings, trained and scored.
- **Nested validation:** a search inside each fold of an outer loop, so that the outer folds score the whole procedure.

### Machine learning engineering

**1. How do you tune hyperparameters without overfitting to the validation set?**

*A test set out of the search; validation like real use; a fixed budget; the winner is optimistic; nested validation; compare with a baseline and a range; record every trial.*

**2. Compare grid search, random search, Bayesian optimization and successive halving. When would you use each?**

*Number of settings, how many matter, the cost of a trial, whether an early score is a good guide.*

**3. Why does random search usually beat grid search with the same budget?**

*Few settings matter; values per setting; Bergstra and Bengio; check it with an importance measure.*

**4. How does Bayesian optimization with TPE choose the next trial?**

*Good and bad trials, two densities, the ratio, startup trials, the defaults; why it can chase noise.*

**5. Your tuned model scored 0.63 in cross-validation. How good is it really, and how would you find out?**

*The winner's curse, the number of trials, nested validation, a fresh period, a baseline.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers one:

| Question | In our words | Where the answer is |
|---|---|---|
| ML 155 | Hyperparameter tuning: grid search, random search, Bayesian optimization and successive halving; how do they work, and when do you use each? | Theory parts 1 to 5 (the objective, the four ways with their numbers, why random beats grid, TPE, halving and Hyperband), parts 6 and 7 (how a long search fools you, nested validation), part 10 (the checklist), and the model answers of interview questions 1 to 3 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 149 | [Tuning without fooling yourself](phase-13-trees-and-boosting/149-tuning-without-fooling-yourself.md) | Lab | 7/10 | 9/10 | 2027-07-14 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from the practice (put the next free number in the first column):

```
| N | 149 · Tuning without fooling yourself | LightGBM challenger (3 inputs) tuned 4 ways, 240 fold-fits each (60 trials x 4 folds), objective mean backtest AUC, 3 seeds; winner's curse on 400 settings; nested validation by time; exam once | best mean AUC (median of seeds): grid 0.6227, random 0.6249, TPE 0.6264, successive halving 0.6249 (122 trials, reached at 80 fold-fits) vs recipe 0.6222; nested: TPE 0.6262 vs recipe 0.6297 (−0.0068 to −0.0003), candidate optimistic by 0.0114; exam: tuned 0.5866 vs champion 0.7343 (−0.1666 to −0.1295); champion and challenger unchanged | searches 34 to 81 s of trials each (8 threads); winner's gap on the next block +0.0015 at 10 trials, +0.0030 at 100, +0.0082 at 400 | `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/149-tuning-without-fooling-yourself/exam.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 149: Tuning without fooling yourself"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'An honest exam: validation', theory part 8: "the best cross-validated score is again the winner of a contest, and optimistic. Nested cross-validation puts the whole choice inside another loop... The outer scores then measure the whole recipe 'choose, then train', honestly." This page does it by time: the TPE candidate looked 0.0114 better on the outer blocks than its procedure.
*Why not the others:* A: scoring every example once does not stop the choice from picking luck. C: the size of the folds is not the problem; the choice is. D: stratifying helps with rare classes, not with selection.

**2. A.** Taught in 'An honest exam: validation', theory part 8: "A win that is smaller than its own noise is not a win. A sensible rule: keep the simpler model unless the more complex one wins by more than the noise"; B's range −0.0054 to +0.0117 holds 0, so A stayed, and the exam agreed. This page applied the same idea to the tuned model against the recipe.
*Why not the others:* B: a higher number inside its noise is not a better model. C: the exam is opened once, after the choice. D: the page did not average them.

**3. A.** Taught in 'Track every experiment', theory part 6: "params are text... A param can only be equal, unequal, or match a pattern. So log a number you want to filter or sort by as a metric." This page logs the mean AUC of every trial as a metric, so that `order_by=["metrics.mean_auc DESC"]` works.
*Why not the others:* B: alpha was recorded, as text. C: the server needs no restart. D: `search_runs()` takes the same filter language as the UI.

**4. C.** Taught in 'Track every experiment', theory part 5: "A six-order gap in a stormy spring said nothing about a calm summer... So the product keeps the model of the course. Without the record, someone would have remembered 'dropping the weight was better' and shipped it." The winner of 20 runs is a small version of this page's winner of 60 trials.
*Why not the others:* A: without the weight the summer got worse. B: the exam was fixed in advance; the choice was the problem. D: choosing on the exam is the mistake.

**5. A.** Taught in 'XGBoost, LightGBM and CatBoost', theory part 8: "The learning rate hardly mattered once early stopping chose the trees... smaller steps only took more trees (rate 0.01: 23 to 147)". On this page fANOVA gave the learning rate 3.0% of the spread of the scores, for the same reason.
*Why not the others:* B: LightGBM uses the learning rate in every tree. C: with a fixed number of trees, the rate changes the model a lot. D: the backtest has four blocks of three months; the reason is early stopping.

**6. D.** Taught in 'XGBoost, LightGBM and CatBoost', theory part 8: "These are one-at-a-time changes: they show which knobs are sensitive, not the best combination. Searching combinations without fooling yourself is the work of 'Tuning without fooling yourself'." This page found such a combination: few leaves with small leaves and a strong lambda.
*Why not the others:* A: no combination was tried. B: the summer flip is about the data (promises below the training range), not settings. C: scoring every change on the same folds is what makes them comparable.

**7. C.** Taught in 'A stronger model takes over', theory part 6: the shadow model "gets the same inputs, gives its probabilities, and one line per order goes to `data/shadow/late-delivery.jsonl`"; the answer is the champion's. This page's rule B decided whether a tuned model would take version 2's place in that shadow (it did not).
*Why not the others:* A: that would be a canary or an A/B test, not a shadow. B: no model is retrained on a request. D: with the variable set, the challenger answers every request in the shadow.

**8. B.** Taught in 'Gradient boosting for any loss', theory part 5: the AUC peaked after 5 trees while the log loss fell until 74; "the later trees raised the probabilities a little towards that level" (10.11% late in the spring against 6.60% in the fit months), which the log loss rewards and the AUC does not see. This page uses that fact to choose its objective.
*Why not the others:* A: both were computed correctly. C: on other data they can agree or reverse. D: the log loss counts every order.

**9. C.** Taught in 'Overfitting, bias and variance', theory part 6: low training error with a much higher validation error is "high variance, overfitting", and the fixes are "more training data, a price on the weights (L2, L1), fewer inputs or a simpler model, early stopping, averaging many models". Overfitting the validation set, on this page, is the same disease one level up: the search fits the validation block.
*Why not the others:* A: high bias shows as a high training error too. B: the training set cannot judge overfitting. D: a large gap is the sign.

**10. D.** Taught in 'Regularization: L1 and L2', theory part 8: "The fewer the rows per column, the more the price helps and the larger the best λ"; "λ is a setting, so it must not be chosen on the test". The best setting moves with the data, so it is tuned on validation each time; nested validation on this page runs the search again in every outer fold for the same reason.
*Why not the others:* A: λ = 3 was best only for 30 orders. B: ridge was measured too. C: it is the other way round.

### Answers: quiz after

**1. C.** Theory part 1: "The decision is made on AUC", and "the folds have very different shares of late orders: 2.90%, 8.00%, 9.09% and 10.11%... A mean of log losses listens mostly to the stormy folds." The best trial by log loss had a mean AUC of only 0.6181.
*Why not the others:* A: every trial records its log loss. B: it is the other way round: the log loss is the smoother one. D: they picked different trials (0.6284 against 0.6181 in AUC).

**2. B.** Theory part 3: "Two settings out of seven explain 94% of what moves the score", and "60 random trials try 60 different values of every setting"; the grid "changed `num_leaves` and `learning_rate`, which matter little here... and the leaf brake with only 5".
*Why not the others:* A: both had 240 fold-fits. C: the grid's rates were tried as written. D: seed 1 lost to the grid (0.6218).

**3. A.** Theory part 4: TPE keeps "the one with the highest ratio l(x) ÷ g(x)"; 0.5 ÷ 0.1 = 5 against 0.4 ÷ 0.4 = 1.
*Why not the others:* B: a high g(x) means bad trials sit there. C: only the first 10 trials are random (`n_startup_trials=10`). D: the sum is not what TPE maximizes.

**4. B.** Theory part 5: "a trial is checked after 1 fold and after 2 folds... it goes on only if it is in the better half of the trials that reached that rung." Of 122 trials (median), most stopped early.
*Why not the others:* A: the pruner stops trials (845 of the halving and Hyperband trials were pruned). C: the first trial passes because it is alone, but others pass too. D: the pruner decides before the last fold.

**5. D.** Theory part 5: "The bet of successive halving is that an early score puts the trials in nearly the same order as the full score... The bet holds on our orders, so halving throws away few good trials."
*Why not the others:* A: the check says the first fold orders trials well, not that it matters most. B: halving saved compute and reached the same best; it did not search better. C: a correlation of 0.8 says they agree, not that they are useless.

**6. C.** Theory part 6: "After about a hundred trials, searching longer bought a better-looking validation score and a worse model: the search started to pick the settings that fit the quirks of December to February, which the spring did not share."
*Why not the others:* A: true (−0.0573 for a random trial), but it is why the gap is measured beyond a random trial's; it does not explain a fall with more trials. B: nothing was broken. D: there were 400 settings, the search used all of them.

**7. A.** Theory part 6: "most of the noise is shared: a half that happens to be easy is easy for every setting, and a shared piece of luck does not change who wins. Only the part of the noise that differs between trials is selected."
*Why not the others:* B: the gap did grow with the trials, from 0.0005 at 10 to 0.0011 at 100. C: each half is a sample, with its own noise. D: the AUC on a sample is a noisy number like any other.

**8. D.** Theory part 7: "The candidate looks 0.0114 better than the procedure that made it... about 0.011 of its lead on them is selection", and nested validation measures "the whole procedure".
*Why not the others:* A: two runs gave the same nested numbers. B: the 0.0114 is luck of the choice, not a gain. C: one is chosen on the blocks, the other not.

**9. D.** Theory part 9: "The exam plays no part in rule B... using it now would choose the challenger on the exam after the rule said otherwise... The way to settle it is new months."
*Why not the others:* A: the range is entirely above 0, not small. B: age plays no part in either rule. C: the exam's range does not hold 0.

**10. B.** Theory part 5: "It is still experimental in scikit-learn 1.10... its default resource is the number of training rows, drawn at random... Optuna's pruner runs the very same objective and only stops it early."
*Why not the others:* A: scikit-learn has `HalvingGridSearchCV` and `HalvingRandomSearchCV`. C: the pruner saves compute; it does not search better. D: any scikit-learn-style model works with it.

### Answers: interview questions

#### 1. How do you tune hyperparameters without overfitting to the validation set?

First, keep a test set entirely out of the search, and open it once, after the candidate and the rule for using it are fixed. Validate the way the model will be used: for data in time, a rolling backtest of several blocks, each trained only on the past, with early stopping on earlier months inside each fold. Fix the objective (the number the decision reads) and the budget before the search. Use random search or Bayesian optimization, and successive halving when an early score orders trials well. Then remember that the best trial's score is the winner of a contest, optimistic, and more so the longer you search: on our orders, choosing among 400 settings on one block made the winner look 0.008 better than a random trial on the next block, and after about 100 trials the winner got worse there while its validation score kept rising. So measure the procedure honestly, with nested validation or a fresh period: our tuned LightGBM looked 0.0114 better on the outer blocks than the procedure that made it, and the procedure did not beat a hand-made recipe. Compare with a simple baseline and a paired range, keep the simpler model unless the tuned one wins by more than the noise, and record every trial with the number of trials.

#### 2. Compare grid search, random search, Bayesian optimization and successive halving. When would you use each?

Grid search tries every combination of a few values: fine for one or two settings you understand, hopeless beyond (5 values of 7 settings is 78,125 points), and wasteful when only some settings matter. Random search draws every setting from its range: the default baseline, trivially parallel, good when you do not know which settings matter. Bayesian optimization (TPE in Optuna, Gaussian processes in others) learns from earlier trials where good settings are: best when trials are expensive and run one after another, but it can chase noise, and its path depends on every earlier score. Successive halving and Hyperband stop bad trials early on a small budget (rows, trees, epochs, folds): best when an early score is a good guide, which you should check, and they combine with any sampler. On our orders with 240 fold-fits: grid 0.6227, random 0.6249, TPE 0.6264, halving reached 0.6249 at a third of the budget. Nested validation then ranked random first: the differences between methods were within the noise.

#### 3. Why does random search usually beat grid search with the same budget?

Because in most problems only a few hyperparameters matter, and which ones changes from one data set to the next (Bergstra and Bengio, JMLR 2012). A grid of 60 points over three settings tries only 4, 5 and 3 different values of them, and fixes the rest; 60 random trials try 60 values of every setting. If one setting dominates, random search has explored it twelve times more finely. On our trials, fANOVA gave two of seven settings 94% of the spread of the scores (`colsample_bytree` 64.6%, `min_child_samples` 29.6%); our grid had fixed the first and tried 5 values of the second. Random search won with two seeds of three; with seed 1 it lost, so compare searches over several seeds.

#### 4. How does Bayesian optimization with TPE choose the next trial?

TPE sorts the finished trials and calls the best ones good (in Optuna 5.1, ceil(10%) of them, at most 25). It fits a smooth density to the settings of the good trials, l(x), and one to the others, g(x), draws 24 candidates from l(x) and proposes the one with the largest l(x) ÷ g(x): where good trials sit much more often than bad ones. That ratio is equivalent to maximizing the expected improvement. Optuna's defaults: 10 random startup trials, 24 candidates, multivariate for one objective (settings modeled together), constant liar for parallel workers. It needs no smooth score and copes with integers and categories. Its weakness: it learns from noisy scores, so it can concentrate on a lucky region, and a tiny change in one score changes its path (seed 1 ended at 0.6244 in one run and 0.6253 in the next). In our nested validation it ranked second, behind random search.

#### 5. Your tuned model scored 0.63 in cross-validation. How good is it really, and how would you find out?

0.63 is the best of many trials on the same folds, so it is optimistic; by how much depends on how many trials were run and how much of the noise differs between them. Ask how many trials, and how the folds relate to real use (for data in time, a rolling backtest, not random folds). To find out, rerun the whole tuning procedure inside an outer loop (nested validation by time): each outer block is scored by a winner chosen only on earlier blocks. Or score the chosen model once on a fresh period the search never saw. Then compare with a simple baseline on the same blocks with a paired range. On our orders, the candidate's 0.6376 on the outer blocks became 0.6262 nested, and a hand-made recipe scored 0.6297: the tuning bought nothing reliable, and on the summer exam the tuned model scored 0.5866 against the logistic regression's 0.7343.

<!-- nav:start -->
**Previous:** [148 · A stronger model takes over](148-a-stronger-model-takes-over.md) · **Next:** [150 · Which features matter](150-which-features-matter.md) · [Phase 13: Trees, forests and boosting](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 14 iterations)
<!-- nav:end -->
