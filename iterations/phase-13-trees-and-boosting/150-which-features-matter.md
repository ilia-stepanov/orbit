# 150 · Which features matter

`ML` · `Lab` · [Phase 13: Trees, forests and boosting](README.md) · 30 minutes

**Goal:** ask one model which of its columns it relies on, in three ways (the gain the library counted while it grew its trees, the fall of the score when one column is shuffled, and SHAP values), add the weights of a logistic regression as a fourth view, and watch the answers disagree. The model is the richer-input LightGBM of 'XGBoost, LightGBM and CatBoost' (14 inputs), with one column of pure noise added on purpose. Find out what each number really measures, what each one does with the noise and with columns that carry the same information, what it costs, and which one to trust for which purpose: debugging, choosing columns, explaining one decision to a person, and telling a story about causes (none of them). Then one honest look at the summer: which inputs the model leans on changed their meaning.

**You will learn:** what "feature importance" can mean, and the four different questions hiding in it; gain and split counts in LightGBM and XGBoost (and why XGBoost's "gain" is an average while LightGBM's is a total), worked from the printed numbers; permutation importance, its formula read out loud and worked, on validation and on training, with its spread over ten shuffles and what a negative value says; SHAP values: the Shapley value of game theory worked on two columns, the check that they add up to the model's raw score to 4 × 10⁻¹⁵, three single orders explained, a dependence view as a text table, and why SHAP never looks at the labels; what each view does with a noise column (the oversized model gave it 9.89% of its gain) and with twins (the credit is split, permutation under-counts both, drop-column sees almost nothing); drop-column importance and when a difference is real; a column that every view but one ranked second and that made the model worse; what each view costs, measured; the drift view on the summer exam; and the answer to "compare gain, permutation and SHAP feature importance".

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Feature, column, input:** the three words mean the same here: one piece of information about an order that the model reads, such as `distance_km`.
- **Decision tree, question, leaf, gain:** a tree asks yes/no **questions** about the inputs ("is the distance at most 263 km?") until it reaches a **leaf**, which predicts; the **gain** of a question is how much it lowers the training loss when it is chosen ('A decision tree: the best question', 'XGBoost, LightGBM and CatBoost').
- **Boosting, raw score, log-odds:** a boosted model is a start value plus a sum of small trees; for a yes/no answer that sum is the **raw score**, the **log-odds** ln(p ÷ (1 − p)), which the sigmoid p = 1 ÷ (1 + e^(−raw)) turns into a chance; a raw score of 0 is 50%, −2.80 is 5.7% ('Gradient boosting for any loss').
- **LightGBM, XGBoost:** two libraries of gradient boosted trees; LightGBM grows its trees leaf by leaf, XGBoost level by level ('XGBoost, LightGBM and CatBoost').
- **The late-delivery orders and the periods:** 96,470 delivered orders with a label `late` (1 = arrived after the promised day). The model of this page learns from the **training orders** (bought before 1 March 2018, 57,317) and is checked on the **validation months** (March to May 2018, 20,550 orders, 10.11% late). The **exam** is June to August 2018 (18,603 orders, 3.61% late), already opened for the decision on 'XGBoost, LightGBM and CatBoost'.
- **AUC:** the chance that a random late order gets a higher score than a random on-time order; 0.5 is a coin ('ROC-AUC by hand').
- **Correlation, Spearman:** a number from −1 to 1 that says how closely two columns rise and fall together; **Spearman**'s version compares the order of the values (their ranks), so it also sees a curved relation.
- **Logistic regression weight:** the course's first model adds each input times its **weight**; with every input scaled to "spreads from its average", a weight is the change of the log-odds for one spread more of that input, with the other inputs held fixed ('What the weights mean').
- **Paired bootstrap range:** draw the same orders again with replacement many times, score both models on each draw, and keep the middle 95% of the differences; if the range holds 0, the data cannot tell the two apart ('Is the difference real?').

> **From Leo, head of customer support:** My team calls the riskiest orders on our list every morning, and customers ask the same thing: "why me?". The agents want one honest sentence about why the model flagged an order, and Maya wants to know which of the fourteen inputs are worth the cost of collecting. People already repeat "the model says distance matters most". Before anyone says that to a customer, tell me what the model really relies on, how sure we can be, and what a reason given to a person may and may not claim.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Run the four scripts of the lab and read what they say | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Four come from 'XGBoost, LightGBM and CatBoost', the lab whose model this page questions (the cover of a question, the month left out, trees outside their training range, how LightGBM splits a category); one from 'Gradient boosting for any loss' (raw score and chance); one from 'Grow the tree, then stop it' (a question that learns noise). Four come from further back: 'What the weights mean' (an input alone and with its partner), 'Leakage: when the answer hides in the data' (a column that is too good), 'One feature, two codes: training-serving skew' (where a new input must live) and 'Is the difference real?' (what a bootstrap range cannot tell). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 150` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: the **gradient** g of an order is p − y (the chance minus the label) and its **hessian** h = p (1 − p), the curvature of the log loss; a **category** is a column of words with no order, such as a state.

**1.** *(review: 'XGBoost, LightGBM and CatBoost')* On the six made-up orders, XGBoost's dump printed `0:[f0<300] ... cover=1.5`, then `1:leaf=-0.666666687,cover=0.5` and `2:leaf=0.5,cover=1`, with every order at p = 0.5. What is the `cover` of a node?

- A. The number of orders that reached it
- B. The gain of its question
- C. The share of late orders in it
- D. The sum of the hessians h = p (1 − p) of the orders that reached it: 6 × 0.25 = 1.5 at the root, 2 × 0.25 = 0.5 on the left

**Your answer:**

**2.** *(review: 'XGBoost, LightGBM and CatBoost')* The first version of the richer inputs had the weekday and the month of the purchase. LightGBM with them scored a mean backtest AUC of 0.6258, without them 0.6408. Why was the calendar left out?

- A. Because dates cannot be read by trees
- B. Because the weekday was missing for many orders
- C. Because a month names a period: a tree learns "November is late", true in November 2017 (the month of Black Friday), and not a rule for the next year
- D. Because the calendar leaked the label

**Your answer:**

**3.** *(review: 'XGBoost, LightGBM and CatBoost')* 21.3% of the exam orders had promises shorter than 13 days, the 5th percentile of the training orders. Why does that hurt a tree model more than the logistic regression?

- A. Because trees cannot read whole numbers
- B. Because the logistic regression ignores the promise
- C. Because short promises are missing values
- D. Because a tree is a step function: beyond the last threshold it saw, its prediction stays flat, while the logistic regression's line keeps leaning in the direction it learned

**Your answer:**

**4.** *(review: 'XGBoost, LightGBM and CatBoost')* How does LightGBM ask a question about a category with many values, such as the customer's state (27 values)?

- A. It asks about one state at a time, "is it SP?", and nothing else
- B. It sorts the values by their mean step, sum of gradients ÷ sum of hessians, and finds the best cut of that sorted list into two groups (with `cat_smooth` against values with few orders)
- C. It replaces every state by its share of late orders on the same training rows
- D. It cannot read categories; they must be one-hot first

**Your answer:**

**5.** *(review: 'Gradient boosting for any loss')* A boosted classifier gives an order a raw score of −2.0. What chance of late does it give, with the sigmoid p = 1 ÷ (1 + e^(−raw))?

- A. About 11.9%, because e^2.0 ≈ 7.39 and 1 ÷ (1 + 7.39) ≈ 0.119
- B. 20%
- C. −2%
- D. 50%

**Your answer:**

**6.** *(review: 'Grow the tree, then stop it')* On eight made-up orders, the tree with no brakes asked "distance ≤ 460?" to separate order D (late) from order E (on time), two neighbors whose labels differ by chance, and predicted every training order right. What did that question learn?

- A. The training orders by heart: a chance difference between two orders, so a new order at 450 km is called surely late and one at 470 km surely on time
- B. A real rule of the shop about 460 km
- C. Nothing: a question that predicts the training orders right is always good
- D. The missing values

**Your answer:**

**7.** *(review: 'What the weights mean')* Alone, the distance gave an odds ratio of 1.0494 per 100 km; in the model with the promise (and the weight), 1.0882. Why does the distance look less harmful alone?

- A. Because the model alone had fewer orders
- B. Because of regularization
- C. Because the distance is measured in miles alone
- D. Because the shop promises more days to far orders, and the longer promise protects them: alone, the distance carries part of the promise's effect in the opposite direction; with the promise in the model, the two are separated

**Your answer:**

**8.** *(review: 'Leakage: when the answer hides in the data')* In the KDD Cup 2008 (find breast cancer in mammography data), the patient ID had "tremendous and unexpected predictive power". What did that page say was the likely reason?

- A. Patients with low IDs were older
- B. The data was merged from several sources, some of which had chosen their patients knowing their condition, and each source got consecutive IDs: the ID told where a patient came from
- C. The ID was computed from the diagnosis
- D. It was luck, and disappeared on new data

**Your answer:**

**9.** *(review: 'One feature, two codes: training-serving skew')* This page uses inputs from a lab copy (`labs/147-.../richer_inputs.py`). If one of them ever goes into the product, where must it be written, and why?

- A. In the service, where the orders arrive
- B. In `src/orbit/models/delivery/features.py`, the one path that training, the service and the consistency check all read, so that the model never sees one value at training and another when it serves
- C. In the lab file, imported by the product
- D. In the database, as a new table

**Your answer:**

**10.** *(review: 'Is the difference real?')* A percentile bootstrap range is built by drawing the cases again with replacement and keeping the middle 95% of the scores. What can it NOT tell you?

- A. How much the score moves with the luck of which cases were drawn
- B. Whether two versions differ beyond that luck, when it is paired
- C. How the model does on cases unlike the ones you have: it measures the luck within these kinds of cases, not a change of the world
- D. The 2.5th and 97.5th percentiles of the scores

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Four questions hiding in one, the model and its columns, the four views (gain, permutation, SHAP, logistic weights), what they do with noise and with twins, drop-column importance, a column the views disagree on, the summer, the costs, and which view to trust for what. Every new word is explained the first time it appears. Every number comes from the four scripts of [`labs/150-which-features-matter/`](../../labs/150-which-features-matter/) (practice steps 1 to 4), run on this server; their full output is in [`results.md`](../../labs/150-which-features-matter/results.md).

### 1. "Which features matter?" is four questions

**Feature importance** is any number per column that says how much a model "relies" on it. The phrase hides at least four different questions, and each method answers one of them:

| Question | Who asks it | Example |
|---|---|---|
| How does the model compute its answer? | an engineer **debugging** the model | "Is it leaning on a column it should not have?" |
| Do we need this column? | whoever pays for the data: **feature selection** | Maya: "Is the seller's history worth collecting?" |
| Why did this order get this score? | a person who receives **one decision** | a customer on Leo's list: "Why me?" |
| What happens if we change it? | a manager who wants a **cause** | Priya: "If we promise two more days, do fewer orders arrive late?" |

An analogy: a football team won. "Who mattered?" can mean who touched the ball most (a count), how much worse the team plays when one player is replaced by a random stranger (a test), how much of this one goal each player made (a share), or whether training one player harder would win more matches (a cause). Four questions, four answers, and the last one cannot be read from the match.

### 2. The model under questioning, and its columns

The model is LightGBM with the 14 inputs of the richer lab copy of 'XGBoost, LightGBM and CatBoost' (`richer_inputs.py`, imported, not copied), the settings fixed there (learning rate 0.05, 15 leaves, at least 1,000 orders per leaf, the number of trees chosen by early stopping on December to February), and **one column of pure noise**: a normal random number per order (seed 0) that by construction says nothing about lateness. We add it on purpose, as a known zero against which each method can be checked.

| Column | What it is |
|---|---|
| `distance_km`, `weight_kg`, `promised_days` | the course's three inputs |
| `slack` | `promised_days` minus the usual delivery days for the order's distance band (learned on the training orders): how generous the promise is |
| `n_items`, `n_sellers`, `price`, `freight`, `same_state` | items, sellers, total price and delivery fee (reais), 1 if seller and customer share a state |
| `seller_late_rate`, `seller_orders` | the seller's share of late orders among its own orders delivered before the purchase, pulled towards the shop's share at that time, and how many there were |
| `customer_state`, `seller_state`, `category` | categories: 27 customer states, the seller's state, 74 product categories |
| `noise` | the column we added |

The model trained 43 trees and scored an AUC of **0.7455** on the training orders and **0.6992** on validation ([`three_views.py`](../../labs/150-which-features-matter/three_views.py) step 1). Several columns are **correlated**: they move together, so the model can get the same information from either (Spearman on validation, [`twins_and_noise.py`](../../labs/150-which-features-matter/twins_and_noise.py) part 3): `slack` and `promised_days` +0.86, `distance_km` and `same_state` −0.77 (far orders cross state borders), `distance_km` and `freight` +0.59, `price` and `freight` +0.44. The customer's state also tells a lot about the distance: most sellers are in São Paulo.

### 3. View 1: gain and split counts, counted while the trees grew

Every library keeps two numbers per column while it grows its trees:

- **Split count** (LightGBM `"split"`, XGBoost `"weight"`): how many questions in all the trees ask about the column. LightGBM's documentation: "numbers of times the feature is used in a model".
- **Gain importance** (LightGBM `"gain"`, XGBoost `"total_gain"`): the sum of the gains of those questions. LightGBM: "total gains of splits which use the feature".

> gain importance of column j = Σ over every question about j of the gain of that question

Read it as "add up how much the training loss fell at every question that asked about this column". XGBoost's `feature_importances_` uses `"gain"` by default, and its documentation defines it as "the average gain across all splits the feature is used in": the **average**, so `gain = total_gain ÷ weight`. **Worked** on XGBoost's distance: 4,199.1 ÷ 87 questions = **48.27**. XGBoost also offers `"cover"` and `"total_cover"`: the average and the total sum of hessians (the curvature p (1 − p) of the orders) that reached those questions.

Measured (`three_views.py` step 2; the shares are of LightGBM's total gain):

| Column | LightGBM questions | LightGBM gain | share | XGBoost questions | XGBoost average gain | XGBoost total gain |
|---|---|---|---|---|---|---|
| customer_state | 83 | 11,952.3 | **42.7%** | 99 | 76.93 | 7,615.8 |
| seller_late_rate | 99 | 3,960.4 | 14.2% | 115 | 39.53 | 4,545.5 |
| slack | 83 | 3,498.0 | 12.5% | 121 | 34.39 | 4,160.7 |
| category | **152** | 3,289.5 | 11.8% | 45 | 12.22 | 550.0 |
| distance_km | 29 | 1,012.3 | 3.6% | 87 | 48.27 | 4,199.1 |
| promised_days | 18 | 805.7 | 2.9% | 47 | 23.46 | 1,102.8 |
| freight | 19 | 373.4 | 1.3% | 45 | 22.59 | 1,016.7 |
| same_state | **0** | 0.0 | 0.0% | 4 | 21.54 | 86.2 |
| n_sellers | 0 | 0.0 | 0.0% | 13 | 22.37 | 290.9 |
| noise | 2 | 30.8 | 0.1% | 26 | 5.03 | 130.7 |

(The other five columns are in `results.md`.) Three lessons already:

- **Count and gain disagree.** The product category has the most questions (152) but a third of the customer state's gain: many small questions that each sort a few orders. A count says how often a column is asked about, not how much the answers help.
- **Average and total disagree.** By XGBoost's default (average gain) the category ranks 12th of 15 and the distance 2nd; by LightGBM's total gain, 4th and 6th. A column asked about once at the root with a big gain beats a column asked about often. Always say which kind you print.
- **What gain cannot see.** It is computed on the **training** orders while the trees grow, so a question that fit a chance pattern of the training orders counts as fully as a real one (part 7). It has no sign (it does not say whether more distance raises or lowers the chance), and it favors columns that offer many possible thresholds: scikit-learn's guide says impurity-based importance for trees "is strongly biased and favor high cardinality features" (cardinality: the number of different values). `same_state` got **zero**: the trees found the same information in the distance and the customer's state first.

### 4. View 2: permutation importance, the fall of the score when a column is shuffled

**Permutation** means shuffling one column: its values are dealt out again to the orders in a random order, so the column keeps its values but loses its link to each order. If the model needed that column, its score falls. Breiman's *Random Forests* paper (2001) measured a column's importance this way; scikit-learn's `permutation_importance()` does it for any model:

> importance of column j = s − (1 ÷ K) × Σ over k = 1 to K of s(k, j)

Read it as "the score on the orders as they are, minus the average score over K shuffles of column j". s is the score (here the AUC), K the number of shuffles (`n_repeats`), s(k, j) the score after the k-th shuffle of column j. **Worked** on the slack: the model's validation AUC is 0.6992; shuffling the slack ten times gave AUCs averaging 0.6413; the importance is 0.6992 − 0.6413 = **0.0579**. Nothing is retrained: the same model predicts the shuffled orders, 15 columns × 10 shuffles = 150 predictions.

Measured on validation and on the training orders, 10 shuffles each, with the **spread** (the standard deviation of the ten falls) (`three_views.py` step 3):

| Column | On validation | spread | On training | spread |
|---|---|---|---|---|
| customer_state | **+0.1232** | 0.0037 | +0.1417 | 0.0044 |
| slack | +0.0579 | 0.0020 | +0.0324 | 0.0015 |
| distance_km | +0.0084 | 0.0011 | +0.0038 | 0.0006 |
| promised_days | +0.0073 | 0.0010 | +0.0049 | 0.0004 |
| freight | +0.0070 | 0.0013 | +0.0043 | 0.0003 |
| category | +0.0052 | 0.0020 | +0.0287 | 0.0014 |
| noise | +0.0002 | 0.0001 | +0.0002 | 0.0001 |
| seller_late_rate | **−0.0043** | 0.0016 | **+0.0353** | 0.0008 |

How to read it:

- **On held-out orders, it measures what the model's score depends on.** The category is worth +0.0287 on the training orders and only +0.0052 on validation: much of what the trees learned about 74 categories was particular to the training months. scikit-learn's guide: "Features that are important on the training set but not on the held-out set might cause the model to overfit."
- **A negative value means the model does better without the column's link to the orders.** Shuffling `seller_late_rate` **raised** the validation AUC in all ten shuffles (−0.0020 to −0.0075). The trees learned something from it on the training orders (+0.0353) that is wrong on the spring months. Part 9 follows this up.
- **The spread is the luck of the shuffle, not the luck of the data.** ±0.002 says how much ten other shuffles would move the number; a different set of 20,550 orders would move it more (the bootstrap of 'Is the difference real?' measures that).
- **It describes this model, not the world.** scikit-learn's guide: "Permutation importance does not reflect the intrinsic predictive value of a feature by itself but how important this feature is for a particular model."

**Its blind spot: impossible orders and twins.** Shuffling the customer's state gives an order in São Paulo the state of Roraima while its distance stays 12 km: an order that cannot exist. The model has never seen such orders and its answers for them can be wild, so the AUC falls by 0.1232. That measures how much the model **trusts** the column, not how much information would be lost without it (part 8 shows the difference). And with two correlated columns, shuffling one leaves the other: scikit-learn's guide, "When two features are correlated and one of the features is permuted, the model still has access to the latter through its correlated feature. This results in a lower reported importance value for both features" (part 7).

### 5. View 3: SHAP values, a fair share of one order's score

A **SHAP value** (from SHapley Additive exPlanations; Lundberg and Lee, NeurIPS 2017) answers the third question: for one order, how much did each column push its raw score away from the average raw score? It comes from the **Shapley value** of game theory (Lloyd Shapley, 1953), the one fair way to split a team's prize among its players: give each player the average of what it adds when it joins, over every order in which the team could have been built.

**Worked, on a made-up model with two columns.** Let f(S) be the model's raw score for an order when only the columns in the set S are known (the others replaced by "typical"): f(nothing) = −2.80 (the average order), f(slack) = −2.40, f(customer_state) = −2.10, f(both) = −1.50. Two orders of joining:

- slack first: slack adds −2.40 − (−2.80) = +0.40, then the state adds −1.50 − (−2.40) = +0.90
- state first: the state adds −2.10 − (−2.80) = +0.70, then slack adds −1.50 − (−2.10) = +0.60

SHAP(slack) = (0.40 + 0.60) ÷ 2 = **+0.50**, SHAP(state) = (0.90 + 0.70) ÷ 2 = **+0.80**. Together +1.30 = −1.50 − (−2.80): the shares add up exactly to the distance from the average. With M columns the general formula is

> SHAP of column j = Σ over every set S of the other columns of [ |S|! × (M − |S| − 1)! ÷ M! ] × [ f(S with j) − f(S) ]

Read it as "for every group of other columns, how much the score moves when j joins that group, weighted by how many orders of joining put exactly that group before j" (|S| is the number of columns in S, and n! = 1 × 2 × … × n). With M = 2 both weights are ½, the average above. With our 15 columns, one order has 2¹⁴ = 16,384 groups per column: too many to try. **TreeSHAP** (Lundberg and others, *Nature Machine Intelligence* 2020) computes the exact values for trees with "a polynomial time algorithm" by walking each tree once per order. `shap.TreeExplainer` runs it; for LightGBM and XGBoost it hands the work to the library's own code (`predict(..., pred_contrib=True)`).

**What "typical" means: two ways.** With `feature_perturbation="tree_path_dependent"` (shap's choice when no background data is given), at a question about an unknown column the walk follows both branches, weighted by the training orders that went each way: shap's documentation, "use the number of training examples that went down each leaf to represent the background distribution". With `"interventional"` and a set of **background** orders, the unknown columns take the values of those orders, one by one, and the results are averaged. shap 0.54.1 refuses the interventional way for a model with category splits ("Currently TreeExplainer can only handle models with categorical splits when feature_perturbation="tree_path_dependent""), so this page uses the path-dependent way.

**The check: they add up.** For every order, start value + the sum of its SHAP values = its raw score. Measured on all 20,550 validation orders (`three_views.py` step 4): start value **−2.8009** (5.73%), largest gap **3.6 × 10⁻¹⁵**, the size of rounding. (The start value is the average raw score of the training orders; its sigmoid, 5.73%, is not the share of late orders, 6.60%, because the average of a log-odds is not the log-odds of an average.)

**Three orders explained** (the six largest pushes of each, in log-odds):

| | The riskiest order (late) | An order at the median chance | The safest order |
|---|---|---|---|
| start value | −2.801 | −2.801 | −2.801 |
| largest pushes | customer_state RJ **+0.909**, slack 9.2 days +0.354, seller_late_rate 0.048 +0.348, seller_orders 768 +0.178, category bed_bath_table +0.163, promised_days 21 +0.076 | customer_state SP −0.275, slack 1.0 day +0.263, weight 14.8 kg +0.152, seller_late_rate 0.039 +0.119, 4 items −0.068, housewares −0.046 | customer_state SP −0.295, slack 25.8 days −0.218, promised_days 37 −0.099, seller_late_rate 0.031 −0.089, seller_state MG −0.082, computers_accessories −0.049 |
| the other 9 columns | +0.187 | +0.060 | −0.015 |
| raw score, chance | −0.585, **35.8%** | −2.596, 6.9% | −3.648, 2.5% |

Read the first column as a sentence for an agent: "the model put this order at 36% instead of the usual 6%, mostly because it goes to Rio de Janeiro, its promise is tight for its distance, and its seller has had late orders." That is an honest account of **what the model did**. It is not a promise that a longer promise would have saved it (part 12).

**Global importance** is the mean size of the SHAP values of a column over many orders, mean |SHAP|: customer_state **0.3943**, seller_late_rate 0.2907, slack 0.1940, category 0.0764, seller_orders 0.0440, promised_days 0.0416, distance_km 0.0342, noise 0.0019, same_state and n_sellers 0. Its units are log-odds, so the numbers are comparable across columns.

**A dependence view** puts a column's SHAP next to its own value. As a text table for the slack (8 groups of equal size, `three_views.py` step 4):

| slack (days) | Orders | Mean SHAP | Lowest | Highest | Real share late |
|---|---|---|---|---|---|
| −9.1 to 5.7 | 2,668 | +0.265 | +0.124 | +0.462 | 12.59% |
| 7.6 to 9.0 | 2,545 | +0.250 | +0.116 | +0.448 | 14.34% |
| 10.9 to 12.8 | 2,606 | +0.036 | −0.056 | +0.205 | 10.09% |
| 15.5 to 20.4 | 2,544 | −0.139 | −0.489 | +0.025 | 5.31% |
| 20.4 to 142.7 | 2,560 | **−0.366** | −0.572 | −0.159 | 4.45% |

(Three middle groups are in `results.md`.) A tight promise pushes the chance up, a generous one down, and the push stops changing below about 9 days: a tree's steps stay flat outside the range it learned well. The wide range inside a group (−0.489 to +0.025 for 15.5 to 20.4 days) is the sign of an **interaction**: the push of the slack depends on the other columns of the order.

**What SHAP never looks at: the labels.** SHAP explains the model's output, whatever the truth. It cannot tell a useful push from a harmful one, and it gives a noise column credit wherever the model uses it, on validation as on training (part 7).

### 6. View 4, for contrast: the weights of a logistic regression

The course's logistic pipeline on the 12 number columns (no categories), inputs scaled to one spread (`three_views.py` step 5): validation AUC 0.6671. The largest weights per spread: `same_state` **−0.377**, `slack` −0.355, `seller_late_rate` +0.257, `n_sellers` −0.193, `distance_km` +0.187; `noise` +0.010. A weight has a **sign** and a **unit** ("one spread more, the others fixed"), which no tree view has. But it describes a straight line, and it is shared out among correlated columns ('What the weights mean'): `same_state`, the column LightGBM never asked about, is the line's largest weight, because the line has no customer state to carry that information.

The ranks of every view side by side (`three_views.py` step 6; 1 = relied on most, 0 = not an input of the line):

| Column | LightGBM questions | LightGBM gain | XGBoost average gain | Permutation, validation | Permutation, training | Mean SHAP | Logistic weight |
|---|---|---|---|---|---|---|---|
| customer_state | 3 | 1 | 1 | 1 | 1 | 1 | 0 |
| slack | 3 | 3 | 4 | 2 | 3 | 3 | 2 |
| distance_km | 6 | 6 | 2 | 3 | 10 | 8 | 5 |
| seller_late_rate | 2 | 2 | 3 | **15** | 2 | 2 | 3 |
| category | **1** | 4 | 12 | 6 | 4 | 4 | 0 |
| same_state | 14 | 14 | 9 | 12 | 14 | 14 | **1** |
| noise | 13 | 13 | 15 | 10 | 13 | 13 | 11 |

The views agree on the top two or three and disagree almost everywhere else. The rest of the theory explains why.

### 7. What each view does with noise and with twins

**The noise column** in the page's model and in a deliberately **oversized** one (500 trees of 63 leaves, leaves of 20 orders, no early stopping) (`twins_and_noise.py` part 1):

| | Page's model (43 trees) | Oversized (500 trees) |
|---|---|---|
| AUC training / validation | 0.7455 / 0.6992 | **0.9944** / 0.7082 |
| questions about noise, share of the gain | 2, 0.11% (rank 13 of 15) | **3,839, 9.89% (rank 4 of 15)** |
| permutation on training | +0.0002 | **+0.0273** |
| permutation on validation | +0.0002 | +0.0014 (spread 0.0012) |
| mean SHAP size, training / validation | 0.0018 / 0.0019 | 0.0954 / **0.0913** |

The oversized model learned the training orders almost by heart (AUC 0.9944) and used the noise to do it: a random number is a perfect way to tell two training orders apart. Gain put the noise **4th** of 15. Permutation on the training orders said the same (+0.0273). Permutation on validation said almost nothing (+0.0014, about one spread from 0). SHAP gave the noise 0.0913 on validation, as much as on training, because SHAP does not use labels: it faithfully reports that the model **uses** the noise, which is true, and cannot say that the use is worthless. Only a view that compares predictions with the truth on orders the model never saw can find a useless column. (The oversized model scored higher on validation than the page's model, 0.7082 against 0.6992; it was not chosen here, and 'XGBoost, LightGBM and CatBoost' chose its recipe on the four-fold backtest, not on one block.)

**Twins made on purpose.** `slack_twin` = slack plus a small random wobble (5% of its spread): Spearman 0.9973 (`twins_and_noise.py` part 2):

| Model: column | Share of the gain | Permutation alone | Mean SHAP size |
|---|---|---|---|
| without the twin: slack | 12.5% | +0.0579 | 0.1940 |
| with the twin: slack | 7.0% | +0.0285 | 0.1189 |
| with the twin: slack_twin | 6.4% | +0.0239 | 0.1093 |
| with the twin: both (gain and SHAP summed; permutation shuffled together) | 13.4% | **+0.0648** | 0.2282 |

- **Gain and SHAP split the credit** between the twins, roughly in half: the trees asked about one twin in some places and the other elsewhere. Each twin looks half as important as the information really is; the sum is about the old total.
- **Permutation under-counts both**: shuffled alone, each twin lost about half (0.0285 and 0.0239, together 0.0524), while shuffling the two **together** (the same new order of rows for both: a **grouped permutation**) lost 0.0648. Read a group of twins as a group.
- **Drop-column sees almost nothing**: trained again without slack, the twin carries everything (AUC 0.7023 with both, 0.7017 without slack, 0.6992 without the twin); only without both does the AUC fall, to 0.6877.

**Natural twins** of the shop, each column shuffled alone and the group shuffled together (validation, `twins_and_noise.py` part 3): slack + promised_days 0.0579 + 0.0073 = 0.0652 alone, **0.0731** together; distance + freight 0.0153 alone, 0.0163 together; distance + same_state 0.0084 alone, 0.0077 together (same_state adds nothing to this model); the four columns of geography (customer state, seller state, same state, distance) 0.1361 alone, 0.1376 together.

### 8. Drop-column importance: what is lost without a column

**Drop-column importance** trains the model again without the column and compares the validation AUC:

> drop-column importance of j = AUC of the model with every column − AUC of a model trained without j

Read it as "how much worse can a model be built without this column?". It answers Maya's question directly, and costs one training per column. Measured with a 95% paired bootstrap range of each difference (500 draws of the validation orders; `twins_and_noise.py` part 4):

| Column | AUC without it | Drop-column | 95% range | Permutation (validation) |
|---|---|---|---|---|
| slack | 0.6877 | **+0.0115** | +0.0083 to +0.0148 | +0.0579 |
| freight | 0.6963 | +0.0029 | +0.0013 to +0.0049 | +0.0070 |
| distance_km | 0.7018 | −0.0026 | −0.0044 to −0.0007 | +0.0084 |
| customer_state | 0.7074 | **−0.0081** | −0.0187 to +0.0015 | **+0.1232** |
| category | 0.7075 | −0.0082 | −0.0123 to −0.0044 | +0.0052 |
| seller_late_rate | 0.7059 | −0.0066 | −0.0134 to −0.0001 | −0.0043 |
| noise | 0.7010 | −0.0018 | −0.0028 to −0.0006 | +0.0002 |

The customer's state is the most important column of **this model** by every view, and a model trained **without** it is no worse (0.7074 against 0.6992, range −0.0187 to +0.0015, which holds 0): the seller's state, `same_state` and the distance carry the same geography, and the retrained trees find it there. Permutation measured how much this model trusts the state; drop-column measured how much information only the state holds. Different questions, both true.

Only two columns are clearly needed: the slack (+0.0115, range +0.0083 to +0.0148) and the fee (+0.0029). Dropping almost any other column **raised** the validation AUC by a few thousandths, with a range below 0, even dropping the noise (0.7010 against 0.6992). Read that carefully: the paired bootstrap covers the luck of **which validation orders** were drawn, not the luck of **retraining** (early stopping picks another number of trees, and every later question changes when one column is missing). So these small gains are real on these 20,550 spring orders, and say nothing yet about other months. Before deleting a column, check it on the four folds of the backtest of 'XGBoost, LightGBM and CatBoost', as any other change of the model.

### 9. A column the views disagree on: the seller's history

`seller_late_rate` is 2nd by LightGBM's gain, 2nd by mean |SHAP|, 3rd by XGBoost and 3rd among the logistic weights, and **last** by permutation on validation (−0.0043), and a model trained without it scored 0.7059 against 0.6992. Why (`three_views.py` step 7)?

- Ranked alone, as a score, it gives an AUC of **0.5810** on the training orders and **0.4783** on validation: below a coin in the spring.
- The rate is pulled towards the shop's own share of late orders at the time of the purchase, and that share rose: the column's average went from 0.0285 in July 2017 to 0.0492 in January 2018 and 0.0790 in May 2018. Inside the training months, higher values came with the later, stormier months (12.40% late in November 2017, 14.13% in February 2018), so the trees learned "high rate, late". In the spring the highest values came in April and May, which were calm (4.50% and 6.56% late), while March, the stormiest month (18.96%), had lower values.

So the column carries a piece of "when", and "when" turned around: the same trap as the month that 'XGBoost, LightGBM and CatBoost' left out. Gain and SHAP could not see it (they never compare with the truth on new orders); permutation on validation could. This is the debugging use of importance. It is reported here, not fixed: the lab copy stays a lab copy, and any change of inputs goes through the backtest of that page and then through `features.py`.

### 10. The summer: which inputs changed their meaning

'A decision tree: the best question', 'Boosting on stumps' and 'A forest of random trees' found the cause of the summer: in June to August 2018 the shop shortened its promises, most of all for near orders, and near orders became the late ones (5.92% against 2.47% for far ones). [`drift.py`](../../labs/150-which-features-matter/drift.py) asks the same model (trained before March) which columns it leans on in each period. The exam is used here to **explain** a result that is already known; nothing is chosen by it. The model's AUC: 0.6992 on validation, **0.5653** on the exam.

| Column | Permutation, validation | Permutation, exam | Mean SHAP size, validation | Mean SHAP size, exam |
|---|---|---|---|---|
| slack | +0.0579 (rank 2) | **+0.0802 (rank 1)** | 0.1940 | 0.2224 |
| promised_days | +0.0073 (4) | +0.0160 (2) | 0.0416 | 0.0440 |
| distance_km | +0.0084 (3) | **−0.0114 (14)** | 0.0342 | 0.0358 |
| freight | +0.0070 (5) | **−0.0140 (15)** | 0.0307 | 0.0309 |
| customer_state | +0.1232 (1) | **−0.0114 (13)** | 0.3943 | 0.3876 |

The SHAP sizes hardly moved: the model leans on the distance, the fee and the state in the summer exactly as in the spring. Permutation, which compares with the truth, says that in the summer the model would have done **better** with those three columns shuffled: they all measure "how far", and "far" stopped meaning "late". Band by band (`drift.py` step 5): orders under 100 km were late 3.52% of the time in the spring and **6.99%** in the summer, orders of 300 to 600 km 10.50% and 1.90%, while the model's push for the near band stayed −0.080 and −0.083. The columns about the promise (slack, promised_days) became more useful. A drift monitor built on SHAP alone would have seen nothing; one that scores permutation importance on fresh labeled orders sees the change, once the labels arrive.

### 11. What each view costs

Medians of 3 runs on the 20,550 validation orders ([`cost.py`](../../labs/150-which-features-matter/cost.py)), with the threads of each timing; "one prediction" is the page's model scoring all 20,550 orders on 1 thread, 45.0 ms:

| Way of asking | Page's model (43 trees of 15 leaves) | Oversized model (500 trees of 63 leaves) |
|---|---|---|
| gain and split counts (stored in the trees) | 0.0 ms | 0.1 ms |
| one prediction, 1 thread / 8 threads | 45.0 / 10.8 ms | 1,025.7 / 152.5 ms |
| SHAP (LightGBM's `pred_contrib`), 1 thread | 1,697 ms (38 predictions) | **160 s** (timed on 1,000 orders, scaled) |
| SHAP, 8 threads | 256 ms | 23.5 s |
| SHAP through `shap.TreeExplainer`, 8 threads | 491 ms | 38.2 s |
| permutation, 15 columns × 10 shuffles, 8 threads | 3.82 s | |
| drop-column, one retraining / all 15 | 0.38 s / 5.7 s (estimated) | |

More: XGBoost's SHAP (`pred_contribs`) for its 56 trees took 651 ms on 1 thread and 255 ms on 8. Interventional SHAP (shap's own code, one thread) on the numbers-only model took 916 ms for 1,000 orders against 100 background orders, about 19 s for all of them, against 22 ms for the path-dependent way on the same 1,000 orders: its time grows with the number of background orders. SHAP's time grows with the number of trees, their leaves and their depth: the oversized model predicted 23 times slower than the page's model and explained 94 times slower on one thread. `shap.TreeExplainer` adds time to LightGBM's own call (0.23 s for the page's model, 14.7 s for the oversized one: its own handling of the data and its check that the values add up). On our orders every view takes seconds; on a model of thousands of deep trees and millions of rows, SHAP is the one to budget for.

### 12. Which view to trust for which purpose

| Purpose | Trust | Why | Beware |
|---|---|---|---|
| A quick look while building | gain (say total or average) | free, stored in the model | training data only; favors many-valued columns; no sign; gave the noise 9.89% |
| **Debugging**: what does the model's score depend on, is it leaning on something wrong? | **permutation on held-out orders** | compares with the truth on orders it never saw: found `seller_late_rate` (−0.0043) and the summer's distance (−0.0114) | twins share it out; impossible orders; spread is shuffle luck only |
| **Feature selection**: do we need it? | **drop-column** (or a grouped permutation for twins), with a bootstrap range | trains without it: what a model can do without | slow; noisy; one twin always looks useless |
| **Explaining one decision to a person** | **SHAP** of that order | adds up exactly to its score; signed; in log-odds | explains the model, not the world; correlated columns share; not "what would change the decision" |
| **A causal story**: what happens if we change it? | **none of them** | every view describes what the model does with the data it saw | an **experiment** (an A/B test) or a careful argument about every confounder ('What the weights mean') |

On Priya's question: the dependence view says the model gives a tight promise a push of +0.265 and a generous one −0.366. That is how the model reads the orders it saw, where generous promises went to orders the shop expected to be slow and the summer turned the meaning of "near" around. Whether adding two days to every promise lowers the share of late orders by that much is a question for an experiment, and 'What the weights mean' already counted one case where the model's reading and the real effect differed (5.27% against 3.47%).

### Key terms

| Term | Meaning |
|---|---|
| **Feature importance** | Any number per column that says how much a model relies on it; gain, permutation, SHAP and drop-column answer different questions |
| **Gain importance** | The sum (LightGBM "gain", XGBoost "total_gain") or the average (XGBoost "gain") of the gains of all the questions about a column, counted on the training data while the trees grew |
| **Split count** | How many questions in all the trees ask about a column (LightGBM "split", XGBoost "weight") |
| **Permutation importance** | The fall of a score when one column is shuffled, averaged over several shuffles; on held-out data it shows what the model's score depends on; negative when the model does better without the column's link to the rows |
| **Grouped permutation** | Shuffling several correlated columns with the same new order of rows, so none can stand in for another |
| **SHAP value** | One column's share in moving one order's raw score away from the average, computed as a Shapley value; start value plus all SHAP values equals the raw score |
| **Shapley value** | Game theory's fair split of a prize: each player gets the average of what it adds when it joins, over every order of joining |
| **TreeSHAP** | The exact, polynomial-time algorithm for SHAP values of tree models (`shap.TreeExplainer`); path-dependent or interventional |
| **Mean absolute SHAP** | The average size of a column's SHAP values over many orders: a global importance in log-odds |
| **Dependence view** | A column's SHAP values next to its own values; a wide spread at one value shows an interaction |
| **Correlated features** | Columns that move together, so the model can take the same information from either; importance is shared or under-counted |
| **Drop-column importance** | The fall of the validation score when the model is trained again without a column |

### Common mistakes

- Printing `feature_importances_` without saying which kind: LightGBM's default is the split count, XGBoost's the average gain; on our model the category was 1st by one and 12th by the other.
- Trusting gain to find useless columns: the oversized model gave a column of random numbers 9.89% of its gain (rank 4 of 15).
- Computing permutation importance on the training orders: it repeats what gain says (noise +0.0273); compute it on orders the model never saw.
- Using SHAP to decide that a column is useful: SHAP never looks at the labels, and gave the noise 0.0913 on validation.
- Reading one twin's low importance as "this column is useless": shuffled alone each slack twin lost about half, together +0.0648; dropped alone, almost nothing.
- Deleting the most important column by permutation and expecting the model to collapse: without the customer's state the retrained model was no worse (0.7074 against 0.6992).
- Deleting columns on one block's drop-column numbers: the bootstrap range covers the orders, not the retraining; dropping almost any column "helped" by a few thousandths on the spring, even the noise. Confirm on the backtest.
- Ignoring a negative permutation importance: it is the model telling you that a column hurts on new data (`seller_late_rate`, −0.0043 in all ten shuffles).
- Building a drift monitor on SHAP sizes alone: on the summer exam they hardly moved while the distance went from +0.0084 to −0.0114 by permutation.
- Telling a customer or a manager that a column with a large SHAP value "causes" the risk: SHAP explains the model, an experiment explains the world.

### Read more

- Scott Lundberg and Su-In Lee, [*A Unified Approach to Interpreting Model Predictions*](https://arxiv.org/abs/1705.07874), NeurIPS (then NIPS) 2017: SHAP values and their properties.
- Scott M. Lundberg and others, *From local explanations to global understanding with explainable AI for trees*, Nature Machine Intelligence 2020 ([arXiv version](https://arxiv.org/abs/1905.04610)): TreeSHAP, path-dependent and interventional explanations.
- scikit-learn's user guide, [*Permutation feature importance*](https://scikit-learn.org/stable/modules/permutation_importance.html): the formula, correlated features, and impurity-based importance against permutation.
- shap's documentation, [*shap.TreeExplainer*](https://shap.readthedocs.io/en/latest/generated/shap.TreeExplainer.html): `feature_perturbation` and `model_output`.
- The libraries: LightGBM's [*Booster.feature_importance*](https://lightgbm.readthedocs.io/en/latest/pythonapi/lightgbm.Booster.html) and XGBoost's [*Python API*](https://xgboost.readthedocs.io/en/stable/python/python_api.html) (`get_score` and its importance types).
- Leo Breiman, *Random Forests*, Machine Learning 45, 2001: the first permutation importance, for forests.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. The scripts read the shop's database (the PostgreSQL container `orbit-postgres` must be running); nothing is written to it. No graphics card is needed.

This is a **Lab** iteration: you run experiments and read what they say. The scripts are in [`labs/150-which-features-matter/`](../../labs/150-which-features-matter/) (the folder of this page's experiments); each one explains itself at its top. [`shared.py`](../../labs/150-which-features-matter/shared.py) holds what they share: it loads the orders with the richer inputs by **importing** `richer_inputs.py` and the training function `train_model()` from the lab of 'XGBoost, LightGBM and CatBoost' (so both pages use one code), adds the noise column, trains the page's model, and wraps scikit-learn's `permutation_importance()`. Two **environment variables** (settings handed to a program when it starts) come first in every command: `OPENBLAS_NUM_THREADS=1` keeps NumPy on one thread, and `OMP_NUM_THREADS=8` lets LightGBM and XGBoost use the 8 threads they are given (not 1: that silently holds XGBoost on one thread). **SHAP** (a fair share of one order's score per column) comes from the library `shap` 0.54.1.

### 1. Three views of one model (3 min)

[`three_views.py`](../../labs/150-which-features-matter/three_views.py) trains the model and prints the four views, three single orders, two dependence tables, the ranks, and a closer look at the seller's history, in about half a minute:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/150-which-features-matter/three_views.py
```

What it printed on our server (shortened; the full output is in [`results.md`](../../labs/150-which-features-matter/results.md)):

```
   LightGBM, 15 columns (14 inputs + noise), 43 trees chosen by early stopping, 8 threads
   AUC on the training orders 0.7455, on validation 0.6992
3. View 2: permutation importance, the fall of the AUC when one column is shuffled (10 shuffles)
   column            valid_mean  valid_spread  train_mean  train_spread
   seller_late_rate     -0.0043       +0.0016     +0.0353       +0.0008
   customer_state       +0.1232       +0.0037     +0.1417       +0.0044
4. View 3: SHAP values (TreeExplainer, tree_path_dependent) on validation
   start value -2.8009 (= 5.73%); largest gap between start + sum of SHAP values and the raw score, over 20,550 orders: 3.6e-15
```

What to look at: the split count against the gain (the category); XGBoost's average gain against its total; the training against the validation column of the permutation table; the ten shuffles of `seller_late_rate`, all negative; the gap of 3.6e-15; the riskiest order's six pushes; the slack's dependence table; `same_state` at 0 in the trees and first in the logistic weights; step 7's months.

### 2. Noise and twins (3 min)

[`twins_and_noise.py`](../../labs/150-which-features-matter/twins_and_noise.py) takes about four minutes (most of it the permutation of the oversized model on the 57,317 training orders). Start it, then read the top of the file while it runs:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/150-which-features-matter/twins_and_noise.py
```

It prints the noise column in two models, the made-up twin of the slack, the natural twins shuffled alone and together, and the drop-column table with its bootstrap ranges. Read `grouped_permutation()` in `shared.py`: one new order of rows (`rng.permutation`) is shared by every column of the group, and `set_axis` puts the shuffled values back on the original rows while keeping a category a category, as LightGBM expects.

What to look at: the noise's 9.89% of the oversized model's gain against +0.0014 by permutation on validation and 0.0913 by SHAP; the twins' halves; "without slack (the twin stays)" against "without both"; the customer's state in the drop-column table.

### 3. The summer, honestly (2 min)

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/150-which-features-matter/drift.py
```

[`drift.py`](../../labs/150-which-features-matter/drift.py) (about half a minute) scores the exam months to explain a known result, as its top says. What it printed (shortened):

```
2. AUC of the same model on both periods (the exam only to explain, see the top)
   validation 0.6992, exam 0.5653
   column              valid  valid_spread     exam  exam_spread  rank_valid  rank_exam
   distance_km       +0.0084       +0.0011  -0.0114      +0.0009           3         14
   slack             +0.0579       +0.0020  +0.0802      +0.0054           2          1
   freight           +0.0070       +0.0013  -0.0140      +0.0014           5         15
   customer_state    +0.1232       +0.0037  -0.0114      +0.0058           1         13
```

What to look at: the ranks that collapse (distance, fee, state: all "how far") against the mean SHAP sizes that do not move; the distance bands, where the real share late turns around while the model's push stays.

### 4. The cost (2 min)

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/150-which-features-matter/cost.py
```

[`cost.py`](../../labs/150-which-features-matter/cost.py) (about a minute and a half) times every view with 1 and 8 threads, medians of 3 runs. What to look at: SHAP against one prediction for the small and the oversized model; what 8 threads buy; the interventional way against the path-dependent way; shap's message when it is asked for interventional values of a model with category splits (in the comments of the script).

### What you built

- A lab that asks one model which columns matter in four ways and puts the ranks side by side, with three single orders explained and dependence views as text: [`three_views.py`](../../labs/150-which-features-matter/three_views.py), on top of [`shared.py`](../../labs/150-which-features-matter/shared.py), which reuses the inputs and the training function of 'XGBoost, LightGBM and CatBoost'
- Measured behavior of every view with a known zero (a noise column) and with twins, plus drop-column importance with bootstrap ranges: [`twins_and_noise.py`](../../labs/150-which-features-matter/twins_and_noise.py)
- A drift view of the summer that tells what SHAP cannot: [`drift.py`](../../labs/150-which-features-matter/drift.py); the cost of each view: [`cost.py`](../../labs/150-which-features-matter/cost.py); every number in [`results.md`](../../labs/150-which-features-matter/results.md)
- A finding for the team: `seller_late_rate`, high by gain and SHAP, makes the model worse on the spring months, because it carries a piece of "when"
- An answer for Leo: "The model relies most on the customer's state, the tightness of the promise and the seller's history; it does not need the state (a model without it is as good), and the seller's history hurts it on new months. For one customer, SHAP gives an honest sentence about what the model did: 'flagged mostly because the parcel goes to Rio, the promise is tight for the distance, and the seller has had late orders'. It must not say that a longer promise would have avoided the delay: that is a question for an experiment."

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: **gain importance** adds up how much the training loss fell at the questions about a column; **permutation importance** is the fall of the AUC (the chance that a random late order scores above a random on-time one) when one column is shuffled; a **SHAP value** is one column's share in moving one order's raw score (the log-odds) away from the average; **validation** is March to May 2018, orders the model never learned from.

**1.** LightGBM asked 152 questions about the product category and 83 about the customer's state, yet the state's total gain was 11,952.3 and the category's 3,289.5. What does this show?

- A. LightGBM counted the questions wrongly
- B. The category is the most important column
- C. The gain is the number of questions times a constant
- D. A count says how often a column is asked about, not how much the answers help: the category's many questions each sorted a few orders, the state's fewer questions lowered the loss much more

**Your answer:**

**2.** The validation AUC is 0.6992; ten shuffles of the slack gave AUCs averaging 0.6413. What is the slack's permutation importance?

- A. 0.0579
- B. 0.6413
- C. 0.6992
- D. 1.3405

**Your answer:**

**3.** In the oversized model (training AUC 0.9944), the noise column had 9.89% of the gain (4th of 15), a permutation importance of +0.0273 on the training orders and +0.0014 on validation. Which view tells the truth about the noise, and why?

- A. Gain, because it uses every training order
- B. Permutation on validation, because it compares the predictions with the truth on orders the model never learned from, where a pattern learned by heart does not help
- C. Permutation on training, because it has more orders
- D. None: noise cannot be measured

**Your answer:**

**4.** For the riskiest validation order, the start value is −2.801 and its SHAP values add up to +2.216. What is guaranteed about these numbers?

- A. −2.801 + 2.216 = −0.585 is exactly the model's raw score for that order (the check gave a largest gap of 3.6 × 10⁻¹⁵ over 20,550 orders), so its chance is sigmoid(−0.585) = 35.8%
- B. The order was late because of those columns
- C. 2.216 is the order's chance of being late
- D. The SHAP values are the same for every order

**Your answer:**

**5.** With a near copy of the slack in the model (Spearman 0.9973), each twin shuffled alone lost 0.0285 and 0.0239 of AUC, and the two shuffled together 0.0648. What happened?

- A. The twin made the slack useless
- B. The shuffles were unlucky
- C. When one twin is shuffled, the trees that ask about the other still work, so each looks half as important; only shuffling both together (a grouped permutation) shows what the pair's information is worth
- D. Permutation importance adds up exactly over columns

**Your answer:**

**6.** The customer's state had the largest permutation importance (+0.1232), and a model trained again without it scored 0.7074 against 0.6992. How can both be true?

- A. The permutation was computed on the training orders
- B. The retrained model cheated
- C. One of the two numbers is a bug
- D. Permutation measured how much this model trusts the state (shuffling it also makes impossible orders, an SP state with a far distance); drop-column measured how much information only the state holds, and the seller's state, `same_state` and the distance carry the same geography

**Your answer:**

**7.** `seller_late_rate` was 2nd by gain and by mean |SHAP|, and its permutation importance on validation was −0.0043 (negative in all ten shuffles). What does that say?

- A. Permutation importance cannot be negative; it is a bug
- B. The column is the second most useful one
- C. The column is pure noise
- D. The model leans hard on it, and on the spring months it would do better without the column's link to the orders: the rate carries a piece of "when" (it rose with the shop's own late share), and "when" turned around; gain and SHAP cannot see this because they never compare with the truth on new orders

**Your answer:**

**8.** Why did SHAP give the noise column of the oversized model 0.0913 on validation, almost as much as on training (0.0954)?

- A. Because the validation orders were noisier
- B. Because SHAP was computed the interventional way
- C. Because SHAP explains the model's output and never looks at the labels: the model really uses the noise on every order, so SHAP reports it, right or wrong
- D. Because the noise column correlates with the slack

**Your answer:**

**9.** On the exam, the same model's permutation importance of `distance_km` went from +0.0084 (validation) to −0.0114, while its mean SHAP size stayed 0.0342 and 0.0358. What is the reading?

- A. The model uses the distance as before, but the distance's meaning changed: near orders became the late ones in the summer, so the old use now hurts; only the view that compares with the truth sees it
- B. The model stopped using the distance in the summer
- C. The distance column was broken on the exam
- D. SHAP and permutation always agree, so this is noise

**Your answer:**

**10.** Priya asks: "The slack's SHAP values say a generous promise pushes the risk down by 0.366. If we add two days to every promise, will lateness fall that much?" What is the honest answer?

- A. Yes, SHAP values are causal effects
- B. No view of this page can answer it: each describes what the model does with the orders it saw, where generous promises went to orders the shop expected to be slow; the effect of changing promises needs an experiment
- C. Yes, if the permutation importance agrees
- D. No, because the slack is not important

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Feature importance:** a number per input column that says how much a model relies on it.
- **Gain importance:** the total (or average) loss reduction of a tree model's splits on a feature, counted on the training data.
- **Permutation importance:** the drop in a score when one feature's values are shuffled, on held-out data.
- **SHAP value:** a feature's additive share of one prediction, a Shapley value; for trees computed exactly by TreeSHAP.

### Machine learning engineering

**1. Compare gain, permutation and SHAP feature importance.**

*What each measures, on which data, its biases, its cost, what it does with correlated and useless features, which to use for what, and what none of them can say.*

**2. What are SHAP values, and how does TreeSHAP compute them?**

*Shapley value, additivity, base value, path-dependent against interventional, cost, a check you can run.*

**3. How do correlated features affect feature importance?**

*Gain and SHAP split credit, permutation under-counts both and creates impossible rows, drop-column sees nothing; grouped permutation, clustering features.*

**4. A model's most important feature by SHAP is X. Can you tell the business that X causes the outcome?**

*Model explanation against causal effect, confounding, experiments; what you can say to a customer.*

**5. How would you use feature importance to select features, or to find leakage or drift?**

*Drop-column or permutation on held-out time-split data with bootstrap ranges, groups of twins, a noise column as a floor; a too-good feature as a leak; permutation on fresh labeled data against SHAP for drift.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers one:

| Question | In our words | Where the answer is |
|---|---|---|
| ML 138 | Feature importance: compare gain, permutation and SHAP. | Theory parts 3 to 5 (each view), parts 7 and 8 (noise, twins, drop-column), part 12 (which to trust for what), and the model answer of interview question 1 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 150 | [Which features matter](phase-13-trees-and-boosting/150-which-features-matter.md) | Lab | 7/10 | 9/10 | 2027-07-15 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from the practice (put the next free number in the first column):

```
| N | 150 · Which features matter | Gain, permutation, SHAP (TreeExplainer) and logistic weights for the richer-input LightGBM + a noise column; twins, drop-column, summer drift | noise: 9.89% of gain in an oversized model vs +0.0014 permutation on validation, SHAP 0.0913; SHAP sums to the raw score within 3.6e-15; seller_late_rate 2nd by gain/SHAP, -0.0043 by permutation (model 0.6992 -> 0.7059 without it); distance permutation +0.0084 validation vs -0.0114 exam | SHAP 20,550 orders: 1.70 s (1 thread) / 0.26 s (8) for 43 trees, 160 s / 23.5 s for 500 trees of 63 leaves; permutation 15 columns x 10 shuffles 3.8 s | `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/150-which-features-matter/three_views.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 150: Which features matter"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'XGBoost, LightGBM and CatBoost', theory part 2: "the **cover** is H: 0.5 on the left, 1.0 on the right, 1.5 at the root", the sum of the hessians of the orders in the node. XGBoost's `"cover"` importance on this page is the average of that number over the questions about a column.
*Why not the others:* A: with every h = 0.25, six orders give 1.5, not 6. B: the gain is printed separately (`gain=1.16666663`). C: the share late is not a cover.

**2. C.** Taught in 'XGBoost, LightGBM and CatBoost', theory part 9: "A month names a period: a tree learns 'November is late', true in November 2017 (the month of Black Friday) and not a rule for the next year." This page found the same trap hidden inside the seller's history (theory part 9).
*Why not the others:* A: trees read the month as a number without trouble. B: every order has a purchase date. D: the month is known at the purchase; it does not contain the answer.

**3. D.** Taught in 'XGBoost, LightGBM and CatBoost', theory part 10: "A tree is a step function: beyond the last threshold it saw, its prediction stays flat, while the logistic regression's line keeps leaning." This page's dependence view of the slack shows the flat end: the same push, about +0.25, for every slack below 9 days.
*Why not the others:* A: trees read numbers of every kind. B: the line's weight on the promise carried the summer. C: the short promises are real values.

**4. B.** Taught in 'XGBoost, LightGBM and CatBoost', theory part 5: for more than `max_cat_to_onehot=4` values LightGBM "sorts the values by sum_gradient ÷ sum_hessian ... and finds the best cut of that sorted list into two groups". One such question can sort the orders of many states at once, which is part of why the customer's state collected 42.7% of the gain here.
*Why not the others:* A: that is one-hot, used for at most 4 values. C: that is the naive target statistic, which leaks. D: LightGBM reads pandas' category type directly.

**5. A.** Taught in 'Gradient boosting for any loss': the raw score is the log-odds, and the sigmoid turns it into a chance; 1 ÷ (1 + e^2.0) = 1 ÷ 8.39 ≈ 0.119. This page's SHAP values are in the same unit: the start value −2.8009 is 5.73%.
*Why not the others:* B: 20% would be a raw score of about −1.39. C: a chance is never negative. D: 50% is a raw score of 0.

**6. A.** Taught in 'Grow the tree, then stop it', theory part 2: "two neighbors whose labels differ by chance ... That is the tree learning the training orders by heart." This page's oversized model did the same at scale with a column of random numbers: 3,839 questions and 9.89% of its gain.
*Why not the others:* B: one late and one on-time order are no rule. C: predicting every training order right is the alarm, not the goal. D: no value was missing there.

**7. D.** Taught in 'What the weights mean', theory part 7: "Alone, each input hides part of the other. The distance alone looks half as harmful ... because far orders come with the longer promises that protect them." This page sees the same sharing in the importance of correlated columns.
*Why not the others:* A: both models used the same orders. B: the penalty moved the weights only in the fourth decimal. C: the distance was in km in both.

**8. B.** Taught in 'Leakage: when the answer hides in the data', theory part 7: "most likely because the data was merged from several sources, some of which had chosen their patients knowing their condition, and each source got consecutive IDs." A column that is too important is the first thing to audit; importance on held-out data is one way to find it.
*Why not the others:* A: no age was involved. C: the ID was not computed from the diagnosis. D: it was not luck; it was where the patient came from.

**9. B.** Taught in 'One feature, two codes: training-serving skew', theory part 6: one source of truth for every input, `features.py`, read by training, the service and the consistency check. `richer_inputs.py` says the same at its top, and this page leaves the lab copy a lab copy.
*Why not the others:* A: a second code in the service is exactly the skew that page measured. C: the product must not import a lab. D: a table does not compute an input for a new order the same way as training.

**10. C.** Taught in 'Is the difference real?', theory part 4: the bootstrap "assumes that our cases are like a random sample of the questions that matter ... the range says how much luck there is in these kinds of cases". On this page the spring and the summer are different worlds: no range computed on the spring could have warned of the summer.
*Why not the others:* A: that is exactly what it measures. B: a paired range does tell that. D: those percentiles are the range itself.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** Theory part 3: split count and gain answer different questions; the category's 152 questions sort few orders each (it ranks 1st by count, 4th by gain, 12th by XGBoost's average gain), while the state's 83 questions carry 42.7% of the total gain.
*Why not the others:* A: both numbers come from the same trees. B: by permutation on validation the category is 6th. C: the gain of each question differs.

**2. A.** Theory part 4: importance = s − the average of the shuffled scores = 0.6992 − 0.6413 = 0.0579.
*Why not the others:* B: 0.6413 is the score after shuffling, not the fall. C: 0.6992 is the score before. D: 1.3405 is the sum, which means nothing.

**3. B.** Theory part 7: a pattern learned by heart helps only on the orders it was learned from; on validation shuffling the noise cost +0.0014, about one spread from 0.
*Why not the others:* A: gain is counted on the training orders, where the noise did help the model fit. C: the training orders are the ones the model memorized. D: the noise was measured: by the right view it is near 0.

**4. A.** Theory part 5: the additivity of SHAP values; the lab checked it on every validation order.
*Why not the others:* B: SHAP explains the model's score, not why the parcel was late. C: the SHAP values are in log-odds; the chance is the sigmoid of the sum. D: each order gets its own values.

**5. C.** Theory part 7: twins share the trees' questions; scikit-learn's guide says permutation then gives "a lower reported importance value for both features".
*Why not the others:* A: the pair together was worth more than the slack alone. B: the spreads were small (0.0020 for the slack alone). D: 0.0285 + 0.0239 = 0.0524 is less than 0.0648.

**6. D.** Theory parts 4 and 8: permutation asks "how much does this model's score depend on the column?", drop-column "how much worse can a model be without it?".
*Why not the others:* A: both numbers are on validation. B: the retrained model used only the other columns. C: both are true; they answer different questions.

**7. D.** Theory part 9: ranked alone, the column's AUC was 0.5810 on training and 0.4783 on validation; its average rose from 0.0285 to 0.0790 with the shop's own late share; a model without it scored 0.7059 against 0.6992.
*Why not the others:* A: a negative value is allowed and meaningful. B: on validation it ranks last. C: noise would give about 0, not a fall in all ten shuffles.

**8. C.** Theory parts 5 and 7: SHAP shares out the model's output; it is right that the model uses the noise and silent about whether that use helps.
*Why not the others:* A: the noise was drawn the same way for every order. B: the page used the path-dependent way. D: the noise correlates with nothing.

**9. A.** Theory part 10: the model's use of the distance is the same in both periods (SHAP sizes 0.0342 and 0.0358), but near orders went from 3.52% late in the spring to 6.99% in the summer, while the model's push for them stayed −0.080 and −0.083.
*Why not the others:* B: the SHAP sizes show it still uses it. C: the distances are computed the same way. D: they answer different questions and need not agree.

**10. B.** Theory part 12: none of the views is causal; 'What the weights mean' counted a case where the model's reading (5.27%) and the real effect of a week longer promise (3.47%) differed.
*Why not the others:* A: SHAP values describe the model, not the effect of an action. C: permutation is not causal either. D: the slack is one of the most important columns; importance is still not a cause.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#answers-interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Compare gain, permutation and SHAP feature importance.

- **Gain (impurity / split-gain) importance:** sum (LightGBM `gain`, XGBoost `total_gain`) or average (XGBoost default `gain`) of the loss reduction of all splits on a feature; split count is a different thing (`split`, `weight`). Free (stored in the model), **computed on training data**, unsigned, **biased toward high-cardinality features** and toward features used to overfit. Ours: a pure-noise column got 9.89% of the gain (rank 4/15) in an oversized model.
- **Permutation importance:** score drop when one feature is shuffled, averaged over repeats (`sklearn.inspection.permutation_importance`); model-agnostic, uses labels, **compute it on held-out data** (on training it repeats gain: noise +0.0273 on train, +0.0014 on validation). Measures **model reliance**, not intrinsic value. Weaknesses: **correlated features** (each twin under-counted, extrapolation to impossible rows: our customer_state +0.1232 while a model without it was no worse), shuffle noise (report the spread), cost = features × repeats predictions (3.8 s here). Negative values flag features that hurt on new data (our seller history, −0.0043).
- **SHAP:** Shapley-value attribution per prediction; **additive** (base + Σφ = raw output; we checked to 3.6e-15), signed, consistent; global importance = **mean |SHAP|**; TreeSHAP exact in polynomial time; path-dependent vs **interventional** (background data, causal-style conditioning). **Does not use labels**: explains the model, cannot tell useful from harmful (noise kept 0.0913 on validation); correlated features share credit; cost grows with trees × leaves × depth (1.7 s for 43 trees, 160 s for 500 deep trees on one thread for 20,550 rows).
- **Use:** quick look → gain (say which kind); debugging / what the score depends on → permutation on a time-split holdout; feature selection → drop-column or grouped permutation with bootstrap ranges and a noise floor; explaining one decision → SHAP; causal claims → none, run an experiment.

#### 2. What are SHAP values, and how does TreeSHAP compute them?

- **Shapley value:** φ_j = Σ_{S ⊆ F∖{j}} |S|!(M−|S|−1)!/M! · [f(S∪{j}) − f(S)], the average marginal contribution of j over all orderings. Properties: **local accuracy** (sum to f(x) − E[f]), missingness, consistency.
- **f(S):** the expected model output when only S is known. **Path-dependent**: follow both branches at splits on unknown features, weighted by training cover (no background data). **Interventional**: average over a background set (100 to 1,000 rows), breaking dependence between features; time grows with the background (ours: 0.92 s for 1,000 rows × 100 background vs 22 ms path-dependent).
- **TreeSHAP** (Lundberg et al., Nature MI 2020): exact, polynomial time instead of 2^M subsets; in LightGBM/XGBoost/CatBoost native (`pred_contrib`, `pred_contribs`, `ShapValues`), which `shap.TreeExplainer` calls.
- **Checks:** base_value + values.sum(1) == raw margin (log-odds for classifiers); mind the output space (`model_output="raw"` vs probability, which needs interventional). shap 0.54.1 does not support interventional with categorical splits.
- **Uses:** per-prediction reasons (reason codes), global mean |SHAP|, dependence plots for shape and interactions.

#### 3. How do correlated features affect feature importance?

- **Gain and SHAP split credit** among correlated features, often arbitrarily (which twin the trees picked); each looks about half as important (our slack twin: 7.0% + 6.4% of gain, SHAP 0.119 + 0.109).
- **Permutation under-counts both** (the model falls back on the other twin: 0.0285 and 0.0239 alone vs 0.0648 together) and can **over-count** when shuffling creates impossible combinations the model extrapolates on.
- **Drop-column** of one twin shows ~0 (the other carries it).
- **Remedies:** group features (grouped permutation, clustering by Spearman correlation and keeping one per cluster), conditional permutation, interventional vs path-dependent SHAP chosen on purpose, report groups, and do feature selection with retraining on held-out data.
- A feature with zero importance may still be informative (our `same_state`: 0 in the trees, the logistic regression's largest weight).

#### 4. A model's most important feature by SHAP is X. Can you tell the business that X causes the outcome?

- **No.** SHAP (and gain, permutation) describe how the model maps inputs to outputs on the observed data. Correlation with confounders, selection (the shop gives longer promises to orders it expects to be slow) and drift (our distance flipped meaning in the summer) make "important" ≠ "causal".
- What you can say: "the model scored this order high mainly because of X, Y, Z" (a faithful explanation of the model), useful for transparency, appeals and debugging.
- For "what happens if we change X": a randomized experiment (A/B test), or causal inference with explicit assumptions about confounders. Our earlier measurement: the model's reading of a week longer promise said 5.27% late, the real count 3.47%.
- For customers: reasons must be accurate about the model, not over-claim, and avoid sensitive attributes (fairness, regulation).

#### 5. How would you use feature importance to select features, or to find leakage or drift?

- **Selection:** add a **random noise feature** as a floor; compute **permutation** importance (or **drop-column** by retraining) on a **time-based holdout**; treat correlated features as groups; require improvements beyond a **paired bootstrap** range; confirm on a rolling backtest, not on the test set. Ours: dropping almost any single column moved the spring AUC by a few thousandths with a range that excluded 0 (even the noise column), because the range covers the luck of the rows, not of retraining; only the slack (+0.0115) and the fee (+0.0029) were clearly needed.
- **Leakage:** a single feature with suspiciously large importance (or a huge train/holdout gap in its importance) is a leak candidate: check when it becomes known.
- **Drift:** recompute permutation importance on fresh labeled data; a feature whose importance turns negative has changed meaning (ours: distance +0.0084 → −0.0114, fee +0.0070 → −0.0140, state +0.1232 → −0.0114 on the summer exam), while SHAP sizes, which use no labels, stayed flat. Monitor input distributions (no labels needed) and permutation/performance by feature once labels arrive.

---

<!-- nav:start -->
**Previous:** [149 · Tuning without fooling yourself](149-tuning-without-fooling-yourself.md) · **Next:** [151 · A model that must explain itself](151-a-model-that-must-explain-itself.md) · [Phase 13: Trees, forests and boosting](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 13 iterations)
<!-- nav:end -->
