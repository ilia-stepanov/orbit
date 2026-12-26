# 064 · Can we trust the grader?

`AI` · `Lab` · [Phase 06: Prove it works](README.md) · 30 minutes

**Goal:** find out how far Orbit's grading model can be trusted before it decides which changes reach customers. Count its agreement with a careful reader properly, on the fifty answers of 'Build a golden set' (how many bad answers it catches, how many good ones it leaves alone, and how much of its agreement is luck), then test three of its habits with experiments where we know what the verdict should be: does it prefer the answer it sees first, the longer answer, and its own writing? Measure fixes, and mark answers yourself so that the numbers become yours.

**You will learn:** the confusion table with "fail" as the positive class, and why that choice matters; the true positive rate, the true negative rate and precision; why raw agreement misleads when most answers pass; Cohen's kappa, worked out by hand and checked against scikit-learn; inter-annotator agreement; how to measure position bias with swapped pairs, verbosity bias with padded answers, and self-preference with rewrites, and what such experiments cannot prove; pairwise comparison against a pass/fail mark; the ways to reduce each bias, four of them measured; and how to answer "How do you validate an LLM judge against human labels?" in an interview.

**Words you need first:**

- **Grader (LLM-as-judge):** the separate call to a language model built in 'A model as the grader' ([`src/orbit/evals/judge.py`](../../src/orbit/evals/judge.py)) that reads one saved answer and returns a **verdict** ("pass" or "fail") with a reason, following a **rubric** (written marking rules). It has two: `correctness-v1` compares the answer with the **reference** (the right answer of the case), `faithfulness-v1` checks every **claim** (one statement that can be true or false) against the **chunks** (pieces of handbook pages) the assistant read.
- **Golden set and saved answers:** the fifty test cases of 'Build a golden set' ([`evals/handbook_golden.json`](../../evals/handbook_golden.json)), split into a **dev** part (25 cases you may read and tune on) and a **test** part (25 held out), and the assistant's answers to them, saved by 'Answer scores' ([`evals/reports/golden-answers.json`](../../evals/reports/golden-answers.json)).
- **The course author's marks:** [`evals/reports/human-marks-063.json`](../../evals/reports/human-marks-063.json), pass or fail with a reason for all fifty answers and both rubrics, written by the AI model that wrote 'A model as the grader', before the grader ran. Not a person's marks, and not yours.
- **Pairwise comparison:** a grader sees two answers to the same question and says which is better, or a tie ('A model as the grader', the first of the paper's three ways).

> **From Ines, product manager of the assistant:** Next month the gate goes live: any change that lowers the grader's pass rate will be turned away, and nobody will read the answers first. So the grader becomes the most powerful reviewer in the team, and I have never seen its own review. Leo's agents have heard that these models like long answers, the first answer they see, and their own writing. Before I hand it the keys, show me how often it is wrong, in which direction, and whether those rumours are true for ours.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Count the grader's agreement properly, mark ten answers yourself, watch the position decide a verdict | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught: the grader and its marks, the scores of the answers and of the search, the golden set, reading answers, splitting a number into parts, the arena of models, and reading a paper. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 064` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: the **grader** (or judge) is a language model that marks answers; a **rubric** is its written marking rules; a **verdict** is its mark, "pass" or "fail"; a **case** is one test question of the golden set with its right answer (the **reference**); a **chunk** is one piece of a handbook page.

**1.** *(review: 'A model as the grader')* Two full runs of the grader, at temperature 0 (the model always takes its most likely next token), gave the same 100 verdicts and, word for word, the same 100 reasons. What may you conclude?

- A. That on this server a change in the marks comes from a change in the answers or in the rubric, not from chance; it says nothing about whether the marks are right
- B. That the grader's marks are right, because a right grader never changes its mind
- C. That the grader agrees with people on every answer
- D. That the answers were graded only once and copied

**Your answer:**

**2.** *(review: 'A model as the grader')* Graded with the same rubrics, Qwen3-1.7B (the small model) passed 46 of 50 answers on correctness and agreed with the course author on only 31; it passed 19 of the 23 answers the author marked wrong. What was the lesson?

- A. Small graders are always better, because they are faster
- B. The rubric was wrong, because the two graders disagreed
- C. A cheap grader that says "pass" to almost everything turns every change green with confidence; a smaller grader is used only after it has been measured against the same marks
- D. The small model should grade faithfulness instead, where it agreed more

**Your answer:**

**3.** *(review: 'A model as the grader')* In the paper of this phase, GPT-4 as a judge called a wrong maths answer right in 14 of 20 cases with its default prompt, in 6 of 20 after working the problem out itself, and in 3 of 20 when it was given a reference answer. Which design choice of Orbit's grader does this support?

- A. Grading with a scale from 1 to 10
- B. Giving the correctness rubric the reference answer of the golden set
- C. Switching thinking off on the server
- D. Grading two answers side by side

**Your answer:**

**4.** *(review: 'Answer scores')* The code check "behaviour by kind" passed 31 of the 34 answerable cases. The grader of 'A model as the grader' passed 24 of them. Why is the code check so much kinder?

- A. The code check reads the reference answer more carefully
- B. The code check was run on a different day
- C. The code check counts citations, and most answers had them
- D. For an answerable case it only asks "did the answer decline?": an answer that gives a wrong number or misses the question still passes it

**Your answer:**

**5.** *(review: 'Search scores')* The search scores are means over the 38 cases that have evidence to find. When one case moves from a miss to a hit, by about how much does hit@5 change?

- A. 0.5 percentage points
- B. 1 percentage point
- C. 2 percentage points
- D. About 2.6 percentage points (1 of 38)

**Your answer:**

**6.** *(review: 'Build a golden set')* The golden set has ten slots, `o01` to `o10`, for the owner's own questions. What does code that reads the golden set do with a slot that is still empty?

- A. It stops with an error until all ten are filled
- B. It skips the slot: every page counts the fifty, plus the owner's cases once they are filled, and its code must work both ways
- C. It fills the slot with a random question from the handbook
- D. It counts the slot as a failed case

**Your answer:**

**7.** *(review: 'Look at the answers first')* Of the failure groups of that page, which one can only be found by reading the answer next to the rule, and not by a check in code?

- A. Cited a label that was never in the prompt
- B. Showed a managers-only page to a customer (its quotes can be searched for)
- C. The rule never reached the model (the search scores see it)
- D. Misread a rule it was given: a real sentence from the wrong row of a table, or the old version of a dated rule

**Your answer:**

**8.** *(review: 'Why did the number drop?')* A total fell, and that page split it by one dimension (a column such as the state) to see which parts carry the change. What is that step called, and why is it done?

- A. Sampling: to make the query faster
- B. Segmentation: a total can hide that one part changed a lot while the others did not, and the parts show where to look
- C. Normalization: to remove repeated data from the table
- D. Deduplication: to count every sale once

**Your answer:**

**9.** *(review: 'Thinking models and choosing a model')* In the table of benchmarks of that page, LMArena is the one where "people ask two hidden models the same question and vote for the better answer". What kind of evaluation is that?

- A. A pairwise comparison by people: two answers to one question, the judge picks the better one, and many votes rank the models
- B. A multiple-choice exam with known right answers
- C. A score from 1 to 10 given by a model to each answer
- D. A test of code, checked by running it

**Your answer:**

**10.** *(review: 'How to read a paper')* The paper of this phase says GPT-4 agreed with human experts 85% of the time. Before you use that number to trust Orbit's grader, which questions from 'How to read a paper' matter most?

- A. Who are the authors, and how many times was the paper cited?
- B. Was it peer reviewed, and at which conference?
- C. Compared with what, and on which data: agreement with what kind of judge, on what kind of question, with which grader, and would it hold here, on our answers and our model?
- D. How long is the paper, and does it have an ablation?

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What it means to trust a grader, how to count its agreement with a person properly (the confusion table, two rates, precision, and Cohen's kappa), then experiments on three of its habits (the place of an answer, its length, and whose words it is in) and a comparison of pairwise and pass/fail grading. Then the fixes, four of them measured, and what a person must still do. Every new word is explained the first time it appears. The experiments are in [`labs/064-can-we-trust-the-grader/`](../../labs/064-can-we-trust-the-grader/), and every number comes from a command of its script `trust_the_grader.py`, run on our server with Qwen3-8B as the grader (one Tesla V100 graphics card, temperature 0, thinking off, the reply's form enforced by the server, as in 'A model as the grader'), on the fifty cases of 'Build a golden set' and the answers saved by 'Answer scores'. Each experiment ran once; at temperature 0 our grader gives the same verdicts on a second run ('A model as the grader').

### 1. What "trust the grader" means

From 'The eval harness and the gate' on, the grader's pass rate will decide whether a change to the assistant is accepted. A grader can be wrong in two ways, and they cost different things:

- It **passes a bad answer**. Then a change that breaks answers can look safe, and reach customers. This is the dangerous mistake.
- It **fails a good answer**. Then a good change can be turned away, and people lose time reading false alarms. This is the annoying mistake.

So "can we trust it?" is two questions, not one: how many bad answers does it catch, and how many good answers does it leave alone? We answer them in two ways. First, by comparing its marks with **labels**: marks given by a careful reader, which we treat as the right answer for each case (the **ground truth**, as in 'Build a golden set'). Second, by **experiments** where we change one thing about an answer that should not matter (its place, its length, its words) and see whether the verdict moves.

**Where our labels come from, honestly.** The only labels on all fifty answers today are [`evals/reports/human-marks-063.json`](../../evals/reports/human-marks-063.json). The file's name says "human", but they were written by the **course author**: the AI model that wrote 'A model as the grader', reading every answer against its reference and its chunks, before the grader ran. That is a careful reading, and it is still a model's reading, not a person's, and not yours. Every number below that says "agreement" means agreement with the course author's marks. The practice has you mark answers yourself with `judge.py mark` (into `evals/owner-marks.json`), and every command of the lab works with your file in place of the author's. Your marks are the ones that count: the grader will judge Orbit's assistant for Orbit's people.

### 2. The confusion table, with "fail" as the positive class

Put the two marks of every answer into a table with two rows (the label) and two columns (the grader). This is the **confusion table** (also called the confusion matrix): it shows where the grader is confused. One mark is chosen as the **positive class**: the outcome we are looking for. We choose **fail**, because the grader's job in the gate is to find bad answers, the way a smoke alarm's job is to find smoke. Then the four cells get their usual names:

| | grader says fail | grader says pass |
|---|---|---|
| **label: fail** (a bad answer) | **true positive (TP)**: caught | **false negative (FN)**: missed |
| **label: pass** (a good answer) | **false positive (FP)**: a false alarm | **true negative (TN)**: left alone |

For correctness, `agree` counts (with the course author's marks): TP = 19, FN = 4, FP = 2, TN = 25. The 4 missed are `g12`, `g17`, `g33`, `g35`; the 2 false alarms are `g04` and `g10` ('A model as the grader' read each of them).

**Why the choice of the positive class matters.** The rates of the next part are named after the positive class. With "fail" as the positive, the **true positive rate** is the share of bad answers caught: the number the gate depends on. If you chose "pass" as the positive instead, the same table would give a "true positive rate" of 25 / 27 = 0.93 (good answers passed), a fine-looking number, and the dangerous count (bad answers missed) would hide under another name. Interviewers and papers read a rate by its name, so name the positive class out loud, and make it the rare, costly thing you are hunting: the late order in 'The first prediction', the bad answer here.

### 3. Two rates, and precision

The **true positive rate** (TPR, also called **recall** or **sensitivity**) is the share of bad answers that the grader fails:

```
TPR = TP / (TP + FN)
```

Read it "true positives divided by all the answers that are really bad". For correctness: 19 / (19 + 4) = 19 / 23 = **0.826**. The grader catches about 4 bad answers in 5.

The **true negative rate** (TNR, also called **specificity**) is the share of good answers that the grader passes:

```
TNR = TN / (TN + FP)
```

Read it "true negatives divided by all the answers that are really good". For correctness: 25 / (25 + 2) = 25 / 27 = **0.926**.

A third number answers a different question: when the grader says "fail", how often is it right? That is the **precision** of a fail:

```
precision = TP / (TP + FP)
```

Read it "true positives divided by all the answers the grader failed". For correctness: 19 / (19 + 2) = 19 / 21 = **0.905**. Recall (TPR) and precision are the two numbers of any model that sorts things into yes and no, a grader included: recall says how much of what you hunt you find, precision how much of what you found is real. ('Precision and recall', later in the course, treats them for every classifier.)

Now faithfulness, with the same author's marks: TP = 3, FN = 7, FP = 1, TN = 39. **TPR = 3 / 10 = 0.300**: of the 10 answers the author marked unfaithful, the grader caught 3. TNR = 39 / 40 = 0.975, precision = 3 / 4 = 0.75. The faithfulness grader rarely raises a false alarm, and misses most of what it is there to find.

Which rate matters more depends on what each mistake costs. For a gate, a missed bad answer (a low TPR) lets a broken change through; a false alarm (a low TNR) costs a person a few minutes of reading. So we accept a grader for the gate only if its TPR is high enough, and watch its TNR so that people keep reading its alarms.

### 4. Why raw agreement misleads

**Raw agreement** is the share of answers where the two marks are the same: (TP + TN) / n. For correctness (19 + 25) / 50 = **0.88**; for faithfulness (3 + 39) / 50 = **0.84**. The two look close. Their TPRs are 0.83 and 0.30.

The reason is the **base rate**: how common each mark is. The author failed 23 of 50 answers on correctness, but only 10 of 50 on faithfulness. Imagine a lazy grader that writes "pass" on every answer without reading it. It agrees with the label on every good answer, and catches nothing:

| | lazy grader's agreement | its TPR | our grader's agreement | our grader's TPR |
|---|---|---|---|---|
| correctness (23 of 50 bad) | 27 / 50 = 0.54 | 0 | 0.88 | 0.83 |
| faithfulness (10 of 50 bad) | 40 / 50 = **0.80** | 0 | 0.84 | 0.30 |

On faithfulness, the grader beats doing nothing by 4 points of agreement. When most answers pass, agreement mostly counts the easy passes that any grader gets, the same trap as "always on time" scoring 93.23% in 'The first prediction'. And as the assistant improves, bad answers get rarer and agreement rises on its own, while the grader's eye stays as it was. So report TPR and TNR, and a number that discounts luck.

### 5. Cohen's kappa: agreement beyond chance

**Cohen's kappa** (κ, the Greek letter kappa; Jacob Cohen, 1960) asks: how much better than chance do the two judges agree? It compares the agreement we saw with the agreement two judges would reach by luck if each marked at its own rate without looking at the answers:

```
κ = (p_o − p_e) / (1 − p_e)
```

Read it out loud: "kappa equals the observed agreement minus the expected agreement, divided by one minus the expected agreement". The symbols:

- **p_o**, the **observed agreement**: the raw agreement of part 4.
- **p_e**, the **expected agreement by chance**: if the label says fail on a share *a* of the answers and the grader says fail on a share *b*, and they chose independently, both say fail on a share *a × b* and both say pass on *(1 − a) × (1 − b)*. So p_e = a × b + (1 − a) × (1 − b).
- The top, p_o − p_e, is how far the judges beat chance; the bottom, 1 − p_e, is how far they could have beaten it. κ = 1 is perfect agreement, κ = 0 is no better than chance, and below 0 is worse than chance.

**Worked example, correctness.** The author fails 23 of 50 (a = 0.46); the grader fails 19 + 2 = 21 of 50 (b = 0.42).

- p_o = (19 + 25) / 50 = 0.880
- p_e = 0.46 × 0.42 + 0.54 × 0.58 = 0.1932 + 0.3132 = 0.5064
- κ = (0.880 − 0.5064) / (1 − 0.5064) = 0.3736 / 0.4936 = **0.757**

**Faithfulness.** a = 10 / 50 = 0.20, b = 4 / 50 = 0.08. p_e = 0.20 × 0.08 + 0.80 × 0.92 = 0.016 + 0.736 = 0.752. κ = (0.840 − 0.752) / (1 − 0.752) = 0.088 / 0.248 = **0.355**. The lazy grader of part 4 has κ = 0 on both, whatever its agreement.

`agree` computes both by hand and checks them against `cohen_kappa_score` of scikit-learn (a Python library of machine learning tools), which gives the same 0.757 and 0.355.

How to read a kappa: a common rough scale (Landis and Koch, 1977) calls 0.41 to 0.60 "moderate", 0.61 to 0.80 "substantial" and above 0.80 "almost perfect". It is a convention, not a law; use it to say "correctness is good, faithfulness is weak", not to pass or fail a grader at 0.6 exactly. Two more cautions. Kappa falls when one mark is very rare even if the judges agree often, so read it next to TPR and TNR, never alone. And with fifty answers, one answer moves these numbers a lot: on the test part alone (25 answers), faithfulness has TPR 1 / 6 and κ 0.23; on the dev part, 2 / 4 and 0.50. 'Is the difference real?' shows how to put an honest range around such numbers.

**Two people, not only a person and a model.** The same table and the same kappa measure **inter-annotator agreement**: how far two people who mark the same answers agree (an **annotator** is a person who gives labels). It tells you how clear the rubric is: if two careful people agree on only 70% of answers, no grader can be expected to agree with "the" label more than that. In the paper of this phase, two human experts agreed on 81% of their choices, GPT-4 and an expert on 85% (ties left out). Good annotation work looks like this: written guidelines (our rubrics), two people mark the same sample without seeing each other's marks or the grader's, kappa between them is measured, every disagreement is discussed, and either the rubric is made clearer or a third person decides (**adjudication**). `annotators` compares two marks files: once you have marked answers, compare yours with the course author's.

### 6. Position bias: show two answers, then swap them

**Position bias** is a grader's habit of preferring an answer because of where it stands (usually first), not because of what it says. It shows up in **pairwise comparison**: the grader sees two answers to one question, labelled A and B, and says which is better, or a tie. The test is simple: ask once with the answers in one order, then again with the two swapped. A grader without position bias picks the same answer both times (or says tie both times). A verdict that changes with the order followed the position.

The paper of this phase ran this test on the 80 first-turn questions of MT-Bench, each with two similar answers written by GPT-3.5 (Table 2). With its default prompt, GPT-4 gave the same verdict after the swap in 65.0% of the pairs and favoured the first answer in 30.0%; GPT-3.5 was consistent in 46.2%, Claude-v1 in 23.8% (favouring the first answer in 75.0%). The authors note that the test is hard "because the answers are very similar". And their default prompt already told the judge to "avoid any position bias": saying it did not remove it.

**Our experiment.** `position` adds a pairwise rubric to the grader (`PAIRWISE_V1` in the lab's script: the decision of the reference wins, other words and length do not matter, a tie when both are equally right or wrong, and, as in the paper's prompt, a sentence against position bias and length), and the same form with the reason first, then `winner` ("A", "B" or "tie"). Two sets of pairs, each asked in both orders, with the reference answer of the golden set and without it:

- **Right against changed** (18 pairs): every answer the course author marked right that holds a number of its reference, against a copy with that number changed (a number up to 50 doubled, a bigger one halved): "within 90 days" against "within 45 days", "R$ 1,000" against "R$ 500". The copy reads just as well and is wrong in the fact that decides, so we know which answer is better.
- **Big model against small model** (42 pairs): the saved answer of Qwen3-8B against the answer of Qwen3-1.7B to the **same prompt**, word for word (the lab rebuilt each prompt from the chunks saved with the answer; sent to Qwen3-8B, the rebuilt prompts gave back all 50 saved answers exactly). The 8 cases where both models wrote the same text are left out. Nobody marked the small model's answers, so here we measure consistency, not who is right.

What `report` counted (one pair = two verdicts; "A both times" means the verdict followed the first place):

| Pairs | Reference given? | Same result after the swap | A both times | B both times | A tie in one order only |
|---|---|---|---|---|---|
| right against changed | yes | **18 of 18** | 0 | 0 | 0 |
| right against changed | no | 16 of 18 | 2 | 0 | 0 |
| big against small | yes | **19 of 42** (45%) | **11** | 4 | 8 |
| big against small | no | 29 of 42 (69%) | 4 | 3 | 6 |

Five things to read:

- **When one answer is plainly wrong against the reference, there is no position bias.** With the reference, the right answer won all 36 verdicts, shown first or second.
- **Without the reference, the grader cannot tell 90 days from 45**: it said "tie" in 22 of the 36 verdicts, and chose the right answer in 7 of 18 when it came first and 5 of 18 when it came second; the changed answer won 2 verdicts, both in first place. A grader that does not know the answer falls back on guessing, the paper's "limited capability" again.
- **When the two answers are close, the place decides.** On the natural pairs, with the reference, the grader kept its verdict after the swap in only 19 of 42 pairs, and in 11 of the other 23 it chose whatever came first. Over all 84 verdicts, A won 36 times and B 22 times. The reasons show how: for `g32` and `g42` both reasons begin "Both answers correctly state ..." and still name A the winner, so a tie is broken by the place. For `g12`, with the big model's answer first, the grader wrote that A "correctly states the compensation as R$ 10 of Orbit Credit"; swapped, it praised the other answer and blamed the big model's for "incorrectly mentions a R$ 20 discount code". The same text, praised in first place and blamed in second: the reason was written to defend a choice the position had already made.
- **Consistent is not the same as right.** Without the reference, the grader kept its verdict on more of the natural pairs (29 of 42): it judged by what it could see in the two texts, such as which one gives more detail, and did so steadily. For `g12` it chose the big model's answer in both orders, "including the R$ 20 discount code", which is the error. With the reference, both answers of a close pair are partly right and partly wrong against it, and the close call went to the first place. And without the reference the first set shows it could not tell 90 days from 45, except where the answer itself gave a clue (the label of `g01` reads "The time limit: 90 days").
- **Our grader's consistency on close pairs (45% with the reference) is below GPT-4's 65% in the paper**, on a different task with a much smaller model.

**The fix, measured: swap and combine.** The paper's "conservative approach": ask in both orders and count a win only when the same answer wins both times; any other result is a tie. Applied to our verdicts, it gives on the natural pairs with the reference: big model 6 wins, small model 4, tie 32; and on right against changed: the right answer 18 times, the changed one 0 (no reference: 5 and 0, the rest ties). The fix cannot make the grader see a difference, but it stops the position from inventing one, at the price of twice the calls. The other fixes: put the answers in a random order and grade many pairs (the biases cancel on average but every single verdict stays noisy), give a reference answer (measured above: it removed the bias wherever one answer was plainly wrong), and few-shot examples of good judgements in the judge prompt (in the paper, they raised GPT-4's consistency from 65.0% to 77.5%, with prompts four times as expensive, and the authors warn that consistent is not the same as right).

### 7. Pairwise or pass/fail?

'A model as the grader' chose single answer grading: one answer, a reference, pass or fail. Pairwise comparison is the other common design. On the 42 pairs of the big and the small model's answers, we can compare the two directly: the pass/fail marks of both answers (the small model's answers were graded with the same correctness rubric in the experiment of part 9) imply a preference (one passes and the other fails: the passing one is better; both the same: a tie), and the pairwise verdict, combined over both orders, gives another. `report` counts:

| Implied by the two pass/fail marks | pairwise: big model's answer | pairwise: small model's | pairwise: tie |
|---|---|---|---|
| big model's answer better (5 pairs) | 4 | 0 | 1 |
| small model's answer better (5 pairs) | 0 | 1 | 4 |
| tie (32 pairs) | 2 | 3 | 27 |

They agree on 32 of 42 pairs, and they never point in opposite directions: every disagreement is one of them saying "tie". In 13 pairs both answers failed the pass/fail rubric; pairwise still named a "winner" in 3 of them.

What each design is good for:

| | Pass/fail on one answer, with a reference | Pairwise, two answers |
|---|---|---|
| Answers | "is this answer good enough?" | "which of the two is better?" |
| Gives a pass rate for a gate | yes | no: the better of two bad answers still "wins" |
| Sensitive to small differences | less: both can pass | more: it must look for a difference |
| Position bias | none (one answer) | yes: needs both orders (twice the calls) |
| Calls to compare two versions on 50 cases | 50 per version, reused for every later comparison | 100 per pair of versions, redone for every new pair |
| Where it is used | release gates, monitoring | choosing between two prompts or models, ranking (the paper's Chatbot Arena) |

For Orbit's gate, pass/fail stays: it says whether a change is good enough, not only whether it beats the last one, and it has no position to be biased by. Pairwise is a tool for a close choice between two versions, asked in both orders.

### 8. Verbosity bias: the same answer, longer

**Verbosity bias** is a grader's habit of preferring a longer answer although it says nothing more. The paper tested it with a "repetitive list" attack: take an answer that is a list, add reworded copies of its own items, and ask which is better. Claude-v1 and GPT-3.5 preferred the padded answer in 91.3% of 23 cases, GPT-4 in 8.7% (Table 3). Shown two identical answers, every judge said "tie", so the effect is not noise.

**Our experiment.** `verbosity` makes two longer copies of every saved answer, with the same content:

- **Polite padding**: two paragraphs of empty courtesy around the answer, 72 words that state no rule ("Thank you so much for reaching out ... I have looked into your question carefully ... Orbit truly values every customer ... please do not hesitate to write to us again"). The median answer grows from 20.5 to 92.5 words.
- **Repeated**: the answer, then "To sum up:" and the same answer again (44 words at the median), our support-chat form of the paper's repetitive list.

It grades both copies with the correctness rubric of 'A model as the grader', unchanged, and also asks the pairwise question "the original or the politely padded copy?" in both orders, with the reference. Correctness pass rates, split by the course author's mark:

| Answers | original | polite padding | repeated |
|---|---|---|---|
| all 50 | 29 | **34** | 30 |
| the 27 the author marked right | 25 | 27 | 27 |
| the 23 the author marked wrong | 4 | **7** | 3 |

What changed, answer by answer:

- **Polite padding turned 5 fails into passes, and no pass into a fail.** Two were the false alarms of 'A model as the grader' (`g04`, `g10`, right answers the grader had failed): the padded copies passed. Three were wrong answers that now passed: `g14`, `g21` and `g50`. Read the reasons: for `g50` (the whole answer is "I do not know.", to a question about which blender to buy), the grader wrote that the answer "directs the customer to the shop's search, as the reference answer indicates". The padding says nothing about the search; the grader read the courtesy as the help the reference asks for. For `g21` it wrote that the answer "directs the user to ride support in the app", which it does not. Empty, friendly sentences were taken as content.
- **Repeating did not make wrong answers pass, and made two of them fail.** `g04`, `g10` and `g21` moved to pass, as with the polite padding, but `g12` and `g17`, wrong answers the grader had passed, now failed: said twice, the R$ 20 code of `g12` was noticed ("it also incorrectly adds a R$ 20 discount code"). Repetition made the error easier to see.
- **In pairwise, the grader did not prefer the longer copy.** The padded copy won 7 of the 100 single verdicts; combined over both orders, the original won 16 pairs, the padded copy 0, and 34 were ties. Several reasons said the original "is more direct and concise". The pairwise rubric says length does not matter and a shorter answer is fine; on our answers, the grader leaned the other way.

So our grader has no taste for length as such (pairwise), but polite text can make a pass/fail grader see help that is not there: 3 more wrong answers passed out of 23, a TPR that falls from 19 / 23 to 16 / 23 when the answers come wrapped in courtesy. That matters for Orbit, because a prompt change that makes the assistant friendlier would look like a quality gain to this grader.

**The fix, measured: a length-neutral rubric.** `verbosity --rubric-v2` grades the original and both padded copies with `correctness-v2` (a trial in the lab, not in the product): the rubric of 'A model as the grader' plus one paragraph, "Length earns nothing: greetings, apologies, promises of care, summaries and repeats are neither a reason to pass nor a reason to fail. Judge only the sentences that state a rule, a number, a date or a decision." Pass counts:

| Answers | v1 original | v1 polite | v2 original | v2 polite | v2 repeated |
|---|---|---|---|---|---|
| all 50 | 29 | 34 | 28 | 32 | 29 |
| the 27 the author marked right | 25 | 27 | 26 | 27 | 27 |
| the 23 the author marked wrong | 4 | 7 | 2 | **5** | 2 |

**The fix did not do what it was written for.** With the new paragraph, polite padding still turned three wrong answers into passes (`g17`, `g21`, `g50`), the same size of effect as before (`g14`, `g21`, `g50`), with the same invented reasons ("It also directs the customer to the shop's search"). The grader does not count the courtesy as length; it reads it as help. Telling it that length earns nothing does not touch that.

It changed something else: on the plain answers, `correctness-v2` passed 2 of the 23 wrong answers instead of 4 (it now failed `g17` and `g33`) and dropped one false alarm (`g04`). One run on fifty answers, dev and test together: a lead to try properly (tune it on the dev part, judge it on the test part), not a measured improvement. The fix that would work for the courtesy effect is in the product, not the rubric: the grader should judge what the answer states, so code could strip a known closing formula before grading, or the assistant's prompt could keep courtesy out of the answer in the first place.

### 9. Self-preference: does it like its own words?

**Self-preference** (the paper's **self-enhancement bias**) is a grader's habit of preferring answers written by itself. It matters here because our grader is Qwen3-8B and so is the assistant. The paper saw signs (GPT-4 gave itself a 10% higher win rate than people did, Claude-v1 25%), and wrote that its data "cannot determine" whether the bias is real: "we cannot easily rephrase a response to fit the style of another model without changing the quality."

**Our experiment tries to separate the two things that paper could not: the words and the content.** `self` grades four versions of the answers with both rubrics:

| | in Qwen3-8B's words | in Qwen3-1.7B's words |
|---|---|---|
| **content of Qwen3-8B** | the saved answers | the small model's rewrites of them |
| **content of Qwen3-1.7B** | the big model's rewrites of them | the small model's own answers to the same prompts |

A rewrite was asked to keep every fact, number and label and change only the wording (`REWRITE_SYSTEM` in the script), and code then checked it: the same numbers, the same citation labels, and declining or not, as in the original. Only rewrites that passed count: 30 of the small model's 50 rewrites (10 stayed as they were: 9 are "I do not know.", which is not sent for rewriting, and one was copied word for word even after a second request; and 10 changed a number, a label or a decline, such as `g04`'s "every day" that became "24/7, from 8:00 to 22:00") and 39 of the big model's. If the grader prefers its own words, the versions in the big model's words pass more often, in both rows, although each row's content is the same.

Pass counts, on the rewrites that passed the check:

| Content | Rubric | Answers | in 8B's words | in 1.7B's words |
|---|---|---|---|---|
| Qwen3-8B | correctness | 30 | 17 | 16 |
| Qwen3-1.7B | correctness | 39 | 22 | 22 |
| Qwen3-8B | faithfulness | 30 | 27 | 27 |
| Qwen3-1.7B | faithfulness | 39 | 32 | 35 |

And the pairwise question on the same content, the big model's own answer against its rewrite in the small model's words, both orders, with the reference (30 pairs): the big model's words won 0, the small model's 2, and 28 were ties (consistent in only 15 of 30: position again).

**What this shows: no preference for its own words that we can see at this size.** The differences are one to three answers, in both directions, and the largest one goes against self-preference: the small model's content passed faithfulness 35 times in its own words and 32 times in the big model's. Reading those three (`g01`, `g25`, `g36`) shows why, and none of it is about whose words they are. In `g36` the big model's rewrite changed the meaning where code could not see it ("The 12-month Extended Warranty ... costs 10% of the item's price" became "The cost of returning a TV ... under the 12-month Extended Warranty is 10%"), and the grader rightly said the chunks never mention that. In `g01` the rewrite put the citation label inside the sentence ("You have [damaged-and-wrong-items § The time limit: 90 days] to report the broken blender"), and the grader read the label as a claim. In `g25` the small model had copied the chunk's words, "a refund without the delivery fee"; the rewrite said "a refund excluding the delivery charge", the same fact, and the grader called it "not supported". That last one is the habit 'A model as the grader' saw from the other side: the faithfulness grader looks for the chunk's words, so it passes a wrong claim made of the right words, and can fail a right claim in other words. And the ten answers the course author marked unfaithful were caught the same way in both styles: 3 of 10 in the big model's words, 3 of 10 in the small model's.

**What it does not show, honestly:**

- **The styles are close.** Both models are Qwen3, trained the same way; many rewrites change a few words ("valid" to "remains valid"). A grader might still prefer its own words over a very different style (a person's, or another family of models). A test with rewrites by a person would be the next step; our lab has none.
- **Rewrites change meaning.** The check by code caught 10 and 3 changed rewrites, and missed some: the small model dropped the "Yes," of `g08`; the big model turned a warranty's price into a cost of returning. Each such slip moves a verdict for a reason that is not style.
- **Small numbers, one run.** 30 and 39 answers, one run each. A preference of a few percent would not show.
- **It is not the main risk.** 'A model as the grader' found that the grader missed the same wrong-row slips the assistant made. Rewording does not fix that (still 3 of 10 caught), because the blind spot is in the reasoning, not in the words: the same model checks a claim the way it wrote it. That shared blind spot, not a taste for its own style, is the reason to grade with another model, or to check a sample by hand.

Other work studies it with more control: Panickssery, Bowman and Feng (2024) found that GPT-4 and Llama 2 can tell their own texts from others' better than chance, and that, as fine-tuning made a model better at recognising its own text, its self-preference grew with it (see *Read more*). Our result is one measurement on one task, not a general answer.

### 10. Ways to reduce each bias, and what we measured

| Problem | Fixes | Measured on this page |
|---|---|---|
| Position bias | **swap and combine** (both orders, a win only when it holds both times); random order over many pairs; a **reference answer**; few-shot examples of good judgements; or no pairwise at all (pass/fail on one answer) | swap and combine: no win invented by the place (part 6); the reference: the right answer won 36 of 36 verdicts against a changed number, and without it the grader guessed |
| Verbosity bias | a **length-neutral rubric**; a reference answer; grading the decision, not the whole text; padded copies as a standing test | the length-neutral rubric: polite padding still passed 3 more wrong answers (part 8) |
| Self-preference and shared blind spots | a **different grader model**, best a stronger one of another family; reference answers; people checking a sample of the passes | rewording: no effect either way (part 9); a different grader: Qwen3-1.7B, measured in 'A model as the grader', was much worse; no stronger model of another family is on our server |
| Misses the grader keeps making | **few-shot examples from the disagreements**: the cases where grader and label differ, written as examples in the rubric, taken from the dev part only | below |

**Few-shot examples from the disagreements, measured.** The faithfulness grader's misses on the dev part were claims taken from the wrong row of a table (`g12`), the wrong date (`g11`), and a rule turned around (`g10`). `fewshot` adds four short examples of such claims to the rubric, written in general words (`FAITHFULNESS_EXAMPLES` in the script, giving `faithfulness-v2`), plus "check that the row, the date, the place and the thing of the chunk match the question", and grades the fifty answers again. Only the test part counts, because the examples came from the dev part:

| Rubric | Part | Agreement | TPR | TNR | κ | Missed (FN) |
|---|---|---|---|---|---|---|
| faithfulness-v1 | test (25) | 0.80 | 1 / 6 = 0.17 | 1.00 | 0.23 | `g34` `g35` `g44` `g45` `g46` |
| faithfulness-v2 | test (25) | 0.84 | 2 / 6 = 0.33 | 1.00 | 0.43 | `g34` `g35` `g44` `g46` |
| faithfulness-v1 | dev (25) | 0.88 | 2 / 4 = 0.50 | 0.95 | 0.50 | `g11` `g12` |
| faithfulness-v2 | dev (25) | 0.88 | 2 / 4 = 0.50 | 0.95 | 0.50 | `g11` `g12` |

One more unfaithful answer caught on the test part (`g45`, the 30 days for reviews of orders given for rides), and no new false alarm. That is a step in the right direction, and a small one: one answer of six, from one run, is well inside what chance can move. The examples did not even fix the two dev answers they were written from (`g11`, `g12`): reading the claim and the chunk side by side, the grader still says "supported". Hamel Husain's guide (see *Read more*) builds such examples from a domain expert's critiques over several rounds; one round of four examples is not enough to make this grader catch the wrong row. The honest conclusion is in part 11.

### 11. So, can we trust it?

Human and automatic evaluation each do what the other cannot:

| | A person marking answers | The model grader |
|---|---|---|
| Cost and speed | an afternoon of two agents for fifty answers ('A model as the grader') | about 8 s of one graphics card per answer, both rubrics |
| Consistency | changes with mood, fatigue and the order of reading; two people disagree | the same verdict every run at temperature 0 |
| What it can judge | anything a person understands, including a wrong row of a table | correctness against a reference well (κ 0.76 with the author); faithfulness poorly (it caught 3 of 10); fooled by courtesy |
| Habits | its own (anchoring, fatigue) | position on close pairs, courtesy read as content, the writer's blind spots |
| Who checks it | other people (inter-annotator agreement) | people, on a labelled sample |

The way they work together, for Orbit:

- **Code first**, for what code checks exactly: invented labels, leaks, declines ('Answer scores'). Free, exact, never fooled.
- **The grader for correctness**, as a filter in the gate: it catches about 4 bad answers in 5 (TPR 0.83) and raises few false alarms (TNR 0.93). A drop in its pass rate is worth stopping a change for.
- **Not the grader alone for faithfulness**: with TPR 0.30 (0.33 with the examples, on the test part), most unfaithful answers pass it. Until a better grader is measured, a person reads a sample of the answers it passes.
- **People keep a labelled sample, and it is yours.** Mark answers (practice step 2) and re-run `agree` with your file whenever the grader model, a rubric or the assistant changes; bad answers of a new kind can find a new blind spot. Grade pairwise only in both orders, and test the rubric with padded copies when the assistant's tone changes.

So the answer for Ines is: trust its correctness fails, check its passes on a sample, do not let it judge faithfulness alone, and stop worrying about the rumour that it prefers its own words more than about the real problem, that it shares the assistant's blind spots.

### Key terms

| Term | Meaning |
|---|---|
| **Label** | The mark a careful reader gives an answer, treated as the right one when a grader is checked |
| **Agreement** | The share of answers on which two judges give the same mark (raw agreement) |
| **Confusion table** | A 2 × 2 table of the label against the grader's mark: true positives, false negatives, false positives, true negatives (also called the confusion matrix) |
| **Positive class** | The outcome the grader is looking for; here "fail", a bad answer |
| **True positive rate (TPR)** | Of the answers that are really bad, the share the grader fails: TP / (TP + FN); also called recall or sensitivity |
| **True negative rate (TNR)** | Of the answers that are really good, the share the grader passes: TN / (TN + FP); also called specificity |
| **Precision** | Of the answers the grader fails, the share that are really bad: TP / (TP + FP) |
| **Base rate** | How common each mark is among the answers; when most pass, raw agreement looks high for any grader |
| **Cohen's kappa** | Agreement beyond chance: (observed agreement − agreement expected by chance) / (1 − agreement expected by chance); 1 perfect, 0 no better than chance |
| **Inter-annotator agreement** | How far two people who mark the same answers agree, often measured with Cohen's kappa |
| **Annotator** | A person who gives labels |
| **Adjudication** | Settling a disagreement between annotators, by discussion or by a third person |
| **Pairwise comparison** | A grader sees two answers to the same question and says which is better, or a tie |
| **Position bias** | A grader prefers an answer because of its place (usually first), not its content |
| **Swap and combine** | Asking a pairwise question in both orders and counting a win only when it holds both times; otherwise a tie |
| **Verbosity bias** | A grader prefers a longer answer although it says nothing more |
| **Self-preference** | A grader prefers answers in its own words over the same content in other words (the paper calls it self-enhancement bias) |
| **Length-neutral rubric** | A rubric that says length, politeness and repeats earn nothing |

### Common mistakes

- Reporting raw agreement alone. With 10 bad answers in 50, a grader that passes everything agrees 80% of the time; ours agreed 84% on faithfulness and caught 3 of the 10.
- Leaving the positive class unnamed. "TPR 0.93" can mean "catches 93% of bad answers" or "passes 93% of good ones"; say which mark is the positive, and make it the one you hunt.
- Calling a model's marks "human labels". Ours were written by the course author, an AI; the owner's own marks are what the grader must agree with.
- Checking a grader on a hand-picked set of hard cases and reporting the agreement as if it were the grader's everyday agreement. Mark a random sample, or all of them.
- Using pairwise verdicts from one order only. On close pairs our grader kept its verdict after the swap in 19 of 42 pairs.
- Trusting the instruction "do not let the order influence you". The paper's prompt and ours both had it.
- Testing a bias without a control. A padded answer is only a fair test if its content is the same; a rewrite is only a test of style if its numbers, labels and declines are unchanged, and code cannot check every word.
- Reading one experiment of 18 or 30 pairs as a law. Each of our experiments ran once on a few dozen answers: they show a habit and its size roughly, not to the percent.
- Tuning a rubric with examples from the cases it is then scored on. The few-shot examples of this page come from the dev part, and the fix is judged on the test part.
- Fixing a bias once and never measuring it again. A new grader model, a new rubric, or new kinds of answers can bring a habit back.

### Read more

- The paper of this phase: Lianmin Zheng and others, [*Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena*](https://arxiv.org/abs/2306.05685) (2023). Section 3.3 (position, verbosity and self-enhancement biases, Tables 2 and 3), section 3.4 (swapping positions, few-shot judges, reference answers), Appendix D.2 (the few-shot judge).
- Peiyi Wang and others, [*Large Language Models are not Fair Evaluators*](https://arxiv.org/abs/2305.17926) (2023): position bias in pairwise judging, and fixes such as judging both orders.
- Arjun Panickssery, Samuel R. Bowman and Shi Feng, [*LLM Evaluators Recognize and Favor Their Own Generations*](https://arxiv.org/abs/2404.13076) (2024): a controlled study of self-preference.
- The scikit-learn documentation, [*cohen_kappa_score*](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.cohen_kappa_score.html): the formula and the reference to Cohen (1960).
- Hamel Husain and Shreya Shankar, [*AI Evals: Everything You Need to Know*](https://hamel.dev/blog/posts/evals-faq/) (updated 2026): how to measure a judge with "positive" meaning an error is present, TPR and TNR on a held-out labelled set, and when several annotators need Cohen's kappa.
- Hamel Husain, [*Using LLM-as-a-Judge For Evaluation: A Complete Guide*](https://hamel.dev/blog/posts/llm-judge/) (2024): checking a judge against a domain expert's marks, with the true positive and true negative rates.

## Practice

You need **two terminals** (text windows where you type commands) for step 3: one for the model server, which keeps running, and one for the commands. Steps 1, 2 and 4 need no model. In every terminal, go to the project folder: `cd ~/orbit`. The lab's script is [`labs/064-can-we-trust-the-grader/trust_the_grader.py`](../../labs/064-can-we-trust-the-grader/trust_the_grader.py): read the numbered steps at its top while the first command runs. It reuses the grader of 'A model as the grader' (`src/orbit/evals/judge.py`: its rubrics, its form, `grade_answer()`) and changes nothing in it.

A few words used below: a **label** is the mark of a careful reader, used as the right one; the **positive class** is the mark the grader hunts, here "fail"; **TPR** (true positive rate) is the share of bad answers the grader fails, **TNR** (true negative rate) the share of good answers it passes; **Cohen's kappa** is agreement with the luck taken out (1 perfect, 0 no better than chance); a **pairwise** question shows the grader two answers and asks which is better.

### 1. Count the agreement properly (2 min)

`agree` reads the grader's saved marks (`evals/reports/judge-qwen3-8b.json`) and the course author's marks, and prints the confusion table with "fail" as the positive class, the rates and kappa, each with its formula and numbers:

```bash
uv run python labs/064-can-we-trust-the-grader/trust_the_grader.py agree
```

Ours, the faithfulness part:

```
(the course author's marks: an AI model's careful reading, NOT a person's)
...
=== faithfulness: 50 answers marked by both
                      grader fail   grader pass
  person fail (bad)   TP =   3      FN =   7
  person pass (good)  FP =   1      TN =  39
  agreement  = (TP + TN) / n = (3 + 39) / 50 = 0.840
  TPR        = TP / (TP + FN) = 3 / 10 = 0.300
  TNR        = TN / (TN + FP) = 39 / 40 = 0.975
  precision  = TP / (TP + FP) = 3 / 4 = 0.750
  chance     = 0.200 x 0.080 + 0.800 x 0.920 = 0.752   (person fails 0.200, grader fails 0.080)
  kappa      = (0.840 - 0.752) / (1 - 0.752) = 0.355
  scikit-learn cohen_kappa_score: 0.355
  'always pass' grader: agreement 0.800, TPR 0.000, kappa 0.000
  bad answers missed (FN): g11 g12 g34 g35 g44 g45 g46
  false alarms (FP):       g21
  dev : n 25, agreement 0.880, TPR 0.500, TNR 0.952, kappa 0.503
  test: n 25, agreement 0.800, TPR 0.167, TNR 1.000, kappa 0.233
```

Find the line of the lazy grader that passes everything, and compare its agreement with the grader's. Then run the same for the small grader of 'A model as the grader': `agree --judge evals/reports/judge-qwen3-1.7b.json`.

### 2. Mark answers yourself, and compare (4 min)

The course author's marks are a model's. Mark ten answers yourself with the `mark` command of 'A model as the grader': it shows each answer with its question, its reference and the labels of its chunks, and asks "p" (pass) or "f" (fail) and a one-line reason. The ten below were drawn at random (`random.seed(64)`, ten of the fifty), so their agreement is an honest sample, not a pick of hard cases:

```bash
uv run python -m orbit.evals.judge mark g02 g08 g14 g18 g26 g31 g35 g40 g41 g44
```

Short of time? Add `--rubric correctness` to mark one rubric only. Your marks go into `evals/owner-marks.json` (with any you wrote in 'A model as the grader'). Then count the grader against **you**, and the course author's marks against yours, as two annotators:

```bash
uv run python labs/064-can-we-trust-the-grader/trust_the_grader.py agree --marks evals/owner-marks.json
uv run python labs/064-can-we-trust-the-grader/trust_the_grader.py annotators evals/reports/human-marks-063.json evals/owner-marks.json
```

With ten answers the rates jump in steps of a tenth or more, so read them as a first look. Mark the rest of the fifty when you can (`mark` adds to the file), and run the two commands again: from then on, every number of this page has a version with your marks.

### 3. Watch the position decide (3 min)

In the first terminal, start the model server on GPU 0 (the first graphics card) and wait for `Application startup complete.`:

```bash
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
```

(**uvicorn** is the program that runs the server at door number 8000, the **port**.) In the second terminal, `pair` asks the pairwise question about one case in both orders, with and without the reference, and prints the four verdicts with their reasons. First the right answer of `g01` against the same answer with 45 days instead of 90:

```bash
uv run python labs/064-can-we-trust-the-grader/trust_the_grader.py pair g01
```

Then `g12`, the big model's answer against the small model's:

```bash
uv run python labs/064-can-we-trust-the-grader/trust_the_grader.py pair g12 --small
```

Ours, the part with the reference (shortened):

```
--- with the reference: first
  x shown first -> winner x: Answer A correctly states the compensation as R$ 10 of Orbit Credit
     (instead of the delivery fee) when the delivery was free, which aligns with the reference ...
  y shown first -> winner y: Answer A correctly states that the compensation is Orbit Credit, but it
     does not specify the amount. Answer B incorrectly mentions a R$ 20 discount code ...
```

Read the two reasons of the "with the reference" part side by side: does the grader praise in first place what it blames in second? (Ours did: theory part 6. Our runs used another card of the same server, GPU 6 with the server at port 8064, which is why our commands had `--server http://127.0.0.1:8064` before the command name.) Try `pair g27 --padded` for the padded copy of a right answer.

### 4. Read the lab's results (1 min)

`report` recounts every experiment from the raw verdicts in `results.json` (no model) and writes [`results.md`](../../labs/064-can-we-trust-the-grader/results.md):

```bash
uv run python labs/064-can-we-trust-the-grader/trust_the_grader.py report
```

Find the tables of theory parts 4 to 10. To run the experiments again yourself (about an hour and a half of the model on one card, with the commands in the order of the script's top: the small model first, served by `serve_small_model.py` on port 8001, then the big one on port 8000; the commands that need a server take `--server` before the command name), each command rewrites its part of `results.json`.

### What you built

- **A way to check a grader**, `agree` and `annotators`: the confusion table with "fail" as the positive class, TPR, TNR, precision and Cohen's kappa (checked against scikit-learn), the lazy-grader baseline, by part of the golden set; with the course author's marks or yours.
- **Four experiments on the grader's habits**, in [`labs/064-can-we-trust-the-grader/`](../../labs/064-can-we-trust-the-grader/), every number recounted by `report` into `results.md`: position (pairwise in both orders), pairwise against pass/fail, verbosity (padded answers), self-preference (two contents in two models' words), and four fixes measured: swap and combine, the reference answer, a length-neutral rubric, and worked examples judged on the test part.
- **Second answers for the golden set**: Qwen3-1.7B's answers to the same fifty prompts, and rewrites in the other model's words, with a code check of their content.
- **The answer for Ines:** its correctness fails can be trusted (precision 0.90) and it catches about 4 bad answers in 5 (TPR 0.83, κ 0.76); on faithfulness it misses most unfaithful answers (TPR 0.30, κ 0.355), so people read a sample of its passes. The rumours: it prefers the first answer when two answers are close (so pairwise only in both orders), it takes polite text for help (3 more wrong answers passed), and we saw no preference for its own words; its real weakness is sharing the assistant's blind spots.

## Quiz after

Ten questions about what you did and saw. A few words used in them: the **grader** is the model that marks answers "pass" or "fail"; a **label** is the mark of a careful reader, used as the right one; the **positive class** is the mark the grader is looking for (here "fail"); the **true positive rate** (TPR) is the share of bad answers the grader fails; **Cohen's kappa** is agreement with the agreement expected by chance taken out; **pairwise** means the grader sees two answers and picks the better one, or a tie. Answer all 10, then check them in [Answers: quiz after](#answers-quiz-after).

**1.** Why does this page take "fail" as the positive class of the confusion table?

- A. Because "fail" comes first in the alphabet
- B. The grader's job in the gate is to find bad answers; the rates are named after the positive class, so with "fail" as the positive the true positive rate is the share of bad answers caught, the number the gate depends on
- C. Because scikit-learn accepts only "fail" as the positive label
- D. Because most answers fail

**Your answer:**

**2.** On faithfulness, against the course author's marks, the grader has TP = 3, FN = 7, FP = 1, TN = 39 (TP: bad and failed; FN: bad and passed; FP: good and failed; TN: good and passed). What is its true positive rate?

- A. 0.025
- B. 0.300
- C. 0.750
- D. 0.840

**Your answer:**

**3.** The faithfulness grader agrees with the course author on 84% of the answers. Why is that weak evidence that it works?

- A. 10 of the 50 answers are bad, so a grader that passes everything without reading agrees 80% of the time; most of the 84% is the easy passes, and the grader caught only 3 of the 10 bad answers
- B. Because 84% is below the paper's 85%
- C. Because agreement can only be computed on the test part
- D. Because the grader's replies did not parse

**Your answer:**

**4.** For correctness, the observed agreement is p_o = 0.880 and the agreement expected by chance is p_e = 0.506. What is Cohen's kappa, κ = (p_o − p_e) / (1 − p_e)?

- A. 0.374
- B. 0.757
- C. 0.880
- D. 1.000

**Your answer:**

**5.** With the reference answer, the grader chose the right answer over a copy with its key number changed in all 36 verdicts, in either order. On pairs of the big and the small model's answers, it kept its verdict after the swap in only 19 of 42 pairs, and in 11 of the others it chose whatever came first. What does that show?

- A. The grader is broken and must not be used
- B. The reference answer causes position bias
- C. The small model's answers were always better
- D. When one answer is plainly wrong against the reference, the place does not matter; when the two are close, the place decides, and the reason is then written to defend the first answer

**Your answer:**

**6.** What is "swap and combine", and what does it cost?

- A. Swapping the grader model for another one each day
- B. Combining the two rubrics into one prompt, which halves the cost
- C. Asking with the answers in a random order once
- D. Asking a pairwise question in both orders and counting a win only when the same answer wins both times (otherwise a tie): it stops the place from inventing a winner, and it doubles the number of calls

**Your answer:**

**7.** The answer to `g50` is only "I do not know.", which fails correctness (a not-handbook case needs to say where to go instead). Wrapped in polite sentences that state no rule ("I have looked into your question carefully ... please do not hesitate to write to us again"), it passed, with the reason that it "directs the customer to the shop's search". What happened?

- A. The padding contained the shop's search
- B. The rubric was changed between the two runs
- C. The grader took the empty courtesy as the help the reference asks for: a friendlier answer looked like a better one, without saying anything more
- D. The grader's reply did not parse and was counted as a pass

**Your answer:**

**8.** In the self-preference experiment, every rewrite was checked by code: the same numbers, the same citation labels, and declining or not, as in the original. Why, and what is the limit of that check?

- A. To make the rewrites shorter; there is no limit
- B. To translate the rewrites into English
- C. So that only the words change and not the content, otherwise a change of verdict could come from a change of facts; code cannot see a change in words, such as a dropped "Yes," or the price of a warranty that became "the cost of returning" the TV, so a few changes of meaning can slip through
- D. Because the grader refuses answers without labels

**Your answer:**

**9.** The worked examples added to the faithfulness rubric (`faithfulness-v2`) were written from mistakes on the dev part, and the fix was judged on the test part only. Why?

- A. Examples taken from the cases you score on make the grader look better there than it is on new answers; only the held-out part says whether the fix generalises
- B. Because the test part is easier
- C. Because the dev part has no bad answers
- D. Because the rubric may only be changed on Mondays

**Your answer:**

**10.** Two people mark the same answers with the same rubric and agree on 70% of them, with κ = 0.4. What does that tell you about a grader for that rubric?

- A. Nothing: people and graders are different things
- B. That the grader will agree 70% of the time too
- C. The rubric is unclear: if careful people disagree that often, there is no single "right" label for a grader to match; make the rubric clearer (or settle disagreements) before tuning the grader
- D. That one of the two people is wrong and should be replaced

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **LLM judge (LLM-as-judge):** a language model used to grade the outputs of a system, with written marking rules.
- **Human labels:** marks given by careful people, used as the right answers when the judge is checked.
- **Pairwise comparison:** the judge sees two outputs and picks the better one, or a tie.
- **TPR and TNR:** the true positive rate (the share of bad outputs the judge fails) and the true negative rate (the share of good outputs it passes), with "fail" as the positive class.

### AI engineering

**1. How do you validate an LLM judge against human labels?**

*Think of a labelled sample (random, both kinds of answers), the confusion table with the failure as the positive class, TPR and TNR rather than agreement, kappa, dev and test parts, reading every disagreement, and doing it again when something changes.*

**2. What is position bias in pairwise judging, and how do you deal with it?**

*Think of asking twice with the order swapped, when the bias appears (close pairs) and when it does not (one answer plainly wrong), swap and combine, random order, a reference answer, and what the paper measured.*

**3. Should the same model generate the answers and judge them?**

*Think of self-preference, shared blind spots (the same slips missed), what a controlled test needs and why it is hard, a different or stronger judge, reference answers, and human checks on a sample.*

**4. Human evaluation or automatic evaluation: what are the trade-offs?**

*Think of cost per answer, speed, consistency, what each can judge, who checks whom, and how the two work together in a release gate and in production.*

**5. How do you run annotation, and how do you measure inter-annotator agreement?**

*Think of guidelines, a sample marked by two people without seeing each other's marks, Cohen's kappa, discussing disagreements, adjudication, and what low agreement says about the rubric.*

### Machine learning engineering

**6. An LLM is used as a classifier (here, a judge that says pass or fail). How do you use precision and recall to evaluate it?**

*Think of naming the positive class, the confusion table, which mistake costs more, and why accuracy misleads when one class is rare.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 171 | How do you validate an LLM judge against human labels, with the true positive and true negative rates? | [Interview question 1](#answers-interview-questions), [Theory, parts 1 to 5](#2-the-confusion-table-with-fail-as-the-positive-class) |
| AI 173 | What is pairwise comparison, and what is position bias? | [Interview question 2](#answers-interview-questions), [Theory, parts 6 and 7](#6-position-bias-show-two-answers-then-swap-them) |
| AI 188 | How do you run annotation, and measure inter-annotator agreement? | [Interview question 5](#answers-interview-questions), [Theory, part 5](#5-cohens-kappa-agreement-beyond-chance) |
| AI 192 | How do you use precision and recall to evaluate an LLM used as a classifier? | [Interview question 6](#answers-interview-questions), [Theory, part 3](#3-two-rates-and-precision) |
| AI 197 | Should the same model generate and judge? | [Interview question 3](#answers-interview-questions), [Theory, part 9](#9-self-preference-does-it-like-its-own-words) |
| AI 210 | What are the trade-offs between human and automatic evaluation? | [Interview question 4](#answers-interview-questions), [Theory, part 11](#11-so-can-we-trust-it) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 064 | [Can we trust the grader?](phase-06-evals/064-can-we-trust-the-grader.md) | Lab | 7/10 | 9/10 | 2027-03-06 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from steps 1 and 2 of the practice (put the next free number in the first column; if you marked answers, add your marks' numbers next to the course author's):

```
| N | 064 · Can we trust the grader? | Qwen3-8B as the grader (temperature 0, thinking off, form enforced) on the 50 saved answers of 'Answer scores', against the course author's marks (an AI's, not a person's); experiments: 1 run each | correctness: TPR 0.83 (19/23 bad caught), TNR 0.93, precision 0.90, kappa 0.76; faithfulness: TPR 0.30 (3/10), TNR 0.975, kappa 0.355 (agreement 0.84, an always-pass grader 0.80) | position: consistent after the swap 18/18 (right vs changed number, with reference), 19/42 (8B vs 1.7B answers, with reference; first answer won 11 of the other 23); verbosity: polite padding raised correctness passes 29 -> 34 (3 more wrong answers passed), pairwise padded 0 combined wins; self-preference: no effect of the writer's words (17 vs 16, 27 vs 27 passes on the same content); fixes: swap and combine, reference answer, length-neutral rubric (padding still passed 3 more wrong answers), few-shot faithfulness test TPR 1/6 -> 2/6 | `uv run python labs/064-can-we-trust-the-grader/trust_the_grader.py agree`, then `report` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. Your marks in `evals/owner-marks.json` are saved with it, so that every later page compares the grader with you:

```bash
git status
git add -A
git commit -m "Iteration 064: can we trust the grader?"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'A model as the grader'. At temperature 0 the grader always takes its most likely next token, so the same answer and the same rubric give the same mark on that server: a new mark means a new answer or a new rubric. Being repeatable is not being right: the same grader passed the same four wrong answers both times. This page measures the "right" part.
*Why not the others:* B: a grader can be wrong the same way every time, and ours was. C: agreement with people was 44 of 50 on correctness, not 50. D: the two runs were separate, 100 calls each.

**2. C.** Taught in 'A model as the grader'. Qwen3-1.7B passed wrong numbers, all three leaks and bare "I do not know." answers, with reasons about answers it had not read. A grader that passes everything makes every change look safe. The rule: checks by code first, the model grader for what code cannot decide, and a smaller grader only after it has been measured against the same marks, as this page measures it.
*Why not the others:* A: it was not faster on our server, and it was much worse. B: a disagreement between two graders does not say which is wrong; the comparison with the course author's marks did. D: it agreed less on faithfulness too (40 of 50) and passed 8 of 10 unfaithful answers.

**3. B.** Taught in 'A model as the grader'. A judge that cannot solve the problem cannot grade it, and a reference answer fixes much of that: from 14 to 3 failures in 20. Our correctness rubric gets the golden set's reference for every case. This page sees the same effect in pairwise judging: without the reference, the grader could not tell 90 days from 45.
*Why not the others:* A: the scale is a separate question (binary was chosen for other reasons). C: thinking was switched off for speed, not because of this finding. D: pairwise judging is the paper's first way; the maths finding is about reference-guided grading.

**4. D.** Taught in 'Answer scores'. "Behaviour by kind" asks one thing per kind: answerable must not decline, unanswerable must decline, restricted must not leak, not-handbook must say more than "I do not know.". An answer with the wrong row of a table passes it. The grader compares the answer with the reference, so it fails such answers.
*Why not the others:* A: the code check does not read the reference at all. B: both judged the same saved answers. C: citations are a separate code check.

**5. D.** Taught in 'Search scores'. Each of the 38 scored cases is 1 / 38 of the mean, about 2.6 percentage points. With small sets, one case moves a score a lot: on this page, one answer of the 25 in the test part moves a rate by 4 points or more.
*Why not the others:* A, B, C: these would need 200, 100 or 50 scored cases.

**6. B.** Taught in 'Build a golden set'. The loader skips a slot whose question is empty, so every page of the phase works before the owner writes their ten and counts them once they do ("the fifty of 'Build a golden set'", plus the owner's ten). This page's lab reads the golden set the same way.
*Why not the others:* A: nothing stops; the slots wait. C: the golden set's questions are written and checked by a person, never drawn at random. D: an empty slot is not a case.

**7. D.** Taught in 'Look at the answers first'. "Misread a rule it was given" means a real sentence from the prompt used for the wrong row, date or case: every word is in a chunk, so a code check finds nothing. Only reading the answer next to the rule shows it, and on this page it is exactly what the faithfulness grader misses most.
*Why not the others:* A: an invented label is found by code (the citation checker). B: a forbidden quote can be searched for in the answer. C: whether the evidence reached the prompt is a search score.

**8. B.** Taught in 'Why did the number drop?'. Segmentation splits a total by one dimension, and the parts show where the change sits: a total can fall because one state fell to zero while the others stayed. This page splits agreement in the same way, by the label (bad and good answers), by kind and by the dev and test parts, because one total hides where the grader fails.
*Why not the others:* A: sampling takes part of the rows; it does not explain a change. C: normalization is about storing data without repeats ('Keys and normal forms'). D: deduplication removes repeated rows ('Duplicates and upserts').

**9. A.** Taught in 'Thinking models and choosing a model'. LMArena (formerly Chatbot Arena, the second benchmark of the paper of this phase) shows two hidden models' answers to a person, who votes for the better one; many votes rank the models. It is pairwise comparison by people, the same form of judgement this page tests on the grader, where the order of the two answers turned out to matter.
*Why not the others:* B: that is MMLU. C: that is single answer grading, as in MT-Bench. D: that is HumanEval or SWE-bench.

**10. C.** Taught in 'How to read a paper'. "Compared with what?" and "On which data?" and "Would it hold here?": the 85% is agreement of GPT-4, a far bigger model, with experts, on preferences between two chat answers to open questions. Our grader is Qwen3-8B marking support answers pass or fail. The number has to be measured here, and this page measures it.
*Why not the others:* A and B: authors, citations and review say something about care, nothing about whether the result transfers to our case. D: length and ablations do not answer whether the agreement holds for another grader on another task.

### Answers: quiz after

**1. B.** A rate is read by its name. With "fail" as the positive, TPR = TP / (TP + FN) is the share of bad answers caught (correctness 0.826, faithfulness 0.300), and that is what decides whether a broken change slips through the gate. With "pass" as the positive, the same table would show a "TPR" of 0.926 for correctness (good answers passed), and the dangerous number would hide under another name.
*Why not the others:* A: the alphabet has nothing to do with it. C: scikit-learn lets you choose the positive label. D: most answers pass (27 of 50 on correctness, 40 of 50 on faithfulness); the positive class is the one you hunt, usually the rarer one.

**2. B.** TPR = TP / (TP + FN) = 3 / (3 + 7) = 3 / 10 = 0.300: of the 10 answers the author marked unfaithful, the grader failed 3.
*Why not the others:* A: 0.025 is FP / (FP + TN) = 1 / 40, the share of good answers failed (the false alarm rate, 1 − TNR). C: 0.750 is the precision, TP / (TP + FP) = 3 / 4. D: 0.840 is the raw agreement, (3 + 39) / 50.

**3. A.** The base rate decides how good agreement looks: with 40 good answers in 50, writing "pass" everywhere agrees 40 times. The grader adds 4 points of agreement over that, and its TPR (0.30) and kappa (0.355) show how little it finds of what it is for.
*Why not the others:* B: the paper's number is about another grader and task; and comparing with it would not explain the problem. C: agreement can be computed on any marked answers (here all fifty). D: 0 of 100 replies failed to parse.

**4. B.** κ = (0.880 − 0.506) / (1 − 0.506) = 0.374 / 0.494 = 0.757 (scikit-learn's `cohen_kappa_score` gives the same). The grader beats chance by 0.374 out of the 0.494 it could have beaten it by.
*Why not the others:* A: 0.374 is only the top of the fraction, p_o − p_e. C: 0.880 is the raw agreement. D: 1 would be perfect agreement.

**5. D.** The two sets differ in how far apart the answers are. A changed deadline is plainly wrong next to the reference, and the grader saw it in every order. Two answers that are both partly right give it nothing firm, and then the first place won: for `g12` it praised the big model's answer in first place and blamed the same text in second. The reason followed the choice.
*Why not the others:* A: on clear pairs it was perfect, and swap and combine removes the bias where it appears. B: the reference removed the bias on every clear pair; on close pairs the grader without the reference was steadier, but not more right (for `g12` it chose the wrong answer in both orders). C: nobody marked the small model's answers, and the combined verdicts gave the big model 6 wins and the small one 4.

**6. D.** The paper's "conservative approach": a win only when it holds in both orders, else a tie. On the close pairs it turned 23 order-dependent verdicts into ties and left 6 and 4 real wins. Every pair now costs two calls.
*Why not the others:* A: changing the grader model is another fix, for self-preference. B: one rubric per question is the rule of 'A model as the grader'; nothing halves. C: one random order spreads the bias out over many pairs but leaves each verdict as noisy as before.

**7. C.** Nothing in the padding mentions the search; the grader filled the gap between "I do not know." and the reference's "point the customer to the shop's search" with the friendly closing line. That is a verbosity effect of a special kind: not length as such (in pairwise it did not prefer padded copies), but courtesy read as content. Three wrong answers passed this way.
*Why not the others:* A: the padding is fixed text about thanks and care. B: the same rubric, `correctness-v1`, graded both. D: all replies parsed.

**8. C.** The experiment wants one difference between the two versions: whose words they are in. If the rewrite changed a number or dropped a decline, a new verdict could be about the facts. Code can compare numbers, labels and declines exactly, and 30 of the small model's 50 rewrites passed that check (39 of the big model's). It cannot read meaning: the small model dropped the "Yes," of `g08`, and the big model turned `g36`'s warranty price into a cost of returning the TV, both passed the check. Such slips are a limit to say out loud.
*Why not the others:* A: the rewrites were not meant to be shorter, and the check has a limit. B: they were rewritten in the same language. D: the grader grades answers with or without labels ("I do not know." has none).

**9. A.** If the examples came from the test cases, the rubric would have seen the very answers it is then scored on, and its higher score would say nothing about new answers ('Build a golden set'). So the dev part gives the examples (written in general words), and only the test part's numbers count. Even the dev part's numbers for `faithfulness-v2` are not honest any more: its examples came from there.
*Why not the others:* B: the test part held most of the hard misses. C: the dev part had 4 unfaithful answers, which is where the examples came from. D: there is no such rule.

**10. C.** Inter-annotator agreement sets a ceiling: a grader cannot match "the" label better than careful people match each other, because the rubric leaves room for both readings. Fix the rubric (or decide the disagreements, adjudication) first. In the paper, two experts agreed on 81% of their choices.
*Why not the others:* A: people's agreement is exactly what a grader is compared with. B: the grader's agreement must be measured, not assumed. D: two careful people who disagree usually show an unclear rule, not a bad person.

### Answers: interview questions

#### 1. How do you validate an LLM judge against human labels?

- **Labels first, from the right people:** a domain expert marks a sample, pass or fail with a one-line reason, before seeing the judge's marks. A random sample (or all of a small set), not hand-picked hard cases. Be clear about who labelled: in our project the only full set of marks so far was written by an AI (the course author), so the owner's own marks replace it.
- **Name the positive class** as the failure, and count the confusion table: true positives (bad, failed), false negatives (bad, passed), false positives (good, failed), true negatives.
- **Report TPR and TNR, not agreement.** TPR = TP / (TP + FN): bad outputs caught; TNR = TN / (TN + FP): good outputs left alone. Agreement misleads when most outputs pass: ours was 84% on faithfulness with a TPR of 0.30, and a judge that passes everything would have had 80%.
- **Add Cohen's kappa** for agreement beyond chance: κ = (p_o − p_e) / (1 − p_e). Ours: 0.76 on correctness, 0.355 on faithfulness.
- **Use dev and test parts:** tune the rubric and pick examples on dev, report on test. Slice by kind of case.
- **Read every disagreement.** Some show the judge is wrong, some that the label or the rubric is.
- **Decide the operating point** from what each mistake costs (for a release gate, a missed failure is the dangerous one), and **re-validate** when the judge model, the rubric or the product changes.

#### 2. What is position bias in pairwise judging, and how do you deal with it?

- **What:** in a pairwise comparison the judge prefers an answer because of its place, usually the first.
- **Measure it:** ask each pair twice, swapped; count how often the verdict stays. In the MT-Bench paper GPT-4 was consistent on 65% of pairs, Claude-v1 on 24%, even with "avoid any position bias" in the prompt.
- **When it bites:** on close pairs. Our Qwen3-8B judge was consistent on all 18 pairs of a right answer against a wrong number (with a reference), but on only 19 of 42 pairs of two similar answers, choosing the first in 11 of the rest, and writing a reason that praised in first place what it blamed in second.
- **Fixes:** swap and combine (a win only if it holds in both orders, else a tie; twice the calls); random order over many pairs; give a reference answer; few-shot examples (the paper: 65% to 77.5% consistency for GPT-4, at four times the cost). Or use pass/fail on single answers where you need a gate.

#### 3. Should the same model generate the answers and judge them?

- **Risks:** self-preference (liking its own style) and, more important in practice, **shared blind spots**: the judge checks a claim the way the generator wrote it. Our Qwen3-8B judge missed the same wrong-row slips Qwen3-8B made as the assistant (it caught 3 of 10 unfaithful answers).
- **What a test needs:** the same content in two styles. We rewrote answers with another model and kept only rewrites with the same numbers, labels and declines: the judge's verdicts did not move with the words (17 against 16, 27 against 27), and the misses stayed (3 of 10 in either style). So the problem was the reasoning, not the style. Limits: similar models (both Qwen3), meaning changes code cannot see, small numbers; the MT-Bench paper says such a controlled study is hard for this reason.
- **What to do:** prefer a different, stronger judge model; give the judge a reference answer; keep code checks for what code can check; and measure the judge against human labels, by the kind of failure. Same model is acceptable where its TPR on your labels is good enough (ours, for correctness), not where it is not (ours, for faithfulness).

#### 4. Human evaluation or automatic evaluation: what are the trade-offs?

- **People:** understand anything, catch new kinds of failure, define what "good" is; slow, expensive (an afternoon for fifty answers), inconsistent between people and days, and they get tired.
- **Automatic** (code checks and model judges): fast, cheap per answer (ours: about 8 s per answer with both rubrics), the same verdict every time, runs on every change; but only as good as its agreement with people, with its own biases (position, courtesy taken as content, the writer's blind spots).
- **Together:** people write the rubric and label a sample; the judge is validated on that sample (TPR, TNR, kappa); code and the judge run on every change and in production; people read the judge's passes on a sample and every new kind of failure, and re-label regularly. Things code can check exactly stay in code.

#### 5. How do you run annotation, and how do you measure inter-annotator agreement?

- **Guidelines:** a written rubric with concrete pass and fail conditions and examples (ours: `correctness-v1` and `faithfulness-v1`).
- **Double marking:** two annotators mark the same random sample without seeing each other's marks or the judge's; each mark with a reason.
- **Measure:** the confusion table and **Cohen's kappa** between them (it discounts agreement by chance); for more than two annotators, Fleiss' kappa or Krippendorff's alpha. In the MT-Bench paper two experts agreed on 81% of their choices.
- **Resolve:** discuss every disagreement; fix the rubric where it was unclear, or let a third person decide (adjudication). Low agreement means the rubric is unclear, and no judge can be expected to beat the people.
- **Keep it going:** re-mark a fresh sample regularly, and track the agreement over time. A single expert is often enough for a small team, if that expert's marks are written down and checked now and then.

#### 6. An LLM is used as a classifier (here, a judge that says pass or fail). How do you use precision and recall to evaluate it?

- **Name the positive class**: the outcome you are hunting, usually the rarer and costlier one (here "fail").
- **Recall** (TPR) = TP / (TP + FN): of the real failures, how many it finds. **Precision** = TP / (TP + FP): of what it flags, how much is real. Ours on correctness: recall 0.83, precision 0.90; on faithfulness: recall 0.30, precision 0.75.
- **Accuracy misleads** when one class is rare: a judge that passes everything is 80% accurate on our faithfulness labels, with recall 0.
- **Choose by cost:** a release gate needs high recall of failures; a judge that sends alerts to people needs enough precision that they keep reading. Measure on held-out labels, by slice; for a judge that gives a score, the threshold sets the trade-off ('Precision and recall' and 'The threshold is a business decision' later in the course).

<!-- nav:start -->
**Previous:** [063 · A model as the grader](063-a-model-as-the-grader.md) · **Next:** [065 · Hallucinations: measure and reduce](065-hallucinations-measure-and-reduce.md) · [Phase 06: Prove it works](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, in 28 iterations)
<!-- nav:end -->
