# 148 · A stronger model takes over

`ML` · `Evolve` · [Phase 13: Trees, forests and boosting](README.md) · 30 minutes

**Goal:** try, for real, to replace the late-delivery model (the course's logistic regression) with boosted trees (LightGBM), the way a careful team replaces a model in production: write the rule before opening the exam, choose the candidate on the rolling backtest, compare like with like on the same exam with honest ranges, put the candidate through the floors and the behavior tests, register it, let it answer in the shadow of the old model through the same service, and write the decision down. The title of this page was the plan. The numbers said no: LightGBM wins the earlier months (backtest AUC 0.6222 against 0.6179) and loses the summer exam (0.5702 against 0.7343, range of the difference −0.1842 to −0.1450). So the gate keeps the old model, LightGBM joins as the **challenger**, and the product now has everything it needs for the day a challenger does win.

**You will learn:** what a model replacement checks and in what order; why the rule must be written before the exam, and the like-for-like comparison (same inputs, same split, same exam, same scores); the paired range of a difference, read out loud, and the fair count of Leo's list when scores tie; why the business number (Leo's list) and the ranking number (AUC) can disagree, and what calibration adds; the floors and the behavior tests as a **regression test for a model**, and how a tree breaks the directional rules that a straight line keeps; **champion and challenger** in the registry, and a rollback in one command; a **shadow deployment** inside the service, what it costs in milliseconds and memory, and the exam replayed as live traffic; a **decision record**; and the answer to "you have a new model that scores better offline: what do you check before replacing the old one?".

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **The late-delivery model:** the course's model that gives every order a chance of arriving late, from three inputs: `distance_km` (seller to customer), `weight_kg` and `promised_days` (days from the purchase to the promised day). It is a **logistic regression** (a weighted sum of the inputs turned into a probability by the sigmoid, 'Logistic regression by hand') inside a scikit-learn **pipeline** (fill the gaps with medians, put the columns on one scale, the model).
- **The exam:** the 18,603 orders of June to August 2018 (672 late), scored by a model trained on the 77,867 orders before 1 June 2018, and opened once per decision ('An honest exam: validation').
- **AUC, Leo's list, ECE:** **AUC** is the chance that a random late order gets a higher score than a random on-time order (0.5 = a coin); **Leo's list** is the riskiest 5% of the orders (930 on the exam), whom Leo's support team calls, and "caught" is how many of them were late; the **ECE** (expected calibration error) is the average gap between the predicted and the real share of late orders, over ten bins of equal size ('Is 70% really 70%? Calibration').
- **Boosted trees, LightGBM:** a model built as a sum of many small trees (chains of yes-or-no questions), each fit to what the trees before it still get wrong ('Gradient boosting for any loss'); **LightGBM** is the boosting library from Microsoft that 'XGBoost, LightGBM and CatBoost' raced.
- **Rolling backtest:** testing a way of building a model on several past periods, each time training only on what came before; here four blocks of three months, June 2017 to May 2018 ('XGBoost, LightGBM and CatBoost').
- **Registry, alias, service:** MLflow's **model registry** keeps numbered versions of a model; an **alias** such as `@champion` is a movable name for one version ('Which model is the real one? A registry'); the **service** is the web program that answers `POST /predict` with the champion's probability ('A prediction service').
- **Paired bootstrap range:** draw the exam's orders again with replacement many times, score both models on each draw, and keep the middle 95% of the differences ('Is the difference real?').

> **From Olu, engineer on call:** Everyone says the new tree model "scores better", and someone wants to switch it on next Monday. When a model goes wrong nothing crashes, it quietly gives worse numbers, and I am the one who gets the call at night. Before it answers a single customer, show me that it is better on the same test the old one passed, that it follows the same rules, what it costs in speed, and how we switch back with one command. And if it is not better, write that down, so we do not have this argument again next month.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Train both models, run the gate, register the challenger, switch on the shadow | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Eight come from the pages this replacement stands on: 'Tests for machine learning code' (the kinds of behavior test), 'Which model is the real one? A registry' (aliases, the SHA-256 check), 'A prediction service' (the strict request), 'One feature, two codes: training-serving skew' (the guard test), 'XGBoost, LightGBM and CatBoost' (why the trees lost the summer, early stopping inside each block) and 'A forest of random trees' (the out-of-bag score). Two come from further back: 'Precision and recall' (the precision of Leo's list) and 'Is 70% really 70%? Calibration' (calibration against ranking). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 148` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

**1.** *(review: 'Tests for machine learning code')* That page took three kinds of behavior test (tests of what a trained model does) from the CheckList paper. Which three?

- A. Unit tests, integration tests and end-to-end tests
- B. Accuracy, precision and recall
- C. Directional expectations (change one input, the probability must move one way), invariances (changes that must not move it, such as the order's id) and minimum functionality (exam scores above floors written down in advance)
- D. Smoke tests, data tests and load tests

**Your answer:**

**2.** *(review: 'Which model is the real one? A registry')* What is an **alias** such as `@champion` in MLflow's model registry?

- A. A copy of the model file under a second name
- B. A movable name that points at one version; moving it to another version changes which model is used, while the versions themselves never change
- C. The newest version, chosen by MLflow automatically
- D. A stage such as Staging or Production, which a version moves through

**Your answer:**

**3.** *(review: 'Which model is the real one? A registry')* Before `load_in_use()` loads a model file from the cache, it compares the file's SHA-256 with the version's tag `model.sha256`, and refuses a file that does not match. Why so strict?

- A. To make loading faster
- B. A model file is a pickle (Python's format for saved objects), and loading a pickle can run code hidden in it; a file that is not exactly the registered one must not be loaded
- C. Because MLflow deletes files that are not checked
- D. To find out which library version wrote the file

**Your answer:**

**4.** *(review: 'A prediction service')* A client sends an order with the field `"weight": 2500` instead of `"weight_g": 2500`. What does the service answer, and why was it built that way?

- A. 200 with the weight read correctly: Pydantic guesses the field
- B. 200, and the unknown field is ignored
- C. 500, because the code crashes
- D. 422 with the reasons: `extra="forbid"` refuses an unknown field, and `weight_g` is required; ignoring the typo would have scored the order with the median weight in silence

**Your answer:**

**5.** *(review: 'XGBoost, LightGBM and CatBoost')* On that page's backtest the best boosted models beat the course model, and on the summer exam every boosted candidate's paired range lay entirely below 0. Which mechanism did the page give?

- A. The libraries had a bug in the summer months
- B. The exam's promises were shorter than almost anything in training (21.3% of exam orders below the training's 5th percentile of 13 days), and a tree is a step function that stays flat outside the values it learned, while the logistic line keeps its slope
- C. The exam had too few late orders to score anything
- D. The boosted models were not given the distance

**Your answer:**

**6.** *(review: 'XGBoost, LightGBM and CatBoost')* In that lab's backtest, how was the number of trees chosen for a block, for example the block March to May 2018?

- A. By early stopping on the three months before the block (December to February), held back from a first fit; then the model was trained again on all of the block's training orders with that number of trees
- B. By early stopping on the block itself
- C. Always 100 trees, the default
- D. By the best exam score

**Your answer:**

**7.** *(review: 'One feature, two codes: training-serving skew')* `tests/test_delivery_consistency.py` scans every Python file under `src/orbit` with `ast` (Python's module that reads code as a tree of parts). What does it look for?

- A. Functions without comments
- B. Imports of libraries that are not installed
- C. Signs of feature logic (the trigonometry of a distance, a radius of the Earth, the SQL that places zip areas or counts promised days) anywhere outside `features.py`, so that no second code for an input can appear unnoticed
- D. Lines longer than 100 characters

**Your answer:**

**8.** *(review: 'A forest of random trees')* The forest's out-of-bag score (each tree judged on the training rows it never saw) was an AUC of 0.6134. Why could it not stand in for an exam on later months?

- A. The out-of-bag rows come from the same months as the training rows; it says how the forest does on more orders like those, not on months that come later and may behave differently
- B. Because it is always too optimistic by exactly 0.1
- C. Because out-of-bag scores only work for regression
- D. Because the forest had too few trees

**Your answer:**

**9.** *(review: 'Precision and recall')* Leo's list of 930 calls catches 76 late orders. A new model catches 79 with the same 930 calls. How does the list's precision (the share of called orders that were really late) change?

- A. From 76% to 79%
- B. It stays the same, because the number of calls is the same
- C. From 11.3% to 11.8%
- D. From 8.17% to 8.49% (76 ÷ 930 and 79 ÷ 930): three more useful calls out of 930

**Your answer:**

**10.** *(review: 'Is 70% really 70%? Calibration')* A new model has a slightly lower ECE than the old one (0.0518 against 0.0535) but a much lower AUC. Can its better calibration make up for the worse ranking on Leo's list?

- A. No: Leo's list depends only on the order of the scores (which orders are riskiest); calibration says whether a probability can be read as a share of late orders, and a well-calibrated model can still rank badly
- B. Yes: a lower ECE always means more late orders on the list
- C. Yes, because ECE and AUC measure the same thing
- D. No, because ECE cannot be computed for trees

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a replacement is, the rule written first, the candidate chosen on the backtest, the exam once with paired ranges and the fair count, the floors and the behavior tests, champion and challenger in the registry, the shadow inside the service, the decision record, and the checklist that answers Olu. Every new word is explained the first time it appears. Every number comes from a run on this server: the commands are in the practice, and their full output in [`labs/148-a-stronger-model-takes-over/results.md`](../../labs/148-a-stronger-model-takes-over/results.md).

### 1. A replacement is a decision, not a score

A **model replacement** means that the model whose answers people use is swapped for another. For Orbit that is concrete: Leo's team calls 930 customers a morning from the model's list, Priya's checkout shows a warning from its probability, and every answer of the service carries the version that made it. A better number in a notebook is not a replacement. A replacement is a decision with three parts: *is the new one really better, on what matters to the people who use it?*, *does it behave safely?*, and *can we see it work and undo it?*

An everyday picture: a football club does not put a new goalkeeper in the cup final because he saved more penalties in training. He plays the same kind of match, against the same kind of shots, the coach decides beforehand what "better" means, and the old keeper stays on the bench, ready to come back.

The plan of this phase expected boosted trees to take over (this page's title). The earlier pages warned that it might not happen: 'A decision tree: the best question' found that the summer of 2018 flipped the meaning of distance, and 'XGBoost, LightGBM and CatBoost' found that no boosted candidate came close on the exam, because the shop's promises shrank below anything in training (21.3% of exam orders promised fewer than 13 days, the training's 5th percentile) and a tree stays flat outside the values it learned. This page does the replacement properly anyway, in the product, because the steps are the same whatever the answer, and because the gate has to be built before a challenger that does win comes along.

### 2. The rule first, and like for like

**Like-for-like comparison** means that the two models differ in one thing only, the thing being decided. Here that is the kind of model. So: the same three inputs (no new input sneaks in with the new model; an input would be a separate decision, through `features.py`), the same split by time, the same exam, the same scores computed by the same code. If LightGBM also got the seller's history, a win could come from the input, not from the trees, and the decision would be about the wrong thing.

**The rule is written before the exam is opened.** Each look at the exam that changes a choice leaks a little of the exam into the model, and after enough looks the "winner" is the one that got lucky on these 18,603 orders ('An honest exam: validation'). The phase fixed this protocol before 'XGBoost, LightGBM and CatBoost' ran, and `labs/148-a-stronger-model-takes-over/decide.py` prints it as its first step:

1. The candidate is the LightGBM recipe with the highest mean AUC on the rolling backtest, with the course's three inputs.
2. On the same exam, LightGBM becomes the champion only if **all four** hold:
   a. the 95% paired bootstrap range of AUC(candidate) − AUC(champion) does not lie entirely below 0;
   b. the 95% paired range of Leo's list (fair count), candidate − champion, does not lie entirely below 0 (it does not fall below the champion's 76 by more than the range);
   c. the floors of `checks.py`: exam AUC ≥ 0.70 and Leo's list ≥ 50;
   d. the behavior tests of 'Tests for machine learning code' pass.
3. Otherwise it is registered as the challenger and scored in the shadow, and a decision record says why.

Notice what the rule does *not* ask: it does not ask the candidate to be better by a lot. It asks that the data cannot show it is worse. A replacement that is only "not worse" is still worth it when the new model brings something else (cheaper, faster, easier to retrain); this rule leaves that door open.

**The candidate, chosen on the backtest.** 'XGBoost, LightGBM and CatBoost' measured several LightGBM recipes with the three inputs, mean AUC over the four blocks: at least 1,000 orders per leaf ("the best single change") 0.6222; monotone constraints 0.6194; the shared recipe 0.6122; the last six months only 0.6099. So the candidate is the first: learning rate 0.05, at most 15 leaves per tree, `min_child_samples=1000` (a leaf must hold at least 1,000 training orders), the number of trees chosen by early stopping on the three months before the cut. The monotone variant had a higher Leo's list on the backtest (164.5 against 156.0), and it will come back in part 4; but the rule ranks by AUC, and it was written before anyone looked.

That recipe now lives in the product: `src/orbit/models/delivery/boosted.py`, behind a new field of `Settings`, `model_kind` (`"logistic"`, the default, or `"lightgbm"`). It returns a scikit-learn `Pipeline` with one step, `"model"`, so that everything downstream (joblib files, the registry, the service) works unchanged. LightGBM needs no fill step: at every question it learns which side the unknown values go to (476 orders have no distance), where the logistic pipeline fills them with the training median. Run through the product's own `train()` on the four blocks, it reproduces the lab's numbers to the last digit:

| Model | Jun–Aug 2017 | Sep–Nov 2017 | Dec 2017–Feb 2018 | Mar–May 2018 | Mean AUC | Leo (fair, mean) |
|---|---|---|---|---|---|---|
| champion (logistic) | 0.6145 | 0.6031 | 0.5935 | 0.6604 | **0.6179** | 151.5 |
| candidate (LightGBM; 13, 12, 54, 17 trees) | 0.5997 | 0.5713 | 0.6285 | 0.6894 | **0.6222** | 156.0 |

The candidate wins two blocks of four, the last two, and the mean. Offline, it "scores better". This is the moment of Olu's ticket.

### 3. The exam, once: paired ranges, the fair count, calibration

Both models are trained on the 77,867 orders before 1 June 2018 and scored once on the exam:

| | champion (logistic) | candidate (LightGBM, 95 trees) |
|---|---|---|
| exam AUC | 0.7343 | 0.5702 |
| Leo's list, fair count (of 930 calls) | 76 | 79 |
| ECE / Brier score | 0.0535 / 0.03729 | 0.0518 / 0.03942 |
| the order to Recife / to Campinas (made up) | 0.320 / 0.077 | 0.232 / 0.056 |

**The paired range of a difference.** Write Δ = AUC_cand − AUC_champ, "delta equals the candidate's AUC minus the champion's". On the exam, Δ = 0.5702 − 0.7343 = −0.1641. One exam is one draw of luck, so the bootstrap draws 18,603 orders with replacement 1,000 times, scores *both* models on each draw (so an order that is easy for both stays easy for both), and computes Δ each time. Sorting the 1,000 values and keeping the 25th and the 975th gives the 95% range: **−0.1842 to −0.1450**. The whole range lies below 0, so condition a fails: the data say, clearly, that the candidate ranks worse on this exam. The same for Leo's list: +3.0, range **−9.0 to +14.0**. The range holds 0 on both sides, so condition b passes: three more catches out of 930 could be luck either way.

**The fair count of Leo's list.** A tree gives every order that lands in one leaf the same score, so many orders can tie exactly at the cut of the list. Taking the tied orders in table order (oldest first), as the old `caught_in_top()` did, rewards whichever late orders happen to come first: on 'Grow the tree, then stop it' a depth-1 tree "caught" 339 by table order and 128.7 by a fair count. The product's `evaluate()` now counts fairly, with `fair_caught()` of `evaluate.py`:

caught = L_above + places × (L_at ÷ N_at), with places = k − N_above

Read it out loud: "caught equals the late orders above the cut, plus the places left on the list times the share of late orders among the orders tied at the cut". Here k is the length of the list (930), N_above the orders with a score above the cut, L_above the late ones among them, N_at the orders exactly at the cut and L_at the late ones among them. Worked example: scores 0.9, 0.5, 0.5, 0.5, 0.1 with labels late, late, on time, on time, on time, and a list of k = 2. The cut is 0.5. Above it: one order, late, so L_above = 1 and N_above = 1; places = 2 − 1 = 1. At the cut: three orders, one late, so L_at ÷ N_at = 1/3. Caught = 1 + 1 × 1/3 = 1.33. Table order would have taken the first 0.5, which is late, and said 2. It is the expected count if the tied orders were called in a random order. The logistic regression gives almost every order its own score, so there are no ties: its count stays exactly 76, an integer, and every earlier page prints what it printed before. (`caught_in_top()` keeps table order as its default, because three labs of this phase print that unfair number on purpose; `caught_in_top(..., ties="fair")` gives the fair one.)

**When the business number and the ranking number disagree.** The candidate catches 3 more late orders on Leo's list and its list is cheaper (with the prices of 'The threshold is a business decision': saving R$ 485 against calling nobody, the champion R$ 290), yet its AUC is far lower. Both are true. AUC judges the *whole* ranking of 18,603 orders; Leo's list looks only at the top 930. The candidate's top is about as good; its order below the top is close to a coin. That matters the day Leo's team gets more callers, or Priya's checkout warns from a threshold lower down. This is why the rule asks for both, and why "the business metric went up" alone is not a reason to replace.

**Calibration** asks whether a probability of 8% means 8 late orders in 100 ('Is 70% really 70%? Calibration'). The candidate is slightly better calibrated (ECE 0.0518 against 0.0535). Calibration and ranking are separate properties: a model can promise honest shares and still put the wrong orders on top. The rule did not need calibration to decide; a decision record still writes it down, because the checkout shows the number itself to shoppers.

### 4. A regression test for a model: the floors and the behavior tests

In ordinary software, a **regression test** checks that a change did not break what worked before. A **regression test for a model** is the same idea for a new version: a fixed set of checks that every version must pass, so that it cannot quietly be worse than the one it replaces. The course already has them, written before any candidate existed ('Tests for machine learning code'): the floors (exam AUC ≥ 0.70, Leo's list ≥ 50) and the behavior tests (rules the answers must follow whatever the exact numbers). They now run on any kind of model: `ORBIT_MODEL_KIND=lightgbm uv run pytest tests/test_delivery_data_and_behavior.py` trains the candidate instead of the champion and runs the same twelve tests. The champion passes 12 of 12. The candidate fails 6:

| Behavior test | champion | candidate (LightGBM) |
|---|---|---|
| 5 more promised days lower the chance, for every order | 100% down (median −0.0190) | 89.9% down, 4.7% unchanged, **5.4% up** |
| 5 fewer promised days raise it, for every order | 100% up (median +0.0238) | 73.5% up, **18.1% unchanged**, 8.3% down |
| 1,000 km farther raises it, for every order | 100% up (median +0.0922) | 97.1% up, 1.8% unchanged, 1.1% down |
| one gram more moves it by less than 0.0001 | largest move 0.00000 | largest move **0.02626** |
| exam above the floors | 0.7343, 76 | AUC 0.5702 < 0.70 |
| beats a model that knows nothing (AUC > 0.6) | 0.7343 | 0.5702 |
| the id, column order, row order, one order alone change nothing; every input is used | pass | pass |

Each failure tells the same story about the shape of a tree. A tree is a **step function**: its answer changes only when an input crosses one of its thresholds. Five fewer promised days for an order already near the bottom of the training range crosses no threshold, because the trees never saw such short promises: 18.1% of exam orders did not move at all. That is the mechanism of the summer, caught by a test, without looking at a single label. One gram more moved one order by 0.026, because its weight sat right on a threshold. And 5.4% of orders got *more* likely late with *more* days, because the steps learned from noise go both ways. The logistic regression passes by construction: one weight per input, one direction over the whole range.

**Monotone constraints** are LightGBM's way to forbid a wrong direction (`monotone_constraints=[1, 0, -1]`: the chance may only rise with distance, is free in weight, may only fall with promised days). The monotone variant of 'XGBoost, LightGBM and CatBoost', put through the same checks: 5 more days, 98.0% down and 2.0% unchanged, none up; 5 fewer days, 10.9% unchanged; one gram more, a largest move of 0.189 (weight has no constraint, and that variant allows leaves of 20 orders). The constraint removes the wrong direction, not the flat steps. It still fails the strict tests, and it lost the exam on that page (0.6032). It is not a candidate here; it is a lead for later (part 7).

So the candidate fails conditions a, c and d. Any one of them was enough.

### 5. Champion and challenger in the registry

**Champion and challenger** is the name of the pattern: the **champion** is the version in use; a **challenger** is a version that wants its place and is measured against it, the same way, until it wins or is dropped. In the registry they are two aliases of one registered model, `late-delivery`:

```
  v alias       model     alpha features                                  AUC caught  code     data
  1 @champion   logistic    1.0 distance_km,weight_kg,promised_days    0.7343     76  e8ebe0a+ fdce0f2e9bb1
  2 @challenger lightgbm      - distance_km,weight_kg,promised_days    0.5702     79  e8ebe0a+ d1445e396bd3
```

Version 2 was made by `registry register --model lightgbm --alias challenger`, the same command as version 1 with one option more. (In a registry that already holds the alpha-100 challenger of 'Which model is the real one? A registry', LightGBM becomes version 3 and `@challenger` moves to it; the alias history of the old version records an "off".) It carries its whole recipe: `model_kind=lightgbm` among the settings, the LightGBM version (4.7.0) among the libraries, a seed note ("random_state=0; no random step is on"), the data snapshot with its SHA-256. `registry rebuild 2` built it again from that record alone: 1,330 thresholds, 2,755 node values and 96,470 probabilities identical to the last bit, the same file bytes. The two versions have two different data snapshots (SHA-256 `fdce0f2e…` and `d1445e39…`) because reading the database is not repeatable to the last digit ('Which model is the real one? A registry'); the AUC and the catch do not move.

**Rollback** means going back to the previous version. With aliases it is one command: `registry promote 1` points `@champion` at version 1 again (the alias history on each version records the move), and a restart of the service loads it. Olu asked for exactly that. The registry made the way back cheap before the way forward was ever needed.

### 6. The challenger in the shadow

A **shadow deployment** runs a second model on the same live requests as the first, logs its answers, and uses none of them. The customer cannot tell; the team learns how the new model would have done on real traffic, with real inputs computed by the real service. It answers questions an exam cannot: does the challenger survive real requests (odd zip areas, missing weights), how often do the two disagree, what does it cost in milliseconds, and, once outcomes are known, which one was right.

The service now does this when it is started with `ORBIT_SHADOW_ALIAS=challenger` (an **environment variable**: a named setting a program reads when it starts). It is off by default. In `score()`, the one path from a request to a probability ('A prediction service'):

1. The inputs are computed once, by the training code (`features_from_items()`), as before.
2. The champion gives its probabilities, and the answers are built from them, as before.
3. Then the shadow model (`delivery_shadow.py`) gets the *same* inputs, gives its probabilities, and one line per order goes to `data/shadow/late-delivery.jsonl`: the time, the caller's order id, both versions with their probabilities, the inputs. A **JSON lines** file holds one record per line, so a new answer is one more line at the end.
4. Anything that goes wrong in step 3 is caught, counted and logged as a warning; the champion's answer goes out regardless. A shadow model that cannot even be loaded at start is a warning too, and the service starts without it. A test plants a "model" whose every prediction raises an error: the answer stays exactly the same.

The answer's JSON does not change at all. `GET /model` shows the shadow's stamp and how many lines it wrote; `Server-Timing` gains a `shadow` part.

**What it costs**, measured with the load test of 'A prediction service' (one worker, one request at a time, 2,000 requests, medians of 3 runs each):

| | p50 | p99 | requests per second | memory of the process |
|---|---|---|---|---|
| champion alone | 8.78 ms | 10.45 ms | 112 | 311.2 MB |
| champion + shadow | 9.39 ms | 11.49 ms | 105 | 315.7 MB |

The shadow part itself took a median of 1.38 ms (LightGBM alone answers one order in 1.26 ms on this server; the rest is the log line). So about 0.6 ms more at the median and 1 ms more at the 99th percentile (the p99 is the time 99 requests in 100 stay under). The shadow runs *inside* the request, after the answer is built: simple, measured, and paid by every customer. A larger model would move it after the answer (FastAPI's background tasks) or onto a copy of the traffic sent to another machine, which is what 'Shadow mode' builds.

**The exam, replayed as live traffic.** Real shadow traffic needs weeks: an order's outcome is known only after its promised day. To see the whole loop now, `replay_exam.py` sends the 18,603 exam orders to the service one request each, from their raw facts (zip areas, purchase time, promised date, items), each with its real order id, as a checkout would: 194 s, 96 per second, every answer 200 and stamped version 1, 18,603 shadow lines, 0 failures. Then `python -m orbit.serving.delivery_shadow` joins the outcomes to the log:

```
served (answered) version   1: AUC 0.7343, Leo's list 76, ECE 0.0535, mean probability 8.96%
shadow (silent)   version   2: AUC 0.5702, Leo's list 79, ECE 0.0518, mean probability 8.79%
on both lists: 638 of 930; mean gap between the two probabilities 0.0270
```

The live path gives exactly the offline exam. That is a quiet but important result: the service computes the same inputs as training for both models (no skew), so the offline verdict is the verdict the service would have reached. And the two lists share 638 of 930 orders: a replacement would have changed who Leo's team calls for 292 customers a day of this kind, for a worse ranking.

### 7. The decision record

A **decision record** (an architecture decision record, ADR) is a short document that says what was decided, why, with which numbers, and what would change the decision. Michael Nygard proposed the form in 2011; the course writes one at the end of every Evolve iteration. [`docs/decisions/0005-lightgbm-joins-as-a-shadow-challenger.md`](../../docs/decisions/0005-lightgbm-joins-as-a-shadow-challenger.md) holds this one: the context (the backtest win, the summer), the rule as it was written, the table of every check above, the decision (the logistic regression stays `@champion`; LightGBM is version 2, `@challenger`, scored in the shadow when switched on; Leo's list counted fairly), the consequences (the shadow's price; a log that grows by about 422 bytes per order and holds real orders, so it lives in git-ignored `data/` and needs rotating; a live verdict that waits weeks for outcomes) and what would change it:

- a season whose promises stay inside the training range, where the shadow log shows the challenger ahead by the same rule;
- richer inputs that win the backtest **and** the exam by the rule, added through `features.py` only (for example the tightness of the promise for the distance, which helped the logistic model on the backtest);
- monotone constraints that keep the backtest's gain and pass the behavior tests;
- retraining often enough that the model always learns from promises like the ones it will see ('Retraining without hands').

Without the record, the same argument comes back next month with no memory of the numbers: Olu's last sentence.

### 8. Before you replace a model: the checklist

This is the answer to the plan's question, *you have a new model that scores better offline; what do you check before replacing the old one?*, in the order this page did it:

1. **Same test:** the same exam, the same split by time, the same inputs unless the inputs are the decision, the same scoring code. Like for like.
2. **The rule first:** what "better" means, written before the exam is opened; the candidate chosen on validation or a backtest, never on the exam.
3. **An honest range:** a paired bootstrap of the difference, not two numbers side by side.
4. **The business number:** what the users of the model feel (Leo's list, its cost), counted fairly when scores tie.
5. **Calibration,** if anyone reads the probability itself.
6. **The regression tests:** the floors and the behavior tests that the old model passes.
7. **Cost:** latency (p50 and p99), memory, model size, training time.
8. **The contract:** the same inputs and outputs for the service, the same stamp, the consistency check.
9. **Shadow traffic:** the new model on live requests, logged, compared when outcomes arrive.
10. **A rollback plan:** one command back, tested before it is needed.
11. **The decision record.**

Only then a gradual release on real users, which later phases build ('Canary and blue-green').

### Key terms

| Term | Meaning |
|---|---|
| **Model replacement** | Swapping the model whose answers people use for another one; a decision with checks on quality, behavior, cost and a way back, not a single better score |
| **Like-for-like comparison** | A comparison in which the two models differ only in the thing being decided: the same inputs, split, exam and scoring code |
| **Replacement rule** | The conditions a candidate must meet to replace the champion, written down before the exam is opened |
| **Regression test for a model** | A fixed set of checks (floors, behavior tests) that every new version must pass, so that it cannot quietly be worse than the version it replaces |
| **Champion and challenger** | The champion is the model version in use; a challenger is a version measured against it the same way, which takes its place only if it wins by the rule |
| **Shadow deployment** | Running a second model on the same live requests as the first, logging its answers and using none of them |
| **Shadow log** | The file in which the service writes, for every order, both models' answers with their versions, to be compared when outcomes are known |
| **Fair count** | Leo's list counted as if orders tied at the cut were called in a random order: late orders above the cut, plus the places left times the share of late orders at the cut |
| **Monotone constraint** | A setting of a tree model that allows its prediction only to rise (or only to fall) as one input grows |
| **Rollback** | Going back to the previous version; with registry aliases, moving `@champion` back and restarting the service |
| **Decision record** | A short document with the context, the options, the numbers, the decision, its consequences and what would change it (an architecture decision record, ADR) |

### Common mistakes

- **Choosing on the exam.** Trying candidates on the exam until one wins turns the exam into a training set. 'One feature, two codes: training-serving skew' saw distances in miles "improve" this exam (AUC 0.7740) while making the spring worse (0.6604 to 0.6284): picking it would have been luck.
- **Changing two things at once.** A new model with new inputs cannot tell you which one helped. Decide the kind of model with the same inputs first.
- **Comparing two numbers without a range.** 79 against 76 looks like a win; the range of the difference, −9 to +14, says it might be a loss.
- **Counting ties in table order.** A tree's score ties for hundreds of orders; the old count gave whichever came first in the table.
- **Trusting one business number.** Leo's list rose by 3 while the ranking of everything below the top fell to near a coin.
- **Writing tests only for the old model.** Behavior tests that read `coef_` (the logistic weights) cannot judge a tree; ours now ask the model's answers, whatever its kind.
- **A shadow that can break the answer.** The shadow's errors must be caught and counted, never raised; a shadow that cannot load must not stop the service.
- **Logging real orders into git.** The shadow log holds real orders and grows without end: it goes into git-ignored `data/` and needs a rule for deleting it.
- **No way back.** A replacement without a tested rollback is a bet.

### Read more

- MLflow's guide to the [model registry](https://mlflow.org/docs/latest/ml/model-registry/): versions, aliases, tags.
- LightGBM's [parameters](https://lightgbm.readthedocs.io/en/latest/Parameters.html), among them `monotone_constraints`, `min_child_samples` and `num_leaves`.
- Eric Breck, Shanqing Cai, Eric Nielsen, Michael Salib, D. Sculley, [*The ML Test Score: A Rubric for ML Production Readiness and Technical Debt Reduction*](https://research.google/pubs/the-ml-test-score-a-rubric-for-ml-production-readiness-and-technical-debt-reduction/), IEEE Big Data 2017: the tests a production model needs, from data to monitoring.
- Martin Fowler, [*Dark Launching*](https://martinfowler.com/bliki/DarkLaunching.html) (2020): calling new code from real requests without the users being able to tell, the idea behind a shadow.
- Michael Nygard, [*Documenting Architecture Decisions*](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions) (2011), the origin of the decision record.

## Practice

Train the challenger with the product's code, run the gate, register both versions, and switch on the shadow. The **database container** (the program that runs the shop's PostgreSQL database) must be running; nothing here writes to it. Steps 4 and 5 need the **MLflow tracking server** (the program that keeps runs and the registry) of 'Track every experiment' in a terminal of its own:

```bash
MLFLOW_DISABLE_AGENT_HINT=1 uvx --from 'mlflow==3.19.0' mlflow server \
    --backend-store-uri sqlite:///data/mlflow/mlflow.db --artifacts-destination data/mlflow/artifacts \
    --host 127.0.0.1 --port 5050
```

### 1. Two kinds of model, one command (2 min)

`train` (the product's command of 'Python that other people can read') now takes `--model`:

```bash
uv run python -m orbit.models.delivery.train --metrics                   # the champion, as before
uv run python -m orbit.models.delivery.train --model lightgbm --metrics  # the candidate
```

The first prints exactly the lines of the earlier pages: ROC-AUC 0.734282, 76 of 672 on Leo's list, ECE 0.0535. The second:

```
trained on 77,867 orders in 1070 ms (lightgbm, 95 trees chosen by early stopping)
riskiest 5% (930 orders): 79 of 672 late orders  (random pick of 930: about 33.6)
model file: models/delivery/lightgbm_model.joblib, 173,831 bytes; loaded, same answers: True
prediction time: 3.81 µs per order in a batch, 1.26 ms for one order alone (median of 100)
ROC-AUC on the exam: 0.570155
Leo's list costs R$ 53,275, calling nobody R$ 53,760: saving R$ 485
calibration: ECE 0.0518 (10 bins of equal size), Brier score 0.03942
```

(Some lines left out.) Its own file, so the course's `first_model.joblib` is never overwritten. Open [`boosted.py`](../../src/orbit/models/delivery/boosted.py): the recipe with a reason for each number, `choose_trees()` (early stopping on March to May, never the exam) and `fit_lightgbm()` (then a refit on all 77,867 orders).

### 2. The gate, once (3 min)

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/148-a-stronger-model-takes-over/decide.py
```

About 15 seconds. `OPENBLAS_NUM_THREADS=1` keeps NumPy on one thread; `OMP_NUM_THREADS=8` lets the 147 recipe of step 6 use its 8 threads. It prints the rule first, then the backtest with the product's code (part 2's table), the exam (part 3), the paired ranges, the floors and the behavior checks on every exam order (part 4), the monotone variant, and the verdict:

```
4. Paired bootstrap of candidate - champion (1,000 draws, seed 0)
   AUC -0.1641 (95% range -0.1842 to -0.1450)   -> a. FAILS: the whole range is below 0
   Leo +3.0 (95% range -9.0 to +14.0)   -> b. passes
...
7. The verdict
   a fail, b pass, c fail, d fail
   the rule says NO: LightGBM is registered as @challenger and scored in the shadow;
   the logistic regression stays @champion
```

Now the behavior tests themselves, on the candidate, then on the champion:

```bash
ORBIT_MODEL_KIND=lightgbm uv run pytest -rA tests/test_delivery_data_and_behavior.py   # 6 failed, 6 passed
uv run pytest tests/test_delivery_data_and_behavior.py                                 # 12 passed
```

### 3. Read the fair count (1 min)

```bash
uv run python -c "
import numpy as np, pandas as pd
from orbit.models.delivery.evaluate import fair_caught
from orbit.models.delivery.train import caught_in_top
labels = np.array([1, 1, 0, 0, 0])            # late, late, on time, on time, on time
scores = np.array([0.9, 0.5, 0.5, 0.5, 0.1])  # three orders tied at 0.5
print('fair :', fair_caught(labels, scores, 2))                       # 1 + 1 x 1/3
print('table:', caught_in_top(pd.Series(labels), scores, 0.4)[1])    # takes the first 0.5
"
```

It prints `fair : 1.3333333333333333` and `table: 2`. The product's `evaluate()` uses the fair one; `tests/test_delivery_boosted.py` checks that a model without ties keeps its old whole number.

### 4. Register the champion and the challenger (2 min)

With the tracking server running (see the start of the practice):

```bash
export MLFLOW_TRACKING_URI=http://127.0.0.1:5050
uv run python -m orbit.models.delivery.registry register --alias champion     # skip if you have v1
uv run python -m orbit.models.delivery.registry register --model lightgbm --alias challenger \
    --note "LightGBM, the backtest's best recipe; lost the exam: challenger, scored in the shadow"
uv run python -m orbit.models.delivery.registry list
uv run python -m orbit.models.delivery.registry show @challenger
uv run python -m orbit.models.delivery.registry rebuild 2
```

`list` shows the two lines of theory part 5 (your version numbers may differ if your registry already holds versions from 'Which model is the real one? A registry'; then use your number in `rebuild`). `show @challenger` prints `settings model_kind=lightgbm, ...`, `lightgbm 4.7.0` among the libraries and the seed note. `rebuild 2` ends with `verdict: REBUILT EXACTLY`. The rollback, should you ever promote the challenger: `registry promote 1`.

### 5. The challenger in the shadow (2 min)

In a terminal of its own, start the service with the shadow switched on:

```bash
ORBIT_SHADOW_ALIAS=challenger MLFLOW_TRACKING_URI=http://127.0.0.1:5050 \
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
    uv run uvicorn orbit.serving.delivery_service:app --port 8120
```

It logs `shadow: @challenger version 2, logging to .../data/shadow/late-delivery.jsonl`. From a second terminal:

```bash
curl -s http://127.0.0.1:8120/predict -H "Content-Type: application/json" -d '{"order_id": "try-1",
    "customer_zip": "50030", "purchase_time": "2018-06-02T10:15:00", "promised_date": "2018-06-17",
    "items": [{"seller_zip": "01310", "weight_g": 2500}]}' -D - | grep -i "server-timing\|late_prob"
tail -1 data/shadow/late-delivery.jsonl      # both probabilities, both versions, the inputs
curl -s http://127.0.0.1:8120/model          # "shadow": {..., "written": 1, "failed": 0}
uv run python labs/120-a-prediction-service/load_test.py     # the price; compare with no shadow
```

The answer is the champion's, as without the shadow; `Server-Timing` now ends with `shadow;dur=...`. Optional, about four minutes: replay the whole exam as live traffic and compare. Restart the service with `ORBIT_SHADOW_LOG=data/shadow/exam-replay.jsonl` added to its command, then:

```bash
uv run python labs/148-a-stronger-model-takes-over/replay_exam.py --log data/shadow/exam-replay.jsonl
```

It ends with theory part 6's three lines. Press Ctrl+C in the service's terminal when you are done. To undo everything this practice wrote: delete `data/shadow/`, `models/delivery/lightgbm_model.joblib`, and, if you do not want them, the registry's version 2 (in the MLflow UI at http://127.0.0.1:5050).

### What you built

- A second kind of model in the product behind the same interface: `Settings(model_kind="lightgbm")`, [`boosted.py`](../../src/orbit/models/delivery/boosted.py), `train --model lightgbm`, `registry register --model lightgbm`; the default still prints the old numbers (0.734282, 76)
- A fair count of Leo's list in `evaluate()` (`fair_caught()`, `count_text()`), and `caught_in_top(..., ties="fair")`, with tests in [`tests/test_delivery_boosted.py`](../../tests/test_delivery_boosted.py)
- The behavior tests of 'Tests for machine learning code' runnable against any candidate (`ORBIT_MODEL_KIND`)
- Version 2 of `late-delivery`, `@challenger`, rebuilt bit for bit from its record
- Shadow scoring in the service, off by default, unable to change the answer: [`delivery_shadow.py`](../../src/orbit/serving/delivery_shadow.py) with its log and its comparison command; tests in [`tests/test_delivery_shadow.py`](../../tests/test_delivery_shadow.py)
- The gate and the replay: [`decide.py`](../../labs/148-a-stronger-model-takes-over/decide.py), [`replay_exam.py`](../../labs/148-a-stronger-model-takes-over/replay_exam.py), every number in [`results.md`](../../labs/148-a-stronger-model-takes-over/results.md)
- The decision record [ADR 0005](../../docs/decisions/0005-lightgbm-joins-as-a-shadow-challenger.md)
- An answer for Olu: "On the same exam, by a rule written before we looked, the tree model ranks clearly worse (AUC 0.5702 against 0.7343, the whole range of the difference below 0) and breaks six of our twelve behavior tests, so it does not go live. It is registered as the challenger and can answer in the shadow: about 0.6 ms more per request at the median, 1 ms at the 99th, 4.5 MB of memory, and it can never change an answer. If we ever switch, the way back is one command. It is all in ADR 0005."

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: the **champion** is the version in use (`@champion`), the **challenger** the one measured against it; the **exam** is June to August 2018; a **paired range** is the middle 95% of 1,000 bootstrap differences computed on the same drawn orders; **Leo's list** is the riskiest 930 exam orders.

**1.** What did the rule demand of the candidate's AUC on the exam?

- A. That it be higher than the champion's 0.7343
- B. That the 95% paired range of its difference from the champion not lie entirely below 0
- C. That it be at least 0.6222, its backtest score
- D. Nothing: only Leo's list counted

**Your answer:**

**2.** Why was the candidate the recipe with at least 1,000 orders per leaf, and not the monotone variant, whose Leo's list on the backtest was higher (164.5 against 156.0)?

- A. Because the monotone variant scored better on the exam
- B. Because monotone constraints cannot be saved with joblib
- C. Because the rule, written before the exam, ranks recipes by their mean backtest AUC, and that recipe had the highest (0.6222 against 0.6194); the exam played no part in the choice
- D. Because it trains faster

**Your answer:**

**3.** On the exam the candidate catches 79 late orders on Leo's list, the champion 76; the paired range of the difference is −9.0 to +14.0. What does the rule conclude from that?

- A. The candidate is better on the list, so it replaces the champion
- B. The candidate is worse on the list
- C. The list cannot be compared, because trees have ties
- D. Condition b passes (the range is not entirely below 0), but the candidate still fails the rule on conditions a, c and d

**Your answer:**

**4.** Scores 0.9, 0.3, 0.3, 0.3, 0.3, 0.1; labels late, on time, on time, late, late, on time; a list of 3. What is the fair count of late orders on the list?

- A. 1
- B. 1.5
- C. 1.67
- D. 2

**Your answer:**

**5.** With 5 fewer promised days, the candidate's chance of late did not move at all for 18.1% of the exam orders. Why?

- A. A tree's answer changes only when an input crosses one of its thresholds, and these orders were already near or below the shortest promises the trees learned from: there was no threshold left to cross
- B. LightGBM ignores promised days
- C. The behavior test has a bug for trees
- D. Those orders have no distance

**Your answer:**

**6.** The service runs with `ORBIT_SHADOW_ALIAS=challenger`, and the challenger's prediction raises an error. What does the customer get?

- A. The champion's answer, exactly as without a shadow; the error is caught, counted in `GET /model` as `failed`, and logged as a warning
- B. An error 500
- C. The challenger's answer
- D. No answer until the challenger is fixed

**Your answer:**

**7.** The load test gave p50 8.78 ms and p99 10.45 ms without the shadow, 9.39 ms and 11.49 ms with it, and a `shadow` part of 1.38 ms. Where does the extra time go?

- A. Into computing the inputs twice
- B. Into the network
- C. Into the second model's prediction (about 1.26 ms for LightGBM on one order) and the log line, done inside the request after the answer is built
- D. Into loading the challenger from the registry on every request

**Your answer:**

**8.** Replaying the 18,603 exam orders through the service gave the shadow AUC 0.5702 and Leo's list 79, the same as the offline exam. What does that confirm?

- A. That the challenger is better than it looked
- B. That the service computes the same inputs as training for both models (no skew), so the offline verdict is what the service would have reached, and that the shadow log is complete
- C. That the champion was trained on the exam
- D. That shadow traffic makes models more accurate

**Your answer:**

**9.** Suppose a challenger had been promoted and went wrong. What is the way back?

- A. Retrain the old model from scratch
- B. Restore a backup of the database
- C. Delete the registry
- D. `registry promote 1` points `@champion` at version 1 again (the alias history records it), and a restart of the service loads it

**Your answer:**

**10.** Why does a fair comparison of champion and challenger on live shadow traffic take weeks, while the exam replay took minutes?

- A. Because the shadow is slower than the champion
- B. Because whether an order was late is known only after its promised day, so live orders get their outcomes weeks later; the exam's outcomes were already in the database
- C. Because MLflow keeps the log for weeks
- D. Because the service writes the log once a week

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Champion and challenger:** the model version in use, and a version measured against it the same way, which replaces it only if it wins by a rule.
- **Shadow deployment:** a second model answers the same live requests, its answers are logged and never used.
- **Offline and online:** offline means scored on stored data (an exam); online means on live requests.
- **Regression test for a model:** fixed checks (minimum scores, behavior rules) every new version must pass.

### Machine learning engineering

**1. You have a new model that scores better offline. What do you check before replacing the old one?**

*Same test and split, rule written first, a range for the difference, the business metric, calibration, regression tests, latency and memory, the service contract, shadow traffic, a rollback plan, a written decision.*

**2. What is a shadow deployment, what can it tell you, and what can it not?**

*Same live inputs, logged and unused; real inputs, disagreement, cost, errors; outcomes arrive late; it cannot show the effect of acting on the new model's answers.*

**3. What is the champion-challenger pattern, and how do you run it with a model registry?**

*Aliases, versions that never change, a rule, promote and roll back, the history of an alias.*

**4. What is a regression test for a machine learning model?**

*Floors chosen from a bootstrap, directional and invariance tests, a golden set; run on any candidate, not only on the current model.*

**5. A model wins on the backtest and loses on the next season. What could be going on?**

*A change of regime, extrapolation, step functions against lines, choosing on the exam, what you would do next.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The plan gives this iteration no question from the banks: its interview question is the plan's own, *You have a new model that scores better offline. What do you check before replacing the old one?*, interview question 1 above, answered in theory part 8. The bank questions about releasing a model are answered by later pages that build on this one: ML 420 (logging predictions for training) by 'Shadow mode', and ML 404 (shadow, canary and blue-green deployment) by 'Canary and blue-green'.

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 148 | [A stronger model takes over](phase-13-trees-and-boosting/148-a-stronger-model-takes-over.md) | Evolve | 7/10 | 9/10 | 2027-07-13 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from steps 2 and 5 of the practice (put the next free number in the first column):

```
| N | 148 · A stronger model takes over | LightGBM (backtest's best recipe, 3 inputs) against the course logistic regression: rule written first, exam once, floors, behavior tests, registry, shadow in the service | backtest mean AUC 0.6222 vs 0.6179; exam AUC 0.5702 vs 0.7343 (paired range of the difference −0.1842 to −0.1450), Leo fair 79 vs 76 (−9 to +14); 6 of 12 behavior tests fail; champion kept, LightGBM v2 @challenger | service one at a time, medians of 3: p50 8.78 → 9.39 ms, p99 10.45 → 11.49 ms with the shadow (shadow part 1.38 ms), memory 311.2 → 315.7 MB; exam replay 18,603 orders in 194 s, same numbers live | `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/148-a-stronger-model-takes-over/decide.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 148: A stronger model takes over"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'Tests for machine learning code', theory part 5: "The CheckList paper (Ribeiro, Wu, Guestrin and Singh, ACL 2020) named three types": directional expectations (5 more promised days lower the probability), invariances (other ids, the column order, one order alone change nothing) and minimum functionality (the floors: exam AUC at least 0.70, Leo's list at least 50). On this page the candidate passed every invariance and failed the directional tests and the floors.
*Why not the others:* A: those are kinds of tests of ordinary software, by how much of it they cover. B: those are scores, not tests of behavior. D: smoke and data tests were on that page too, but they are not behavior tests, and no load test was.

**2. B.** Taught in 'Which model is the real one? A registry': an alias is "a movable name for one version"; `models:/late-delivery@champion` always means the version it points at now, and a version never changes once it is made. This page adds `@challenger` for version 2.
*Why not the others:* A: no file is copied; the alias is a label. C: MLflow does not move aliases by itself. D: stages are the older way, deprecated by MLflow in favor of aliases.

**3. B.** Taught in 'Which model is the real one? A registry': "a file is a pickle, and loading a pickle can run code, so a changed file must be refused, not loaded". The challenger's file, 173,831 bytes, is checked the same way when the shadow loads it.
*Why not the others:* A: hashing makes loading slower, not faster. C: MLflow deletes nothing. D: the library versions are tags of the version, not something a hash reveals.

**4. D.** Taught in 'A prediction service': with `extra="forbid"` "a field we do not know is an error, not ignored. A typo such as "weight" instead of "weight_g" would otherwise be dropped in silence", and `weight_g` must be there. The shadow added on this page sits after these checks: a refused request reaches neither model.
*Why not the others:* A: Pydantic does not guess fields. B: ignoring is what `extra="forbid"` prevents. C: the request never reaches our code, so nothing crashes.

**5. B.** Taught in 'XGBoost, LightGBM and CatBoost', theory part 10 and `exam.py`: 21.3% of exam orders were promised fewer than 13 days, the training's 5th percentile; a tree stays flat outside the values it learned, while the logistic line keeps its slope. This page saw the same mechanism in a behavior test: 18.1% of exam orders did not move with 5 fewer days.
*Why not the others:* A: no bug; the same libraries won the backtest. C: 672 late orders are enough for a range of ±0.02. D: every candidate had the distance.

**6. A.** Taught in 'XGBoost, LightGBM and CatBoost', `common.py`: the "inner holdout" is the last three months of a fold's training orders, used to choose the number of trees, "then the model is trained again on all of the fold's training orders with that number". The product's `boosted.py` does the same before the exam: 95 trees chosen on March to May.
*Why not the others:* B: choosing on the block would use its labels, a leak. C: early stopping chose 13, 12, 54 and 17 trees. D: the exam is never used to choose.

**7. C.** Taught in 'One feature, two codes: training-serving skew': the guard test looks for "the trigonometry of a distance, a radius of the Earth, a query that places zip code areas on the map, the SQL that counts promised days" outside `features.py`. This page's new files (`boosted.py`, `delivery_shadow.py`) compute no input: the shadow reuses the inputs the service already computed, and the guard still passes.
*Why not the others:* A, B, D: comments, imports and line lengths are checked by ruff, not by this test.

**8. A.** Taught in 'A forest of random trees': the out-of-bag AUC 0.6134 answers "how good is the forest on new orders **like** its training orders?", and "does **not** answer 'how good is it on **next** months' orders?'" (it was 0.08 below the next months). The months after the training can behave differently, which is what the summer did to every tree model of the phase.
*Why not the others:* B: there is no fixed bias of 0.1. C: out-of-bag scores work for classification too; that page computed one. D: the forest had 100 trees.

**9. D.** Taught in 'Precision and recall': precision = TP ÷ (TP + FP), the true late orders among those called: 76 ÷ 930 = 0.0817 and 79 ÷ 930 = 0.0849. With a fixed list length, precision moves with the catch. This page's range for the 3 extra catches, −9 to +14, says they may be luck.
*Why not the others:* A: those are the counts read as percentages. B: precision changes when the catch changes. C: 11.3% is the recall, 76 ÷ 672.

**10. A.** Taught in 'Is 70% really 70%? Calibration': calibration asks whether a promised 8% means 8 in 100, and that page warned that ECE alone says nothing about ranking. Leo's list picks the highest scores, so only their order matters ('ROC-AUC by hand' showed that any change that keeps the order keeps the AUC). The candidate's ECE 0.0518 sits next to an AUC of 0.5702.
*Why not the others:* B: a lower ECE does not reorder anything. C: they measure different properties. D: ECE needs only probabilities and labels, from any model.

### Answers: quiz after

**1. B.** Theory part 2, condition a: "the 95% paired bootstrap range of AUC(candidate) − AUC(champion) does not lie entirely below 0". It asks that the data cannot show the candidate is worse. The candidate's range was −0.1842 to −0.1450: entirely below 0, so it failed.
*Why not the others:* A: the rule does not demand a higher number, only one that is not clearly worse. C: backtest and exam scores are on different months and not compared with each other. D: the rule has four conditions, AUC first.

**2. C.** Theory part 2: "the rule ranks by AUC, and it was written before anyone looked"; 0.6222 against 0.6194. Choosing by a second number after seeing the results would be a choice made with hindsight.
*Why not the others:* A: the exam was not used to choose; and the monotone variant also lost it (0.6032). B: joblib saves either. D: speed was not part of the rule.

**3. D.** Theory part 3: "the range holds 0 on both sides, so condition b passes: three more catches out of 930 could be luck either way"; and part 4: "the candidate fails conditions a, c and d. Any one of them was enough".
*Why not the others:* A: a passing b alone is not enough, and +3 is inside the noise. B: the range does not show it worse either. C: the fair count makes tied scores comparable; that is what it is for.

**4. D.** Theory part 3's formula: the cut is 0.3; above it the 0.9 order, late, so L_above = 1, N_above = 1, places = 3 − 1 = 2; at the cut four orders, two late, so L_at ÷ N_at = 2/4; caught = 1 + 2 × 0.5 = 2. Table order would have taken the first two 0.3 orders, both on time, and said 1.
*Why not the others:* A: that is the table-order count. B and C: the places are 2, not 1, and the share at the cut is 1/2, not 1/3 or 2/3.

**5. A.** Theory part 4: "a tree is a step function: its answer changes only when an input crosses one of its thresholds. Five fewer promised days for an order already near the bottom of the training range crosses no threshold, because the trees never saw such short promises".
*Why not the others:* B: 89.9% of orders did move with 5 more days. C: the same test passes for the logistic model and fails for a real reason. D: the test uses only orders with a known distance.

**6. A.** Theory part 6, step 4: "anything that goes wrong in step 3 is caught, counted and logged as a warning; the champion's answer goes out regardless". `tests/test_delivery_shadow.py` plants such a model and checks that the answer stays the same and `failed` is 1.
*Why not the others:* B: the error never leaves the shadow. C: the shadow's answers are never used. D: the champion does not wait for the shadow.

**7. C.** Theory part 6: "the shadow part itself took a median of 1.38 ms (LightGBM alone answers one order in 1.26 ms on this server; the rest is the log line)". It runs inside the request, after the answer is built.
*Why not the others:* A: the inputs are computed once and reused. B: the network part did not change. D: the challenger is loaded once, at start.

**8. B.** Theory part 6: "the service computes the same inputs as training for both models (no skew), so the offline verdict is the verdict the service would have reached". 18,603 lines, 0 failures, every order joined to its outcome.
*Why not the others:* A: the numbers are the same, not better. C: the champion was trained before 1 June 2018. D: logging changes no model.

**9. D.** Theory part 5: "`registry promote 1` points `@champion` at version 1 again (the alias history on each version records the move), and a restart of the service loads it".
*Why not the others:* A: version 1 is kept, unchanged, and needs no training. B: the database holds the shop, not the models. C: deleting the registry would lose every version and its record.

**10. B.** Theory parts 6 and 7: "an order's outcome is known only after its promised day", so "a live verdict that waits weeks for outcomes"; the replay used outcomes the database already had. (Labels that arrive late are a whole topic of a later phase.)
*Why not the others:* A: speed has nothing to do with when outcomes are known. C and D: the log is written at every request and kept as long as you keep the file.

### Answers: interview questions

#### 1. You have a new model that scores better offline. What do you check before replacing the old one?

First that "better" was measured fairly: the same exam, the same split by time, the same inputs and the same scoring code as the old model, with the new model chosen on validation or a backtest, never on the exam, and with the rule for replacing written before the exam was opened. Then a range, not two numbers: a paired bootstrap of the difference on the same orders. Then the number the users feel (for us Leo's list of 930 calls, counted fairly when scores tie) and calibration if anyone reads the probability. Then the regression tests the old model passes: minimum scores and behavior rules (more promised days must lower the chance of late, for every order). Then cost: p50 and p99 latency, memory, size, training time. Then the contract: same inputs and outputs in the service, same version stamp, no training-serving skew. Then shadow traffic, then a rollback plan, then a written record. On our orders LightGBM won the backtest (0.6222 against 0.6179) and lost the exam (0.5702 against 0.7343, range −0.18 to −0.15), and broke 6 of 12 behavior tests: it stays a challenger.

#### 2. What is a shadow deployment, what can it tell you, and what can it not?

The new model gets the same live requests as the one in use, with the same inputs, and its answers are logged next to the old model's and never sent to anyone. It tells you whether the new model survives real traffic (errors, odd inputs), how often the two disagree (for us 638 of 930 orders on both lists), what it costs (here 0.6 ms at the median and 1 ms at p99 more, 4.5 MB), and, once the outcomes arrive, how both would have scored. It cannot tell you what happens when people act on the new model's answers: if Leo's team called different customers, those customers' behavior would change, and a shadow never sees that; that needs a canary or an A/B test. And it is slow when labels arrive late: lateness is known only after the promised day. It must never be able to change or delay the real answer.

#### 3. What is the champion-challenger pattern, and how do you run it with a model registry?

The champion is the version in use; challengers are versions measured against it in the same way, by a rule fixed in advance, and one replaces it only when it wins. In a registry such as MLflow's, every trained model is an immutable numbered version with its recipe (settings, code, data snapshot, library versions); `@champion` and `@challenger` are aliases, movable names. The service loads `@champion`; the shadow loads `@challenger`. Promotion moves the alias; rollback moves it back; a tag keeps the history of each move, because the registry itself only knows where an alias points now. Ours: v1 logistic `@champion`, v2 LightGBM `@challenger`, rebuilt bit for bit from its record.

#### 4. What is a regression test for a machine learning model?

A fixed set of checks every new version must pass, so that it cannot quietly be worse than the one it replaces. Exact answers do not exist for a model, so the checks are rules: minimum scores on a fixed exam (ours: AUC ≥ 0.70, Leo's list ≥ 50 of 930, set below the bootstrap range of the current model so normal months pass), directional tests (more promised days lower the probability for every order), invariance tests (the order id changes nothing), sometimes a golden set of cases with known answers. The point is that they are written for the task, not for one model: ours read `coef_` once, which only a linear model has, and had to be rewritten to ask the model's answers. Run on LightGBM they failed 6 of 12, and the failures explained the exam: a tree is flat where it saw no data.

#### 5. A model wins on the backtest and loses on the next season. What could be going on?

Most likely the world changed (a change of regime): the relation between inputs and outcome moved, or the inputs went outside the range the model learned. For us the shop's promises shrank in the summer of 2018 (median promised days 28, 20, 14 from June to August) and 21.3% of orders were promised fewer days than 95% of the training orders. A tree is a step function and stays flat outside its data; a logistic line keeps its slope, which happened to be right. Other causes to rule out: the model was chosen with hindsight (on the exam itself), a leak in the backtest, a skew between training and serving, or plain luck (check the range). Next steps: report it honestly, keep the old model, test remedies on the backtest first (an input for the tightness of the promise, monotone constraints, more recent training data, retraining more often), and watch the new season in the shadow.

<!-- nav:start -->
**Previous:** [147 · XGBoost, LightGBM and CatBoost](147-xgboost-lightgbm-and-catboost.md) · **Next:** [149 · Tuning without fooling yourself](149-tuning-without-fooling-yourself.md) · [Phase 13: Trees, forests and boosting](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 15 iterations)
<!-- nav:end -->
