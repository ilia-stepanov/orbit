# 126 · Code review: find the bugs

`Platform` · `Drill` · [Phase 11: Ship the first model](README.md) · 30 minutes

**Goal:** review a colleague's training script the way a reviewer at work, or an interviewer in a code review round, would. Leo's script for the late-delivery model runs without a warning and reports an exam ROC-AUC of **0.8632** (the first model: 0.7343) and an F1 of **0.9298**. It holds five silent mistakes of the kinds phase 09 taught. Find each one by reading, write down its line and its kind, write a review comment that Leo will be glad to get, and let the tests say whether you found all five. Then run the fixed script and watch the honest numbers appear: AUC **0.7098** and an F1 of the late orders of **0.1291**. The gap between the two runs is the lesson.

**You will learn:** what a code review is and what a silent bug is; how to read a training script in a review round: first the claim, then the life of a model from the top (data, split, features, fit and choices, evaluation), asking of every line "which rows does it see?"; eight silent mistakes of machine learning code, how each one looks in code and what it cost in phase 09; why a weighted F1 gives 0.9461 to a model that calls nobody; why a fix can make the number go up, or leave it unchanged, and still be right; how to write a review comment: a label, what you see, why it matters, a suggestion, a question rather than an order, and a reproduction; how to write the summary of a review; and the answer to the interview task "here is a training script: what is wrong with it?".

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **The model of the phase, the exam:** the first late-delivery model of 'The first model, end to end' (holes filled with training medians, the three inputs distance, weight and promised days put on one scale, scikit-learn's logistic regression), trained on the 77,867 orders bought before 1 June 2018 and scored on the **exam** (the test set): the 18,603 orders of June to August 2018, 672 of them late (3.61%). Its exam ROC-AUC is 0.7343.
- **ROC-AUC:** the chance that a random late order gets a higher probability than a random on-time one, ties counting one half; 0.5 is a coin, 1 is perfect ('ROC-AUC by hand').
- **Precision, recall, F1:** of the orders called late, the share that really are late; of the late orders, the share called; F1 = 2 TP ÷ (2 TP + FP + FN), one number for both, where TP, FP and FN count the late orders caught, the false alarms and the late orders missed ('Precision and recall').
- **Threshold, validation months:** the probability from which an order is called late; it is chosen on orders from the training period that the model did not learn from, March to May 2018, never on the exam ('The threshold is a business decision', 'An honest exam: validation').
- **Leakage, moment of prediction:** information about the answer that reaches a model while it is built or scored but will not exist when it is really used; the moment of prediction is when the model is asked, here the purchase ('Leakage: when the answer hides in the data').
- **Split by time, random split, pipeline:** train on older orders and test on newer ones, or shuffle and cut; a scikit-learn pipeline chains the steps (fill holes, scale, model) and fits all of them on the training rows only ('Look before you model', 'The first model, end to end').
- **pandas, scikit-learn, pytest:** the Python library for tables; the library of ready-made models and scores; the tool that runs tests, small programs that check other programs.

> **From Sam, finance:** Leo taught himself Python this winter and rewrote the late-delivery model in his evenings. His script says it finds late orders far better than ours (a score of 0.86 against 0.73), and he is asking me for two more agents to call all the customers it finds. Before I sign, please review his script the way engineers review each other's code, and tell me whether the number is real. And be kind: I want him to keep trying.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Silent bugs, the reading order, eight mistakes, how to write a review comment | 5 min |
| [Practice](#practice) | Review Leo's script, write down five findings, check them, see the price of each mistake | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Two come from 'An honest exam: validation' (what happens after the choices are made, and why model B lost), two from 'Leakage: when the answer hides in the data' (an input known two days late, and the ids split by time), and one each from 'Precision and recall' (a weighted average), 'ROC-AUC by hand' (what ROC-AUC says about yes/no calls) and 'Is 70% really 70%? Calibration' (a setting from an old tutorial). Three come from further back: 'Test the pipeline' (a test that was wrong), 'Python traps that interviewers love' (a default made once) and 'The eval harness and the gate' (why a scorecard keeps a hash). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 126` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: the **exam** (test set) is the 18,603 orders of June to August 2018 that the model never saw while learning, 672 of them late; the **training orders** are the 77,867 orders bought before 1 June 2018; a **probability** is a number from 0 to 1 that says how likely something is.

**1.** *(review: 'An honest exam: validation')* That page used three sets: training (the orders before March 2018), validation (March to May 2018) and the exam (June to August 2018). After the choices (the model, the setting `alpha`, the threshold) were made on validation, what happened before the exam was opened?

- A. The exam was used to check the choices once more, and to change them if it disagreed
- B. The copy trained before March was scored on the exam as it was
- C. The chosen model was trained again on training + validation (all 77,867 orders bought before June), and then scored once on the exam
- D. The validation orders were deleted, so that they could not leak

**Your answer:**

**2.** *(review: 'An honest exam: validation')* On the exam, model B (model A plus each seller's late share, computed by `TargetEncoder`) lost to model A even on the orders of sellers it already knew: 0.7099 against 0.7370. What did that page read in it?

- A. A seller's lateness in the past did not carry into the summer, while the new input made the model lean on it; the split by time had warned "+0.004 ± 0.019, not shown"
- B. The exam held no orders of known sellers, so the number means nothing
- C. `TargetEncoder` has a bug for sellers it has already seen
- D. A seller's record always helps, so the exam must be wrong

**Your answer:**

**3.** *(review: 'Leakage: when the answer hides in the data')* A colleague proposed a new input: the days from the purchase until the seller handed the parcel to the carrier. Alone it scored AUC 0.6336 (not flagged as too good), it lifted the exam AUC from 0.7343 to 0.8520, and the timeline said its value is known only after the purchase in 99.83% of the orders (a median of 2.2 days later). What was the verdict?

- A. Add it: the "too good to be true" check did not flag it
- B. Add it: a higher exam AUC proves that an input is honest
- C. Never use it in any model: a column known after the purchase is forbidden everywhere
- D. For a warning given at the purchase it is a leak; for a second model asked when the parcel is handed over, it is a legitimate input; write down the moment of prediction first

**Your answer:**

**4.** *(review: 'Leakage: when the answer hides in the data')* With the seller and customer ids as one-hot inputs (one yes/no column per seller or customer), the seller id was worth +0.0478 of AUC in a random split; split by time, the ids gave 0.6855, below the honest 0.7343. Why?

- A. What the seller id "knew" in the random split was each seller's same weeks, which sat on both sides; split by time, the exam's weeks lie in the future, and the model leaned on memories that did not carry over
- B. One-hot columns only work in a random split
- C. The split by time removes the sellers from the exam
- D. The ids are filled in after delivery

**Your answer:**

**5.** *(review: 'Precision and recall')* Ten made-up products in three categories, with 6, 3 and 1 products, had per-category F1 scores of 0.769, 0.667 and 0. Their **weighted** average was (6 × 0.769 + 3 × 0.667 + 1 × 0) ÷ 10 = 0.662. What does a weighted average do?

- A. It gives every category the same say, so the small one counts as much as the big one
- B. It keeps only the categories with an F1 above 0.5
- C. It adds up the four boxes of all categories first, so it equals the accuracy
- D. It counts each category's score by its number of examples (its support), so the big categories decide the result and a small category that fails hardly moves it

**Your answer:**

**6.** *(review: 'ROC-AUC by hand')* At the threshold 0.5, the first model calls 3 exam orders late, 2 of them really late: a true positive rate (TPR, the share of late orders called) of 0.0030 and a false positive rate (FPR, the share of on-time orders called) of 0.0001. Someone gives scikit-learn's `roc_auc_score` these yes/no calls (1 or 0) instead of the probabilities. About what AUC comes out?

- A. 0.7343, the same, because ROC-AUC does not depend on a threshold
- B. About 0.5: almost every (late, on-time) pair is a tie at 0, and a tie counts one half; the AUC is (TPR + 1 − FPR) ÷ 2 = (0.0030 + 0.9999) ÷ 2 ≈ 0.501
- C. 1.0, because yes/no calls are exact
- D. An error, because `roc_auc_score` refuses whole numbers

**Your answer:**

**7.** *(review: 'Is 70% really 70%? Calibration')* You want to calibrate (repair the probabilities of) a model that is already trained, with scikit-learn 1.10's `CalibratedClassifierCV`, without training it again. An old tutorial writes `CalibratedClassifierCV(model, cv="prefit")`. What did that page say?

- A. It works the same in every version of scikit-learn
- B. Write `cv=5`: it keeps the trained model as it is
- C. Calibrate on the training orders instead: that needs no setting
- D. scikit-learn 1.10 refuses `cv="prefit"`: wrap the trained model in `FrozenEstimator(model)`, and calibrate on orders the model did not learn from

**Your answer:**

**8.** *(review: 'Test the pipeline')* After the fixes of that page, one test failed with `[(3, 'wrong_total')] == [(3, 'duplicate_key')]`. What was wrong?

- A. The pipeline's duplicate check was broken, and the code had to change
- B. The test: the row it planted had a new price but the old total, so it broke two rules and the check reported the first one; the code was right, so read the message before changing code
- C. pytest compared the two lists in a random order
- D. Two rules may never be checked in the same run

**Your answer:**

**9.** *(review: 'Python traps that interviewers love')* `def run_started(at=datetime.now()): return at`. A program calls `run_started()` twice, one second apart. What comes back?

- A. The same time twice: a default value is computed once, when the `def` line runs, so both calls get the moment the function was defined
- B. Two times, one second apart
- C. An error: a default value may not call a function
- D. `None` the first time and the time the second

**Your answer:**

**10.** *(review: 'The eval harness and the gate')* Next to every scorecard, the harness writes a **hash** of the prompt (the first 12 of the 64 characters that SHA-256, a fixed recipe, computes from the prompt's text), for example `f3cd7f5cd807`, and not only the prompt's name. Why?

- A. A hash makes the prompt shorter, so the model reads it faster
- B. A hash hides the prompt from people who should not read it
- C. The same text always gives the same hash and a change of one letter gives a completely different one, so "was it the same prompt?" becomes a comparison of two short strings; a name can stay the same while the text changes
- D. The model server refuses prompts without a hash

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a review is, what a silent bug is, the order in which to read, eight silent mistakes with their price, why fixes can surprise you, how to write the comments, and the interview round. Every new word is explained the first time it appears. The numbers about the shop come from the pages of phase 09 (each says which) and from the lab of this page, [`bug_by_bug.py`](../../labs/126-code-review-find-the-bugs/bug_by_bug.py), run on this server; its full output is in [`results.md`](../../labs/126-code-review-find-the-bugs/results.md). Leo's own mistakes are not named here: finding them is the practice.

### 1. Code review, and the bugs that make no noise

A **code review** is the moment when a colleague reads a change to the code before it joins the shared code. The change is usually sent as a **pull request** (a request to "pull" your change into the main version of the project, on a site such as GitHub), and the reviewer reads its **diff** (the lines removed and added, side by side). The reviewer approves it, or asks for changes with **review comments**: notes pinned to single lines. Google's public guide to code review says a reviewer should approve a change once it "definitely improves the overall code health of the system", even if it is not perfect. Reviews catch bugs, but they also spread knowledge: after a review, two people understand the code instead of one.

Most bugs make noise: the program stops with an error, a test goes red, a page does not load. A **silent bug** makes none. The script runs to the end, every line does what it says, and the number it prints is wrong. Think of a bathroom scale that reads five kilograms light: no alarm, no error, and everybody who steps on it is pleased. That is the danger: **in machine learning, a silent bug usually makes the score too good**, so nobody goes looking for it. Phase 09 measured how good: a column filled in after delivery lifted the exam AUC from 0.7343 to 0.9948 ('Leakage: when the answer hides in the data'), and a random split promised a gain of +0.036 for a model that the exam then found worse ('An honest exam: validation').

So a review of training code reads for a different thing than a review of a web page. It checks that the code is readable and correct, as always, and above all that **the number it prints means what it claims**. A rule that follows: when a new score is much better than the old one, the score has to prove itself, not the reviewer. Leo's 0.8632 against the first model's 0.7343 is exactly such a case.

### 2. How to read: the claim first, then the life of a model, following the exam rows

A script read from the first line to the last, at the speed of a novel, hides its mistakes well. Read it in a fixed order instead, as 'How to read a paper' reads a paper in passes.

**First, the claim.** Jump to the end: what does the script print, and what does it compare itself with? "exam ROC-AUC 0.8632 (the first model: 0.7343)" is a claim with two parts: a number and a comparison. Both must survive the review. Write them down.

**Then, the life of a model, from the top.** Every training script does the same six things, whatever order its author wrote them in. Read them in this order, and if the script does them in another order, that is already a finding:

| Step | What to ask | What goes wrong silently | Taught in |
|---|---|---|---|
| 1. **Data** | What does one row stand for? For each column: when does its value become known, compared with the moment of prediction? Does a join repeat rows? | an input filled in after the event; orders counted twice | 'Leakage: when the answer hides in the data', 'Joins and their traps' |
| 2. **Split** | Is the exam like real use: later in time, or new customers, as the model will meet them? Is it cut before anything is learned? | a random split of data that happens in time | 'Look before you model', 'An honest exam: validation' |
| 3. **Features** | Is every statistic (a median, a scale, a share, an encoding) learned from the training rows only, inside the pipeline? | the exam's rows or answers inside a feature | 'Leakage: when the answer hides in the data' |
| 4. **Fit** | Which rows does the model learn from? | the exam among the training rows | 'The first model, end to end' |
| 5. **Choices** | Where are the threshold, the setting and the model chosen? On validation? | a choice made by looking at the exam | 'The threshold is a business decision', 'An honest exam: validation' |
| 6. **Evaluation** | Which rows are scored, which class, which average, next to which baseline? | a score that the big class dominates; the training rows scored; the wrong class | 'Precision and recall', 'ROC-AUC by hand' |

**Following the exam rows.** One question does most of the work, asked of every line: **which rows does this line see, and could an exam row, or an exam answer, reach anything that is fitted or chosen here?** Picture a referee who watches one player for the whole match: here the player is the exam. Find the line where the exam is cut off. Every line above it that computes something from all the rows has seen the exam. Every line below it that uses the exam must only score, never fit or choose. And for every column, add the second half of the question: would this value exist at the moment of prediction? In a correct script, the exam appears in exactly one kind of line: the final score.

**At the pace of an interview.** In a ten-minute round: one minute for the claim, six to read the six steps out loud with a line number for every note, three to sort the notes by how serious they are and say them. Name what is good too: it shows you read the whole thing, and it is true.

### 3. Eight silent mistakes, and how each one looks

The examples below are not Leo's lines; they are the common forms of each mistake, so that you recognize the family when you meet one of its members. They come in the order of the reading: data, split, features, choices, evaluation. Their eight names are the kinds that the drill's `task.py` asks you to choose from; five of them are in Leo's script, three are not.

**1. An input known too late** (`known_too_late`, target leakage). A column whose value appears after the moment of prediction.

```python
orders["review_days"] = (orders["review_created"] - orders["purchase_time"]).dt.days
```

It reads like "how long until the customer was asked", but the shop sends the review form after the parcel has arrived. Price in phase 09: the exam AUC went from 0.7343 to 0.9948. A quieter one: the days until the seller handed the parcel to the carrier, known a median of 2.2 days after the purchase, lifted the AUC to 0.8520 without looking suspicious alone (AUC 0.6336). The check is the **timeline**: for every input, write when its value becomes known (`known_after()` in `src/orbit/models/leakage.py` measures it).

**2. The same order on both sides** (`duplicates_across`). A join that repeats rows (one row per item or per review instead of per order: fan-out, 'Joins and their traps'), followed by a random split, puts copies of one order into training and the exam. The copies are answered by memory. In our data even the honest table had 39 exam orders that were twins of a training order of the same customer in a random split; at the wrong grain, copies can be most of the exam. Check the row count after every join (`merge(..., validate="one_to_one")` stops if a key repeats).

**3. A random split where time matters** (`random_split`).

```python
train, test = train_test_split(orders, test_size=0.2)
```

`train_test_split` shuffles before it cuts, so the exam is a random fifth of all months, with the same weeks and sellers as the training part, and half of the training orders are newer than the exam orders they are tested on. The model will be used on next month's orders. Price in phase 09: the random split said a new input won by +0.036; on the exam by time it lost by −0.025. Fix: `split_by_time()` of `orbit.models.delivery.split` (cut 1 June 2018). A sign in the code: a script that compares its score with a score measured on another exam.

**4. A statistic fitted on all rows** (`fit_on_all_rows`, train-test contamination). Anything learned from data before the split: a median, a scale, a category's average answer.

```python
X = StandardScaler().fit_transform(X)  # before the split
X_train, X_test = X[:n], X[n:]
```

How much it leaks depends on what the statistic knows about the answer. A scale or a median of distances leaked almost nothing (+0.0001 of AUC); a seller's late share computed over all orders, the exam's answers and each order's own answer inside it, took the AUC from 0.7343 to 0.8045. Both are mistakes, because nobody can tell in advance which kind a statistic is. Fix: split first, and put every statistic inside the pipeline, which fits it on the training rows; for a share made of answers, scikit-learn's `TargetEncoder` adds cross fitting (each training order's value computed without its own answer).

**5. A choice made on the exam** (`chosen_on_exam`). A threshold, a setting or a model picked by the exam's score, and then the same exam reports that score.

```python
best = max(thresholds, key=lambda t: f1_score(y_test, p_test >= t))
```

Each choice fits the exam's luck a little. In phase 09, twenty "models" that gave random scores reached up to 0.5221 on the exam; the best of them scored 0.4987 on the validation months. Fix: choose on validation (a copy of the model trained before March 2018, scored on March to May), then touch the exam once.

**6. A score on the training rows** (`scored_on_training`).

```python
print(roc_auc_score(y_train, model.predict_proba(X_train)[:, 1]))
```

A model looks better on rows it learned from. In 'Leakage: when the answer hides in the data', a model with the customer id as an input scored 0.9720 on its training orders and 0.6284 on its exam. Look at which variable goes into every score.

**7. A score that the big class dominates** (`majority_metric`). Accuracy on a set where 96% of the orders are on time, or an F1 averaged over both classes with the weights of their sizes, reported as if it measured how well late orders are found. scikit-learn's `f1_score(y, called, average="weighted")` computes the F1 of each class and averages them, each counted by its number of orders:

> weighted F1 = (n_on time × F1_on time + n_late × F1_late) ÷ n

Read it as "the F1 of the on-time orders times their number, plus the F1 of the late orders times their number, divided by the number of all orders". Worked on the exam for a model that calls **nobody** late. The on-time class: every one of its 17,931 orders is "called on time" correctly, and the 672 late ones are called on time wrongly, so its F1 = 2 × 17,931 ÷ (2 × 17,931 + 672) = 35,862 ÷ 36,534 = 0.9816. The late class: nothing caught, F1 = 0. Weighted: (17,931 × 0.9816 + 672 × 0) ÷ 18,603 = **0.9461** (the lab printed the same). A model that does nothing gets 0.95. Its accuracy is 96.39%, as 'The first prediction' found for "always on time". The cure: report the F1, precision and recall **of the late orders** (`average="binary"`, scikit-learn's default, with `pos_label=1`), next to what doing nothing would score.

**8. The other class** (`wrong_class`). The probability of the wrong column, or labels swapped.

```python
p = model.predict_proba(X)[:, 0]  # column 0 is P(on time), not P(late)
```

The scores are read upside down: 'ROC-AUC by hand' measured the flipped scores at 0.2657, which is 1 − 0.7343. A relative of this mistake is feeding a score the wrong thing: `roc_auc_score(y, model.predict(X))` gives ROC-AUC the yes/no calls at 0.5 instead of the probabilities, and on the exam it printed **0.5015** instead of 0.7343, because almost every (late, on-time) pair becomes a tie. Look at the column index and at what goes into every metric.

### 4. Why a script with these mistakes still looks fine, and why fixes surprise

**Nothing complains.** scikit-learn has no way to know when the exam was cut or when a column was filled in; it fits what it is given. The tests of the delivery code check that functions work, not that a script uses them honestly. The review is the check that reads intentions. ('Tests for machine learning code' later turns some of these checks into tests.)

**Mistakes stack.** A script with several mistakes does not add their prices: one can hide or strengthen another. With a weighted F1, choosing the threshold that maximizes it pushes towards calling almost nobody, because 0.9461 is already near the top; the two mistakes together pick the worst threshold for Leo's team and report it as excellent.

**A fix can raise the number.** Fixing a split changes the exam. 'Leakage: when the answer hides in the data' scored the same honest model on a random exam (6.70% late, all months mixed) at 0.6257 and on the summer exam at 0.7343: the summer of 2018 was an easy period. So the AUC can go up when a random split is replaced by the split by time. A score on one exam cannot be compared with a score on another, and whether a number rises or falls says nothing about whether a fix is right. The only question is: is the new number honest?

**A fix can change nothing, and still be a fix.** A threshold chosen on the exam can happen to equal the one validation would choose. That run was lucky, but nobody can know it was lucky without an exam that was never looked at. A review judges the method, not today's number.

### 5. Writing the review comment

Finding the mistake is half of the work. The other half is a comment that gets it fixed and leaves the author glad to have been reviewed. Google's guide sums it up in three lines: "Be kind. Explain your reasoning." And find the balance between giving explicit directions and pointing out the problem while letting the developer decide. A good comment on a serious mistake has six parts:

1. **A label.** **Conventional Comments** (a public convention for review comments) starts each comment with a word that says what it is: `issue` (a problem), `suggestion`, `question` (you are not sure), `nitpick` (a small matter of taste, never blocking), `praise`. A decoration in brackets says whether it must be fixed before the change goes in: **blocking** or **non-blocking**. Google's guide asks for the same with "Nit:", "Optional:" and "FYI:". The label tells the author where to start.
2. **What you see,** on that line, in facts: "this line computes the share over all orders".
3. **Why it matters,** in the author's terms, with a number when you have one: what will happen in real use.
4. **A suggestion:** the function, the step, the page. The guide says the author owns the fix, so point the way rather than rewrite their code.
5. **A question rather than an order:** "Could we split first?" invites the author in; "Split first." gives orders. Ask real questions: maybe the author knows something you do not.
6. **A reproduction,** when you can: the smallest command or set of steps that shows the problem, with what you expected and what you got, so that the author can see it with their own eyes and does not have to trust you. "Drop column X from the inputs and the exam AUC goes from a to b: `uv run python ...`."

Write about **the code, never the person**. The guide's example: not a question that sounds like an accusation ("why did you use threads here, when there is clearly nothing to gain?"), but a statement about the code: "The concurrency model here is adding complexity to the system without any actual performance benefit that I can see." A worked pair, on mistake 6 of part 3 (scoring the training rows; not one of Leo's):

- Bad: "You scored on the training data. That's wrong."
- Good: "issue (blocking): line 40 scores the model on `X_train`, the rows it learned from, so 0.97 is a memory test; the exam orders are never scored. Suggestion: score `X_test` here, and print the training score next to it, so that a big gap shows. Reproduction: with `X_test` the same model prints 0.63. Was the training score meant as a check?"

**Praise, sincerely.** Conventional Comments asks for at least one praise comment per review, and warns: "Do not leave false praise." Praise something specific and true: a check that guards against a real trap, a clear name.

**The summary.** One comment at the top of the review: thanks, the verdict (approve, or "request changes"), how many blocking issues and what they share, the honest number if you have it, and an offer to help (pairing for an hour is worth ten comments). Kind is not soft: a blocking issue stays blocking, said once, clearly.

**One comment per mistake, the serious ones first.** Twenty comments on spaces and names bury the one that matters; let the automatic checker of 'Python that other people can read' handle style, and keep your comments for meaning.

### 6. The code review interview round

In an interview, "here is some code: find the bugs" tests a method more than luck. Say your method first (the claim, then top-down, following the exam rows), read out loud, and give each finding a line, a kind, a reason and a fix. Sort them: what makes the number wrong comes before what makes the code hard to read. The interviewer may hand you plain Python instead of a training script; the usual suspects there come from earlier pages: a default value made once ('Python traps that interviewers love'), two names for one object, a copy that is not a copy, a loop off by one ('Drill: binary search without mistakes'), money in floats, `except Exception: pass` that hides every error ('A small pipeline: read, check, write'), empty or strange inputs nobody tried ('Test the pipeline'), a loop inside a loop where a dictionary would do ('How fast is your code?').

End with **prevention**: for each finding, the guard that would have stopped it. A random split is stopped by one line in the training code that fails when the newest training purchase is not older than the oldest exam purchase (`assert train["order_purchase_timestamp"].max() < exam["order_purchase_timestamp"].min()`), or by a test that does the same. An input known too late is stopped by a timeline that the training code checks. A comment fixes one script; a guard fixes every later one.

### Key terms

| Term | Meaning |
|---|---|
| **Code review** | A colleague reads a change to the code before it joins the shared code, and approves it or asks for changes |
| **Pull request** | A request to bring your change into the main version of a project; the reviewer reads its diff |
| **Diff** | The lines removed and added by a change, shown side by side |
| **Silent bug** | A mistake that raises no error and fails no test: the program runs and prints a wrong number, in machine learning usually a too-good score |
| **Review comment** | A note pinned to one line of a change: a label, what you see, why it matters, a suggestion, a question, and a reproduction when possible |
| **Blocking / non-blocking** | Whether a comment must be resolved before the change goes in |
| **Nitpick** | A small comment about taste, never blocking |
| **Conventional Comments** | A public convention that starts each review comment with a label (issue, suggestion, question, nitpick, praise) and a decoration (blocking or non-blocking) |
| **Reproduction** | The smallest command or set of steps that shows a problem, with what you expected and what you got |
| **Reading top-down** | Reading a training script in the order of a model's life: data, split, features, fit, choices, evaluation, after reading its claim |
| **Following the exam rows** | Asking of every line which rows it sees, and whether an exam row or answer reaches anything fitted or chosen |
| **Weighted average (of a score)** | Each class's score counted by its number of examples; the big class decides, so a model that calls nobody late gets a weighted F1 of 0.9461 on our exam |
| **Guard** | A check in the code or a test that makes a mistake fail loudly the next time, instead of waiting for a reviewer |

### Common mistakes

- Reading the script once, at the speed of a story. Read the claim, then the six steps, with the exam in sight.
- Stopping at the first mistake. Scripts with one silent mistake usually have more; the paper of 'Leakage: when the answer hides in the data' warns that "where there is one leaking feature, there are more".
- Judging a fix by its number. A fix can raise the AUC (another exam) or change nothing (luck); ask whether the method is honest.
- Comparing a score with one measured on another exam. A random fifth of all months and the summer of 2018 are two different tests (0.6257 and 0.7343 for the same honest model).
- Commenting on style while a blocking mistake waits. Let the checker handle spaces; spend your comments on meaning.
- Writing about the person ("you forgot") instead of the code ("this line computes ...").
- Giving orders without reasons. "Use split_by_time" teaches nothing; "the model predicts next month, and this split mixes all months" teaches the rule.
- Praise that is not true or not specific. It devalues the praise that is.
- Rewriting the author's code in a comment. Point the way and let them own the fix, unless they ask.
- Fixing the script and forgetting the guard: the same mistake comes back in the next script.

### Read more

- Google, *Engineering Practices*, [How to write code review comments](https://google.github.io/eng-practices/review/reviewer/comments.html) (courtesy, explaining why, labeling severity) and [What to look for in a code review](https://google.github.io/eng-practices/review/reviewer/looking-for.html); the standard of approval is in [The standard of code review](https://google.github.io/eng-practices/review/reviewer/standard.html).
- [Conventional Comments](https://conventionalcomments.org/): the labels and decorations of part 5, with examples.
- scikit-learn user guide, [*Common pitfalls and recommended practices*](https://scikit-learn.org/stable/common_pitfalls.html): preprocessing fitted before the split, and leakage, with code.
- The paper of this phase: D. Sculley, Gary Holt, Daniel Golovin, Eugene Davydov, Todd Phillips, Dietmar Ebner, Vinay Chaudhary, Michael Young, Jean-François Crespo and Dan Dennison, [*Hidden Technical Debt in Machine Learning Systems*](https://proceedings.neurips.cc/paper_files/paper/2015/hash/86df7dcfd896fcaf2674f757a2463eba-Abstract.html), NeurIPS 2015. Its picture shows the model code as a small box among data collection, feature extraction and configuration: the boxes where Leo's mistakes live.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. Steps 1 and 4 read the shop's database (the PostgreSQL container `orbit-postgres` must be running); nothing is written to it. Step 3 needs no database.

This is a **drill**: you do the review yourself. The script under review is [`gym/126-code-review-find-the-bugs/buggy_train.py`](../../gym/126-code-review-find-the-bugs/buggy_train.py) (`gym/` holds the tasks you solve yourself, explained in [`gym/README.md`](../../gym/README.md)). You write your findings into [`task.py`](../../gym/126-code-review-find-the-bugs/task.py) next to it, and [`test_task.py`](../../gym/126-code-review-find-the-bugs/test_task.py) checks them. Do not open the lab folder `labs/126-code-review-find-the-bugs/` before step 4: it holds the fixed script, which names every mistake.

### 1. Read the claim, and run the script (1 min)

```bash
uv run python gym/126-code-review-find-the-bugs/buggy_train.py
```

`uv run` runs the script with the project's libraries. It takes about 4 seconds. What it printed on our server:

```
trained on 77,176 orders; exam 19,294 orders
exam ROC-AUC:  0.8632   (the first model: 0.7343)
best threshold: 0.35
F1:            0.9298
accuracy:      93.43%
```

Write down the claim: a ROC-AUC of 0.8632 against 0.7343, an F1 of 0.93, an accuracy of 93%. Notice already that the exam has 19,294 orders, not 18,603.

### 2. Review the script top-down (5 min)

Open `buggy_train.py` in your editor, with line numbers on, and `task.py` next to it. The top of `buggy_train.py` lists Leo's six steps and explains every word; his comments say what he meant each line to do. Read in the order of theory part 2 (data, split, features, fit, choices, evaluation), following the exam rows, and for every line ask: which rows does it see, and would its value exist at the purchase?

For each mistake, add one `Finding` to `FINDINGS` in `task.py`: the line number, one of the eight kinds of `KINDS` (five are in the script, three are not), and the comment you would post to Leo, in the six parts of theory part 5. The form:

```python
FINDINGS: list[Finding] = [
    Finding(line=10, kind="scored_on_training", comment="issue (blocking): what, why, ..."),
]
```

`uv run python gym/126-code-review-find-the-bugs/task.py` prints each of your findings next to the line it points to, so that you can check the numbers. Any line of a mistake counts (for a mistake spread over several lines, any one of them).

### 3. Check your findings (1 min)

```bash
uv run pytest gym/126-code-review-find-the-bugs
```

**pytest** runs the 8 tests of `test_task.py`. Before you write anything: `6 failed, 2 passed`. With the five findings of the model answer: `8 passed`. Five tests are one per mistake, and a failing one says in which step of the script that mistake is (for example "mistake 2 of 5, in the step '3. split' of the script, is not found yet"), or that your line is right and your kind is not. One test checks that every kind is one of the eight and every line exists; one checks that every comment has at least 12 words. A finding that matches none of the five is not an error, but pytest prints a warning, so that you look at it again: a comment on a correct line costs the author time.

How can the tests know the answers without showing them? For each mistake they keep a **fingerprint** of its lines: the first 12 characters of the SHA-256 hash of the line's text (a **hash** is a short code computed from a text; the same text always gives the same code, and the code cannot be turned back into the text; 'The eval harness and the gate' uses the same recipe for its scorecards). Reading `test_task.py` does not give the lines away.

### 4. The price of each mistake (2 min)

Now open the lab: [`fixed_train.py`](../../labs/126-code-review-find-the-bugs/fixed_train.py) is Leo's script with the five mistakes fixed, each change marked `FIX`, and [`bug_by_bug.py`](../../labs/126-code-review-find-the-bugs/bug_by_bug.py) trains Leo's model with any set of the five mistakes switched on. Both explain themselves at the top. Run both (about 4 and 12 seconds):

```bash
uv run python labs/126-code-review-find-the-bugs/fixed_train.py
uv run python labs/126-code-review-find-the-bugs/bug_by_bug.py
```

What the fixed script printed:

```
trained on 77,867 orders bought before 1 June 2018; exam 18,603 orders of June to August 2018, 672 late (3.61%)
exam ROC-AUC:  0.7098   (the first model on the same exam: 0.7343)
threshold 0.10, chosen on March to May 2018 (F1 there 0.2407)
late orders at that threshold: 5,771 called, 416 of 672 caught; precision 0.0721, recall 0.6190, F1 0.1291
for comparison: 'always on time' is right on 96.39% of the exam and catches no late order
Leo's list, the riskiest 5% (930 orders): 74 late
```

`bug_by_bug.py` first checks itself: with all five mistakes on it gives exactly the numbers of `buggy_train.py`, with all five off exactly those of `fixed_train.py` (it printed `True` twice). Then it fixes one mistake per line, in the order of a review. Its long lines, as a table ("reported F1" is the F1 the script would print; "list" is the late orders among the riskiest 5% of the exam):

| After fixing | Exam | AUC | Threshold | Reported F1 | F1 of the late orders | Called | Late caught | List |
|---|---|---|---|---|---|---|---|---|
| nothing (Leo's script) | random, 6.75% late | 0.8632 | 0.35 | 0.9298 | 0.4429 | 973 | 504 | 502 of 965 |
| + the input known too late | random | 0.7366 | 0.30 | 0.9062 | 0.1236 | 266 | 97 | 259 of 965 |
| + the split | by time, 3.61% late | **0.8045** | 0.55 | 0.9502 | 0.1228 | 110 | 48 | 166 of 930 |
| + the statistics fitted on all rows | by time | 0.7098 | **0.95** | 0.9463 | 0.0030 | **1** | 1 | 74 of 930 |
| + the threshold chosen on the exam | by time | 0.7098 | 0.25 | 0.9410 | 0.0701 | 355 | 36 | 74 of 930 |
| + the score of the big class (all fixed) | by time | **0.7098** | 0.10 | **0.1291** | 0.1291 | 5,771 | 416 | 74 of 930 |

What to look at:

- **The claim falls:** AUC 0.8632 → 0.7098, F1 0.9298 → 0.1291. The second F1 is not "worse": it finally measures the late orders, the ones Leo's team calls.
- **The AUC went up** when the split was fixed (0.7366 → 0.8045): another exam, the easier summer (theory part 4).
- **Threshold 0.95, one order called,** while the reported F1 stayed at 0.9463: two mistakes together chose "call almost nobody" and reported it as excellent.
- **The honest version 2 is below version 1:** 0.7098 against 0.7343 on the same exam (part 4 of the output: without the seller's share, the honest script is the first model, 0.7343, 76 of 930). Leo's new input, computed honestly, does not help, as 'An honest exam: validation' found for model B.

Part 3 of the output adds each mistake **alone** to the honest script: the input known too late alone gives 0.8218, the split alone 0.6545 (on its random exam), the statistics on all rows alone 0.8045, and the threshold chosen on the exam alone changes **nothing** (both pick 0.10). Part 5 prints the facts quoted in the model answer's comments, among them:

```
   average stars: late orders 2.27, on-time orders 4.29
   review form created after the purchase: 99.99% of reviewed orders, median 10.48 days after it
   review form created on or after the day of delivery: 94.68%
   'call nobody' on the exam by time: weighted F1 0.9461, F1 of the late orders 0.0000, accuracy 96.39%
```

We ran both scripts twice: the same numbers each time (the seeds are 42 for Leo's split and 0 for the folds of `TargetEncoder`).

### 5. Write the summary comment (1 min)

Write, in your notes, the comment you would put at the top of the review: thanks and one true praise, the verdict, the five blocking issues in one line each, the honest number, and an offer to help. Then compare it with the model answer in [Answers: practice](#answers-practice).

### What you built

- Your review of Leo's script, five findings with their lines, kinds and comments, in [`gym/126-code-review-find-the-bugs/task.py`](../../gym/126-code-review-find-the-bugs/task.py), checked by [`test_task.py`](../../gym/126-code-review-find-the-bugs/test_task.py) without giving the answers away
- The fixed script and the price of each mistake, with every number reproducible: [`labs/126-code-review-find-the-bugs/fixed_train.py`](../../labs/126-code-review-find-the-bugs/fixed_train.py), [`bug_by_bug.py`](../../labs/126-code-review-find-the-bugs/bug_by_bug.py), [`results.md`](../../labs/126-code-review-find-the-bugs/results.md)
- An answer for Sam: Leo's number is not real, and his script cannot be used to plan the calls or go into the service. Its 0.8632 comes from five silent mistakes; fixed, it scores 0.7098, below the first model's 0.7343 on the same exam, so the first model stays, and two more agents would be calling customers chosen on a number that does not exist. The review comments, in the model answer, tell Leo why each line matters and what to use instead.

**For the product:** nothing new. The first model stays the model of the phase; the guards suggested in the review belong to 'Tests for machine learning code'.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **silent bug** runs without an error and prints a wrong number; **following the exam rows** means asking of every line which rows it sees; the **exam** is the set of orders kept aside for the final score; a **review comment** is a note pinned to one line of a colleague's change.

**1.** In what order does the page read a colleague's training script in a review?

- A. From the last line up, because the report is what matters
- B. Only the lines the author changed, and nothing around them
- C. In alphabetical order of the function names
- D. First the claim (what it prints and what it compares itself with), then the life of a model from the top: data, split, features, fit and choices, evaluation, whatever order the script itself uses

**Your answer:**

**2.** What is the question that "following the exam rows" asks of every line?

- A. Is the line formatted by the automatic checker?
- B. Which rows does this line see, and could an exam row or an exam answer reach anything that is fitted or chosen here (and would the value exist at the moment of prediction)?
- C. How long does the line take to run?
- D. Does the line have a comment above it?

**Your answer:**

**3.** On the exam by time (17,931 on-time orders, 672 late), calling nobody late gets a weighted F1 of 0.9461. Why so high?

- A. Calling nobody is a good plan for Leo's team
- B. The on-time class carries 96.39% of the weight, and its own F1 is 0.9816 when nobody is called; the late class, with an F1 of 0, counts for only 3.61%
- C. A weighted F1 leaves the on-time orders out
- D. F1 is always higher than accuracy

**Your answer:**

**4.** In the lab, fixing Leo's split raised the exam AUC from 0.7366 to 0.8045. What does that mean?

- A. The fix changed the exam (a random fifth of all months became the summer of 2018, an easier period for this model), and scores on two exams cannot be compared: whether a number rises or falls says nothing about whether a fix is right
- B. The random split was the better split after all
- C. A split by time always leaks more than a random split
- D. ROC-AUC rises whenever a bug is fixed

**Your answer:**

**5.** Added alone to the honest script, choosing the threshold on the exam changed nothing: the exam and the validation months both picked 0.10. Why is it still a finding?

- A. It is not: a mistake that changes no number can stay
- B. Once the exam has helped to choose, its score is no longer an honest estimate, and nobody can tell how much luck it holds without a set that was never looked at; this time it was lucky, next month it may not be
- C. Because 0.10 is a bad threshold
- D. Because validation months always give better thresholds than the exam

**Your answer:**

**6.** Which review comment follows the page's advice?

- A. "Wrong. Use split_by_time."
- B. "You clearly don't know about leakage."
- C. "nitpick: split looks off maybe?"
- D. "issue (blocking): `train_test_split` here shuffles all the months together, so the exam is a random fifth of them and half of the training orders are newer than the exam orders, while the model will be used on next month's orders. Suggestion: `split_by_time()` (cut 1 June 2018), the exam our other models use. Would that work for your plan?"

**Your answer:**

**7.** What is a **reproduction** in a review comment?

- A. A copy of the author's whole script with your changes in it
- B. A screenshot of the final score
- C. The smallest command or set of steps that shows the problem, with what you expected and what you got, so that the author can see it for themselves (for example: drop `review_score` from the inputs, and the AUC goes from 0.8632 to 0.7366)
- D. A second review by another colleague

**Your answer:**

**8.** After all five fixes, Leo's version 2 scores 0.7098 on the exam, and the first model 0.7343 on the same exam. What does the model answer's summary comment tell Leo?

- A. Nothing about numbers: a review only comments on lines
- B. That the seller idea was foolish
- C. The honest number, plainly: version 2 is below version 1, because the seller's late share computed honestly does not help (as 'An honest exam: validation' found); thanks for what is good, keep version 1 for now, and an offer to work on the next idea together
- D. That he can report 0.8632 until a better model comes

**Your answer:**

**9.** Late orders get fewer stars (2.27 on average, on-time orders 4.29). Why is the review score still an input known too late?

- A. The customer gives it after the parcel arrives: the review form is created after the purchase in 99.99% of the reviewed orders (a median of 10.48 days later, and on or after the day of delivery in 94.68%), so at the purchase, when the warning is needed, it does not exist
- B. Because stars are text, not numbers
- C. Because 646 orders have no review
- D. Because averaging several reviews of one order is wrong

**Your answer:**

**10.** Which guard in the training code would stop a random split from coming back, before any reviewer reads the script?

- A. A comment that says "split by time"
- B. A larger `test_size`
- C. `random_state=0` instead of 42
- D. A check that fails when the newest training purchase is not older than the oldest exam purchase (`assert train[time].max() < exam[time].min()`), or a test that does the same

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Code review:** a colleague reads a change before it joins the shared code, and approves it or asks for changes.
- **Silent bug:** a mistake that raises no error; the program prints a wrong number, in machine learning usually a too-good score.
- **Leakage:** information about the answer that reaches a model in training or evaluation but will not exist when it is used.

### Machine learning engineering

**1. Here is a training script. What is wrong with it?**

*Say the method first: the claim, then data, split, features, fit, choices, evaluation, following the exam rows; then each finding with a line, a kind, a reason and a fix.*

**2. How do you review a pull request that changes a model's training code? What do you look at first?**

*The claimed number and its comparison; then the six steps; the usual suspects; what tests or checks would guard it.*

**3. A colleague's new model scores far better than the old one. What do you check in the code before you believe it?**

*Too good to be true: same exam? split? inputs known in time? statistics fitted where? choices made where? which metric?*

**4. What is a silent bug, and how do you stop the same one from coming back?**

*Runs, prints a wrong number; a guard per finding: an assertion, a test, a check in the pipeline.*

### Craft

**5. How do you write a review comment about a serious mistake without hurting the author?**

*A label, what, why, a suggestion, a question; about the code, not the person; a reproduction; true praise; a summary.*

**6. The author disagrees with your comment. What do you do?**

*Ask for their reasoning; show the reproduction; decide by evidence; take it to a call; escalate only for blocking issues.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers one:

| Question | In our words | Where the answer is |
|---|---|---|
| ML 69 | Code review: find the bugs in a given piece of code | Theory parts 2, 3 and 6, the practice with [Answers: practice](#answers-practice), and the model answer of interview question 1 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 126 | [Code review: find the bugs](phase-11-ship-the-first-model/126-code-review-find-the-bugs.md) | Drill | 7/10 | 9/10 | 2027-05-20 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 4 of the practice (put the next free number in the first column):

```
| N | 126 · Code review: find the bugs | Leo's late-delivery script with five silent mistakes (review score as input, random split, statistics on all rows, threshold chosen on the exam, weighted F1) against the same script fixed | buggy: AUC 0.8632, F1 0.9298 (weighted), on a random exam; fixed: AUC 0.7098, F1 of the late orders 0.1291 at threshold 0.10 chosen on March–May 2018, 416 of 672 caught, on the exam June–August 2018 | first model on the same exam: 0.7343; calling nobody: weighted F1 0.9461 | `uv run python labs/126-code-review-find-the-bugs/bug_by_bug.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git add -A` also takes your findings in `task.py`; to keep the drill fresh for a second attempt in a few weeks, copy your findings into your notes and undo the change first with `git checkout gym/126-code-review-find-the-bugs/task.py`:

```bash
git status
git add -A
git commit -m "Iteration 126: code review, find the bugs"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'An honest exam: validation', part 1: "After the choices are made, the chosen model is usually trained again on training + validation (all 77,867 orders) and then scored on the exam." The validation months are good training data once they have done their job, and the exam stays untouched until the very end. Leo's script skips the validation step entirely, which is one of the things this page's review is about.
*Why not the others:* A: changing a choice because the exam disagreed turns the exam into a validation set; its score is no longer honest. B: the copy trained before March served only to choose; the model that goes to the exam uses all the training orders. D: nothing is deleted; validation orders join the training orders for the final fit.

**2. A.** Taught in 'An honest exam: validation', part 7: "Even on the orders of sellers it knew, B lost (0.7099 against 0.7370): a seller's lateness in the past did not carry into the summer, while the input made the model lean on it." The random split had promised +0.036; the split by time had said "not shown". On this page, Leo's script uses the same idea, and its honest version gives the same 0.7098.
*Why not the others:* B: 16,201 of the 18,603 exam orders came from known sellers. C: `TargetEncoder` did what it should (cross fitting, smoothing); the input itself did not help. D: the exam is the honest judge here; the random split was the one that cheated.

**3. D.** Taught in 'Leakage: when the answer hides in the data', practice step 3: "For a warning at the purchase it is a leak; for a second model that is asked when the seller hands the parcel over, it is a legitimate input. Write down the moment first." The "too good" check missed it; the timeline decided.
*Why not the others:* A: passing one check does not make a column safe; the timeline is a separate check. B: a higher exam AUC is exactly what a leak produces. C: legitimacy depends on the moment the model is asked; at the handover, the handover time is known.

**4. A.** Taught in 'Leakage: when the answer hides in the data', check 6 and check 7: "Split by time, the ids as inputs give 0.6855, below the honest 0.7343: what the seller id 'knew' in the random split was each seller's same weeks." A random split put a seller's orders of the same stormy week on both sides; the id let the model use that, and it does not exist for next month.
*Why not the others:* B: the one-hot columns work in any split; they hurt in the split by time because their memories did not carry. C: 87.09% of the exam orders come from sellers also in training. D: ids exist at the purchase; their problem is memory, not timing.

**5. D.** Taught in 'Precision and recall', part 7: "Weighted average: the mean weighted by support. Big classes count more." In the example the category of 1 product with F1 0 lowers the result by little. On this page the same average, over two classes where 96% of the orders are on time, gives a model that calls nobody late a weighted F1 of 0.9461.
*Why not the others:* A: that is the macro average (0.2462 on the ten real categories). B: no average drops classes by their score. C: that is the micro average, which equals the accuracy for one label per example.

**6. B.** Taught in 'ROC-AUC by hand': ROC-AUC is the share of (late, on-time) pairs in which the late order has the higher score, a tie counting one half. With only two scores, 1 and 0, the ROC curve has one point between (0, 0) and (1, 1), at (FPR, TPR), and the area under the two straight pieces is (TPR + 1 − FPR) ÷ 2 = (0.0030 + 0.9999) ÷ 2 ≈ 0.501. The lab of this page printed 0.5015 for exactly this call. On this page, feeding a metric the wrong thing is a relative of mistake 8.
*Why not the others:* A: ROC-AUC does not depend on a threshold only when it gets the scores; the calls are already thresholded. C: the calls hold almost no ranking: 3 orders called of 18,603. D: `roc_auc_score` accepts any numbers as scores, including 0 and 1, and prints no warning: that is why the mistake is silent.

**7. D.** Taught in 'Is 70% really 70%? Calibration', common mistakes: "Writing `CalibratedClassifierCV(model, cv="prefit")` from an old tutorial: scikit-learn 1.10 refuses it. Wrap a trained model in `FrozenEstimator(model)` instead." And the repair is learned on a calibration set, never the training orders. A reviewer meets such lines often: code copied from an old tutorial.
*Why not the others:* A: settings change between versions; that page checked 1.10. B: `cv=5` trains new copies of the model on folds; it does not keep the trained one. C: a model looks calibrated on its own training rows (ECE 0.0029 there), so a repair learned there repairs nothing.

**8. B.** Taught in 'Test the pipeline', part 8, "A test can be wrong too": "the row we planted had a new price but the old total, so it broke two rules and the check reported the first one. The code was right; the test was not. Read the message before changing code." A reviewer reads the tests with the same care as the code.
*Why not the others:* A: the code was right; changing it would have broken it. C: the lists were compared in order; the order was not the problem. D: a row can break several rules; the check reports the first, by design.

**9. A.** Taught in 'Python traps that interviewers love', part 3: "`def run_started(at=datetime.now())` computes the time once, when the `def` line runs. Our run called it twice, one second apart, and got `12:23:17.771290` both times." A silent bug in plain Python: no error, a wrong value. The fix is a default of `None` and `datetime.now()` inside the function.
*Why not the others:* B: that is what the author expected, and why the trap is a trap. C: a default may be any expression; it is evaluated once. D: there is no `None` unless the default says so.

**10. C.** Taught in 'The eval harness and the gate', part 2: "The same text always gives the same hash, and a change of one letter gives a completely different one ... So 'the prompt is the same' becomes a comparison of two short strings." A score without the version of what produced it is a rumor. The tests of this page's drill use the same recipe the other way round: they keep the fingerprints of the lines where Leo's mistakes are, so they can recognize your line numbers without showing the lines.
*Why not the others:* A: the model gets the whole prompt; the hash is written only into the scorecard. B: a hash is not meant to keep a secret here; the prompt is in the repository anyway. D: the server knows nothing about hashes.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** Theory part 2: first the claim, written down (Leo's: 0.8632 against 0.7343), then the six steps of a model's life in their natural order. Leo's script computes its features before it splits; reading in the natural order makes that jump out, because step 3 appears above step 2.
*Why not the others:* A: the report tells you the claim, not where it went wrong. B: in a review of a change you read around it too; here the whole script is new. C: function names say nothing about the flow of the rows.

**2. B.** Theory part 2: "which rows does this line see, and could an exam row, or an exam answer, reach anything that is fitted or chosen here?", with the second half for every column: would the value exist at the moment of prediction. In Leo's script it catches the statistics on all rows (they see the exam), the threshold loop (it chooses on the exam) and the review score (it does not exist at the purchase).
*Why not the others:* A, D: style matters, but the checker handles it; it cannot see meaning. C: speed is a different review.

**3. B.** Theory part 3, mistake 7: the on-time F1 when nobody is called is 2 × 17,931 ÷ (2 × 17,931 + 672) = 0.9816; weighted, (17,931 × 0.9816 + 672 × 0) ÷ 18,603 = 0.9461. The lab printed 0.9461. A model that does nothing scores 0.95, so an F1 of 0.93 on its own proves nothing; on Leo's own random exam, 'always on time' already has an accuracy of 93.25%, next to his 93.43%.
*Why not the others:* A: calling nobody catches no late order; Leo's team would never call. C: the on-time orders decide it. D: F1 and accuracy measure different things; no rule orders them.

**4. A.** Theory part 4: the same honest first model scored 0.6257 on a random exam and 0.7343 on the summer exam ('Leakage: when the answer hides in the data'). In the lab's row, the statistics on all rows were still in (0.8045 is the number of leak 2 of that page), and the exam changed. Compare scores only on one exam.
*Why not the others:* B: the random split mixes the future into training; the summer exam is what real use looks like. C: the split by time removes a leak; the rise came from the exam. D: fixes can lower, raise or leave the number.

**5. B.** Theory part 4: "A review judges the method, not today's number." The exam is honest only if it was never used to choose. Here both picked 0.10 on a grid of 19 thresholds; with other months, or a finer grid, they could differ, and the exam's number would carry the luck of the choice ('An honest exam: validation': the best of 20 random scores reached 0.5221 on the exam).
*Why not the others:* A: a review cannot know a mistake is harmless without the untouched set the mistake used up. C: 0.10 is the honest choice here. D: validation is not better at picking; it is the set you are allowed to pick on.

**6. D.** Theory part 5: a label (`issue (blocking)`), what (the line shuffles all months), why (half the training orders are newer than the exam; real use is next month), a suggestion (`split_by_time()`), a question. It talks about the code.
*Why not the others:* A: an order with no reason teaches nothing. B: about the person, and unkind. C: a serious mistake labeled `nitpick` and hedged: the author will skip it.

**7. C.** Theory part 5, point 6: a reproduction lets the author see the problem with their own eyes. The lab's number is the one quoted: dropping the review score takes the AUC from 0.8632 to 0.7366 (bug_by_bug.py, part 2).
*Why not the others:* A: rewriting the script takes the fix away from its owner. B: a screenshot shows the claim, not the cause. D: a second reviewer is a second opinion, not a reproduction.

**8. C.** Theory part 5, the summary: thanks, true praise, the verdict, the blocking issues, the honest number, an offer to help. The number is plain: 0.7098 against 0.7343 on the same exam. Saying it kindly does not mean hiding it; Sam needs it to decide, and Leo needs it to learn.
*Why not the others:* A: the honest number is the most useful line of the review. B: the idea was reasonable; 'An honest exam: validation' had to measure it to know. D: 0.8632 is not a property of the model; reporting it would mislead every reader.

**9. A.** Lab part 5: the form is created after the purchase in 99.99% of the reviewed orders, a median of 10.48 days later, on or after the day of delivery in 94.68%. The stars do follow lateness (2.27 against 4.29), which is why the column helps the model: it tells the story after the end. Alone, added to the honest script, it lifts the exam AUC from 0.7098 to 0.8218.
*Why not the others:* B: stars are numbers from 1 to 5. C: missing values are filled with a median; that is not the problem. D: averaging per order is correct, and Leo did it right (no repeated orders).

**10. D.** Theory part 6: a guard makes the mistake fail loudly. The assertion fails the moment any training order is newer than an exam order, which a random split always produces. 'Tests for machine learning code' builds such tests.
*Why not the others:* A: a comment does not run. B: a larger exam is still a random exam. C: another seed gives another random split, as leaky as the first.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#answers-interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Here is a training script. What is wrong with it?

- **Method out loud:** read the **claim** (metric, number, baseline it compares with), then top-down in the order of the model's life: **data → split → features → fit → model/threshold selection → evaluation**, regardless of the script's own order. For every line, **follow the test rows**: which rows does it see, does test data (rows or labels) reach anything fitted or selected; for every feature, is it available at **prediction time**?
- **ML suspects:** **target leakage** (post-outcome features), **random split** on temporal or grouped data, **preprocessing fitted before the split** (scalers, imputers, target encoding, feature selection, resampling outside CV), **selection on the test set** (threshold, hyperparameters, early stopping), **misleading metric** (accuracy or weighted F1 on imbalanced data, no baseline), **evaluation on training data**, **duplicates across the split**, **wrong class column** / swapped labels, **AUC fed hard predictions**.
- **Generic suspects:** mutable defaults, aliasing and shallow copies, off-by-one, float money, swallowed exceptions, unhandled empty input, resource leaks, quadratic loops.
- **Report:** each finding with line, kind, impact, fix, severity; blocking first. Ours: five findings took AUC 0.8632 → 0.7098 and F1 0.9298 → 0.1291 (late class).
- **Prevention:** a guard per finding (assert time ordering, a feature timeline check, `Pipeline` everywhere, a single evaluation function used by all models).

#### 2. How do you review a pull request that changes a model's training code? What do you look at first?

- First the **claimed improvement**: which metric, on which set, against which baseline, measured the same way as the old model? A comparison across different test sets is invalid.
- Then the data flow, top-down, with the test set in sight: features available at prediction time, the split (time or group as in production), every fitted step inside the pipeline, selection on validation only, the metric for the class that matters.
- Then reproducibility (seeds, data version), tests for the new logic, and readability; style last, and only what the linter cannot catch.
- Ask for evidence: a run on the standard exam, an ablation of the new feature, a comparison with the current model on the same rows.

#### 3. A colleague's new model scores far better than the old one. What do you check in the code before you believe it?

- **Same exam?** Same rows, same period, same metric definition (ours: Leo's random exam vs the summer exam).
- **Split:** time-based or group-based like production; no future rows in training.
- **Features:** a timeline per new feature; one feature alone near AUC 1, or a big jump when it is added (ours: review score alone +0.11 of AUC on the honest script).
- **Fitting:** every statistic fitted inside the pipeline on training rows.
- **Selection:** threshold and hyperparameters chosen on validation, test used once.
- **Metric:** class-specific scores and a baseline (weighted F1 0.9461 for calling nobody).
- Then rerun honestly; ours fell from 0.8632 to 0.7098, below the old 0.7343.

#### 4. What is a silent bug, and how do you stop the same one from coming back?

- A defect that raises no error and fails no existing test, but produces wrong output; in ML typically an optimistic metric (leakage, wrong split, wrong metric), so nobody investigates.
- Stop recurrence with **guards** at the level where the bug lived: assertions in the training code (time ordering of train and test), data tests (feature timestamps before the prediction time, row counts after joins), a shared evaluation function with the right metric and baseline, behavior tests on the model, a review checklist.
- Each finding in a review should end as a test or a check, so the next script fails loudly.

#### 5. How do you write a review comment about a serious mistake without hurting the author?

- **Label** the severity (Conventional Comments: `issue (blocking)`; Google: "Nit:", "Optional:").
- **What** (a fact about the line), **why** (impact in production, with a number), **suggestion** (the function or pattern), **a question** ("Could we ...?"), and a **reproduction** (a command with expected vs actual).
- About the **code, not the person** ("this line computes ...", not "you forgot ...").
- **Sincere, specific praise** for what is right; a **summary** with the verdict and an offer to pair. Kind is not vague: blocking stays blocking.

#### 6. The author disagrees with your comment. What do you do?

- Assume they may know something you do not: ask for their reasoning, and listen.
- Move the discussion to evidence: the reproduction, a measurement on the standard exam, the documentation.
- If it is a matter of taste, let it go (it was a nitpick). If it is a correctness issue, keep it blocking and explain the consequence once more, in other words; a short call often settles what ten comments cannot.
- If you still disagree on something that matters, ask a third person (the tech lead) to decide, and record the decision so that the next review does not repeat the debate.

### Answers: practice

#### The five findings

Line numbers are those of `buggy_train.py` as it is in the repository. Each comment is written as it would be posted to Leo.

```python
FINDINGS: list[Finding] = [
    Finding(
        line=78,  # also 62 and 66: where review_score comes from
        kind="known_too_late",
        comment=(
            "issue (blocking): review_score is given by the customer after the parcel "
            "arrives: the review form is created a median of 10.48 days after the purchase, "
            "on or after the day of delivery in 94.68% of the orders. At the purchase, when "
            "your team wants the warning, it does not exist yet, so the model learns 'one "
            "star means late', which is true but too late to act on. Reproduction: remove "
            "it from INPUTS and the exam AUC goes from 0.8632 to 0.7366 "
            "(labs/126-code-review-find-the-bugs/bug_by_bug.py). Suggestion: keep only "
            "inputs known at the purchase. Could we write down, for each input, when its "
            "value becomes known?"
        ),
    ),
    Finding(
        line=122,
        kind="random_split",
        comment=(
            "issue (blocking): train_test_split shuffles all the months before it cuts, so "
            "the exam is a random fifth of them: 99.38% of its orders have their seller in "
            "training, and half of the training orders are newer than the exam order they "
            "are tested on. The model will be used on next month's orders. Suggestion: "
            "split_by_time() from orbit.models.delivery.split (cut 1 June 2018), the exam "
            "all our models use; then the comparison with 0.7343 on line 146 is on the same "
            "orders. Would that work for you?"
        ),
    ),
    Finding(
        line=115,  # also 116 and 117: the medians and the scale
        kind="fit_on_all_rows",
        comment=(
            "issue (blocking): the seller's late share is computed over all orders, so the "
            "exam's answers, and each order's own answer, are inside its input; the medians "
            "(line 116) and the scale (line 117) also see the exam. Reproduction: with only "
            "this left (no review score, split by time) the AUC is 0.8045; computed from "
            "the training orders only, 0.7098. Suggestion: split first, and put all three "
            "in one Pipeline, with scikit-learn's TargetEncoder for the seller share (it "
            "does the cross fitting), as model B of 'An honest exam: validation'. What do "
            "you think about moving the split above step 2?"
        ),
    ),
    Finding(
        line=131,
        kind="chosen_on_exam",
        comment=(
            "issue (blocking): the threshold is picked by the exam's F1, and then the same "
            "exam reports the F1 at that threshold, so the exam helped choose and its "
            "number is no longer an honest estimate. Suggestion: choose on March to May "
            "2018 with a copy of the model trained before March, as 'The threshold is a "
            "business decision' does, and look at the exam once at the end. With the other "
            "fixes, validation picks 0.10. Could we move the choice into the training "
            "months?"
        ),
    ),
    Finding(
        line=105,  # also 143 and 149: the accuracy, with no baseline next to it
        kind="majority_metric",
        comment=(
            "issue (blocking for the report): average='weighted' gives the on-time orders "
            "96% of the weight, so this F1 mostly measures the orders your team never "
            "calls: calling nobody scores 0.9461 on the summer exam. The accuracy on line "
            "143 has the same problem ('always on time' scores 96.39%). Suggestion: the F1, "
            "precision and recall of the late orders (scikit-learn's default "
            "average='binary'), with 'always on time' printed next to them. Honest: F1 "
            "0.1291, 416 of 672 late orders caught at 0.10. Was there a reason to pick "
            "'weighted'?"
        ),
    ),
]
```

With these findings, `uv run pytest gym/126-code-review-find-the-bugs` says `8 passed`.

Notes:

- **Several lines per mistake.** The review score appears on lines 62, 66 and 78; the statistics on all rows on lines 113 to 117; the threshold choice on lines 130 to 132; the weighted score on lines 99 to 105 and 142 to 149; the split on lines 120 to 122 and in the comparison of line 146. Any of them counts. In a real review, put the comment on the line where the fix goes, and mention the others.
- **What is not a mistake.** The three kinds that are not in the script are worth a sentence of praise: the scores are averaged per order and the merge has `validate="one_to_one"` (no repeated orders: `duplicates_across` would need them), the AUC is computed on the exam rows (`scored_on_training`), and `predict_proba(...)[:, 1]` takes the probability of "late" (`wrong_class`).
- **The order of the script is itself a hint.** Leo's step 2 (features) comes before step 3 (split): any statistic in step 2 has seen the exam.

#### The summary comment

> Thanks, Leo: this is a clear script, easy to follow, and some of it is better than code we see from engineers. Averaging the review scores per order and `validate="one_to_one"` protect you from a trap that catches many people, `random_state` makes the run repeatable, and `[:, 1]` is the right column.
>
> I'm requesting changes before we use it to plan the calls or put it in the service: five blocking issues, all of the same family. Each one lets the model see something it will not have when it is used for real: the review score (written after delivery), a random split (all months mixed), the seller share and the scale computed with the exam's answers, a threshold chosen on the exam, and a weighted F1 that mostly scores the on-time orders. The comments on the lines have the details and a command to reproduce each one.
>
> With all five fixed (labs/126-code-review-find-the-bugs/fixed_train.py), the model scores AUC 0.7098 on the summer exam, against 0.7343 for the current model on the same orders, so for now the current model stays, and the case for more agents does not hold yet. That is not a judgment on the idea: the seller's record was a reasonable thing to try, and it took a careful experiment ('An honest exam: validation') to show that it does not help yet. I'd be glad to pair for an hour on your next idea; the review score could become a useful input for a second model that is asked after delivery.

#### The fixed script

[`labs/126-code-review-find-the-bugs/fixed_train.py`](../../labs/126-code-review-find-the-bugs/fixed_train.py) shows every change, marked `FIX 1` to `FIX 5`: no review score; `split_by_time()` before anything is learned; the medians, the scale and the seller share (`TargetEncoder` with cross fitting) inside one pipeline; the threshold chosen on March to May 2018 with a copy trained before March; and the F1, precision and recall of the late orders next to "always on time". Its numbers are in step 4 of the practice.

---

<!-- nav:start -->
**Previous:** [125 · Drill: an LRU cache](125-drill-an-lru-cache.md) · **Next:** [127 · Review: ship the first model](127-review-ship-the-first-model.md) · [Phase 11: Ship the first model](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 37 iterations)
<!-- nav:end -->
