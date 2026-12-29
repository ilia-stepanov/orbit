# 154 · Review: trees and boosting

`ML` · `Review` · [Phase 13: Trees, forests and boosting](README.md) · 30 minutes

**Goal:** check what stayed from the whole phase, with two quizzes that cover all thirteen pages; sit a **rapid round** of twelve short questions on trees, forests and boosting in seven minutes, out loud, including the one that looks ahead: boosted trees or a neural network for a table of data?; measure on our own orders how the size of the data changes the winner (with 1,000 training orders the logistic regression wins, AUC 0.6507 against 0.5857; with all 57,317 LightGBM wins, 0.6894 against 0.6604); then answer the deep-dive question "Why did you choose this model, and which alternatives did you try?" from one **ablation table**: thirteen rows, one change each, from the logistic regression through a tree, a forest, boosting, LightGBM, monotone constraints, richer inputs, tuning and a stack, each with what it brought on the spring months, on the backtest and on the summer exam, and the decision. You leave with the table of the phase, a template for your own projects in `interview/`, and an honest two-minute answer for the case where the stronger offline model lost.

**You will learn:** how the thirteen pages are one chain, from one question to a challenger in the shadow; the short answer to "boosted trees or a neural network for a table?" and the three reasons a 2022 benchmark of 45 datasets gave for it, with the limits of that benchmark and what newer tabular foundation models claim; what **small and large data** mean for choosing a model, read from a **learning curve** measured for this page; what **model selection** and a **baseline comparison** are, and the traps in each; what an **ablation table** is, the seven rules that keep one honest, and how to read the phase's own table; how to say "the stronger offline model lost, and here is why we kept the old one" without sounding defensive; and the answers to the three bank questions of this page.

**Words you need first:**

- **Decision tree, leaf, split:** a model that predicts by a chain of yes/no questions on the inputs ("is the distance at most 263.6 km?"); each question is a **split**, and each **leaf** at the bottom predicts from the training rows that ended there ('A decision tree: the best question').
- **Random forest, gradient boosting:** a **random forest** averages many trees, each grown on a random sample of the rows with random columns at every question ('A forest of random trees'); **gradient boosting** adds small trees one after another, each fit to what the trees before it still get wrong ('Boosting on stumps', 'Gradient boosting for any loss').
- **XGBoost, LightGBM, CatBoost:** three fast libraries for gradient boosting ('XGBoost, LightGBM and CatBoost').
- **The late-delivery orders:** 96,470 delivered orders with a label `late` (1 = arrived after the promised day) and three inputs, `distance_km`, `weight_kg` and `promised_days`. The course's model is a **logistic regression** (a weighted sum of the inputs turned into a chance). The **spring months** (or validation months) are March to May 2018, scored by models trained on the 57,317 orders bought before March; the **exam** is June to August 2018 (18,603 orders, 3.61% late), trained on the 77,867 orders before it and opened once per decision.
- **Rolling backtest, fold:** four **folds**; each trains on every order bought before a block of three months and tests on the block (June 2017 to May 2018); the phase chose on the backtest, never on the exam ('XGBoost, LightGBM and CatBoost').
- **AUC, Leo's list, fair count:** **AUC** is the chance that a random late order gets a higher score than a random on-time order (0.5 is a coin, 1 is perfect); **Leo's list** is the riskiest 5% of the orders, whom Leo's support team calls, and "caught" is how many of them were late; the **fair count** shares tied scores out evenly ('Grow the tree, then stop it').
- **Paired bootstrap range:** draw the same exam orders again with replacement 1,000 times, score both models on each draw, keep the middle 95% of the differences; if the whole range lies below 0, the new model is worse, not by luck ('Is the difference real?').
- **Champion, challenger, shadow:** the **champion** is the model version in use; a **challenger** is measured against it the same way; in the **shadow** it answers every live request too, but only into a log ('A stronger model takes over').
- **Mock round, rapid round:** a **mock round** is a practice interview against the clock; a **rapid round** is short questions fired one after another ('Review: measuring models'). Your notes go into `interview/mocks/`.

> **From Noor, chief executive:** The board asked me why the team spent a whole season on boosted trees and then kept the old model. I need the answer in two minutes, the way you would give it to an interviewer: what did we try, what did each step bring, and why does the old one stay. Kenji also wants to use your rapid round on trees with the candidates for his team next month, including the question he says every candidate gets wrong: would a neural network not do better on our tables?

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered. This page takes about 35 minutes instead of 30: the rapid round and the spoken answer teach something only at the pace of a real interview.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 review questions about the whole phase, then check them | 5 min |
| [Theory](#theory) | The phase in one table, the rapid round, trees or a neural network, small and large data, model selection, the ablation table, the spoken answer | 5 min |
| [Practice](#practice) | The rapid round out loud; build the ablation table; say the deep-dive answer with a timer | 14 min |
| [Quiz after](#quiz-after) | Answer 10 harder questions about the whole phase and this page, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer "why this model, and which alternatives?" out loud, then compare | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

This is the review that ends the phase, so both quizzes cover all of it. These ten questions come back to ten pages of the phase, one question per page (the other three, 'Tuning without fooling yourself', 'A model that must explain itself' and 'Drill: ancestors and trees as text', return in the quiz after), and none of them repeats a question those pages asked. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 154` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page. Each question says in which iteration it was taught.

A few words used below: **Gini impurity** and **entropy** are two numbers for how mixed a group of orders is (0 when all are alike); the **gain** of a question is how much less mixed the two sides are than the group; a **stump** is a tree with one question; **boosting** adds trees one after another; a **pseudo-residual** is what the next boosted tree is fit to; **AUC** is the chance that a random late order scores above a random on-time one.

**1.** *(review: 'A decision tree: the best question')* Eight made-up orders, sorted by one input, have the labels 0 0 0 0 1 0 0 1 (1 = late). Gini prefers the question "≤ 7.5?" (sides of 6 on-time + 1 late, and 1 late); entropy prefers "≤ 4.5?" (4 on time, and 2 + 2). Why do the two measures disagree?

- A. Entropy cannot score a side with a single order, so it skips "≤ 7.5?"
- B. Gini always prefers the question nearest the middle of the sorted column
- C. Entropy's logarithm punishes a mixed group such as (6, 1) harder than Gini's square does, so entropy pays more for the pure group of four; on near-ties like this the two break the tie differently, while a question that clearly wins is found by both
- D. One of the two has a bug: on the same data they must always choose the same question

**Your answer:**

**2.** *(review: 'Grow the tree, then stop it')* Late orders are late when exactly one of "far" and "heavy" is true. Neither input alone says anything. Why can the brake `min_impurity_decrease` (stop when the best question's weighted gain is too small) miss this pattern, while growing the full tree and pruning it afterwards does not?

- A. The brake only works on regression trees
- B. Pruning looks at the validation months while it grows, and the brake does not
- C. The brake removes the inputs "far" and "heavy" before the tree starts
- D. A brake decides at one node by that node's best question alone: the first question on either input gains nothing, so the node stops, and the good question one level down is never seen; a full tree grows past the useless first question, and pruning then judges the whole branch

**Your answer:**

**3.** *(review: 'Drill: trees level by level')* In a coding round you must find the leaf nearest to the root of a binary tree that may be very wide. Which walk, and what does it cost in memory?

- A. Depth-first, because it always reaches a leaf first, with O(1) memory
- B. Breadth-first with a queue: it meets the nodes nearest the root first, so the first leaf it takes out of the queue is the answer and it can stop there; its memory is O(w), the widest level (524,288 nodes waiting at once on the lab's full tree of 1,048,575 nodes), against O(h) for depth-first (20 there)
- C. Inorder, because it visits the leaves in sorted order
- D. Breadth-first with a stack, so that memory stays O(h)

**Your answer:**

**4.** *(review: 'A forest of random trees')* A regression forest for the days from purchase to arrival reached a validation RMSE (the typical size of an error, in days) of 8.382 and an out-of-bag R² of 0.1897. What does R² = 0.1897 say?

- A. 18.97% of the orders were predicted to the exact day
- B. The forest is wrong by 0.1897 days on average
- C. The forest is worse than always predicting the mean, because R² is below 0.5
- D. R² = 1 − (sum of squared errors) ÷ (sum of squared distances from the mean): the forest removes about 19% of the squared error that "always predict the mean" makes; three inputs leave most of the days unexplained, and averaging trees cannot invent the missing information

**Your answer:**

**5.** *(review: 'Boosting on stumps')* That page boosted the 0/1 late label with the squared error and called it "only a step". For a late order scored 0.1, the squared error is (1 − 0.1)² = 0.81. What is the problem with that number?

- A. It is too large: the squared error punishes confident mistakes too hard
- B. The squared error is at most 1 per row, so a confident mistake costs little; the log loss gives −ln 0.1 = 2.303 and grows without limit as the score goes to 0, which is why 'Gradient boosting for any loss' switched to it for chances
- C. 0.81 is the AUC of that order
- D. Nothing: the squared error and the log loss always rank models the same way

**Your answer:**

**6.** *(review: 'Gradient boosting for any loss')* Boosting with the absolute error |y − F| instead of the squared error. What does each new tree fit, and what goes into a leaf?

- A. Each tree fits only the sign of the residual (−1 where the prediction is too high, +1 where too low), so a parcel 3 days late and one 100 days late send the same signal; a leaf takes the median of its residuals, and the start is the median of y
- B. Each tree fits the squared residuals, and a leaf takes their mean
- C. Each tree fits the residuals as with the squared error; only the learning rate changes
- D. Each tree fits the log-odds, and a leaf takes one Newton step

**Your answer:**

**7.** *(review: 'XGBoost, LightGBM and CatBoost')* An order arrives with no distance (a missing value). What do the three libraries do with it by default?

- A. All three refuse to train until the gaps are filled with the median
- B. All three drop the order from training and give it a chance of 0.5
- C. XGBoost and LightGBM learn, at every question, a default direction for missing values (the side where the gain is larger); CatBoost by default treats a missing value as smaller than every value (`nan_mode="Min"`)
- D. XGBoost and LightGBM treat it as 0; CatBoost learns a direction

**Your answer:**

**8.** *(review: 'A stronger model takes over')* In the behavior tests, one gram more moved one order's chance of late by 0.026 under the LightGBM candidate, and five more promised days made 5.4% of the orders *more* likely late. The logistic regression passed both tests for every order. Why?

- A. A tree is a step function: an order whose weight sits right on a threshold jumps to another leaf for one gram, and steps learned from noise go up and down, so "more days" can cross into a riskier leaf; the logistic regression has one weight per input and one direction over the whole range, so it passes by construction
- B. The LightGBM candidate was trained on different inputs from the champion
- C. The tests were run on the training orders, where trees always fail
- D. LightGBM rounds weights to whole kilograms, so one gram is a whole step

**Your answer:**

**9.** *(review: 'Which features matter')* Priya asks: "Does the model need the column `n_items` at all, or can we stop collecting it?" By that page's table of which view to trust for which purpose, what do you measure?

- A. The gain of `n_items`, because it is free and stored in the model
- B. The SHAP value of `n_items` for the riskiest order
- C. Drop-column importance: train again without the column and compare on held-out orders with a bootstrap range (or a grouped permutation if it has a twin); that answers "what can a model do without it"
- D. The permutation importance on the training orders, because those are the rows the model knows

**Your answer:**

**10.** *(review: 'Stacking and blending')* By that page, when does stacking pay?

- A. Always: a meta-model can learn to ignore any bad base model
- B. When the base models are good and different (small correlation ρ), and the relation between inputs and label stays the same from the rows the meta-model learned from to the rows it scores; it does not pay when the world changes, because the meta-model trusts whoever was right before
- C. Only when the base models are copies of each other, so their mistakes add up
- D. Only with scikit-learn's default `StackingClassifier` split

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Part 1 puts the whole phase into one table. Part 2 is the rapid round and how to answer it. Part 3 answers the question that looks ahead: boosted trees or a neural network for a table? Part 4 measures what the size of the data does to that choice. Parts 5 and 6 are model selection, the baseline and the ablation table of the phase. Part 7 is how to say it all in two minutes. Every word is explained the first time it appears.

### 1. The phase in one table

Thirteen pages, one question: are trees better than the course's straight line for Orbit's late orders, and how would you know? What each page taught, with the numbers that prove it, all measured on this server and quoted from the pages:

| Iteration | The idea in one line | Numbers we measured |
|---|---|---|
| 'A decision tree: the best question' | Try every question on every column, keep the one with the largest gain in Gini or entropy; sort once and count while walking | best first question distance ≤ 263.634 km (near 4.25% late, far 8.80%); the sorted walk 24.3 ms against 550 s for trying every threshold; on the summer exam the question turns around (near 5.92%, far 2.47%) |
| 'Grow the tree, then stop it' | Ask the best question again inside each side; stop with brakes or prune the weakest links | full tree 6,906 leaves, depth 52, AUC 1.0000 on its own orders and 0.5204 in the spring; depth 5 (30 leaves) 0.6874 against the line's 0.6604, then 0.5701 on the exam; Leo's list must be counted fairly when scores tie (339 by table order, 128.7 fair) |
| 'Drill: trees level by level' | Breadth-first with a queue for levels, depth-first for orders, heights, the diameter | full tree of 1,048,575 nodes: 524,288 waiting in the queue, 20 on the stack; level order 95.1 ms; recursion stops at depth 1,000 by default |
| 'A forest of random trees' | Average many trees, each on a bootstrap sample with random columns at every question: it cuts variance, not a mistake all trees share | one tree's chance moved by 0.0495 when 1% of the orders changed; forest 0.6926 in the spring; on the exam 0.5071 (August 0.3669, backwards) |
| 'Boosting on stumps' | Each new stump fits the residuals of the ones before, shrunk by the learning rate: a step of gradient descent | delivery days: stumps 8.393 against a tree's 8.422 and the line's 8.479; the late label: spring 0.6815, exam 0.5373 |
| 'Gradient boosting for any loss' | Each tree fits the negative gradient of any loss; with the log loss, leaves get one Newton step; early stopping; forest fixes variance, boosting bias | spring 0.6929 against the forest's 0.6926 (range −0.0052 to +0.0059: not told apart); ours 9.07 s, scikit-learn's classic 4.36 s, its histogram version 0.20 s |
| 'XGBoost, LightGBM and CatBoost' | Three libraries, one idea: second-order leaves, histograms, leaf-wise or symmetric trees, categories, missing values; the rolling backtest, the exam once | backtest: logistic 0.6179, best LightGBM 0.6222, XGBoost with rich inputs 0.6437; exam: the range of every one of the 14 candidates against the line lies below 0; 21.3% of exam orders promised fewer than 13 days, the 5th percentile of training |
| 'A stronger model takes over' | A replacement is a decision: the rule first, like for like, the exam once, floors and behavior tests, champion and challenger, the shadow, a decision record | exam 0.5702 against 0.7343 (−0.1842 to −0.1450); 6 of 12 behavior tests fail; LightGBM is `@challenger`, the shadow costs 1.38 ms; ADR 0005 |
| 'Tuning without fooling yourself' | Grid, random, Bayesian search, successive halving with the same budget; the winner is optimistic; nested validation measures the procedure | 240 fold-fits: grid 0.6227, random 0.6249, TPE 0.6264; nested TPE 0.6262 against the hand recipe's 0.6297 (−0.0068 to −0.0003); exam 0.5866 |
| 'Which features matter' | Gain, permutation, SHAP and drop-column answer four different questions; none of them says what would happen if we changed the world | a noise column got 0.11% of the gain, 9.89% in an oversized model; the customer's state +0.1232 by permutation in the spring, −0.0114 on the exam; SHAP adds up to the raw score within about 4 × 10⁻¹⁵ |
| 'A model that must explain itself' | A credit model a person can read: bands, points, monotone constraints, reason codes, a fairness check; a ladder that prices clarity | black box 0.7829, monotone LightGBM 0.7652, scorecard 0.7616; every step's range lies below the black box, monotone and scorecard cannot be told apart (+0.0037, −0.0015 to +0.0090); clarity cost about 8% of the profit at the same approval rate |
| 'Stacking and blending' | Combine models that make different mistakes; out-of-fold predictions built forward in time; a mix inherits a member that turns backwards | stack 0.6550 on the backtest against 0.6179, 0.6151 on the exam; the best mix of the exam, ranks of the line and XGBoost rich, 0.6752 against 0.7343: no hedge |
| 'Drill: ancestors and trees as text' | The lowest common ancestor in three settings; a tree as one line of text with null markers; a stack of your own for deep trees | walk down a search tree 0.39 µs against 14.04 ms for the one-pass recursion; the shop's category tree (not binary) written in preorder with the number of children of each node: 97 categories in 1,621 characters |

The chain in one breath: the phase built a tree, a forest and boosting by hand, raced them against the libraries, tried to replace the course's model through a gate written in advance, tuned, explained and stacked the challenger, and every time found the same thing. **Every model with trees in it won the spring; none won the summer.** The cause, found by 'A decision tree: the best question' and pinned down by 'XGBoost, LightGBM and CatBoost': after the Brazilian truck drivers' strike of late May 2018, the shop shortened its promises below anything in the training months, and a tree is a step function that stays flat outside the values it learned, while the line keeps its slope.

### 2. The rapid round, and how to answer it

A **rapid round** is a run of short questions on the basics, fired one after another, to check breadth before an interviewer goes deep on one topic. "Compare boosting with a random forest" is one of the most frequent questions of machine learning interviews, and it rarely comes alone: the next three are about overfitting, the settings, and feature importance. This page's round has twelve questions in seven minutes, about 35 seconds each.

Use the four beats of 'Review: measuring models', each one sentence: **the answer**, **why**, **one number** (from Orbit's runs), **one trap** or limit. Then stop. Example: "A random forest grows deep trees side by side on bootstrap samples and averages them; averaging cancels the trees' different mistakes, so it cuts variance; our forest ranked the spring at 0.6926 against one tree's 0.6874; but it cannot cancel a mistake every tree shares, and on the summer exam it scored 0.5071."

**Scoring:** 2 points for an answer with every must-say point and a correct number in about 35 seconds, 1 if the core was right but something was missing or slow, 0 if wrong, blank or lost in a speech; out of 24. **19 or more**: ready for this part of a first round. **13 to 18**: reread the pages of the questions that scored 0 or 1, and redo those the next day. **12 or less**: reread the table of part 1 and redo the whole round in three days.

### 3. Boosted trees or a neural network for a table of data?

A **table of data** (tabular data) is rows of things (orders, clients, payments) with columns of different kinds: a distance, a weight, a state, a price. A **neural network** is a model built from many layers of weighted sums, each followed by a bend (a non-linear function), trained by gradient descent; the course builds one from scratch in the phase 'Backpropagation and our own autograd'. Interviewers ask which of the two you would start with on a table.

**The short answer.** "For a typical table, thousands to tens of thousands of rows with columns of different kinds, I start with gradient-boosted trees, with a logistic regression as the baseline. A neural network rarely beats boosted trees there, costs more to tune and to train, and needs more care with scaling and missing values. I reach for a neural network when the inputs are images, sound, text or long sequences, when the table is one part of a larger network trained end to end (all parts learned together in one training), or when there is so much data that its flexibility pays for itself. If the stakes are high, I measure both on the same split."

**The reason, from a benchmark.** Léo Grinsztajn, Edouard Oyallon and Gaël Varoquaux, *Why do tree-based models still outperform deep learning on typical tabular data?* (NeurIPS 2022, Datasets and Benchmarks track; on arXiv without the word "typical", 2207.08815), compared tree-based models such as XGBoost and random forests with deep learning models on **45 datasets**, each with a search over settings (20,000 hours of computing per learner in all). Their result: "tree-based models remain state-of-the-art on medium-sized data (∼10K samples) even without accounting for their superior speed". To find out why, they changed the datasets on purpose and watched the gap grow or shrink. Three findings:

1. **Neural networks are biased to overly smooth solutions.** When they smoothed the target (made the answer change gently with the inputs), the gap shrank; real tables have irregular targets, with jumps. A tree is made of jumps: the staircases of 'Boosting on stumps' are exactly that shape.
2. **Uninformative features hurt MLP-like networks more** (an MLP, multi-layer perceptron, is the plain neural network of stacked layers). Removing useless columns narrowed the gap, adding them widened it. A tree asks about one column at a time and can ignore a useless one: our noise column got 0.11% of the gain in 'Which features matter'.
3. **The data are not invariant by rotation.** A table's columns have meanings: distance is distance. A plain network mixes all columns in its first layer, so it would learn the same whether or not the columns were mixed first (it is "rotationally invariant"), and it must first find the meaningful directions again. A tree looks at each column on its own.

**The limits of that answer.** The benchmark chose its datasets on purpose: columns of different kinds, not too few rows (at least 3,000), not high-dimensional, not too easy, and **no time series or stream-like data** (their rule "I.I.D. data": rows independent of each other and drawn the same way, which rules out data that arrive in time); it removed missing values, balanced the two classes, and cut training sets to 10,000 rows (the larger size, 50,000 rows, is studied separately in an appendix with fewer datasets). Orbit's late orders break several of those choices: they arrive in time, 6.77% are late, and 476 have no distance. So the benchmark says what to **start** with; it does not say what wins on our summer. Our own result is the reminder: the family that wins on average lost our exam to a line, because the exam asked about promises shorter than any in training. Any flexible model, a network included, would face the same question, and the behavior tests of 'A stronger model takes over' are how you would check it.

**Newer: tabular foundation models.** A **foundation model** is one large model trained once on a huge amount of data and then used for many tasks. Noah Hollmann and others, *Accurate predictions on small data with a tabular foundation model* (Nature 637, 319–326, January 2025), describe TabPFN, "a generative transformer-based foundation model" (a transformer is the kind of neural network behind today's language models) trained on millions of synthetic (made-up, generated by a program) datasets; given a new table, it predicts without the usual training. They report that it "outperforms all previous methods on datasets with up to 10,000 samples by a wide margin", and that "in 2.8 s, TabPFN outperforms an ensemble of the strongest baselines tuned for 4 h in a classification setting". This course has not run it on our orders, so we make no claim about Orbit; in an interview say: "for small tables, tabular foundation models such as TabPFN are reported to beat tuned boosting; I would test one against my baseline on the same split".

### 4. Small and large data: a learning curve on our orders

"How do you choose a model for small data and for large data?" **Small and large data** are not fixed numbers of rows: data are small when there are too few examples, above all of the rare class, for the pattern a model must learn, and large when more rows no longer change the answer or the cost of the rows becomes the problem. With 6.60% late orders, 1,000 training orders hold only about 66 late ones.

A **learning curve** draws a model's score on fixed test rows against the number of rows it learned from. It answers the question with your own data instead of a rule of thumb. [`labs/154-review-trees-and-boosting/small_and_large.py`](../../labs/154-review-trees-and-boosting/small_and_large.py) trains three models on random samples of the 57,317 orders bought before March 2018 (5 samples per size, seeds 0 to 4) and scores each on the same 20,550 spring orders. Median AUC over the 5 samples, lowest to highest in brackets:

| Training orders | Logistic regression (course) | LightGBM, leaves ≥ 20 | LightGBM, leaves ≥ 1,000 (the challenger) |
|---|---|---|---|
| 1,000 | **0.6507** (0.6369 to 0.6591) | 0.5857 (0.5601 to 0.6466); beats the line in 1 of 5 | 0.5000 in every sample; 0 of 5 |
| 3,000 | **0.6543** (0.6403 to 0.6623) | 0.6049 (0.5756 to 0.6502); 0 of 5 | about 0.59 (see below); 0 of 5 |
| 10,000 | 0.6581 (0.6524 to 0.6640) | 0.6541 (0.6464 to 0.6680); 2 of 5 | **0.6780** (0.6693 to 0.6884); 5 of 5 |
| 30,000 | 0.6605 (0.6575 to 0.6635) | 0.6721 (0.6606 to 0.6827); 5 of 5 | **0.6835** (0.6749 to 0.6922); 5 of 5 |
| all 57,317 | 0.6604 | 0.6857 | **0.6894** |

The row "all" repeats fold 4 of the backtest of 'XGBoost, LightGBM and CatBoost' exactly. One cell moved between runs: with 3,000 orders and leaves of at least 1,000, the median was 0.5899 to 0.5975 over six runs (a tree of two or three leaves can flip on a last-digit change in the data read from the database); it lost to the line in every run. Every other number repeated to four digits ([`results.md`](../../labs/154-review-trees-and-boosting/results.md)).

What the curve says:

- **With few rows, the line wins.** At 1,000 and 3,000 orders the logistic regression won 19 of the 20 comparisons (two LightGBM recipes, five samples, two sizes). Three weights are easy to estimate from 66 late orders; dozens of leaves are not.
- **The trees overtake as the rows grow.** At 10,000 orders the challenger's recipe won all 5 samples; at 30,000 both recipes did.
- **The line is flat, the trees keep climbing.** From 1,000 to 57,317 orders the line moved from 0.6507 to 0.6604: it has learned what three weights can learn (high bias, in the words of 'Overfitting, bias and variance'), and more data will not help it. LightGBM went from 0.5857 to 0.6857 and was still rising: more data would probably help it.
- **A recipe is tuned for a size.** Leaves of at least 1,000 orders were the best setting for 57,317 orders; with 1,000 orders no question can leave 1,000 on each side, every tree is one leaf, and the AUC is 0.5000, a coin.

The backtest of 'XGBoost, LightGBM and CatBoost' had shown the same pattern by accident: in the two smallest folds (11,064 and 22,264 training orders) the line beat every boosted model of the race; in the two largest (38,180 and 57,317) every boosted model with a shared or tuned recipe beat it (only some of the libraries' untuned defaults did not). But those folds also differ by season; the learning curve keeps the test months fixed, so only the size changes.

**Rules of thumb, to be checked with a curve like this one:**

| Data | Start with | Why, and what to watch |
|---|---|---|
| Small: hundreds to a few thousand rows, few of the rare class | a regularized logistic regression, a shallow tree or a scorecard, a few inputs chosen with knowledge of the business; repeated cross-validation with ranges | few parameters to estimate; a flexible model learns the noise; the range of every score is wide; a tabular foundation model is worth a test |
| Medium: thousands to millions of rows in a table | gradient-boosted trees with early stopping, the logistic regression as the baseline | the best family on average (part 3); watch inputs outside the training range, and leakage in the validation |
| Large: tens of millions of rows, or images, text, sound | histogram boosting on many threads or a graphics card, sampling rows for experiments; a neural network when the inputs are not a table or when its gain pays for its cost | the cost of training and serving becomes a decision of its own; on our server CatBoost's graphics card was slower on 57,317 rows (1.735 s against 1.096 s) and faster only on 1,146,340 (2.864 s against 10.844 s) |

### 5. Model selection and the baseline comparison

**Model selection** is choosing among candidate models (and their settings) by a procedure fixed in advance, using data the final test never sees. The phase's procedure, in the order it ran:

1. **Candidates** chosen on the spring months, later on the rolling backtest of four folds ('XGBoost, LightGBM and CatBoost').
2. **The rule written before the exam** (the paired range of the AUC difference not entirely below 0, Leo's list not lower by more than its range, the floors, the behavior tests; 'A stronger model takes over').
3. **The exam opened once** per decision, with paired bootstrap ranges.
4. **The gate**: the floors (AUC at least 0.70, Leo's list at least 50) and the behavior tests of 'Tests for machine learning code'.
5. **The registry and the shadow**: the winner becomes `@champion`; a loser worth watching becomes `@challenger` and answers in the shadow.
6. **The decision record** (ADR 0005).

A **baseline comparison** is comparing every candidate with a simple reference, measured in exactly the same way. The phase used four baselines, each answering a different question:

| Baseline | The question it answers | On our orders |
|---|---|---|
| A model that knows nothing | Does the model learn anything at all? | AUC 0.5; "always on time" is 96.39% accurate on the exam and finds no late order |
| The model in use (the course's logistic regression) | Is the new one better than what we have? | 0.6179 on the backtest, 0.7343 on the exam: the number every row of part 6 is compared with |
| The library's defaults, or a hand-made recipe | Did the tuning buy anything? | LightGBM's defaults 0.6032 against the shared recipe 0.6122 and the challenger 0.6222; nested tuning 0.6262 against the hand recipe 0.6297 |
| One input alone | Is a single obvious signal doing all the work? | promised days alone ranked the summer exam at 0.7444 (read the other way round), and only 0.4841 on the training orders ('Leakage: when the answer hides in the data') |

Three traps: a **weak baseline** (beating "always on time" proves nothing about the model in use); a **different test** (a candidate scored on other months, other orders or other code than its baseline); and **two numbers without a range** (0.6222 against 0.6179 is a win only if the range of the difference says so, and on the exam the range said the opposite).

### 6. The ablation table of the phase

An **ablation table** lists changes to a model, one per row, each with the row it is compared with, what it brought on the data used to choose and on the final test, and where it was measured (an **ablation** is one change, everything else equal, with the score before and after). It is the evidence behind "why this model, and which alternatives did you try?". [`labs/154-review-trees-and-boosting/ablation_table.py`](../../labs/154-review-trees-and-boosting/ablation_table.py) reads every number from the results of the page that measured it and prints the table; it trains nothing:

| # | Change (one at a time) | Against | Mar-May AUC | Backtest AUC | Exam AUC | Exam minus logistic (95% range) | Leo's list on the exam (fair) | Measured in |
|---|---|---|---|---|---|---|---|---|
| 0 | Starting point: the course's logistic regression, three inputs |  | 0.6604 | 0.6179 | 0.7343 |  | 76.0 | 'The first model, end to end' |
| 1 | One decision tree instead of a line (depth 5) | 0 | 0.6874 | not run | 0.5701 | −0.1642 (no range) | 69.5 | 'Grow the tree, then stop it' |
| 2 | Many trees averaged: a random forest of 100 trees | 1 | 0.6926 | not run | 0.5071 | −0.2272 (−0.2513 to −0.2033) | 70.0 | 'A forest of random trees' |
| 3 | Trees in sequence instead of averaged: our gradient boosting, 74 trees | 2 | 0.6929 | 0.5974 | 0.5244 | −0.2098 (−0.2342 to −0.1863) | 76.0 | 'Gradient boosting for any loss' |
| 4 | A library: LightGBM, shared recipe (rate 0.05, 15 leaves, early stopping) | 3 | 0.6857 | 0.6122 | 0.5778 | −0.1565 (−0.1755 to −0.1376) | 81.0 | 'XGBoost, LightGBM and CatBoost' |
| 5 | A leaf needs at least 1,000 orders: the challenger | 4 | 0.6894 | 0.6222 | 0.5702 | −0.1641 (−0.1842 to −0.1450) | 79.0 | 'XGBoost, LightGBM and CatBoost' |
| 6 | Monotone constraints: up with distance, down with promised days | 4 | 0.6927 | 0.6194 | 0.6032 | −0.1311 (−0.1497 to −0.1140) | 82.0 | 'XGBoost, LightGBM and CatBoost' |
| 7 | A new input, the slack (promise minus the usual days for the distance) | 5 | 0.6936 | 0.6235 | 0.5701 | −0.1642 (−0.1840 to −0.1453) | 73.0 | 'XGBoost, LightGBM and CatBoost' |
| 8 | More inputs: items, price, freight, the seller's past, states, category | 7 | 0.7010 | 0.6408 | 0.5918 | −0.1425 (−0.1636 to −0.1206) | 87.0 | 'XGBoost, LightGBM and CatBoost' |
| 9 | The same rich inputs with XGBoost: the backtest winner | 8 | 0.7018 | 0.6437 | 0.5796 | −0.1547 (−0.1750 to −0.1339) | 67.0 | 'XGBoost, LightGBM and CatBoost' |
| 10 | The same slack added to the logistic regression instead | 0 | 0.7042 | 0.6412 | 0.6420 | −0.0923 (−0.1055 to −0.0801) | 95.0 | 'XGBoost, LightGBM and CatBoost' |
| 11 | Settings searched by Bayesian optimization (240 fold-fits) | 5 | 0.6944 | 0.6284 | 0.5866 | −0.1477 (−0.1666 to −0.1295) | 80.0 | 'Tuning without fooling yourself' |
| 12 | Five models stacked (0, 10, 5, a forest, 9), weights at least 0 | 0, 5, 9, 10 | 0.7233 | 0.6550 | 0.6151 | −0.1192 (−0.1357 to −0.1024) | 86.0 | 'Stacking and blending' |

"Mar-May AUC" is the same test for every row: trained on the 57,317 orders before March 2018, scored on the 20,550 of March to May (fold 4 of the backtest). Rows 1 and 2 were chosen on those months before the phase fixed the backtest, so they have no backtest number. Row 1's page computed no paired range on the exam; its difference is 0.5701 − 0.7343. Row 0's numbers were measured again with the shared code of 'XGBoost, LightGBM and CatBoost'.

**How to read it: five lessons.**

1. **Every row with trees beat row 0 in the spring; none came near it on the exam.** The highest spring AUC is row 12 (0.7233); the highest exam AUC is row 0 (0.7343). Every range against row 0 lies entirely below 0.
2. **Inputs moved the backtest more than models or tuning.** From row 5 to row 8, the inputs added +0.0186 of mean backtest AUC (0.6222 to 0.6408); tuning, row 11, added +0.0062 (0.6222 to 0.6284), and nested validation of the tuning procedure showed even that was not reliable (0.6262 against the hand recipe's 0.6297, range −0.0068 to −0.0003, 'Tuning without fooling yourself'). The best model family changed nothing that mattered: rows 4 to 6 all sit within 0.0100 of each other on the backtest.
3. **Like for like shows where an input helps.** The same slack added to the trees (row 7) left the exam where it was (0.5701 against 0.5702), added to the line (row 10) it gave the best exam of any changed model (0.6420) and the most late orders on Leo's list (95.0). An input can only help in the summer if the model can use it outside the range it learned, and only the line can.
4. **The backtest winner had the worst list.** Row 9 had the highest single-model backtest (0.6437) and the fewest late orders on Leo's exam list (67.0). A choice made on one number is fragile; the rule looked at the AUC range, Leo's list, the floors and the behavior tests together.
5. **A mix inherits its members.** The stack (row 12) led the spring by 0.0191 over the best single model, and lost the exam because three of its five members ranked August backwards ('Stacking and blending').

**The decision** ('A stronger model takes over', ADR 0005): the logistic regression stays `@champion`; the LightGBM of row 5 is registered as `@challenger` and answers in the shadow; every other row stays in its lab. **What would change it:** a season whose promises stay inside the training range, with the challenger ahead in the shadow log by the same rule; an input that wins the backtest and the exam by the rule, added through `features.py`; monotone trees that keep their backtest gain and pass the behavior tests; or retraining often enough that the model always learns from promises like the ones it scores.

### 7. Answering "why this model?" out loud, when the stronger model lost

The machine learning bank estimates that about 40 interviews in 100 ask "Why did you choose this model, and which ablations did you run?" (ML 494). Most candidates answer with the model they like. A strong answer has five moves, about two minutes in all:

1. **The frame:** the baseline, the data and split, the score used to choose, the final test opened once.
2. **The path:** three or four rows of the table, each with a number and what it was compared with.
3. **The honest result:** if the stronger offline model lost, say so in the first half of the answer, with the number.
4. **The reason and the decision:** why it lost, as far as you know, and the rule (written before) that made the decision.
5. **What would change it:** one or two measurable conditions.

**On the course project, it sounds like this** (say "the project" for the course's work, and "I" only for what you ran and checked yourself; the template for your own projects is [`interview/ablation-table.md`](../../interview/ablation-table.md)):

> "In a course project, a late-delivery model on public marketplace data, the baseline was a logistic regression on three inputs. The project compared a dozen changes against it, choosing on a rolling backtest of four three-month blocks and opening a summer exam once. Every model with trees in it won the spring months: a depth-5 tree 0.687 against 0.660, LightGBM 0.689, a stack of five models 0.723. On the exam every one of them lost; LightGBM scored 0.570 against 0.734, with the whole bootstrap range of the difference below zero, and it failed six of twelve behavior tests. The reason: in the summer of 2018 the shop shortened its promises below anything in training, and a tree is a step function that stays flat outside the values it learned, while the line keeps its slope. The rule, written before the exam, said no, so the logistic regression stays in use and LightGBM answers in the shadow, logged on every request. The change that came closest was an input, the promise compared with the usual time for the distance, added to the line: 0.641 against 0.618 on the backtest, but still below on the exam. I would revisit the decision when the promises are back in the training range, or with retraining often enough that the model always sees promises like the ones it scores."

**Why keeping the old model is a strong answer, not a weak one.** The interviewer is checking whether your process can say no. A gate that only ever says yes is not a gate. Name what the gate protected: Leo's team would have called worse lists all summer; the service would have grown a model file of 173,831 bytes instead of 2,042 for no gain. And name what you kept: the challenger is registered, logged in the shadow, and can be promoted with one command when the shadow log shows it winning by the same rule.

**What weakens the answer:** a model named with no baseline ("I used XGBoost because it is the best"); rows that changed two things at once; validation numbers presented as results; a loss hidden until the interviewer digs it out; "we" with no word about what you did; and any row you did not run.

### Key terms

| Term | Meaning |
|---|---|
| **Ablation table** | A table of changes to a model, one per row, each with the row it is compared with, its score on the data used to choose and on the final test, and where it was measured; the evidence behind "why this model?" |
| **Ablation** | Changing or removing one part of a model, with everything else kept the same, and measuring the score before and after |
| **Model selection** | Choosing among candidate models and their settings by a procedure fixed in advance, on data the final test never sees, then opening the test once |
| **Baseline comparison** | Comparing every candidate with a simple reference measured in exactly the same way: a model that knows nothing, the model in use, the defaults, one input alone |
| **Small and large data** | Data are small when there are too few examples (above all of the rare class) for the pattern a model must learn, and large when more rows no longer change the answer or their cost becomes the problem; a learning curve tells which |
| **Learning curve** | A model's score on fixed test rows drawn against the number of rows it learned from; ours: the line flat from 0.6507 to 0.6604, LightGBM rising from 0.5857 to 0.6857 |
| **Tabular data** | Rows of things with columns of different kinds (a distance, a weight, a state), as in a spreadsheet or a database table |
| **Tabular foundation model** | One large model trained once on many (often synthetic) tables and then used on a new table without the usual training, such as TabPFN |
| **Rotational invariance** | A learner that would learn the same whatever mixing (rotation) of the columns it was given first, such as a plain neural network; a tree is not, because it asks about one column at a time |
| **Rapid round** | Short interview questions fired one after another to check breadth; answered in four beats: the answer, why, a number, a trap |

### Common mistakes

- Answering "why this model?" with the model's reputation instead of a table with a baseline.
- Changing the model and the inputs in one row, then crediting the model (row 7 against row 10: the same input helped only the line).
- Reporting the backtest or validation number as the result, and the exam number only when asked.
- Treating a tuned model's best trial as its score: the best of many trials on the same folds is optimistic (0.6376 believed, 0.6262 nested).
- Saying "trees always beat neural networks on tables" without the conditions: a benchmark of medium-sized tables without time series, and a family that wins on average can still lose a regime change.
- Choosing by the size of the data from a rule of thumb, without a learning curve on your own data.
- Keeping a setting tuned for 57,317 rows when the data shrink: leaves of 1,000 orders on 1,000 orders give a coin (0.5000).
- Hiding the loss of the stronger offline model, or presenting the gate's "no" as a failure of the project.
- Claiming a row you did not run, or a result of a tool you have not tested (such as a tabular foundation model on your own data).

### Read more

- Léo Grinsztajn, Edouard Oyallon, Gaël Varoquaux, [*Why do tree-based models still outperform deep learning on tabular data?*](https://arxiv.org/abs/2207.08815) (arXiv 2207.08815; published at NeurIPS 2022, Datasets and Benchmarks track, with "typical" in the title): the benchmark of part 3; its section 3 lists how the 45 datasets were chosen, worth reading before quoting it.
- Noah Hollmann, Samuel Müller, Lennart Purucker, Arjun Krishnakumar, Max Körfer, Shi Bin Hoo, Robin Tibor Schirrmeister, Frank Hutter, [*Accurate predictions on small data with a tabular foundation model*](https://pmc.ncbi.nlm.nih.gov/articles/PMC11711098/) (Nature 637, 319–326, 2025; doi 10.1038/s41586-024-08328-6; the link is the free full text in PubMed Central): TabPFN, a pre-trained model for tables of up to 10,000 rows.
- scikit-learn user guide, [*Validation curves: plotting scores to evaluate models*](https://scikit-learn.org/stable/modules/learning_curve.html): learning curves and `learning_curve()`, the tool behind part 4 (for data in time, keep the test months fixed, as our script does).
- Sebastian Raschka, [*Model Evaluation, Model Selection, and Algorithm Selection in Machine Learning*](https://arxiv.org/abs/1811.12808) (2018): one long, careful tour of holdouts, cross-validation, nested validation and comparing models, the ideas of part 5.
- The paper of this phase: Tianqi Chen and Carlos Guestrin, *XGBoost: A Scalable Tree Boosting System* (KDD 2016, arXiv 1603.02754). Reread its introduction now: it argues for boosted trees on tables by the competitions they won, which is a claim about averages; this phase's exam is the reminder that an average says what to try first, not what will win on your data.

## Practice

In a Review, what you write goes into the `interview/` folder (the place for everything you prepare for the interview itself). Two files are ready for you: the notes file of the rapid round, and the ablation table template. They are Markdown files: plain text with a few marks, such as `#` for a heading. Nothing in this practice writes to the database or uses a graphics card.

### 1. Set up (1 min)

1. Open the notes file [`interview/mocks/154-trees-round.md`](../../interview/mocks/154-trees-round.md). `interview/mocks/` holds one file of notes per **mock round** (a practice interview, timed like a real one).
2. Read the three weakest moments of your last rapid round, in [`105-metrics-round.md`](../../interview/mocks/105-metrics-round.md): if it was "I talked too long" or "I gave no number", that is the thing to watch today.
3. Start the voice recorder of your phone, if you can, and have a timer ready for 7 minutes.

### 2. The rapid round (7 min)

Start the timer. Read each question, answer **out loud** in the four beats of theory part 2 (the answer, why, one number, one trap), write two or three words into the table of the notes file, and go on. About 35 seconds per question. Do not open *Answers: practice* until the timer rings.

A few words used below: a **split** is one yes/no question of a tree; **overfitting** is learning the training rows by heart, noise included; **bagging** trains each model on its own random sample of the rows and averages them; the **learning rate** shrinks each boosted tree's step; **extrapolation** is a prediction for inputs outside the range seen in training; **SHAP** values share one prediction out among the inputs; **stacking** trains a second model on the predictions of several models.

1. How does a decision tree choose where to split?
2. Why does a single tree overfit, and how do you stop it?
3. What makes the trees of a random forest different from each other, and what does averaging fix?
4. In gradient boosting, what does each new tree learn? When would you choose a forest, and when boosting?
5. Which settings of gradient boosting matter most, and how do you choose the number of trees?
6. XGBoost, LightGBM and CatBoost: one line each on what sets it apart.
7. Can a tree model extrapolate?
8. Do trees need scaled inputs? How do they handle missing values and categories?
9. Which feature importance do you trust, and for what?
10. When does stacking pay, and when does it not?
11. A bank must tell refused clients why. Would you use boosted trees?
12. Boosted trees or a neural network for a table of data?

### 3. Score the round (1 min)

When the timer rings, stop, even mid-sentence. Open [Answers: practice](#answers-practice) and compare each answer with its **Must say** points. Write 2, 1 or 0 into the last column of the notes file (the rule is in theory part 2), add the total out of 24, and write down the questions that scored 0 with the page that teaches each.

### 4. Build the table (3 min)

1. Print the phase's ablation table. The script reads every number from the results of the page that measured it; it trains nothing and reads no database, and takes under a second:

```bash
uv run python labs/154-review-trees-and-boosting/ablation_table.py
```

2. If you want to see the learning curve of theory part 4 yourself (optional; it reads the shop's database, only reads, and takes about ten seconds; `OPENBLAS_NUM_THREADS=1` keeps NumPy on one thread, `OMP_NUM_THREADS=8` lets LightGBM use its 8):

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/154-review-trees-and-boosting/small_and_large.py
```

3. Open [`interview/ablation-table.md`](../../interview/ablation-table.md). Read its seven rules, then copy *The template* block for one project of your own: a real one from a job or a study if you have one with runs you can show, or the late-delivery model, said as a course project. Fill only rows you ran. If you have no project with real rows yet, fill the project line, the split and the rule, and leave the rows for later; never fill them with something that did not happen.

### 5. Say it out loud (2 min)

Start a two-minute timer and answer, out loud, "Why did you choose this model, and which alternatives did you try?" from the table you have: the five moves of theory part 7. Then fill *Part 2* of the notes file: the seconds, the four yes/no checks, a score of 0, 1 or 2. Compare with the model answer of interview question 1.

### What you built

- [`interview/mocks/154-trees-round.md`](../../interview/mocks/154-trees-round.md): your seventh mock round, twelve rapid questions on trees with your score out of 24, the deep-dive answer with its time, and the three weakest moments.
- [`interview/ablation-table.md`](../../interview/ablation-table.md): the template that answers "why this model, and what else did you try?" for any project, with the seven rules, a two-minute script, the follow-ups it must survive, and the late-delivery model as a clearly labeled worked example; linked from rung 4 of [`interview/project-deep-dive.md`](../../interview/project-deep-dive.md).
- [`labs/154-review-trees-and-boosting/`](../../labs/154-review-trees-and-boosting/): the ablation table of the phase, read from the pages that measured it, and the learning curve of small and large data.
- An answer for Noor: the team tried thirteen versions of the model; every one with trees in it ranked the spring better and the summer worse, because the shop's promises shrank below anything the trees had seen; the rule, written before anyone looked at the summer, kept the old model, and the best new one runs in the shadow, ready to take over when it wins by the same rule. For Kenji: on a typical table, start with boosted trees; a neural network rarely beats them there, and our own data show why "typical" matters.

**For the product:** nothing new in the code. What the phase leaves is the decision tree, the random forest and gradient boosting written by hand in `src/scratch/tree/`, each tested against scikit-learn; a LightGBM challenger in `src/orbit/models/delivery/boosted.py`, registered as `@challenger` and scored in the shadow of the logistic regression by the same service (`src/orbit/serving/delivery_shadow.py`); Leo's list counted fairly when scores tie; the decision record [ADR 0005](../../docs/decisions/0005-lightgbm-joins-as-a-shadow-challenger.md); and the labs of every measurement. This page adds a lab and two files in `interview/`.

## Quiz after

These questions cover the whole phase and this page's theory. Most join two or more pages, and use their numbers. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: an **ablation table** has one change per row, each compared with a named row; the **backtest** is four folds of three months before the exam; the **exam** is June to August 2018, opened once per decision; a **paired range** is the middle 95% of the bootstrap differences between two models on the same orders; a **learning curve** is a score against the number of training rows.

**1.** Row 11 of the ablation table (the challenger's settings tuned by Bayesian optimization) has a backtest AUC of 0.6284 against the challenger's 0.6222. How should the table and your spoken answer report this row?

- A. As a clear win of +0.0062, because it is higher on all four folds
- B. As not shown: 0.6284 is the best of many trials on the same folds, so it is optimistic; nested validation of the whole tuning procedure scored 0.6262 against the hand recipe's 0.6297 (range −0.0068 to −0.0003), so the tuning bought nothing reliable, and on the exam it scored 0.5866
- C. As the new champion, because the exam is not used to choose
- D. It should be removed from the table, because a tuned model is not an ablation

**Your answer:**

**2.** 'A model that must explain itself' built a ladder of credit models, from a LightGBM black box (exam AUC 0.7829) down to a scorecard (0.7616), each step giving up one thing. Read as an ablation table, what does it say?

- A. Clarity is free: the scorecard was as good as the black box
- B. The black box must be used, because it has the highest AUC
- C. The ladder says nothing, because it has no logistic regression row
- D. Each step's cost is real (every range against the black box lies below 0), the monotone LightGBM (0.7652) and the scorecard cannot be told apart (+0.0037, range −0.0015 to +0.0090), and clarity cost about 8% of the profit at the same approval rate; the choice is then made with the business and compliance, often keeping the black box as a challenger that says how much is left on the table

**Your answer:**

**3.** The shop's category tree is not binary: a node can have any number of children. How did 'Drill: ancestors and trees as text' write it as one line and read it back?

- A. Level order with `#` for every missing left and right child, as for binary trees
- B. Preorder, where each node writes its name and how many children follow (`all:6,business:3,auto:0,...`); the 97 categories took 1,621 characters, children sorted by name so the same tree always gives the same text
- C. Inorder, which gives the categories sorted
- D. It cannot be done in one line; a tree with many children needs a table

**Your answer:**

**4.** Kenji's question: "Would a neural network not do better on our tables?" Which answer follows this page?

- A. Yes: neural networks are newer and win on every kind of data
- B. No: neural networks cannot learn from tables at all
- C. On a typical table of thousands to tens of thousands of rows, start with boosted trees and a logistic baseline; a 2022 benchmark of 45 datasets found trees still ahead on medium-sized data, because real targets are irregular (networks prefer smooth answers), useless columns hurt plain networks more, and a table's columns have meanings that a network mixes away; a network fits images, text, sequences or very large data, and newer tabular foundation models are worth testing on small tables
- D. It depends only on the graphics card: with a fast one, a network always wins

**Your answer:**

**5.** In the learning curve, with 1,000 training orders the logistic regression scored 0.6507, LightGBM with leaves of at least 20 orders 0.5857, and LightGBM with leaves of at least 1,000 orders exactly 0.5000 in all five samples. Why?

- A. LightGBM needs a graphics card for fewer than 10,000 rows
- B. 1,000 orders hold only about 66 late ones: three weights can be estimated from them, dozens of leaves cannot; and with leaves of at least 1,000 orders no question can leave 1,000 on each side, so every tree is one leaf, every order gets the same chance, and the AUC is a coin
- C. The spring orders were different in each sample
- D. The logistic regression saw more orders than LightGBM in each sample

**Your answer:**

**6.** Row 7 adds the slack to the LightGBM challenger: exam AUC 0.5701 (the challenger alone: 0.5702). Row 10 adds the same slack to the logistic regression: exam AUC 0.6420, Leo's list 95.0. What does this pair show?

- A. The slack is a useless input
- B. LightGBM was trained on fewer orders than the logistic regression
- C. Like for like, the same input helped only the model that can use it outside the range it learned: the summer's promises were shorter than any in training, the trees stayed flat there, and the line kept its slope; so a credit for "the input" or "the model" must come from such a pair, not from one row
- D. The logistic regression is overfitting the summer

**Your answer:**

**7.** "Why did you choose this model, and which alternatives did you try?" Which answer follows theory part 7?

- A. The baseline and the way of choosing first (the split, the score, the rule written before the final test); three or four rows with numbers and what each was compared with; the stronger offline model's loss said early, with its number and reason; the decision by the rule; what would change it; "the project" for the course's work and "I" only for what you ran
- B. "I used LightGBM because it wins most competitions, and the results were good"
- C. A list of every model tried, without numbers, so that the answer stays short
- D. Only the validation scores, since the exam was opened only once and might be luck

**Your answer:**

**8.** A colleague says: "The 2022 benchmark proves trees win on tables, so our trees must win the summer; something is wrong with the exam." What is the right reply?

- A. The colleague is right: the exam should be replaced by the backtest
- B. The benchmark tested only neural networks, not trees
- C. The benchmark is about graphics cards, not accuracy
- D. The benchmark chose its datasets on purpose (no time series or stream-like data, at least 3,000 rows, missing values removed, classes balanced, training cut to 10,000 rows) and reports averages; our orders arrive in time, 6.77% are late, some have no distance, and the summer asked about promises shorter than any in training, where a tree stays flat; it says what to start with, not what wins here

**Your answer:**

**9.** A new team has 2,000 labeled orders from one small city, 120 of them late, and asks which model to start with. Which plan follows this page?

- A. A regularized logistic regression or a shallow tree on a few inputs chosen with the business, scored by repeated cross-validation with ranges; a learning curve to see whether more data would help; boosted trees, and perhaps a tabular foundation model, tested against that baseline on the same splits, with settings fitted to the size (not leaves of 1,000 orders)
- B. The challenger of 'A stronger model takes over' with its exact settings, because it won the backtest
- C. A deep neural network, because small data need the most flexible model
- D. A stack of five models, because stacking always helps

**Your answer:**

**10.** Noor asks why LightGBM, which won the backtest (0.6222 against 0.6179), is not in use. Which answer is right?

- A. Because LightGBM is slower to train
- B. Because the team prefers simple models on principle
- C. Because the rule, written before the exam, required that the range of the AUC difference not lie entirely below 0 and that the floors and behavior tests pass; on the exam it scored 0.5702 against 0.7343 (range −0.1842 to −0.1450), failed the AUC floor and 6 of 12 behavior tests; so it is registered as the challenger and answers in the shadow, ready to be promoted if the shadow log shows it winning by the same rule
- D. Because its Leo's list on the exam was lower (79 against 76)

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

Start with question 1, the plan's question for this page. Answer it out loud, with a timer, in about two minutes, then compare with the model answer. Answer one more question out loud if time is left.

A few words that appear below:

- **Ablation table:** one change per row against a baseline, with the score used to choose and the final test; **baseline:** the simple reference every candidate is compared with.
- **Backtest:** testing a way of building a model on several past periods, each trained only on what came before; **exam:** the final test, opened once.
- **Boosted trees:** gradient boosting of decision trees (XGBoost, LightGBM, CatBoost); **neural network:** layers of weighted sums with bends, trained by gradient descent.
- **Learning curve:** a score against the number of training rows.

### Project deep dive

**1. Why did you choose this model, and which alternatives did you try?**

*The baseline and how you chose; three or four rows of the ablation table with numbers; the loss of the stronger offline model, early; the rule and the decision; what would change it. True rows only.*

**2. Your new model scores better offline but lost the final test. What do you tell your manager, and what do you do with it?**

*Both numbers with ranges; the reason, found in the data; the rule written before; keep the old one; the new one as a challenger in the shadow; the condition for trying again.*

### Machine learning

**3. Boosted trees or a neural network for a table of data?**

*Boosted trees first, with a linear baseline; the benchmark and its three reasons; when a network instead; the limits of the benchmark; tabular foundation models for small tables, to be tested.*

**4. How does the size of the data change the model you choose?**

*Small: few parameters, regularization, repeated cross-validation; medium: boosted trees; large: cost, histograms, graphics cards, networks for unstructured data; a learning curve to decide; settings tuned for a size.*

**5. What is an ablation study, and how do you keep it honest?**

*One change per row against a named row; the same data, split and code; the score used to choose apart from the final test; ranges; keep the losers; the decision with a rule written before.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The plan gives this iteration three:

| Bank | Question | Where the answer is |
|---|---|---|
| AI 310 | Gradient-boosted trees or a neural network on tabular data: which, and why? | Theory part 3 (the short answer, the benchmark of 45 datasets and its three reasons, its limits, tabular foundation models); rapid round question 12; interview question 3 and its model answer |
| ML 161 | How do you choose a model when the data are small, and when they are large? | Theory part 4 (the learning curve measured for this page, the rules of thumb by size, the recipe tuned for a size); interview question 4 and its model answer |
| ML 494 | Project deep dive: why this model, and which ablations did you run? | Theory parts 5 to 7 (model selection, the baselines, the ablation table of the phase and how to read it, the answer out loud); the template [`interview/ablation-table.md`](../../interview/ablation-table.md); interview questions 1, 2 and 5 and their model answers |

The rapid round also makes you answer again, against the clock, the questions that the other pages of the phase answered in full: how a tree splits ('A decision tree: the best question'), overfitting and pruning ('Grow the tree, then stop it'), forests ('A forest of random trees'), boosting against a forest ('Boosting on stumps', 'Gradient boosting for any loss'), the three libraries ('XGBoost, LightGBM and CatBoost'), feature importance ('Which features matter'), explainable models ('A model that must explain itself') and stacking ('Stacking and blending').

## Finish

1. Finish the notes file [`interview/mocks/154-trees-round.md`](../../interview/mocks/154-trees-round.md): the score of each question and the total out of 24, the deep-dive answer's time and score, **what went well**, your **three weakest moments** with the page that teaches each, and whether a weak moment of an earlier round came back. Put a reminder in your calendar to redo the questions that scored 0 after one day, three days and a week.

2. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 154 | [Review: trees and boosting](phase-13-trees-and-boosting/154-review-trees-and-boosting.md) | Review | 7/10 | 8/10 | 2027-07-28 |
```

3. Add the learning curve to the [scoreboard](../../docs/scoreboard.md), with your own numbers if you ran step 4.2 of the practice (put the next free number in the first column):

```
| N | 154 · Review: trees and boosting | Learning curve on the spring fold: logistic regression and two LightGBM recipes trained on 1,000 to 57,317 orders bought before March 2018 (5 random samples per size), scored on the 20,550 orders of March to May 2018 | LightGBM (leaves >= 1,000) median AUC 0.5000 / about 0.59 / 0.6780 / 0.6835 / 0.6894 at 1,000 / 3,000 / 10,000 / 30,000 / 57,317 orders | logistic regression 0.6507 / 0.6543 / 0.6581 / 0.6605 / 0.6604; the line wins 19 of 20 comparisons at 1,000 and 3,000 orders, the challenger's recipe wins all at 10,000 and more | `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/154-review-trees-and-boosting/small_and_large.py` |
```

4. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

5. Save a snapshot of your work in git (the project's history) and upload it. `git add -A` also takes your files in `interview/`:

```bash
git status
git add -A
git commit -m "Iteration 154: review of phase 13, a rapid round on trees, small and large data, the ablation table"
git push
```

**Phase 13 is over.** You can now find a tree's best question by sorting once and counting as you walk, grow a tree and stop it with brakes or pruning, and count Leo's list fairly when scores tie; walk trees level by level and depth first, find ancestors and write a tree as one line of text; grow a random forest and say what averaging fixes and what it cannot; build gradient boosting for any loss, with Newton leaves and early stopping, and say why it is called gradient boosting; race XGBoost, LightGBM and CatBoost on a rolling backtest and open their trees; replace a model through a gate written in advance, and keep the old one when the gate says no, with the challenger in the shadow and a decision record; tune without fooling yourself; read four kinds of feature importance for what each measures; build a credit model a person can read and price its clarity; stack models without leakage and see when a mix fails; and answer "why this model?" with an ablation table. If a quiz score was low on this page, the answers say where each idea was taught: reread that part before you move on.

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'A decision tree: the best question', theory part 9. For "≤ 7.5?" the Gini gain is 0.1607 and the entropy gain 0.2936; for "≤ 4.5?" the Gini gain is 0.1250 and the entropy gain 0.3113. Entropy uses a logarithm, which punishes a group like (6 on time, 1 late) harder than Gini's square, so it pays more for cutting off a pure group of four. On the whole training set, where one question clearly wins, both chose distance ≤ 263.6 km; on 1,000 random samples of 1,000 orders they agreed only 460 times, because small samples of rare late orders are full of near-ties.
*Why not the others:* A: entropy scores a side of one order without trouble (its impurity is 0). B: neither measure looks at the position of the threshold, only at the counts on each side. D: two different measures may rank near-equal questions differently; that is a fact about the measures, not a bug.

**2. D.** Taught in 'Grow the tree, then stop it', theory part 5 ("the shortsighted brake"). A brake judges a node by its best question alone. In the "exactly one of far and heavy" pattern, the first question on either input leaves both sides as mixed as before: its gain is zero, so the brake stops at the root. Growing fully and then pruning by the weakest link judges a whole branch, so the useful question one level down survives. On the shop the gain brake was the weakest of the four (0.6624 at its best).
*Why not the others:* A: `min_impurity_decrease` works for classification and regression trees alike. B: neither the brake nor pruning looks at the validation months while growing; only the choice of the brake's value or of α is made on validation. C: no brake removes inputs.

**3. B.** Taught in 'Drill: trees level by level', theory parts 2 and 8. Breadth-first takes nodes out of the queue in order of their depth, so the first leaf it meets is the nearest to the root, and it can stop there. Its memory is the widest level, O(w): on the lab's full tree, 524,288 nodes waited at once (4.33 MB of references). Depth-first holds only one path, O(h): 20 nodes there, but it may dive to the bottom of a deep branch before finding a shallow leaf elsewhere.
*Why not the others:* A: depth-first reaches *a* leaf first, not the nearest one, and its memory is O(h), not O(1). C: inorder gives a search tree's values sorted; it says nothing about depth. D: a stack makes the walk depth-first, not breadth-first.

**4. D.** Taught in 'A forest of random trees', theory part 9. R² compares the model's squared errors with those of "always predict the mean": 1 is perfect, 0 is no better than the mean, and 0.1897 means the forest removed about 19% of that error. Three inputs (distance, weight, promised days) leave most of the days of a delivery unexplained, and averaging trees cannot invent information the inputs do not carry; the forest's RMSE of 8.382 days beat the single tree's 8.422 and the line's 8.479 by a little.
*Why not the others:* A: R² is not a share of exact hits; days are rarely predicted exactly. B: the typical error is the RMSE, 8.382 days. C: any R² above 0 is better than the mean; 0.5 has no special meaning.

**5. B.** Taught in 'Boosting on stumps', theory part 8. With a 0/1 label the squared error of one order is at most 1, so a confident wrong score costs little; the log loss of 'Losses: how a model is punished' gives −ln 0.1 = 2.303 for the same order and grows without limit as the score goes to 0. That, and scores outside 0 to 1 (154 spring orders below 0), is why 'Gradient boosting for any loss' boosted the log loss to get chances.
*Why not the others:* A: the opposite; the squared error punishes it too little. C: AUC belongs to a whole set of orders, not to one. D: the two losses can prefer different models; only the ranking scores (AUC, Leo's list) ignore the scale.

**6. A.** Taught in 'Gradient boosting for any loss', theory part 4. The slope of |y − F| is −1 or +1, so each tree learns only the sign of the residual: where the prediction is too high and where too low. The leaf value then comes from the residuals themselves, as their median, and the model starts from the median of y. A parcel lost for a month weighs no more than a 3-day miss in where the trees split; one test planted a target of 1,000 among values from 0 to 10, and the absolute-error model moved by less than 1.
*Why not the others:* B: squared residuals are not a gradient of any of the page's losses. C: that is the squared error; with the absolute error the target of each tree changes. D: Newton steps on the log-odds are the log loss for yes/no labels.

**7. C.** Taught in 'XGBoost, LightGBM and CatBoost', theory parts 6 and 12. XGBoost and LightGBM learn a default direction at every question: missing values go to the side where the gain is larger, and the direction is stored in the tree (LightGBM's `default_left`). CatBoost's default `nan_mode="Min"` treats a missing value as smaller than every value, so it always falls on the "small" side of a question. On the made-up orders where every order without a distance was late, all three learned it (chances of 0.998 to 1.000).
*Why not the others:* A: none of the three needs a fill step; the course's logistic regression is the model that fills with the median. B: no library drops the rows by default. D: they do not treat a gap as 0; that would mix "no distance" with "zero kilometers".

**8. A.** Taught in 'A stronger model takes over', theory part 4. A tree's answer changes only when an input crosses one of its thresholds. An order whose weight sat right on a threshold crossed it with one gram and moved by 0.026. Steps learned from noise can go either way, so five more days moved 5.4% of the orders into riskier leaves. The logistic regression has one weight per input, so every order moves the same way over the whole range. Monotone constraints remove the wrong direction, not the flat steps.
*Why not the others:* B: like for like, both used the same three inputs. C: the tests use the exam orders and made-up changes to them, not training rows. D: LightGBM does not round inputs to kilograms; its histograms put close values in the same bin, which is a different matter.

**9. C.** Taught in 'Which features matter', theory parts 8 and 12. "Do we need it?" is feature selection, and the view for it is drop-column importance: train again without the column and score both on held-out orders, with a bootstrap range, because differences are small and noisy. If the column has a twin, drop both together or use a grouped permutation, or one twin will always look useless.
*Why not the others:* A: gain is counted on the training orders, favors many-valued columns and gave a column of pure noise 9.89% in an oversized model. B: SHAP explains one order's prediction, not what the model can do without the column. D: on training orders a column the model memorized looks important; `seller_late_rate` scored +0.0353 there and −0.0043 on validation.

**10. B.** Taught in 'Stacking and blending', theory part 12. A mix helps when its members are good and make different mistakes, and when the meta-model's weights, learned on earlier rows, still fit the rows it scores. When the world changes, the meta-model keeps trusting whoever was right before: on the exam, the stack (0.6151) inherited three members that ranked August backwards.
*Why not the others:* A: a meta-model learns weights from earlier rows; it cannot know which model will fail next. C: copies share their mistakes, so a mix of them is one model. D: scikit-learn's default split lets base models see the future on time-ordered data, the opposite of what pays.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. B.** Theory parts 5 and 6 (lesson 2), with 'Tuning without fooling yourself'. The best of many trials on the same folds fits their luck, more so the longer the search. Nested validation, where each outer block is scored by a winner chosen only on earlier blocks, measured the procedure at 0.6262, below the hand-made recipe's 0.6297, with a range entirely below 0. The honest row says "tuning: no reliable gain", and gives the exam (0.5866) next to it.
*Why not the others:* A: higher on all four folds of the same folds the search looked at is exactly the optimism nested validation removes. C: the rule kept the logistic regression; the tuned model did not even replace the challenger (rule B failed before the exam). D: a tuning step is a change like any other; an ablation table must keep it, especially when it did not help.

**2. D.** Theory part 1 (the row of 'A model that must explain itself') and part 6. Each rung gives up one thing (raw detail, combinations, shapes that go up and down, fine steps), and its range against the black box shows whether the cost is real: every one lies below 0. Two rungs that cannot be told apart (monotone LightGBM and the scorecard) leave the choice to other things: what a regulator and a refused client can read. The money (about 8% of the profit) is the business number of that table.
*Why not the others:* A: the scorecard lost 0.0213 of exam AUC, with a range below 0. B: the highest AUC is one column; the decision weighs clarity, rules and money too. C: an ablation table needs a baseline, here the black box at the top; any fixed reference works.

**3. B.** Theory part 1 (the row of 'Drill: ancestors and trees as text'). A binary tree marks a missing left or right child with `#`; a tree with any number of children has no left or right, so each node writes how many children follow, and the reader knows when a node's list ends. Sorting children by name makes the text the same for the same tree, so two versions are easy to compare.
*Why not the others:* A: "missing left child" means nothing when a node can have six children. C: inorder needs a left and a right side. D: 1,621 characters held all 97 categories and were read back to the same parents.

**4. C.** Theory part 3. The short answer, its reason (the benchmark of 45 datasets: "tree-based models remain state-of-the-art on medium-sized data (∼10K samples)", with three findings about smoothness, useless columns and rotation), when a network fits instead, and the newer option for small tables, to be tested rather than assumed.
*Why not the others:* A: networks win on images, text and sound; on typical tables the benchmark found the opposite. B: networks do learn from tables; they are rarely the best start. D: hardware changes the cost, not which family fits a table better; on our server the graphics card was not even faster on 57,317 rows.

**5. B.** Theory part 4. The line has three weights to estimate and 66 late orders to estimate them from; a boosted model has many leaves, each needing enough late orders to mean anything. The challenger's leaf brake was tuned for 57,317 orders; on 1,000 it forbids every question, so each tree is a single leaf and every order gets the same score: AUC 0.5000 in every sample.
*Why not the others:* A: no graphics card was used; LightGBM ran on 8 processor threads. C: every sample was scored on the same 20,550 spring orders. D: in each sample all three models learned from the same orders.

**6. C.** Theory part 6, lesson 3, with 'XGBoost, LightGBM and CatBoost'. Rows 7 and 10 add the same input to two models, so the pair separates "what the input does" from "what the model does with it". The trees stayed where they were (0.5701 against 0.5702), the line gained most of any change on the exam. The reason is the summer: 21.3% of exam orders had promises shorter than 13 days, the 5th percentile of training, and only the line can extend its slope there.
*Why not the others:* A: the slack helped both models on the backtest (0.6235 and 0.6412) and the line on the exam. B: both were trained on the same 77,867 orders. D: the logistic regression never saw the summer; it was trained before June.

**7. A.** Theory part 7, the five moves and the honest frame. The interviewer listens for a baseline, numbers with their comparisons, the loss said plainly, a decision by a rule written before, and what would change it.
*Why not the others:* B: a reputation is not a reason, and "good" is not a number. C: rows without numbers cannot be checked or compared. D: validation numbers are what you chose on; the exam is the result, and hiding it is the weakness interviewers dig for.

**8. D.** Theory part 3, "the limits of that answer". The benchmark's own section 3 lists its choices; our data break several of them, and our exam asked a question (promises below the training range) that an average over other tables cannot answer.
*Why not the others:* A: replacing the exam by the backtest would be choosing on the months the trees won; the exam was fixed in advance precisely to avoid that. B: the benchmark compared tree-based models (XGBoost, random forests) with deep learning models. C: it compared accuracy after a search over settings, and noted trees' speed as an extra advantage.

**9. A.** Theory part 4 (the table of rules and the learning curve) and part 5 (baselines). 120 late orders are small data: few parameters, regularization, ranges from repeated cross-validation, and a learning curve to see whether collecting more would help. Boosted trees and a tabular foundation model are candidates to test against that baseline, with settings fitted to 2,000 rows.
*Why not the others:* B: the challenger's leaves of 1,000 orders would allow at most one question on 2,000 orders; a recipe is tuned for a size and a place. C: small data need fewer parameters, not more. D: a stack trains every member several times and needs data for the meta-model; on 2,000 rows it multiplies the noise.

**10. C.** Theory parts 5 to 7, with 'A stronger model takes over' and ADR 0005. The backtest chose the candidate; the rule, written before, decided on the exam: condition a (AUC range) failed, b (Leo's list, 79 against 76, range −9.0 to +14.0) passed, c (floors) and d (behavior tests) failed. Any one failure was enough. The challenger is kept, scored in the shadow, with written conditions for trying again.
*Why not the others:* A: LightGBM trained in about a second; cost was not the reason. B: the phase spent thirteen pages trying to replace the line; the decision came from the numbers, not a principle. D: its Leo's list was higher, 79 against 76, and that condition passed.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud.

#### 1. Why did you choose this model, and which alternatives did you try?

A model answer cannot be your project: your rows, your numbers and your decision must be real. What follows is the **shape**, with the course project as a clearly marked example, the one in [`interview/ablation-table.md`](../../interview/ablation-table.md).

- **The frame.** "In a course project, a late-delivery model on public marketplace data, the baseline was a logistic regression on three inputs: distance, weight, promised days. The project chose on a rolling backtest of four three-month blocks, each trained only on earlier orders, and opened a summer exam once per decision, with a rule written before."
- **The path, three or four rows.** "One decision tree ranked the spring months better, 0.687 against 0.660; a forest and boosting about the same, 0.693; LightGBM with leaves of at least 1,000 orders won the backtest, 0.622 against 0.618. The biggest gain on the backtest came from inputs, not models: the promise compared with the usual time for the distance, the seller's past, states and category took it to 0.641. Tuning added nothing that survived nested validation."
- **The honest result.** "On the exam every model with trees lost: LightGBM 0.570 against 0.734, the whole range of the difference below zero, and it failed six of twelve behavior tests."
- **The reason and the decision.** "In the summer the shop shortened its promises below anything in training; a tree stays flat outside the values it learned, the line keeps its slope. The rule said no: the logistic regression stays in use, LightGBM is registered as the challenger and answers in the shadow."
- **What would change it.** "Promises back inside the training range with the challenger ahead in the shadow log by the same rule, or retraining often enough that the model always sees promises like the ones it scores."

With a real job project, keep the five moves and replace every number by your own; say what was yours and what was the team's.

#### 2. Your new model scores better offline but lost the final test. What do you tell your manager, and what do you do with it?

- **Both numbers, with ranges, in the first sentence.** "It won the backtest by 0.004 (0.6222 against 0.6179) and lost the exam by 0.164, with the whole range of the difference below zero."
- **The reason, found in the data, not guessed.** For us: 21.3% of exam orders had promises shorter than 13 days, the 5th percentile of training; the trees did not move for 18.1% of the orders when the promise shrank by five days.
- **The rule, written before, and its verdict.** Keep the model in use. A gate that can say no is the point of having one.
- **What happens to the new model.** Registered as a challenger, scored in the shadow on live requests, compared by the same rule when outcomes arrive; one command promotes it, one command rolls back.
- **When to try again, measurably.** A season inside the training range, an input that wins both tests, monotone trees that pass the behavior tests, or more frequent retraining.
- **What it cost and what it saved.** A season of work; a summer of worse calling lists avoided; a gate, a shadow and a decision record that the next candidate will use.

#### 3. Boosted trees or a neural network for a table of data?

- **Short answer.** Boosted trees first, with a logistic regression as the baseline, on a typical table of thousands to tens of thousands of rows with columns of different kinds.
- **Why.** Grinsztajn, Oyallon and Varoquaux (NeurIPS 2022, Datasets and Benchmarks): on 45 datasets, tree-based models remained state of the art on medium-sized data (about 10,000 rows), even without counting their speed. Three reasons: real targets are irregular and networks prefer smooth answers; useless columns hurt plain networks more; a table's columns have meanings, while a plain network mixes them (it is rotationally invariant) and a tree asks about one column at a time.
- **When a network.** Images, text, sound or long sequences; very large data where its flexibility pays; a table that is one part of a larger network trained end to end.
- **Limits.** The benchmark left out time series, cut training to 10,000 rows, removed missing values and balanced classes; it says what to start with. On our orders, trees lost a regime change to a line, a question any flexible model must be tested on.
- **Newer.** Tabular foundation models such as TabPFN (Nature, 2025) are reported to beat tuned boosting on tables of up to 10,000 rows; I would test one against my baseline on the same split before claiming anything.

#### 4. How does the size of the data change the model you choose?

- **What "small" means.** Too few examples, above all of the rare class, for the pattern: 1,000 of our orders hold about 66 late ones.
- **Measured.** On our spring fold, the logistic regression won 19 of 20 comparisons with the two LightGBM recipes at 1,000 and 3,000 orders (0.6507 against 0.5857 at 1,000); the challenger's recipe won every sample from 10,000 orders up (0.6894 against 0.6604 with all 57,317). The line was flat, the trees still rising: more data would help the trees, not the line.
- **Small.** Few parameters, strong regularization, a few inputs chosen with the business, repeated cross-validation with ranges; a tabular foundation model is worth a test.
- **Medium.** Boosted trees with early stopping, the linear model as the baseline; watch extrapolation and leakage.
- **Large.** Cost becomes a decision: histogram methods, many threads or a graphics card (ours paid off only at a million rows), sampling for experiments; networks for unstructured inputs.
- **Always.** Settings are tuned for a size (leaves of 1,000 orders gave a coin on 1,000 orders); draw the learning curve on your own data instead of trusting a rule.

#### 5. What is an ablation study, and how do you keep it honest?

- **Definition.** Change one part of a model at a time, everything else equal, and measure the score before and after; the table of such changes shows what each part is worth.
- **Honest.** Row 0 is the baseline, measured with the same data, split and code; one change per row, with the row it is compared with; the score used to choose kept apart from the final test, opened once; a range for the important differences; the business number and the cost next to the model number; the losers and dead ends kept; the decision with its rule written before.
- **Example.** Our rows 7 and 10 added the same input to two models; only the pair could show that the input helped the line on the exam (0.6420) and not the trees (0.5701).
- **Trap.** Credit for "the model" when the inputs also changed, or a tuned score that is the best of many trials on the same folds.

### Answers: practice

Every number below is quoted from the page in brackets, where its command is. Score each answer by its **Must say** points (theory part 2): 2 if you said them all with a correct number in about 35 seconds, 1 if the core was right but something was missing or slow, 0 if wrong or blank.

**1. How does a decision tree choose where to split?** ('A decision tree: the best question')

- **Must say:** (1) it tries every column and every threshold between neighboring values, and keeps the question with the largest gain: the impurity of the group minus the weighted impurity of the two sides; (2) impurity is Gini, 1 − Σp², or entropy, −Σ p log₂ p, for classes, and the variance for numbers; (3) it sorts each column once and walks with running counts, O(n log n) per column instead of O(n²); greedy, one node at a time.
- **Orbit's number:** first question distance ≤ 263.634 km (near 4.25% late, far 8.80%); the walk 24.3 ms against 550 s for trying every threshold.

**2. Why does a single tree overfit, and how do you stop it?** ('Grow the tree, then stop it')

- **Must say:** (1) left alone it keeps splitting until every leaf is pure, learning noise; (2) brakes while growing (`max_depth`, `min_samples_leaf`, `min_samples_split`, `min_impurity_decrease`) or cost-complexity pruning afterwards (cost = impurity + α × leaves, cut the weakest link); (3) the brake's value is chosen on validation; a gain brake can be shortsighted.
- **Orbit's number:** full tree 6,906 leaves, AUC 1.0000 on its own orders and 0.5204 on the spring; depth 5: 0.6874.

**3. What makes the trees of a random forest different, and what does averaging fix?** ('A forest of random trees')

- **Must say:** (1) each tree learns from a bootstrap sample (n rows drawn with replacement, about 37% left out) and looks at a random subset of the columns at every question; (2) averaging cancels their different mistakes, so it cuts variance: ρσ² + (1 − ρ)σ² ÷ B, the shared part ρσ² stays; (3) more trees never overfit, they only cost time; the out-of-bag rows give a free score for the same period, not for the future.
- **Orbit's number:** one tree's chance moved 0.0495 when 1% of orders changed; forest 0.6926 on the spring, 0.5071 on the exam: a mistake all trees share does not average out.

**4. In gradient boosting, what does each new tree learn? Forest or boosting?** ('Boosting on stumps', 'Gradient boosting for any loss')

- **Must say:** (1) each tree fits the negative gradient of the loss at the current predictions: the residual y − F for the squared error, y − p for the log loss, and is added shrunk by the learning rate; (2) a forest grows deep trees side by side and averages (cuts variance); boosting grows small trees in sequence and adds (cuts bias), and can overfit, so the number of trees is chosen on validation; (3) a forest is easy to parallelize and hard to break; boosting is usually stronger after tuning.
- **Orbit's number:** spring: boosting 0.6929, forest 0.6926, range −0.0052 to +0.0059 (not told apart); boosting's log loss 0.3140 against 0.3181.

**5. Which settings of gradient boosting matter most, and how do you choose the number of trees?** ('Gradient boosting for any loss', 'XGBoost, LightGBM and CatBoost', 'Tuning without fooling yourself')

- **Must say:** (1) the learning rate and the number of trees together (halve the rate, about double the trees); the size of the trees (depth or leaves) and the leaf brake (rows per leaf); row and column sampling; (2) the number of trees by early stopping on held-back rows, earlier months for data in time; (3) a search with a budget, judged by nested validation, compared with a hand-made recipe.
- **Orbit's number:** the leaf brake mattered most for LightGBM: leaves of at least 1,000 orders 0.6222 on the backtest against 0.6122; column sampling moved it most (0.5750 to 0.6160).

**6. XGBoost, LightGBM and CatBoost in one line each.** ('XGBoost, LightGBM and CatBoost')

- **Must say:** (1) XGBoost: leaf weights and gains from the gradient and the curvature, −G ÷ (H + λ), with a penalty; trees level by level to a depth; (2) LightGBM: histograms, trees grown leaf by leaf, GOSS and EFB, categories split into two groups; fastest to train on one thread; (3) CatBoost: symmetric trees (one question per level), ordered target statistics for categories, ordered boosting; fastest to predict, slowest to train; start it from the average.
- **Orbit's number:** with one shared recipe the three were within 0.0074 on the backtest (0.6122 to 0.6196); CatBoost predicted 20,550 orders in 5.4 ms against LightGBM's 311.1 ms.

**7. Can a tree model extrapolate?** ('Grow the tree, then stop it', 'XGBoost, LightGBM and CatBoost', 'A stronger model takes over')

- **Must say:** (1) no: a tree is a step function, flat beyond the last threshold it learned, and a sum of trees is a sum of such steps; (2) a value outside the training range gets the prediction of the nearest edge; (3) check it with behavior tests and a range check; remedies: inputs that stay in range (a ratio, a difference), monotone constraints (which remove the wrong direction, not the flatness), retraining, or a linear part.
- **Orbit's number:** 21.3% of exam orders promised fewer than 13 days, the 5th percentile of training; five fewer days left the challenger's chance unchanged for 18.1% of orders.

**8. Do trees need scaled inputs? Missing values and categories?** ('A decision tree: the best question', 'XGBoost, LightGBM and CatBoost')

- **Must say:** (1) no scaling: a threshold question is the same whatever the unit; (2) missing values: scikit-learn's trees, XGBoost and LightGBM learn which side they go to at each question; CatBoost treats them as the smallest value by default; (3) categories: one-hot, LightGBM's two-group split of values sorted by G ÷ H, CatBoost's ordered target statistics; a target statistic computed on the same rows leaks.
- **Orbit's number:** a seller's late share computed on the same rows: 0.8011 on the training orders, 0.6498 on the spring (0.6678 without it).

**9. Which feature importance do you trust, and for what?** ('Which features matter')

- **Must say:** (1) gain: free, training rows only, favors many-valued columns; (2) permutation on held-out rows for debugging; drop-column with a range for "do we need it"; SHAP for explaining one decision (it adds up to the score exactly); (3) none of them says what would happen if we changed the world: that needs an experiment.
- **Orbit's number:** noise got 9.89% of the gain in an oversized model; `seller_late_rate` was second by gain and −0.0043 by permutation on the spring.

**10. When does stacking pay, and when does it not?** ('Stacking and blending')

- **Must say:** (1) a meta-model learns how to combine base models from their out-of-fold predictions; (2) it pays when the models are good and different and the world stays the same; it fails when the world changes, because it trusts whoever was right before; (3) for data in time the out-of-fold predictions must be built forward; scikit-learn's default split leaks the future.
- **Orbit's number:** stack 0.6550 on the backtest against 0.6179; 0.6151 on the exam against 0.7343, no hedge.

**11. A bank must tell refused clients why. Would you use boosted trees?** ('A model that must explain itself')

- **Must say:** (1) measure the cost of clarity with a ladder: black box, readable inputs, additive, monotone, scorecard, with ranges; (2) a scorecard or a monotone boosted model gives stable reason codes that never punish a better value; the black box can stay as a challenger; (3) the rules ask for the principal reasons of a refusal (in the United States, Regulation B) and treat credit scoring as high-risk in the European Union's AI Act; check fairness by group.
- **Orbit's number:** black box 0.7829, monotone LightGBM 0.7652, scorecard 0.7616; clarity cost about 8% of the profit.

**12. Boosted trees or a neural network for a table of data?** (this page, theory part 3)

- **Must say:** (1) boosted trees first on a typical table, with a linear baseline; (2) the reasons: a benchmark of 45 datasets found trees ahead on medium-sized data, because targets are irregular, useless columns hurt networks more, and columns have meanings a network mixes away; (3) a network for images, text, sound, sequences or very large data; tabular foundation models are reported to win on small tables, to be tested.
- **Orbit's number:** our trees lost the summer to a line, a reminder that the family that wins on average must still pass your own exam.

**Your total: ___ / 24.** Write it into the notes file, with the questions that scored 0.

---

<!-- nav:start -->
**Previous:** [153 · Drill: ancestors and trees as text](153-drill-ancestors-and-trees-as-text.md) · **Next:** [155 · Function calling](../phase-14-agents/155-function-calling.md) · [Phase 13: Trees, forests and boosting](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 9 iterations)
<!-- nav:end -->
