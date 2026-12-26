# 067 · Is the difference real?

`AI` · `Scratch` · [Phase 06: Prove it works](README.md) · 30 minutes

**Goal:** put an honest range around every score of the eval harness, so that "29 of 50" comes with how far it could be from the truth; decide whether a change between two versions is real or luck by comparing them on the same cases; work out how many questions it would take to see a gap of two points; and run every question several times at a temperature above 0, to measure how much the assistant's answers and its score move when nothing changes at all.

**You will learn:** why a score on fifty questions is one draw out of many possible exams; the standard error of a pass rate, √(p(1 − p)/n), read out loud and worked through; what a 95% confidence interval is and what it is not; the bootstrap, which finds the same range by drawing the cases again and again, for any score, written by hand in NumPy and checked against SciPy; the paired comparison, which looks only at the cases that changed, and why it is so much sharper than comparing two totals; the sign test, and the words statistical significance and p-value (taught in depth later); how many cases a two-point gap needs, from a formula read out loud; what non-determinism means for a language model, what temperature 0 guarantees and what it does not; pass@k and pass^k with their unbiased formulas; and what all this changes for the gate of 'The eval harness and the gate'.

**Words you need first:**

- **Golden set, case, reference:** the fixed exam of 'Build a golden set', [`evals/handbook_golden.json`](../../evals/handbook_golden.json): fifty **cases** (test questions), each with a **reference** (the right answer, checked by a person) and a **kind** (answerable 34, unanswerable 8, restricted 4, not-handbook 4).
- **Scorecard, baseline, gate:** 'The eval harness and the gate' runs the whole exam with one command and writes a **scorecard** (every answer, every check, every mark). The **baseline** is the scorecard of the product as it is now. The **gate** compares a change with the baseline by written rules and turns it away when a score falls more than allowed (correctness: 2 cases of 50).
- **Grader, correctness:** the **grader** of 'A model as the grader' is a separate call to Qwen3-8B that marks each answer "pass" or "fail"; **correctness** is its mark against the reference. The baseline passed 29 of 50.
- **Mean, standard deviation, sample:** from 'Randomness you can repeat': the **mean** is the average; the **standard deviation** is the typical distance of the numbers from their mean; a **sample** is some of the numbers, picked from a bigger whole, and its standard deviation divides by n − 1.
- **Temperature:** the setting that decides how much chance the model uses when it picks the next token ('Tokens and generation'); at 0 it always takes the most likely token.

> **From Noor, chief executive:** Last week two teams came to me with good news about the assistant. One said their new prompt answers three more questions of fifty correctly, the other said theirs is "as good, but on different questions". I approve changes on numbers like these, and I do not know how much of such a number is luck. Tell me how sure we can be when a score moves by a few questions, how many questions we would need to trust a small gain, and whether the score itself moves when we only ask again.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Write the standard error, the bootstrap, the paired difference and pass@k, then use them on our scorecards | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught: the gate and its cache, the readable variant, the grader's self-preference test, the reading of fifty answers, the mean and spread of a list of scores, and two older ideas (noise in a daily number, and the sampling settings of Qwen3). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 067` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **case** is one test question of the golden set with its right answer; the **grader** is a second call to the model that marks an answer "pass" or "fail"; a **scorecard** is the file one run of the exam writes; the **gate** accepts or turns away a change by written rules.

**1.** *(review: 'The eval harness and the gate')* The change "example label" (another example citation in rule 2 of the prompt) kept correctness at 29 of 50, with two cases worse (`g17`, `g39`) and two better (`g21`, `g37`), and the gate accepted it. What does "accepted" mean there?

- A. The change is better than the product, and should become the new baseline at once
- B. Not worse by the written rules; whether it is a gain was left to a person reading the flipped cases and to a later question about how sure two or three cases can make us
- C. Nothing: the gate accepts every change of the prompt
- D. The answers were the same as the baseline's, word for word

**Your answer:**

**2.** *(review: 'The eval harness and the gate')* The prompt without "I do not know." was turned away by two rules on the full exam (50 cases), and by three rules in quick mode (the 25 dev cases): its correctness fell from 14 to 11 of 25 there. Why can the quick mode be stricter?

- A. The quick mode uses a stricter grader
- B. The quick mode compares 25 cases with all 50 of the baseline
- C. The quick mode has its own, tighter rules file
- D. Half the cases means each case weighs twice as much: the limit of 0.04 is one case of 25, and all five lost passes of that prompt were dev cases, so a drop of 0.12 appeared that the full exam diluted

**Your answer:**

**3.** *(review: 'The eval harness and the gate')* The harness keeps every reply of the model in a cache, keyed by a hash of the exact request, and reuses it when the same request comes again. What does that rely on, and what does it hide?

- A. It relies on the model giving the same reply to the same request at temperature 0 (which every page of the phase measured on this server); it hides any variation between runs, which is why `--fresh` asks again
- B. It relies on the handbook never changing; it hides nothing
- C. It relies on a fast graphics card; it hides the cost of the run
- D. It relies on the grader being a different model from the answerer; it hides the grader's mistakes

**Your answer:**

**4.** *(review: 'Hallucinations: measure and reduce')* The variant "readable" gave the model only the chunks of pages the asker may read (a customer never gets the managers-only page). What did it change?

- A. Nothing: the leaks came from the model's own knowledge
- B. It removed the leaks and every hallucination
- C. The leaks went from 3 to 0, and right answers by the grader went from 29 to 32 of 50
- D. It made every answer slower by several seconds

**Your answer:**

**5.** *(review: 'Can we trust the grader?')* To test self-preference, answers were rewritten in another model's words with the same numbers, labels and declines. The grader passed 17 against 16 on one set and 27 against 27 on the other. What may you conclude?

- A. The grader prefers its own writing by one case in 17
- B. The grader prefers the other model's writing
- C. No effect of the writer's words was found on these answers; with 30 and 39 answers and one run each, a preference of a few percent would not show
- D. Self-preference is proven not to exist in any grader

**Your answer:**

**6.** *(review: 'Look at the answers first')* That lab read all fifty answers and found 38 good and 12 bad. How did the automatic check of the golden set's words (must_contain) compare with the reading?

- A. It agreed on every answer, so reading was not needed
- B. It agreed on 25 of 50, no better than a coin
- C. It found more bad answers than the reading did
- D. It agreed with the reading on 48 of 50, and the groups of what went wrong came only from reading the notes

**Your answer:**

**7.** *(review: 'Randomness you can repeat')* Kenji's two engineers trained the late-delivery model with the same code and data and got different scores. Where does randomness hide in training?

- A. In the starting values, the order of the examples, splits and samples, and random parts of the model or of its use (such as sampling the next token above temperature 0)
- B. Only in the graphics card
- C. Only in the data, never in the code
- D. Nowhere, if the code has no bug

**Your answer:**

**8.** *(review: 'Randomness you can repeat')* You run the exam ten times and get ten correctness scores. You want to report their spread. Which standard deviation, and why?

- A. The population one (divide by n), because the ten runs are all the runs there are
- B. The sample one (divide by n − 1), because ten runs are a sample of all the runs you could make; and say which one you report, since NumPy's default divides by n and pandas' by n − 1
- C. Either: they always give the same number
- D. None: a spread cannot be computed from ten numbers

**Your answer:**

**9.** *(review: 'Why did the number drop?')* Yesterday's revenue was 10% below a normal Tuesday. What did that page find about a drop of that size?

- A. In the shop's history about one day in four is 10% below usual: such a drop is often ordinary noise, so check the data first and look for what noise cannot do (an exact zero, a late batch)
- B. A 10% drop always means a real change in the shop
- C. A 10% drop always means a data problem
- D. Drops below 20% are never worth a look

**Your answer:**

**10.** *(review: 'Thinking models and choosing a model')* Which sampling settings do the makers of Qwen3 recommend for answers **without** thinking?

- A. Temperature 0, so that every answer repeats
- B. Temperature 1.5 and no top-p
- C. Temperature 0.7, top-p 0.8 and top-k 20
- D. Temperature 0.6, top-p 0.95 and top-k 20

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

How much of a score is luck, how to put a range around it, how to compare two versions, how many questions a small gain needs, and how much the assistant moves when it is asked again. Every new word is explained the first time it appears. The finished code is [`src/scratch/metrics/bootstrap.py`](../../src/scratch/metrics/bootstrap.py) (written by hand with NumPy, the Python library for fast math on lists of numbers, and checked against SciPy, a Python library of scientific tools), and the commands that produced every number are in [`labs/067-is-the-difference-real/difference.py`](../../labs/067-is-the-difference-real/difference.py). The scorecards are the ones 'The eval harness and the gate' saved; the new runs used Qwen3-8B on one Tesla V100 graphics card.

### 1. One score is one draw

Think of a school test with 50 questions picked from a big book of exercises. A student who would get 58% of the whole book right might get 26 of these 50, or 33, depending on which 50 were picked. The test does not measure the student exactly: it measures the student **plus the luck of the questions**.

Our golden set is such a test. The assistant passed 29 of 50 on correctness: a **pass rate** of 29 ÷ 50 = 0.58. But the 50 cases are a **sample** of all the questions customers could ask. The number we care about is the pass rate on all of them, the **true pass rate**, and we can never measure it. Another 50 equally fair questions would give another number. How far can it be from 0.58?

Three words carry this whole page:

- **Sample size** (n): how many cases the score is computed on. Here n = 50.
- **Variance**: how much a number moves from one draw to the next ('Randomness you can repeat' defined it as the average squared distance from the mean). The bigger the variance of a score, the less one measurement tells.
- **Noise**: the part of a change that comes from luck, with no cause worth finding ('Why did the number drop?' used the word for a daily revenue that falls 10% one day in four).

The plan of this phase asks the same thing with other numbers: "The score went from 81 to 83. Is the new version better, or was it luck?" To answer, we need the size of the luck. The next three parts measure it in two ways, by formula and by drawing.

### 2. The standard error: how far off one score can be

Give each case a number: **1** if it passed, **0** if it failed. The pass rate is the mean of these fifty 1s and 0s: 29 ones and 21 zeros, mean 29 ÷ 50 = 0.58.

**The spread of one case.** For a list of 1s and 0s with a share p of ones, the standard deviation (dividing by n) is √(p(1 − p)). Read it as "the square root of p times one minus p". For p = 0.58: 0.58 × 0.42 = 0.2436, and √0.2436 = 0.4936. It is largest at p = 0.5 (half pass, half fail: the most uncertain a single case can be) and 0 when every case passes or every case fails.

**The spread of the mean of n cases.** 'Batches, noise and bumpy ground' measured that the spread of an average shrinks with the square root of how many numbers are averaged. The pass rate is an average of n cases, so:

> standard error SE = √(p × (1 − p) ÷ n)

Read it out loud: "the standard error is the square root of p times one minus p, divided by n". The **standard error** is the standard deviation of the score itself: how far a pass rate measured on n cases typically lies from the true pass rate. **Worked example**, our baseline: p = 0.58, n = 50:

- p × (1 − p) = 0.58 × 0.42 = 0.2436
- divided by n: 0.2436 ÷ 50 = 0.004872
- square root: √0.004872 = **0.0698**

So the baseline's 0.58 is typically about 7 points away from the truth, which is about 3.5 cases of 50. The gate allows a drop of 2 cases; the score's own luck is larger than that.

**More cases, smaller error, but slowly.** The square root is the catch: four times the cases only halves the error.

| Cases n | SE at p = 0.58 | 95% range (part 3), in points |
|---|---|---|
| 8 (our unanswerable cases, at p = 0.5) | 0.177 | ± 35 |
| 50 (our golden set) | 0.070 | ± 14 |
| 60 (with the owner's ten) | 0.064 | ± 12.5 |
| 200 | 0.035 | ± 6.8 |
| 1,000 | 0.016 | ± 3.1 |

### 3. A confidence interval

A range around a score that is wide enough to be honest is called a **confidence interval**. The simplest one is the **normal-approximation interval** (also called the Wald interval):

> p − 1.96 × SE  to  p + 1.96 × SE

Read it as "the score minus 1.96 standard errors, to the score plus 1.96 standard errors". For the baseline: 1.96 × 0.0698 = 0.137, so **0.443 to 0.717**: between about 22 and 36 cases of 50. Behaviour by kind, 38 of 50: SE 0.060, range 0.64 to 0.88.

**Where 1.96 comes from.** When n is large, the pass rates of many possible exams pile up in a bell shape around the true value, and 95% of a bell shape lies within 1.96 standard errors of its middle. Why averages become bell-shaped is a page of its own, 'Averages become bell-shaped'; here we use the number. For 90% the factor is 1.64, for 99% it is 2.58: a wider range for more confidence.

**What "95%" means.** It is a promise about the **recipe**, not about one range: if we built such a range on very many independent exams, about 95 of 100 ranges would hold the true pass rate. It does not say that the true value is "probably in the middle", and it says nothing about mistakes the exam makes every time (a wrong reference, a biased grader): it only measures the luck of which cases were drawn.

**Where the formula breaks.** The bell shape needs enough cases and a p that is not near 0 or 1:

- **Small groups.** Our unanswerable cases: 4 of 8 declined. SE = √(0.5 × 0.5 ÷ 8) = 0.177, range 0.15 to 0.85. Four of eight tells almost nothing about the true rate. (A better recipe for small groups, the Wilson interval, gives 0.22 to 0.78; SciPy's `binomtest(...).proportion_ci(method="wilson")` computes it.) The gate's rule "no drop at all on unanswerable cases" is still right, but for another reason: each case is a promise to a customer, not a statistic.
- **At the edges.** 50 of 50 gives SE = 0, a range of zero width: the formula claims certainty that 50 cases cannot give.

### 4. The bootstrap: the same range by drawing

There is a second way to find the range, with no formula at all. Put the fifty cases into a bag as marbles marked "pass" or "fail". Draw one marble, write it down, **put it back**, and repeat 50 times: you get a new exam of 50 cases in which some cases appear twice and some not at all. Score it. Do that 10,000 times, and look at how the 10,000 scores spread. That is the **bootstrap**, introduced by the statistician Bradley Efron in 1979. The name comes from "pulling yourself up by your own bootstraps": the data measure their own uncertainty.

- **With replacement** means a drawn case goes back into the bag, so it can be drawn again. Without replacement, every draw would be the same 50 cases and the score would never move.
- **Percentile interval:** sort the 10,000 scores and keep the middle 95%: the **2.5th percentile** (the score with 250 of the 10,000 below it) to the **97.5th percentile**.

For the baseline, 10,000 draws with seed 67 give **0.44 to 0.72**, the same range as the formula (0.443 to 0.717). The two methods agree here because 50 cases at p = 0.58 is where the formula works well.

**Why bother, then?** Because the bootstrap works for any score, including the ones with no simple formula: the mean reciprocal rank of 'Search scores', a median time per answer, a word F1, the gap between two versions (part 5). The recipe never changes: draw the cases, compute the score, repeat, take the percentiles. Interviewers ask for it as a coding task for exactly this reason.

In code, one draw is one line of NumPy. `rng.integers(0, n, size=n)` gives n random positions from 0 to n − 1 (a position can come twice), and `values[positions].mean()` scores the drawn exam:

```python
import numpy as np

rng = np.random.default_rng(67)  # a seed: the same draws every time ('Randomness you can repeat')
passed = np.array([1] * 29 + [0] * 21)  # the baseline: 29 passes of 50
scores = [passed[rng.integers(0, 50, size=50)].mean() for _ in range(10_000)]
print(np.percentile(scores, [2.5, 97.5]))  # about [0.44 0.72]
```

**What the bootstrap cannot fix.** It assumes that our cases are like a random sample of the questions that matter. Our golden set was chosen by hand, with more hard cases (35 of 50) than real traffic would have: the range says how much luck there is in **these kinds** of cases, not how the assistant does on Monday's real questions. It cannot invent information that 50 cases do not hold; it is also too narrow at the edges (50 of 50 gives 1.0 to 1.0), and it is random itself, so fix the seed and use enough draws (10,000 is common). SciPy's `scipy.stats.bootstrap` does the same job; its default method is not the plain percentile but **BCa** (bias-corrected and accelerated), which corrects for a skewed spread; with `method="percentile"` it does what ours does, and our tests compare the two.

### 5. Two versions: compare them on the same cases

Now Noor's question: a change scores differently from the baseline. Is the difference real?

**The wrong way: two separate ranges.** Baseline 29/50 (0.44 to 0.72), "example label" 29/50 (0.44 to 0.72), "neither" 32/50 (0.51 to 0.77). The ranges overlap almost completely, so one might say "we can never tell anything". That throws information away: both versions answered **the same 50 questions**.

**Paired comparison.** Compare case by case. For each case, the difference is +1 (failed before, passes now), −1 (passed before, fails now) or 0 (same outcome). A case that both versions pass, or both fail, says nothing about which is better: it is the same for both. Only the **flipped** cases carry information. Drawing the bootstrap on the per-case differences (the same cases for both versions in every draw) gives the **paired bootstrap interval** of the difference.

Our three changes of 'The eval harness and the gate', on correctness, candidate minus baseline (`difference.py ranges`, 10,000 draws, seed 67):

| Change | Correctness | Difference | Flips (worse, better) | Paired 95% range | Unpaired 95% range | Sign test |
|---|---|---|---|---|---|---|
| example label | 29 → 29 | 0.00 | 2, 2 | −0.08 to +0.08 | −0.20 to +0.20 | p = 1.00 |
| neither | 29 → 32 | +0.06 | 3, 6 | −0.06 to +0.18 | −0.12 to +0.26 | p = 0.51 |
| no-idk | 29 → 28 | −0.02 | 5, 4 | −0.14 to +0.10 | −0.22 to +0.16 | p = 1.00 |

Three things to read in it:

- **Pairing makes the range far narrower.** For "example label": ± 0.08 paired against ± 0.20 unpaired. The unpaired range (drawing the two versions' cases apart, as if they had taken two different exams) keeps the luck of which cases happen to be easy, which is the same for both versions and cancels out in a pair.
- **"neither" is not shown to be better.** +3 cases, but the paired range runs from −0.06 to +0.18: it holds 0. Six cases got better and three got worse; such a split is common when nothing really changed. (And the gate turned it away for another reason anyway: it stopped declining unanswerable questions.)
- **"As good, but on different questions"** is exactly the example-label change: the same total, with 4 cases that moved. The total hid that the change is not nothing: 2 answers got worse, and a person should read them.

**The same range by formula.** The paired standard error is the sample standard deviation of the per-case differences divided by √n. For "example label": the differences are two +1, two −1 and 46 zeros; their mean is 0, their sample standard deviation √(4 ÷ 49) = 0.286, and 0.286 ÷ √50 = 0.040. Times 1.96: ± 0.079, the paired range of the table. For "neither": 6 of +1, 3 of −1, mean 0.06, sample standard deviation 0.424, SE 0.060, range 0.06 ± 0.118 = −0.058 to +0.178. Formula and bootstrap agree again.

**The sign test.** One more way to look at the flips. If a change did nothing, each flipped case would be as likely to go one way as the other, like a fair coin. "neither" had 9 flips: 6 better, 3 worse. How often do 9 tosses of a fair coin split at least that unevenly (3 or fewer on one side, either side)? Count the ways: C(9, 0) + C(9, 1) + C(9, 2) + C(9, 3) = 1 + 9 + 36 + 84 = 130 of the 2⁹ = 512 possible sequences have 3 or fewer heads, so 130 ÷ 512 = 0.254; both sides: **0.51**. (C(9, 3), read "9 choose 3", is the number of ways to pick 3 things out of 9.) Half the time, luck alone gives a split like ours. This count of the flipped cases is called the **sign test**; for two versions graded pass/fail on the same cases it is also known as **McNemar's exact test**.

**Two words you will meet everywhere.** The number we computed above, the chance that luck alone gives a result at least as extreme as ours, is called a **p-value**. A difference is called **statistically significant** (at the 5% level) when that chance is below 0.05: here it is 0.51, far from significant. Roughly the same test: a 95% range of the difference that does not hold 0. What a p-value does and does not say, and the two kinds of mistake a test can make, are the subject of 'p-values and two kinds of error'; here it is enough to know the words, and that "not significant" means "the data cannot tell", not "there is no difference".

### 6. How many questions would we need?

The plan of this phase asks it directly: with 60 questions, how sure can we be that version B is better than version A?

**Turn the paired formula around.** A paired difference is visible when it is about 2.8 standard errors away from 0: 1.96 to make false alarms rare (the 95% of part 3), plus 0.84 so that a real gap of that size is caught 80% of the time. That 80% is called the **power** of the test. With a share f of the cases flipping, the smallest gap you can reliably see is about:

> smallest visible gap ≈ (1.96 + 0.84) × √(f ÷ n)

Read it as "2.8 times the square root of the flip rate divided by the number of cases". **Worked example** with 60 cases, and 8% of them flipping (as with the example label: 4 of 50): 0.08 ÷ 60 = 0.00133; √0.00133 = 0.0365; × 2.8 = **0.102**. With 60 questions, a paired comparison sees a gap of about 10 points (6 questions) reliably, and when 18% of the cases flip (as with "neither": 9 of 50), about 15 points (9 questions). So the honest answer to the plan's question: **with 60 questions we can be sure only of big differences; a move from 81 to 83 is well inside the luck.**

**How many questions for a gap of 2 points?** Solve the same formula for n:

> n = (1.96 + 0.84)² × (f − d²) ÷ d²

Read it as "n is 2.8 squared times the flip rate minus the gap squared, divided by the gap squared" (d is the gap; f − d² is the variance of one case's difference). For d = 0.02 and f = 0.08: 2.8² = 7.85 (with the exact factors); f − d² = 0.08 − 0.0004 = 0.0796; 7.85 × 0.0796 = 0.625; ÷ 0.0004 = **1,562 cases**. All the numbers, from `difference.py ranges`:

| What we want to see | Cases needed |
|---|---|
| one score of 0.58 to within ± 0.02 (formula of part 3, n = 1.96² × p(1 − p) ÷ 0.02²) | 2,340 |
| a gap of 0.02 between two versions on separate cases (0.58 → 0.60) | 9,490 for each |
| a gap of 0.02, paired, 8% of cases flipping | 1,562 |
| a gap of 0.06 (3 cases of 50), paired, 18% flipping (like "neither") | 385 |
| a gap of 0.10 between two versions on separate cases | 362 for each |

The separate-cases formula is n = (1.96 + 0.84)² × (p₁(1 − p₁) + p₂(1 − p₂)) ÷ (p₂ − p₁)². 'How many users do we need?' derives these formulas properly for A/B tests; the lesson for now is the size: small gains need thousands of questions, and pairing cuts that by about six times here.

**What to do with 50 or 60 cases**, since we will not have 1,562 checked questions soon:

1. **Always pair.** Compare versions on the same cases, never two totals from two exams.
2. **Read the flipped cases.** With 4 or 9 flips, a person can read every one in five minutes, and a reading can find what no count can (`g17` of the example label begins with a wrong reason).
3. **Do not read small moves as findings.** Report the range next to every score, and call a change "not shown to be better" until its paired range clears 0.
4. **Grow the golden set where it matters.** Every confirmed failure from real traffic becomes a case; ranges shrink with √n.
5. **Keep plain rules for promises.** A leak or a new invented answer to an unanswerable question is a failure on its own, whatever the statistics say.

### 7. The model does not answer the same way twice

A program is **deterministic** when the same input always gives the same output, and **non-deterministic** when it may not. A language model picks each next token by chance, weighted by how likely each token is ('Tokens and generation'); only temperature 0 removes the chance by always taking the most likely token. The product asks at temperature 0. So why measure anything else?

- Many applications run above 0 on purpose: chat that should not sound the same every time, writing, brainstorming, and the makers of Qwen3 recommend temperature 0.7, top-p 0.8 and top-k 20 for answers without thinking (**top-p 0.8** keeps the most likely tokens until their chances add up to 80%; **top-k 20** keeps at most the 20 most likely). Our model server uses exactly these when a request asks for a temperature above 0.
- Even at 0, the answer is only one possible answer: change an example in the prompt and 20 of 50 answers changed ('The eval harness and the gate'). How fragile a pass is matters.

**The run.** `difference.py repeat` asks all fifty cases again, through the product's pipeline, with every answer request sent at temperature 0.7 and no answer reused, ten times; every answer is scored by the code checks and graded for correctness by the grader, which stays at temperature 0 (so the same answer always gets the same mark, and an answer seen before costs no new grade). The pipeline writes temperature 0 into every request, so the lab wraps the model client and changes that one number on the way; the product's code did not change. The same command at temperature 0, three times, checks the repeat.

Ten runs at temperature 0.7 (`difference.py repeat --name t07 --temperature 0.7 --runs 10`, then `spread t07`; the server's top-p 0.8 and top-k 20):

| What | Result |
|---|---|
| correctness of each run | 28, 28, 28, 29, 29, 30, 29, 29, 29, 30 of 50 |
| mean and spread over the 10 runs | 28.9, sample standard deviation 0.74 cases |
| behaviour by kind of each run | 38 or 39 of 50 (the baseline: 38) |
| leaks and invented labels | the same in every run: `g23`, `g47`, `g48`; `g37` |
| answers word for word the same as at temperature 0 | 393 of 500 |
| cases with the same answer in all 10 runs | 30 of 50 (in each, the temperature-0 answer) |
| cases that always pass, never pass, sometimes pass | 26, 17, **7** |
| the 7 **flaky** cases (passes of 10) | `g08` 1, `g10` 2, `g12` 4, `g14` 3, `g17` 3, `g21` 8, `g35` 8 |
| two runs compared with each other | they differ on 0 to 5 cases (median 3) |
| cost of one run | median 152 s (138 to 182): 126 s for the 50 answers; 2 to 9 new grades per run, the rest reused |

A **flaky** case passes in some runs and fails in others with nothing changed. What the table shows:

- **The total hardly moves; the cases do.** 28 to 30 of 50, a spread of less than one case. Underneath, 7 cases flip, and two runs of the **same** product differ on up to 5 cases: as many flips as the example-label change had (4). So when sampling is on, a change measured once against a baseline measured once can show flips that are pure chance.
- **Two kinds of luck, of different sizes.** The luck of **which questions** are in the exam (part 2: a standard error of 3.5 cases) and the luck of **which answer** the model draws (here: 0.74 cases). On our assistant the first is about five times larger. More runs shrink only the second; only more questions shrink the first.
- **Temperature 0 gives one answer, not the best one.** `g12` passes at temperature 0 but only 4 times in 10 when the model may choose: a fragile pass. `g21` (a question the handbook does not answer: a rude driver) fails at 0 but passes the grader in 8 of 10 sampled runs, with answers that differ from the temperature-0 one in a few words: a mark that hangs on wording. The temperature-0 answer is not always the one that does best.
- **The model is usually sure.** 393 of the 500 answers were the temperature-0 answer word for word: where one token holds more than 80% of the chance, top-p 0.8 keeps only that token, and sampling changes nothing.
- **Repeats cost answer time.** Ten runs took about 26 minutes of one V100. The grader stays cheap: an answer seen before keeps its mark from the cache.

Three runs at temperature 0 (`repeat --name t0 --temperature 0 --runs 3`): **all 150 answers were the same, word for word, as the baseline's**, which 'The eval harness and the gate' made on another card (GPU 1); correctness 29, 29, 29; 128 s per run, no new grade.

**What temperature 0 does and does not guarantee.** Three earlier pages of this phase asked the same cases at temperature 0 more than once, on two different cards, and got the same answers word for word ('Answer scores' with 2 runs, 'Hallucinations: measure and reduce', 'The eval harness and the gate'), and this page added three more runs on a third card. That guarantees that **on this server, with this software, this card type and one request at a time**, the same request gives the same reply, which is what the harness's cache relies on. It does **not** guarantee the same reply on another card, another version of PyTorch or of the server, or on a server that groups many users' requests together (the order of additions changes, and a tiny difference can flip a near-tie between two tokens: 'Randomness you can repeat'). And it does not make the answer "the" answer: it is one path through the model's choices, and a small change to the prompt moves it. Temperature 0 makes a score **repeatable**; it does not make it **stable**.

### 8. pass@k and pass^k

When the same case is tried several times, two questions are worth asking:

- **pass@k** ("pass at k"): the chance that **at least one** of k tries passes. It fits a task where something can pick the good try: code with tests (the measure comes from code generation, where a program counts as solved if any of k samples passes its unit tests), or an answer that a checker can verify before it is shown.
- **pass^k** ("pass hat k"): the chance that **all** k tries pass. It fits a task that must work every time: a customer gets one answer, and the next customer with the same question gets another try.

**The unbiased formula.** Suppose a case was tried n = 10 times and passed c = 3 times. If we pick k = 5 of the 10 tries at random, there are C(10, 5) = 252 ways to pick them. The ways in which all 5 picked tries failed: pick all 5 among the 7 failures, C(7, 5) = 21. So the chance that all 5 fail is 21 ÷ 252 = 0.083, and:

> pass@k = 1 − C(n − c, k) ÷ C(n, k)

Read it as "one minus (the ways to pick k tries among the failures) divided by (the ways to pick k tries among all)". Here 1 − 21 ÷ 252 = **0.917**. When fewer than k tries failed, there is no way to pick k failures, C(n − c, k) = 0, and pass@k = 1. For k = 1 it is c ÷ n, the plain pass rate.

The same counting for pass^k: the ways to pick k tries that all passed, divided by all ways:

> pass^k = C(c, k) ÷ C(n, k)

For a case that passed c = 8 of n = 10 times, with k = 3: C(8, 3) = 56, C(10, 3) = 120, so 56 ÷ 120 = **0.467**: three of its ten tries, picked at random, all passed in 47% of the picks. (For a case that truly passes 80% of the time, three passes in a row happen 0.8³ = 51% of the time: reliability falls fast with k.)

**Why not 1 − (1 − c/n)^k?** It looks natural ("the chance of failing once, k times"), but averaged over many cases it comes out too low, because c/n is itself a noisy estimate and the formula bends it; on 200,000 simulated cases that each pass 30% of the time, tried 10 times, the true pass@5 is 1 − 0.7⁵ = 0.832; the counting formula averages 0.832 and the naive one 0.759 (a test of the scratch module checks it). The counting formula is right on average: it is **unbiased**. It comes from Mark Chen and others, *Evaluating Large Language Models Trained on Code* (2021), which introduced the HumanEval benchmark; pass^k comes from the τ-bench paper of Shunyu Yao and others (2024), which found that even strong agents "succeed on <50% of the tasks" and that pass^8 was "<25%" in its retail tasks: reliability falls fast with k. Over a whole golden set, both are averaged over the cases.

Our ten runs at temperature 0.7 (`difference.py spread t07`):

| k | pass@k: at least one of k passes | pass^k: all k pass |
|---|---|---|
| 1 | 0.578 (28.9 of 50) | 0.578 (28.9 of 50) |
| 2 | 0.605 (30.3 of 50) | 0.551 (27.5 of 50) |
| 3 | 0.622 (31.1 of 50) | 0.540 (27.0 of 50) |
| 5 | 0.642 (32.1 of 50) | 0.529 (26.4 of 50) |
| 10 | 0.660 (33.0 of 50) | 0.520 (26.0 of 50) |

At k = 1 both are the plain pass rate. With ten tries and something that could pick the good one, four more cases would be right (pass@10: 33 of 50); but **17 cases never pass**, and no number of retries helps them: they need a fix in the search or the prompt. pass^10 is 26 of 50: only 26 cases are right every time. For a support assistant, where each customer gets one answer, that is the honest summary: 26 cases always right, 7 sometimes, 17 never. At temperature 0 all three rows are 0.58 (29 of 50) for every k: the same answer every time, so a pass is always a pass, until something else changes.

### 9. What this changes for the gate

The gate of 'The eval harness and the gate' uses plain thresholds: correctness may fall by at most 2 cases of 50. This page says how much those 2 cases are worth: less than the score's own standard error (3.5 cases). What follows:

- **The gate's "accepted" means "not worse by our rules", never "proven better".** A claimed gain needs a paired range that clears 0, or a person who reads the flipped cases and agrees.
- **Compare paired, and show the flips.** The harness already compares on the shared cases and lists the flipped ones; the next step is a range next to every difference in `compare`, and the sign-test count next to the flips.
- **Run more than once when there is randomness.** At temperature 0 one run describes these answers on this server. With any sampling, or after a change of server, card or library, run each case several times, score each case by its share of passes, and gate on the mean over runs; report the flaky cases apart.
- **A statistical rule on 50 cases would almost never fire.** A rule like "turn away only when the paired range lies wholly below 0" would let a drop from 29 to 24 through, with 8 cases worse and 3 better: its paired range is −0.24 to +0.02 and its sign test p = 0.23. So statistics decide what you **claim**; plain rules keep the **promises** (no new leak, no new invented answer to an unanswerable question).

**Why the product does not use our scratch code.** `src/scratch` is for understanding, and the product must not depend on it (the rule of the course, in [docs/architecture.md](../../docs/architecture.md)). So this page does not change `harness.py`. When the gate gets ranges, the product gets its own small function in `src/orbit/evals/` (the paired bootstrap is ten lines, or SciPy's `scipy.stats.bootstrap` with `paired=True`), tested against our scratch version.

### Key terms

| Term | Meaning |
|---|---|
| **Sample size** | How many cases a score is computed on; the luck in a score shrinks with its square root |
| **True pass rate** | The pass rate on all the questions like ours, which no finite exam measures exactly |
| **Standard error** | The typical distance between a score measured on n cases and its true value; for a pass rate √(p(1 − p)/n) |
| **Confidence interval** | A range around a score built by a recipe that catches the true value in, say, 95 of 100 experiments |
| **Normal-approximation interval** | The interval p ± 1.96 × SE; good for many cases and p away from 0 and 1 (also called the Wald interval) |
| **Bootstrap** | Drawing the cases again at random, with replacement, many times, and using the spread of the scores as the uncertainty |
| **Percentile interval** | The middle 95% of the bootstrap scores: their 2.5th and 97.5th percentiles |
| **Paired comparison** | Comparing two versions case by case on the same cases, so that only the cases that changed count |
| **Flipped case** | A case whose outcome changed between two versions, from pass to fail or back |
| **Sign test** | Counting the flips each way and asking how often a fair coin splits at least as unevenly; McNemar's exact test for pass/fail pairs |
| **p-value** | The chance that luck alone gives a result at least as extreme as the one seen |
| **Statistical significance** | A result whose p-value is below a chosen level, usually 0.05: luck alone would rarely produce it |
| **Power** | The chance that a test catches a real difference of a given size; 80% is the usual target |
| **Non-determinism** | Giving possibly different outputs for the same input; a language model is non-deterministic above temperature 0 |
| **Flaky case** | A case that passes in some runs and fails in others with nothing changed |
| **pass@k** | The chance that at least one of k tries passes; unbiased estimate 1 − C(n − c, k)/C(n, k) |
| **pass^k** | The chance that all k tries pass; unbiased estimate C(c, k)/C(n, k) |

### Common mistakes

- Reporting "29/50" with no range. On 50 cases its standard error is 7 points: say "0.58, 95% range 0.44 to 0.72".
- Comparing two versions by their two separate ranges. They share the cases: pair them, and the range of the difference is two to three times narrower.
- Reading "not significant" as "no difference". It means the data cannot tell; with 50 cases most real differences of a few points cannot be told.
- Reading +3 cases of 50 as a gain. "neither" had 6 better and 3 worse: luck gives a split like that half the time.
- Using the normal formula on 8 cases, or at 50 of 50. The range is then wrong; use the Wilson interval, or say the group is too small.
- Running the bootstrap without replacement, or without a seed. The first gives the same exam every time; the second gives numbers nobody can repeat.
- Forgetting that the bootstrap measures only the luck of the draw. A wrong reference or a biased grader is wrong in every draw.
- Writing pass@k as 1 − (1 − c/n)^k. It is too low on average; count the ways instead.
- Reporting pass@k for a support assistant. A customer gets one answer: pass@1 and pass^k say what customers live with.
- Believing temperature 0 makes the score stable. It makes it repeatable on one server; a small prompt change still moves many answers.
- Turning the gate into a significance test on 50 cases. It would almost never close; keep plain rules for the things that must never happen.

### Read more

- Evan Miller, [*Adding Error Bars to Evals: A Statistical Approach to Language Model Evaluations*](https://arxiv.org/abs/2411.00640) (2024): standard errors, paired differences, repeated answers and sample sizes for language model evals, written for engineers.
- Bradley Efron, [*Bootstrap Methods: Another Look at the Jackknife*](https://projecteuclid.org/journals/annals-of-statistics/volume-7/issue-1/Bootstrap-Methods-Another-Look-at-the-Jackknife/10.1214/aos/1176344552.full) (1979): the paper that introduced the bootstrap; and Wikipedia's [*Bootstrapping (statistics)*](https://en.wikipedia.org/wiki/Bootstrapping_(statistics)) for an overview.
- SciPy's documentation of [`scipy.stats.bootstrap`](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html): the methods (percentile, basic, BCa), `paired=True`, and the number of draws.
- Mark Chen and others, [*Evaluating Large Language Models Trained on Code*](https://arxiv.org/abs/2107.03374) (2021): where the unbiased pass@k formula comes from.
- Shunyu Yao and others, [*τ-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains*](https://arxiv.org/abs/2406.12045) (2024): pass^k, and why reliability over several tries matters for agents.
- Wikipedia, [*McNemar's test*](https://en.wikipedia.org/wiki/McNemar%27s_test): the test on the flipped cases of two versions graded on the same items.

## Practice

You write the four key pieces in `gym/`, then use the finished module on the scorecards of 'The eval harness and the gate' (the files one run of the exam writes: every case, its answer and its marks) and read the repeated runs. Steps 1 to 3 and 5 need no model and no graphics card. In a terminal (a text window where you type commands), go to the project folder: `cd ~/orbit`.

### 1. Fill the four gaps (5 min)

Open [`gym/067-is-the-difference-real/task.py`](../../gym/067-is-the-difference-real/task.py). Its top says what each function does. Four places are marked `# YOUR CODE`:

1. **`standard_error(k, n)`**: p = k ÷ n, then √(p(1 − p) ÷ n) (theory part 2).
2. **`bootstrap_means(values, draws, seed)`**: the loop is there, but its draw uses `rng.permutation(n)` (`rng` is NumPy's random generator, made from the seed), which gives every case exactly once (**without** replacement), so every draw scores 0.58. Change it to draw n positions **with** replacement, `rng.integers(0, n, size=n)` (part 4).
3. **`paired_differences(a, b, draws, seed)`**: the loop draws the cases of the two versions **apart** (the unpaired comparison). Draw the positions **once** per round and use them for both versions: mean of b at those positions minus mean of a (part 5).
4. **`pass_at_k(n, c, k)`**: 1 − C(n − c, k) ÷ C(n, k), with `math.comb` (part 8).

Then run the tests (**pytest** is the tool that runs every function whose name starts with `test_` and reports which fail):

```bash
uv run pytest gym/067-is-the-difference-real
```

Before you write anything, all 7 tests fail. They check the worked examples of the page (0.0698 for 29 of 50, 0.917 for pass@5 with 3 of 10), compare your bootstrap and your paired bootstrap with `scipy.stats.bootstrap` of SciPy, a Python library of scientific tools (to about one case of 50, since both draw at random), check that the paired range is less than half as wide as drawing the versions apart, and compare pass@k with trying every way to pick k of n tries. When you see `7 passed`, compare your lines with [Answers: practice](#answers-practice).

### 2. Your functions on the real scorecards (1 min)

```bash
uv run python gym/067-is-the-difference-real/task.py
```

It reads the saved scorecards of the baseline, "example label" and "neither", and prints (with the page's solution):

```
baseline correctness: 29/50
  standard error:    0.0698
  normal interval:   0.443 to 0.717
  bootstrap:         0.440 to 0.720
example-label: 29/50, paired difference -0.08 to +0.08
neither: 32/50, paired difference -0.06 to +0.18
pass@5 with 3 passes in 10 tries (252 ways to pick 5): 0.917
```

Your bootstrap draws in a loop and the finished module draws all rounds at once, so the last digits can differ a little from the tables of the theory; the ranges are the same.

### 3. Every range, and the sample sizes (1 min)

```bash
uv run python labs/067-is-the-difference-real/difference.py ranges
```

[`difference.py`](../../labs/067-is-the-difference-real/difference.py) is the lab script of this page (its top lists what it does); `ranges` uses the finished module [`src/scratch/metrics/bootstrap.py`](../../src/scratch/metrics/bootstrap.py) on the four saved scorecards and writes [`ranges.json`](../../labs/067-is-the-difference-real/ranges.json). It prints part A (a range around each score), part B (the paired and unpaired ranges, the flips and the sign test of the three changes: the table of theory part 5) and part C (the cases needed: the table of part 6, and the smallest gap that 50, 60, 200 and 1,000 cases can see). It took under 2 seconds. Find the line for no-idk: its correctness fell by one case; is that inside the luck?

### 4. Ask the same questions again, with chance switched on (2 min to read; runs are optional)

The **temperature** decides how much chance the model uses when it picks each next token (0: always the most likely one). Our ten runs at temperature 0.7 and three at 0 are saved in [`labs/067-is-the-difference-real/runs/`](../../labs/067-is-the-difference-real/runs/), and `spread` summarizes them without a model:

```bash
uv run python labs/067-is-the-difference-real/difference.py spread t07 t0
```

It writes [`results.md`](../../labs/067-is-the-difference-real/results.md): the correctness of every run, the flaky cases and pass@k and pass^k (theory parts 7 and 8). To make your own runs, start the model server on GPU 0 (the first graphics card) in a second terminal and wait for `Application startup complete.`:

```bash
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
```

(**uvicorn** is the program that runs the server at door number 8000, the **port**.) Then, back in the first terminal, two runs at temperature 0.7 under your own name (about 2 to 3 minutes each):

```bash
CUDA_VISIBLE_DEVICES=0 uv run python labs/067-is-the-difference-real/difference.py repeat --name mine --temperature 0.7 --runs 2
uv run python labs/067-is-the-difference-real/difference.py spread mine
```

(Ours ran on GPU 2 with the server at port 8067, so our commands had `--server http://127.0.0.1:8067` before the command name.) Which cases flipped for you? Are they the same as ours?

### 5. The tests of the finished module (1 min)

```bash
uv run pytest -q tests/test_scratch_metrics_bootstrap.py
```

[`tests/test_scratch_metrics_bootstrap.py`](../../tests/test_scratch_metrics_bootstrap.py) compares the finished module with SciPy: `scipy.stats.norm` for the z of every interval, `scipy.stats.bootstrap` (alone and with `paired=True`) for the bootstrap ranges, `scipy.stats.binomtest` for the sign test; pass@k and pass^k against trying every way to pick k of n; and the worked examples of the page (the sample sizes 2,340, 9,490 and 1,562 among them). It also simulates 200,000 cases to show that the counting formula of pass@k is right on average and the naive one is not. On our server: `37 passed` in about a second.

### What you built

- The standard error, the bootstrap, the paired difference and pass@k, written by you: [`gym/067-is-the-difference-real/task.py`](../../gym/067-is-the-difference-real/task.py).
- **The finished module** [`src/scratch/metrics/bootstrap.py`](../../src/scratch/metrics/bootstrap.py): the standard error, the normal interval, the percentile bootstrap, the paired and unpaired bootstrap of a difference, the paired standard error, the flips and the sign test, the sample sizes, pass@k and pass^k; with its tests against SciPy.
- **The lab** [`labs/067-is-the-difference-real/`](../../labs/067-is-the-difference-real/): ranges around the saved scorecards, ten runs at temperature 0.7 and three at 0, and their summary.

## Quiz after

Ten questions about what you did and saw. A few words used in them: a **case** is one test question with its right answer; the **pass rate** is the share of cases that passed; the **standard error** is how far a score on n cases typically lies from its true value; the **bootstrap** draws the cases again with replacement, many times; a **paired** comparison looks at two versions case by case on the same cases. Answer all 10, then check them in [Answers: quiz after](#answers-quiz-after).

**1.** The baseline passed 29 of 50 cases on correctness. What is its standard error, √(p(1 − p)/n)?

- A. √(0.58 × 0.42 ÷ 50) = √0.004872 = 0.0698, about 7 points or 3.5 cases
- B. 0.58 ÷ 50 = 0.0116
- C. √(0.58 ÷ 50) = 0.108
- D. 0.58 × 0.42 = 0.2436

**Your answer:**

**2.** The 95% normal-approximation interval of the baseline is 0.443 to 0.717. What does "95%" promise?

- A. That the true pass rate is 0.58 with 95% certainty
- B. That a range built this way on very many independent exams would hold the true pass rate about 95 times in 100; it measures only the luck of which cases were drawn, not a wrong reference or a biased grader
- C. That 95% of the answers are right
- D. That the next run will score between 22 and 36

**Your answer:**

**3.** Why does one bootstrap draw pick the cases **with replacement**?

- A. So that each draw is a different exam of 50 cases (some twice, some not at all); without replacement every draw would be the same 50 cases and the score would never move
- B. To make the code faster
- C. So that every case appears exactly once
- D. Because the cases are sorted

**Your answer:**

**4.** "example label" against the baseline: 29 → 29, 2 cases worse and 2 better. The paired range of the difference is −0.08 to +0.08, the unpaired one −0.20 to +0.20. Why is the paired one so much narrower?

- A. The paired bootstrap uses more draws
- B. Both versions answered the same cases, so the luck of which cases are easy is the same for both and cancels out; only the 4 flipped cases carry information
- C. The unpaired range is computed wrongly
- D. The paired range leaves out the cases that flipped

**Your answer:**

**5.** "neither" scored 32 against the baseline's 29, with 6 cases better and 3 worse. What do the paired range (−0.06 to +0.18) and the sign test (p = 0.51) say?

- A. "neither" is proven better, because 32 is more than 29
- B. "neither" is proven worse
- C. The difference is statistically significant at 5%
- D. The data cannot tell: the range holds 0, and a fair coin splits 9 flips at least this unevenly about half the time; "not significant" means "cannot tell", not "no difference"

**Your answer:**

**6.** With 60 questions and 8% of them flipping between two versions, what is the smallest gap a paired comparison sees reliably, from (1.96 + 0.84) × √(f ÷ n)?

- A. About 2 points
- B. About 10 points: 2.8 × √(0.08 ÷ 60) = 2.8 × 0.0365 = 0.102, about 6 questions
- C. About 50 points
- D. Any gap at all, since the comparison is paired

**Your answer:**

**7.** How many cases does a paired comparison need to see a gap of 2 points when 8% of the cases flip, from n = (1.96 + 0.84)² × (f − d²) ÷ d²?

- A. About 60
- B. About 200
- C. About 1,562: 7.85 × 0.0796 ÷ 0.0004
- D. About 9,490

**Your answer:**

**8.** At temperature 0 every page of this phase got the same answers word for word, run after run. What does that guarantee?

- A. The same answers on any server and any graphics card
- B. That the answers are the best possible
- C. That the score is stable when the prompt changes a little
- D. The same reply to the same request on this server, with this software and card type, one request at a time; not on other hardware or software or a server that groups requests, and not when the prompt changes (one example label changed 20 of 50 answers)

**Your answer:**

**9.** A case was tried n = 10 times and passed c = 3 times. What is pass@5, 1 − C(n − c, k) ÷ C(n, k)?

- A. 0.3, the pass rate
- B. 1.0, because 3 is less than 5
- C. 1 − C(7, 5) ÷ C(10, 5) = 1 − 21 ÷ 252 = 0.917
- D. 1 − (1 − 0.3)⁵ = 0.832

**Your answer:**

**10.** Ten runs at temperature 0.7 gave correctness 28 to 30 of 50 (a sample standard deviation of 0.74 cases), while the standard error of one score on 50 cases is 3.5 cases. What does that say?

- A. The luck of which questions are in the exam is about five times larger than the luck of which answer the model draws; more runs shrink only the second, and only more questions shrink the first
- B. Running the exam ten times shrinks the standard error from 3.5 cases to 0.74
- C. The standard error formula is wrong for language models
- D. Temperature 0.7 makes the assistant more stable than temperature 0

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Eval set:** a fixed set of test questions with known right answers, used to score a system.
- **Confidence interval:** a range around a score, built so that it holds the true value in about 95 of 100 experiments.
- **Bootstrap:** finding that range by drawing the test cases again, with replacement, many times.

### AI engineering

**1. Your eval set has 60 questions. How sure can you be that version B is better than version A?**

*Think of the standard error of one score, pairing on the same questions, the flipped cases, the smallest gap 60 questions can see, and what you do instead of trusting a small gain.*

**2. How do you tell whether a difference on a small eval set is significant?**

*Think of the paired bootstrap, the sign test on the flips, what "significant" and "not significant" mean, and why small sets cannot see small gaps.*

**3. LLM outputs are non-deterministic. How do you evaluate them? What are pass@k and pass^k?**

*Think of several samples per case, temperature, flaky cases, the unbiased pass@k formula, pass^k for reliability, and what temperature 0 does and does not give.*

**4. How many test cases do you need to detect a 2-point improvement?**

*Think of the formula with 1.96 and 0.84, the flip rate, paired against separate cases, and the answer in thousands.*

### Machine learning engineering

**5. What is a confidence interval, and how do you compute one with the bootstrap?**

*Think of the standard error, the normal interval, drawing with replacement, the percentiles, what 95% means, and where each method fails.*

**6. Write a function that returns a bootstrap confidence interval for any metric.**

*Think of drawing row positions, computing the metric on the drawn rows, the percentiles, a seed, and pairs of arrays (labels and predictions) drawn together.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 190 | How do you judge significance with a small eval set? | [Interview questions 1 and 2](#answers-interview-questions), [Theory, parts 5 and 6](#5-two-versions-compare-them-on-the-same-cases) |
| AI 213 | Non-determinism: how do you evaluate with several samples, and what is pass@k? | [Interview question 3](#answers-interview-questions), [Theory, parts 7 and 8](#7-the-model-does-not-answer-the-same-way-twice) |
| AI 306 | Confidence intervals and the bootstrap | [Interview question 5](#answers-interview-questions), [Theory, parts 3 and 4](#3-a-confidence-interval) |
| ML 107 | Code a bootstrap confidence interval for a metric | [Interview question 6](#answers-interview-questions), [Practice, step 1](#1-fill-the-four-gaps-5-min), `src/scratch/metrics/bootstrap.py` |
| ML 151 | What is the bootstrap? | [Interview question 5](#answers-interview-questions), [Theory, part 4](#4-the-bootstrap-the-same-range-by-drawing) |
| ML 450 | How do you use the bootstrap for metrics? | [Interview questions 5 and 6](#answers-interview-questions), [Theory, parts 4 and 5](#4-the-bootstrap-the-same-range-by-drawing) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 067 | [Is the difference real?](phase-06-evals/067-is-the-difference-real.md) | Scratch | 7/10 | 8/10 | 2027-03-09 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md) (put the next free number in the first column):

```
| N | 067 · Is the difference real? | Ranges around the scorecards of 'The eval harness and the gate' (50 golden cases, Qwen3-8B grader; 10,000 bootstrap draws, seed 67), and the product asked 10 times at temperature 0.7 (top-p 0.8, top-k 20) and 3 times at 0 | baseline correctness 29/50, SE 0.070, 95% range 0.44 to 0.72; neither vs baseline +0.06, paired range -0.06 to +0.18, sign test p 0.51; a 2-point gap needs about 1,562 paired cases (9,490 per version unpaired) | temperature 0.7: correctness 28 to 30 (mean 28.9, sd 0.74), 7 flaky cases, pass@10 0.66, pass^10 0.52, about 152 s per run; temperature 0: 3 runs identical to the baseline word for word | `difference.py ranges`, then `repeat` and `spread`, in labs/067-is-the-difference-real/ (model server running for repeat) |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. Your filled-in `task.py` goes in too: it is your solution.

```bash
git status
git add -A
git commit -m "Iteration 067: is the difference real?"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'The eval harness and the gate'. "Accepted does not mean better": the gate checks written limits, and 29 → 29 with two cases each way breaks none. `g17` got a wrong reason, which a reader would not let pass. This page puts a number on it: the paired range of that change is −0.08 to +0.08, so the data cannot call it a gain or a loss.
*Why not the others:* A: not worse is not better; a new baseline is a decision for a person. C: the same page turned two prompt changes away. D: 20 of its 50 answers changed.

**2. D.** Taught in 'The eval harness and the gate'. On 25 cases one case is 4 points, so the 0.04 limit allows one lost case; the full exam had the lost passes spread over 50 cases and gains elsewhere. This page shows why such limits are coarse: on 25 cases the standard error of a score near 0.5 is 10 points.
*Why not the others:* A: the grader and its rubric were the same. B: the gate compares only the shared cases, the 25 dev cases. C: there is one rules file, `evals/gate.toml`.

**3. A.** Taught in 'The eval harness and the gate'. Same request in, same reply out: at temperature 0 the model repeated on this server, so a request seen before needs no model time. The price is that the cache hides any variation between runs: this page asks again on purpose, with no reuse, to measure it.
*Why not the others:* B: a changed page changes the chunks in the request and so its key; the cache does hide variation. C: the cache saves the card's time, it does not need a fast one. D: the answerer and the grader are the same model here; the cache has nothing to do with that.

**4. C.** Taught in 'Hallucinations: measure and reduce'. Filtering the chunks by who may read them removed the managers-only text from the prompt, so nothing could leak, and right answers rose to 32. Whether 32 against 29 is a real gain is this page's kind of question: three cases of fifty are inside the luck of one score.
*Why not the others:* A: the leaks came from chunks in the prompt (the search found managers-only pages). B: 8 of 50 answers still hallucinated by the grader and code, as many as the default. D: the median time per answer stayed at about 2.7 s.

**5. C.** Taught in 'Can we trust the grader?'. On these rewrites the verdicts did not move with the words, and the misses stayed. The page itself warned: small numbers, one run, so a small preference would not show. "No effect found" is not "no effect": this page gives the tools to say how small an effect could hide in 30 answers.
*Why not the others:* A: 17 against 16 is one case, well inside the luck. B: 27 against 27 shows no preference either way. D: one test on one grader cannot prove that for every grader.

**6. D.** Taught in 'Look at the answers first'. The rough check agreed on 48 of 50, but only the notes of a reader gave the six failure groups, which became the things this phase measures. Reading first is still the habit: here, reading the 4 to 9 flipped cases of a change.
*Why not the others:* A: 2 of 50 differed, and the check could not say why any answer was bad. B: it agreed far better than a coin. C: it found fewer problems; the reading found the kinds.

**7. A.** Taught in 'Randomness you can repeat'. Four places: starting values, the order of the examples, splits and samples, and random parts of the model and its use. The last is this page's subject: the assistant sampling its next token above temperature 0.
*Why not the others:* B: the card adds tiny differences, but most randomness is in the method. C: the code draws random numbers on purpose. D: randomness is part of correct code; it is controlled with seeds, not removed.

**8. B.** Taught in 'Randomness you can repeat'. The runs are a sample of all the runs you could make, so the sample standard deviation (divide by n − 1) is the right one; libraries disagree on the default, so say which. This page reports the spread of ten runs that way.
*Why not the others:* A: you could make more runs, so ten are a sample. C: they differ, by a factor √(n ÷ (n − 1)), about 5% for ten numbers. D: two numbers are enough to compute a spread.

**9. A.** Taught in 'Why did the number drop?'. Before looking for a cause, ask how unusual the change is; one day in four is that low by noise alone. This page asks the same question of an eval score: is a move of three cases bigger than the score's own luck?
*Why not the others:* B and C: either can be true; the page split the real drop into a data problem, a real change and noise. D: a drop of any size deserves the first checks.

**10. C.** Taught in 'Thinking models and choosing a model'. 0.7, 0.8 and 20 without thinking; 0.6, 0.95 and 20 with thinking. Our model server uses 0.7's companions (top-p 0.8, top-k 20) whenever a request asks for a temperature above 0, and the repeated runs of this page use them.
*Why not the others:* A: the makers do not recommend greedy decoding with thinking; without thinking they still give 0.7. B: that setting gave nonsense in 'Tokens and generation'. D: those are the settings with thinking.

### Answers: quiz after

**1. A.** The spread of one case is √(p(1 − p)) = 0.494, and the pass rate is an average of 50 cases, so its spread is 0.494 ÷ √50 = 0.0698. The gate allows 2 cases of slack: less than the score's own standard error.
*Why not the others:* B: dividing p by n has no meaning here. C: the formula needs p(1 − p), not p alone. D: that is the variance of one case, before dividing by n and taking the root.

**2. B.** The 95% belongs to the recipe. It counts only the luck of which cases were drawn: a reference that is wrong, or a grader that passes padded answers, is wrong in every draw, and no range shows it.
*Why not the others:* A: the true rate is fixed and unknown; 0.58 is our measurement. C: the share of right answers is 0.58. D: a run on the same 50 cases at temperature 0 gives 29 again; the range is about other cases.

**3. A.** With replacement, each draw is a new exam built from our cases, and the spread of the draws stands in for the spread of exams we did not take.
*Why not the others:* B: replacement does not change the speed. C: that is drawing without replacement, which gives the same 50 cases every time. D: order does not matter to a mean.

**4. B.** A case both versions pass, or both fail, is the same for both: in a pair it gives a difference of 0, whatever luck put it in the draw. The unpaired draw treats the two versions as if they had taken two different exams, and the luck of easy and hard cases does not cancel.
*Why not the others:* A: both used 10,000 draws. C: it is right for its question, the comparison of two separate exams. D: the flipped cases are the only ones that move the paired difference.

**5. D.** 6 against 3 is a split that luck gives often (p = 0.51), and the paired range runs from a loss of 3 cases to a gain of 9. With 50 cases, a real gain of a few points usually cannot be told from luck.
*Why not the others:* A: 3 cases of 50 is inside the luck. B: the range holds gains as well as losses. C: significant would need p below 0.05, or a range that does not hold 0.

**6. B.** Read it as 2.8 times the square root of the flip rate divided by the number of cases. With 18% flipping it is about 15 points. So with 60 questions only big differences can be trusted; 81 → 83 cannot.
*Why not the others:* A: 2 points needs about 1,562 cases at that flip rate. C: 50 points would be far too pessimistic: 6 questions of 60 is enough. D: pairing helps a lot, but it does not remove the luck of the flips.

**7. C.** 2.8² is 7.85 with the exact factors; f − d² = 0.08 − 0.0004 = 0.0796; 7.85 × 0.0796 ÷ 0.0004 = 1,562. On separate cases it would be 9,490 for each version: pairing cuts it about six times.
*Why not the others:* A and B: 60 or 200 cases see gaps of 10 or 6 points. D: 9,490 is for separate cases, not paired.

**8. D.** Repeatable is not stable. The cache of the harness relies on the repeat, and it holds only where it was measured; a server that batches many users, other software or another card can move a token at a near-tie, and a small change to the prompt moves many answers.
*Why not the others:* A: other hardware or software can change the reply. B: greedy picks the most likely token at each step, which is not always the best answer. C: one changed example label changed 20 of 50 answers.

**9. C.** Count the ways: 21 of the 252 ways to pick 5 tries pick only failures, so at least one pass is in the other 231. The naive 1 − (1 − c/n)^k = 0.832 is too low on average.
*Why not the others:* A: that is pass@1. B: pass@k is 1 only when fewer than k tries failed; here 7 failed. D: that is the naive formula, which is biased.

**10. A.** Two different questions: "would another fifty questions give another score?" (3.5 cases) and "would the same fifty questions give another score if asked again?" (0.74 cases). Repeats average away the second; they cannot add information about questions we never asked. That is why growing the golden set matters more than repeating it, and why repeats still matter for flaky cases.
*Why not the others:* B: repeats do not change the 50 questions, so the 3.5 cases of question luck stay. C: the formula measures question luck, which the runs do not measure at all. D: at temperature 0 the score did not move at all (29, 29, 29); at 0.7 it moved by two cases.

### Answers: interview questions

#### 1. Your eval set has 60 questions. How sure can you be that version B is better than version A?

- **One score on 60 cases is noisy:** at a pass rate near 0.6 its standard error is √(0.6 × 0.4 ÷ 60) ≈ 0.064, so its 95% range is about ± 12.5 points. Two separate ranges will almost always overlap.
- **Pair the comparison:** both versions answer the same 60 questions; only the questions that flipped carry information. Bootstrap the per-question differences (the same questions drawn for both) for a range of the difference, and count the flips each way (sign test, McNemar).
- **Know what 60 can see:** with 8% of the questions flipping, the smallest reliable paired gap is about 2.8 × √(0.08 ÷ 60) ≈ 10 points; with 18% flipping, about 15. A move from 81 to 83 is luck as far as 60 questions can tell. On our 50 cases, +3 questions with 6 better and 3 worse gave a paired range of −0.06 to +0.18 and a sign test p of 0.51.
- **What to do instead:** read every flipped case (there are few), report "not shown to be better" rather than "better", grow the set where failures happen, run several samples if there is any randomness, and keep plain rules for failures that must never happen.

#### 2. How do you tell whether a difference on a small eval set is significant?

- **Use the pairing:** same questions, same grader, compare question by question.
- **Range of the difference:** paired bootstrap (draw question positions with replacement, compute mean(B) − mean(A) on the same positions, 10,000 times, take the 2.5th and 97.5th percentiles). Significant at 5% if the range does not hold 0. By formula: the paired SE is sd(differences) ÷ √n.
- **Count the flips:** if the change did nothing, flips go either way like a fair coin; the two-sided binomial p-value on (worse, better) is the sign test, McNemar's exact test. 6 better against 3 worse: p = 0.51.
- **Be honest about power:** on 50 questions, most real differences of a few points are not significant. "Not significant" means "cannot tell". Report the range, not only a yes or no; p-values and the two kinds of error deserve their own care.
- **Multiple variants:** compare many prompts on the same small set and one will look best by luck; confirm a winner on held-out cases.

#### 3. LLM outputs are non-deterministic. How do you evaluate them? What are pass@k and pass^k?

- **Where the randomness is:** sampling above temperature 0 (top-p, top-k), and even at 0, other hardware, software or batching can change a token. Temperature 0 makes a run repeatable on one setup; it does not make the result stable under small prompt changes.
- **Sample several times per case:** n runs, score each case by its share of passes, report the mean over runs with its spread (sample standard deviation over runs) and the flaky cases apart. Grade with a deterministic grader (temperature 0, cached), so that the noise you measure is the answerer's.
- **pass@k:** the chance that at least one of k tries passes; unbiased estimate 1 − C(n − c, k) ÷ C(n, k) from n tries with c passes (Chen et al., 2021); the naive 1 − (1 − c/n)^k is biased low. Right when something can pick the good try (unit tests, a verifier).
- **pass^k:** the chance that all k tries pass, C(c, k) ÷ C(n, k) (τ-bench, 2024). Right for a product that must work every time: a support answer, an agent action.
- **Ours:** ten runs of our 50 cases at temperature 0.7: correctness 28 to 30 (sample standard deviation 0.74 cases), 7 flaky cases, pass@10 0.66 and pass^10 0.52; two runs of the same product differed on up to 5 cases. At temperature 0, three runs on another card gave the baseline's 150 answers word for word.

#### 4. How many test cases do you need to detect a 2-point improvement?

- **The formula** (95% confidence, 80% power): on separate cases, n per version = (1.96 + 0.84)² × (p₁(1 − p₁) + p₂(1 − p₂)) ÷ d². From 0.58 to 0.60: 7.85 × 0.4836 ÷ 0.0004 ≈ 9,490 each.
- **Paired** on the same cases: n = 7.85 × (f − d²) ÷ d², with f the share of cases that flip. With 8% flipping: ≈ 1,562. Pairing helps a lot; fewer flips help more.
- **Just to pin one score to ± 2 points:** 1.96² × p(1 − p) ÷ 0.02² ≈ 2,340 cases at p = 0.58.
- **So:** a 2-point gain needs thousands of cases. With 50 to 60 you can see about 10 to 15 points. Either grow the set, cut the flips (a deterministic grader, more stable prompts), or accept that small gains are claims for online tests later, not for the offline gate.

#### 5. What is a confidence interval, and how do you compute one with the bootstrap?

- **A range** around a measured score, built by a recipe that holds the true value in, say, 95 of 100 experiments. It measures the luck of the sample, not errors that repeat in every draw.
- **By formula** for a pass rate: SE = √(p(1 − p) ÷ n), interval p ± 1.96 × SE. 29 of 50: 0.58 ± 0.137, 0.44 to 0.72. Breaks for small n and p near 0 or 1 (Wilson is better there).
- **By the bootstrap:** draw n cases from your n cases with replacement, compute the metric, repeat 10,000 times, take the 2.5th and 97.5th percentiles (the percentile interval). For our baseline: 0.44 to 0.72, the same as the formula. It works for any metric (MRR, F1, a median, AUC), with no formula.
- **Care:** fix a seed; draw the unit that is independent (a whole conversation or user, not single turns); draw pairs together (labels with predictions, version A with version B); know the edges (a perfect score gives a zero-width range); SciPy's `bootstrap` defaults to BCa, which corrects for skew.

#### 6. Write a function that returns a bootstrap confidence interval for any metric.

```python
import numpy as np


def bootstrap_ci(metric, *arrays, draws=10_000, confidence=0.95, seed=0):
    """Percentile bootstrap of metric(*arrays): rows are drawn together across the arrays."""
    rng = np.random.default_rng(seed)  # fixed seed: the same interval every run
    n = len(arrays[0])
    scores = np.empty(draws)
    for i in range(draws):
        rows = rng.integers(0, n, size=n)  # n row positions, with replacement
        scores[i] = metric(*(a[rows] for a in arrays))  # the same rows for every array
    tail = (1 - confidence) / 2 * 100
    return tuple(np.percentile(scores, [tail, 100 - tail]))
```

- **Points to say:** rows are drawn **together** across arrays (labels and predictions, or version A and version B), so pairs stay pairs; `metric` can be accuracy, F1, AUC or a difference of two means; the seed makes it repeatable; vectorise the draws (one matrix of positions) when it is slow; check against `scipy.stats.bootstrap(..., method="percentile")`. Ours is `src/scratch/metrics/bootstrap.py`.

### Answers: practice

The four gaps of `gym/067-is-the-difference-real/task.py`:

```python
def standard_error(k: int, n: int) -> float:
    """The standard error of a pass rate: sqrt(p * (1 - p) / n), with p = k / n."""
    p = k / n
    return math.sqrt(p * (1 - p) / n)


def bootstrap_means(values, draws: int = 10_000, seed: int = 0) -> np.ndarray:
    ...
    for i in range(draws):
        picks = rng.integers(0, n, size=n)  # was rng.permutation(n): now WITH replacement
        means[i] = values[picks].mean()  # the score of this drawn exam
    return means


def paired_differences(a, b, draws: int = 10_000, seed: int = 0) -> np.ndarray:
    ...
    for i in range(draws):
        picks = rng.integers(0, n, size=n)  # one draw of positions, the SAME for both versions
        diffs[i] = b[picks].mean() - a[picks].mean()
    return diffs


def pass_at_k(n: int, c: int, k: int) -> float:
    """The unbiased pass@k: 1 - C(n - c, k) / C(n, k)."""
    return 1 - math.comb(n - c, k) / math.comb(n, k)
```

Things to notice:

- `rng.integers(0, n, size=n)` is the "with replacement" of the bootstrap: each position is drawn on its own, so some positions repeat and others are missing. `rng.permutation(n)`, the line you replaced, gives every case once in a new order, and the mean of the same 50 values is 0.58 in every draw: a range of zero width.
- In `paired_differences` the positions are drawn **once** per round and used for both arrays. The lines you replaced drew them twice, once for a and once for b: that is the unpaired comparison, and the range for "example label" grows from about ± 0.08 to about ± 0.20.
- `math.comb(n - c, k)` is 0 when k is larger than n − c, so pass@k comes out as 1 with no special case.
- The finished version, [`src/scratch/metrics/bootstrap.py`](../../src/scratch/metrics/bootstrap.py), draws all rounds at once as one table of positions (`rng.integers(0, n, size=(draws, n))`), which is much faster than the loop, and adds the normal interval, the unpaired bootstrap, the paired standard error, the flips and the sign test, the sample sizes and pass^k.

<!-- nav:start -->
**Previous:** [066 · The eval harness and the gate](066-the-eval-harness-and-the-gate.md) · **Next:** [068 · Review: evaluation](068-review-evaluation.md) · [Phase 06: Prove it works](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, in 25 iterations)
<!-- nav:end -->
