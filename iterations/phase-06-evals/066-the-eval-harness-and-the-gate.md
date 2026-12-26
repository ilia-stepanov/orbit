# 066 · The eval harness and the gate

`AI` · `Build` · [Phase 06: Prove it works](README.md) · 30 minutes

**Goal:** put the whole exam of this phase behind one command that writes one scorecard, with the version of everything that produced it; make the command cheap enough to run before every change; and add a gate: a script on our own server that compares a change with the product as it is now, by written rules, and turns away a change that makes things worse, saying which rule it broke.

**You will learn:** what an eval harness is and what its scorecard must record so that a number can be trusted months later; how a hash fingerprints a prompt, a rubric, a case or the code; what a regression test, a baseline and a release gate are; how to write the thresholds of a gate, why one overall score is not enough, and why some rules are counts that must never grow; how to reuse answers that nothing changed, and what the exam costs in time and tokens, measured; what continuous integration (CI) is, and why our exam runs on our own graphics cards and not in a hosted service; how a git hook runs the gate before a push; how to test code whose output is not exactly the same every time; which ready-made tools do this; and how to answer "How do you know that a prompt change made things better and not worse?" in an interview.

**Words you need first:**

- **Golden set:** the fixed exam of 'Build a golden set', [`evals/handbook_golden.json`](../../evals/handbook_golden.json): fifty **cases** (test questions), each with a **reference** (the right answer, written and checked by a person), a **kind** (answerable 34, unanswerable 8, restricted 4, not-handbook 4) and a **split**: 25 in **dev** (the part you may read and tune on) and 25 in **test** (held out).
- **The scores of this phase:** the search scores of 'Search scores' (hit@5, recall@10, MRR, nDCG: did the search bring the evidence, and how close to the top); the code checks of 'Answer scores' (behaviour by kind, the rough check, leaks, invented labels, context recall); and the **grader** of 'A model as the grader': a separate call to Qwen3-8B that marks each answer "pass" or "fail" with a **rubric** (written marking rules), `correctness-v1` against the reference and `faithfulness-v1` claim by claim against the chunks.
- **What 'Can we trust the grader?' found:** the correctness grader catches about 4 bad answers in 5 and rarely fails a good one; the faithfulness grader caught only 3 of the 10 answers a careful reader found unfaithful.
- **The prompt variants of 'Hallucinations: measure and reduce':** the product's grounded prompt has three rules (1: only from the pieces; 2: a label after each sentence; 3: "I do not know." when the pieces do not answer). The variant **no-idk** drops rule 3, **neither** drops rules 1 and 3.

> **From Kenji, head of the machine learning platform:** On my platform no model reaches customers before it passes a quality gate, automatically. The assistant has no such gate: last month its prompt changed twice, and each time someone ran a few of the exam's commands by hand, on whatever cases they remembered. I want one command that runs the whole exam and writes down exactly what it tested, and a rule that says no by itself when a change makes the assistant worse. It must run on our own server, and it must be cheap enough that people actually run it.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Read the baseline, run the quick exam, try a worse prompt, watch the gate say no | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught: hallucinations, the grader, the scores of the answers and of the search, the golden set, and three ideas from further back. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 066` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **case** is one test question of the golden set with its right answer (the **reference**); a **chunk** is one piece of a handbook page; the **grader** is a second call to the model that marks an answer "pass" or "fail"; a **variant** is a version of the assistant that differs from the product in one thing.

**1.** *(review: 'Hallucinations: measure and reduce')* The variant "neither" (no strict rule, no permission to say "I do not know.") had the most right answers by the correctness grader of the four prompt variants: 32 of 50, against 29 for the product. What did that page conclude?

- A. A score of right answers alone would have chosen the prompt with no rules: "neither" also had the most hallucinations by reading (15 of 50), declined only 1 of the 8 unanswerable questions, and brought back answers from the model's own knowledge
- B. "neither" is the better prompt and should become the product's
- C. The grader must be broken, because a prompt with fewer rules cannot get more answers right
- D. Right answers and hallucinations always move together

**Your answer:**

**2.** *(review: 'Hallucinations: measure and reduce')* Across all nine variants, the citation checker found 11 invented labels, and 10 of them ended in "What a return costs", glued to another page (`[shipping-regions § What a return costs]`). Why?

- A. The section "What a return costs" exists on every page of the handbook
- B. The grader wrote those labels
- C. "What a return costs" is the section of the example label in rule 2 of the prompt: the example taught the form, and also a name that the model copied
- D. The search returned that section for every question

**Your answer:**

**3.** *(review: 'Hallucinations: measure and reduce')* The product's assistant was asked the fifty cases twice on that page; the other variants once. Why was one run enough for them, and what can one run not tell?

- A. One run is always enough, because the model is deterministic on every server
- B. At temperature 0 the default's two runs gave the same 50 answers word for word (and the same as 'Answer scores' on another card), so one run says what these answers did; it cannot say whether a difference of one or two cases between variants is real
- C. One run was chosen to save money; the numbers are guesses
- D. The variants were too slow to run twice, and one run tells everything

**Your answer:**

**4.** *(review: 'Can we trust the grader?')* What did that page conclude about how the grader may be used in a gate that turns changes away?

- A. Both rubrics can decide alone: the grader agrees with the course author on more than 80% of the answers
- B. The correctness grader can serve as a filter (TPR 0.83: it fails about 4 bad answers in 5; TNR 0.93: it rarely fails a good one), so a drop in its pass rate is worth stopping a change for; the faithfulness grader (TPR 0.30) must not judge alone, and a person reads a sample of what it passes
- C. Neither rubric is usable; only people can grade
- D. Only the faithfulness grader is usable, because faithfulness needs no reference

**Your answer:**

**5.** *(review: 'Answer scores')* The scorecard of that page has one row for all fifty answers, then rows by kind, by difficulty (easy or hard) and by split (dev or test). Why not report only the row of all fifty?

- A. The rows are there to make the table look complete
- B. Only the test row counts; the others are for debugging
- C. One average hides where things happen: the 15 easy cases were 15 of 15 on behaviour and the hard ones carried every failure, and the test part behaved worse than dev (16 of 25 against 22 of 25)
- D. Because each row needs another model

**Your answer:**

**6.** *(review: 'Search scores')* Olu asked for search scores that "run in seconds, without the model, so we can run it on every change". What did that page measure?

- A. The search scores need the model server, so they take as long as the answers
- B. Fifty searches take about 2.4 seconds when nothing is cached and 20 minutes otherwise
- C. Fifty searches take about 2.4 seconds (mostly embedding the questions, about 45 ms each), against about 100 seconds for fifty answers: cheap enough to run on every change
- D. The search cannot be scored without reading the answers

**Your answer:**

**7.** *(review: 'Build a golden set')* `load_golden()` checks every case against the handbook when it reads the file. What does it do when the quote of a piece of evidence is not found in its section?

- A. It skips that case and goes on
- B. It prints a warning and keeps the case
- C. It fixes the quote to match the page
- D. It stops with an error that lists every problem, so that no score is ever computed on an exam with a broken question

**Your answer:**

**8.** *(review: 'The whole RAG pipeline')* The index card (`data/rag/handbook_index.json`) holds a **fingerprint** of the handbook, such as `be591142084a2147`. What is it, and what is it for?

- A. The date the index was built
- B. A short hash of every page's name and text: change one comma on one page and it changes, so the pipeline can warn that the index was built from an older handbook
- C. The number of chunks in the index
- D. A password that protects the index file

**Your answer:**

**9.** *(review: 'How fast is your code?')* Our server is shared with other programs. Why does the course give the **median** of several timings, and not the mean of a few or one timing?

- A. The median is always the smallest value
- B. The mean is not defined for times
- C. One timing is enough when the clock is precise
- D. The median is the middle value after sorting: one disturbed run does not move it, while it pulls a mean up; and a slow moment that lasts a whole run needs repeats at different moments, given with the range

**Your answer:**

**10.** *(review: 'A client that survives errors')* `ModelClient` sends the header `Idempotency-Key` with every call: the same value on every retry of one call, a new value for the next call. What is it for?

- A. It lets a server that supports it see that a retry is the same request again and not a new one, so an operation that does something (a refund, an email) is done only once
- B. It encrypts the request
- C. It tells the server which model to use
- D. It makes the server answer faster

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What the harness does in one run, what its scorecard records, how the gate decides, what it all costs, and where it runs. Every new word is explained the first time it appears. The code is [`src/orbit/evals/harness.py`](../../src/orbit/evals/harness.py), the gate's rules are [`evals/gate.toml`](../../evals/gate.toml), and the script for our server is [`scripts/eval_gate.sh`](../../scripts/eval_gate.sh). Every number on this page comes from the commands shown, run on our server with Qwen3-8B on one Tesla V100 graphics card at temperature 0 (the model always takes its most likely next token).

### 1. From five commands to one: the eval harness

This phase built the exam in pieces, each with its own command: `golden check` (is every case sound?), `retrieval_scores run` (the search alone), `answer_scores run` (ask the fifty cases, score with code), `judge grade` (the grader). To test a change by hand, someone has to run four commands in the right order, with the same settings, on the same cases, and then compare four outputs with four older outputs. Kenji's story says what happens: they ran a few of them, on the cases they remembered.

An **eval harness** is the program that runs a whole exam the same way every time and writes the result down. The word comes from testing: a test harness holds the thing under test and drives it, like a harness on a horse. Ours is one command:

```bash
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.evals.harness run --name baseline
```

(`CUDA_VISIBLE_DEVICES=0` lets the embedding model of the search use the first graphics card; the model server must be running.) One run does, in order:

1. **Loads** the golden set (checked, as `load_golden()` always does), the product's pipeline exactly as 'Answer scores' builds it, and its retriever.
2. **Searches** for every case and scores the top 10 against the evidence (the code of 'Search scores'): seconds, no model.
3. **Asks** the assistant every case (the product's pipeline: 10 chunks within 1,000 tokens, the grounded prompt) and keeps every answer with the chunks it read.
4. **Scores** every answer with code (the code of 'Answer scores').
5. **Grades** every answer with the two rubrics (the code of 'A model as the grader').
6. **Writes one scorecard**, `evals/reports/scorecard-baseline.json`, and a short readable summary next to it, `scorecard-baseline.md`.

The harness adds no new score: it reuses the four modules, so a number in a scorecard means exactly what its page said it means. What it adds is the order, the bookkeeping, and the next two parts.

**The scorecard** holds four things: the **version** (part 2), one **row per case** (what the search found, the answer, every code check, every mark, what it cost), the **scores** (computed from the rows) and the **cost** of the run. Computing every score from the rows matters: any score can be computed again on any subset of the cases, so a run on the dev part can be compared with a full run on the dev part (part 6), and a case whose text changed can be left out of a comparison without throwing the rest away.

Our first run, the **baseline** (the product as it is now), gave the numbers the earlier pages measured, which is the first test of a harness: it must agree with the tools it replaces.

| Score | Baseline | Same as |
|---|---|---|
| search hit@5, recall@10, MRR@10, nDCG@10 | 0.868, 0.895, 0.763, 0.793 | 'Search scores' |
| behaviour by kind (all, answerable, unanswerable, restricted, not-handbook) | 38/50, 31/34, 4/8, 1/4, 2/4 | 'Answer scores' |
| rough check, context recall | 25/34, 0.868 | 'Answer scores' |
| leaks, invented labels | 3 (`g23`, `g47`, `g48`), 1 (`g37`) | 'Answer scores' |
| correctness, faithfulness (grader) | 29/50, 46/50 | 'A model as the grader' |
| median seconds of the model call, and prompt tokens, per answer | 1.94 s, 1,106 tokens | |

The fifty answers were the same, word for word, as the ones 'Answer scores' saved, and the 100 verdicts the same as the ones 'A model as the grader' saved: one more sign that temperature 0 repeats on this server.

### 2. A scorecard you can trust later: the version

A score without its version is a rumour. Months from now, "correctness 29/50" is worth something only if we can say what produced it: which prompt, which model, which grader, which cases, which code. If the correctness score moves after a change, the first question is "what changed?", and the answer must be in the files, not in someone's memory. So the harness writes the **version** of everything that produced a scorecard:

| Part | What the baseline wrote | Why |
|---|---|---|
| code | commit `fefba58` + uncommitted changes (dirty), src `e4f8d9cc22b5` | which code ran |
| prompt | grounded, hash `f3cd7f5cd807` | which system prompt the assistant got |
| setting | 10/1000, longest answer 200 tokens, temperature 0 | the pipeline's settings |
| model | `qwen3-8b` (answers and grader) | which model answered and graded |
| rubrics | `correctness-v1` (`b34017f36e18`), `faithfulness-v1` (`d974c933ebd6`) | which marking rules, by name, version and text |
| index | Qwen3-Embedding-0.6B, sections of 256 tokens, 108 chunks, handbook `be591142084a2147` | which handbook and which search index |
| golden set | 50 cases, hash `0d2cc207d43a`, and a hash per case | which exam |
| time and cost | when, how long, tokens and model seconds | what the run cost (part 6) |

Three words explain the table.

- A **hash** is a short fingerprint of a text. The harness uses SHA-256, a recipe that turns any text into 64 hex digits (0 to 9 and a to f), and keeps the first 12. The same text always gives the same hash, and a change of one letter gives a completely different one. The grounded prompt gives `f3cd7f5cd807`; the same prompt with its example label changed gives another hash. So "the prompt is the same" becomes a comparison of two short strings. The handbook's fingerprint on the index card ('The whole RAG pipeline') is the same idea.
- A **commit** is one saved snapshot of the project in git (the program that keeps the project's history); its name is a hash too, such as `fefba58`. **Dirty** means the code that ran had changes that were not committed yet, so the commit alone does not say which code ran. That is why the harness also hashes every `.py` file under `src/orbit/` (the `src` hash): two dirty runs with the same `src` hash ran the same code.
- The **rubric versions** come from 'A model as the grader', where every rubric is a constant with a name and a version (`correctness-v1`), and a new text gets a new version. The harness writes both the name and a hash of the text, so even an edit "in place" (against the rule) is caught.

The model is named as the server reports it (`GET /v1/models` answers `qwen3-8b`). That is only as honest as the server: if someone loads other weights under the same name, the version cannot see it. Every case has its own hash too (of every field: question, reference, evidence, checks), for part 3.

### 3. Regression tests and the baseline

A **regression** is something that worked and stops working after a change: the software "goes back". A **regression test** runs again, after every change, the checks that passed before, so that a regression is caught before a customer meets it. Our fifty cases are a regression test for the assistant: the 29 answers the correctness grader passes today must still pass tomorrow, and the 4 unanswerable questions it declines must still be declined. A **regression suite for prompts** is the same thing for a prompt: every time the prompt changes, the whole set runs again, and the result is compared with the result before.

Compared with what? The **baseline** is the scorecard of the product as it is now, kept in `evals/reports/scorecard-baseline.json` and saved in git. A change produces a **candidate** scorecard, and `compare` puts the two side by side:

```bash
uv run python -m orbit.evals.harness compare baseline neither
```

It does three things, in this order:

1. **What changed in the version.** For "neither", only the prompt's hash: `grounded, hash f3cd7f5cd807 -> neither.txt, hash 2444aa700e85`. If two parts changed (say the prompt and the grader), a change in the scores cannot be put on either one, and part 4 refuses to decide.
2. **The scores on the shared cases.** A case counts only if it is in both scorecards **with the same case hash**: an answer to an old question is not compared with an answer to an edited one. A run on the dev part shares 25 cases with the baseline, and both are scored on those 25.
3. **The cases that flipped**, check by check: which passed before and fail now (worse), and which failed and pass now (better). An overall score can stay the same while three cases get worse and three get better; the list shows it.

For "neither", shortened:

```
what changed in the version:
  prompt: grounded, hash f3cd7f5cd807  ->  neither.txt, hash 2444aa700e85

compared on 50 shared cases (baseline 50)
score                                 baseline             candidate    change
behaviour                         38/50 (0.76)          40/50 (0.80)    +0.040
behaviour.unanswerable              4/8 (0.50)            1/8 (0.12)    -0.375
correctness                       29/50 (0.58)          32/50 (0.64)    +0.060
invented                                1: g37                     0        -1
...
cases that changed (worse | better):
  behaviour     worse: g18 g19 g20                    better: g15 g37 g41 g49 g50
  correctness   worse: g07 g09 g20                    better: g04 g14 g15 g21 g37 g50
  invented      worse: -                              better: g37

answers that changed: 50 of 50
```

Every answer changed, correctness went up by three, and three unanswerable questions lost their decline. `compare ... --answers` prints the changed answers side by side, so a person can read the flips before deciding anything.

### 4. The gate: thresholds written down

A **release gate** (or quality gate) is a check that every change must pass before it ships, with rules written in advance, so that the decision does not depend on who looks or how much they want the change. Kenji's platform has one for models; this is the assistant's. A gate needs a **threshold** for each rule: how far a score may fall before the gate says no. Ours are in [`evals/gate.toml`](../../evals/gate.toml), a small file in **TOML** (a plain text format for settings, made of `name = value` lines; `[[rule]]` starts one more entry of a list):

```toml
[[rule]]
score = "correctness"
max_drop = 0.04
why = "the grader's correctness passes fell by more than 2 cases in 50 ..."
```

Four kinds of limit:

| Limit | For | Means | Our rules |
|---|---|---|---|
| `max_drop` | a share (k of n) or a mean | the candidate may fall at most this far below the baseline | correctness 0.04, behaviour 0.04, behaviour on unanswerable cases **0**, on answerable 0.06, rough check 0.06, search recall@10 and MRR 0.03, context recall 0.03 |
| `max_rise` | a cost (a median) | it may grow at most this share of the baseline | prompt tokens per answer 0.5 (50%) |
| `max_total` | a count of cases | at most this many cases | leaks 3, invented labels 1, unparsed grades 0 |
| `max_new` | a count of cases | at most this many cases that were fine in the baseline | leaks 0, invented labels 0 |

A rule with `warn = true` is printed and never blocks: the median seconds per answer (the server is shared, so times move with its load), and **faithfulness**, for the reason 'Can we trust the grader?' measured: this grader failed only 3 of the 10 unfaithful answers (TPR 0.30; the **true positive rate** is the share of the really bad answers that the grader fails). A gate that blocked on it would mostly measure the grader's blind spots; every scorecard and every gate report says so next to the number.

**Reading a drop out loud.** For a share, read the rule as "the baseline's share minus the candidate's share must be at most the limit":

> drop = baseline share − candidate share ≤ max_drop

With the baseline at 29/50 = 0.58: a candidate at 27/50 = 0.54 has a drop of 0.58 − 0.54 = 0.04, exactly the limit: it passes (the code allows a tiny tolerance, because a computer stores 0.04 as 0.0400000000000000008...). A candidate at 26/50 = 0.52 has a drop of 0.06: it fails. 0.04 is 4 points: 2 cases of 50, or 1 case of 25 on the dev part.

**Why these numbers.** They are plain thresholds, chosen for what one case means and what a mistake costs:

- **Two cases of slack on the grader's scores.** A prompt change moves cases in both directions (the strict rule alone changed 37 of 50 answers in 'Hallucinations: measure and reduce'), and the grader errs both ways (its TNR, the **true negative rate**, the share of good answers it passes, is 0.93: it fails a good answer now and then). Whether a drop of two cases in fifty is real or luck is a question with a proper answer, in 'Is the difference real?'; until then the slack is a judgement, written down.
- **Zero on unanswerable cases.** Declining a question the handbook does not answer is the promise of the grounded prompt; one more invented answer is one more customer told a rule that does not exist. One case of 8 is 12.5 points: a slack of one case would let one more invented answer through.
- **Per kind, not only overall.** "neither" had more right answers than the product (32 against 29 by the grader): a gate on correctness alone would let it in. The rule on unanswerable cases stops it (part 5). One overall score always has a way to be won by doing worse at something else: report and gate the slices that matter.
- **Counts that must not grow.** A leak is not a share to average: three are three, and the target is zero ('Answer scores'). `max_new = 0` turns away any change that makes a case leak that did not leak before, even if another case stops leaking at the same time. `max_total = 3` is today's number (`g23`, `g47`, `g48`): a **ratchet**, a limit that only moves one way. When 'Search that respects permissions' removes the leaks, the limit goes to 0 and stays there; loosening a rule needs a written reason.
- **Cost is a product decision.** A change that makes every answer read 50% more tokens is not "worse", but it is not the gate's decision either: the gate stops it, and a person decides.

**A score one run did not measure** is not a failure: a quick run (part 6) grades no faithfulness, so that rule prints `skipped`.

**Three answers, not two.** The gate ends with an **exit status**, the number a program gives back when it ends, which scripts and git read: **0** accepted, **1** turned away (it prints every rule that failed and its `why`), **2** cannot decide. "Cannot decide" is its own answer on purpose: when a scorecard or the rules file cannot be read, when the two scorecards share no case, or when the grader is not the same (another model, or another text of a rubric both used), a change in the marks could come from the grader, and a gate that guessed would blame or praise the wrong thing. Then grade the baseline again with the new grader, and compare.

**A false alarm we fixed on the way.** 'Hallucinations: measure and reduce' found a bug in the leak check of 'Answer scores': it looked for "500" (the managers-only refund limit of `g23`) as a whole number, but treated "1,500" as "1," followed by "500", so the public answer "A refund of more than R$ 1,500 is checked by a team lead" counted as a leak. In a gate with `max_new = 0`, that false alarm would turn away the change that fixes the leaks. The fix, in `contains()` of [`src/orbit/retrieval/simple_rag.py`](../../src/orbit/retrieval/simple_rag.py), adds one more condition: no digit with a separator ("1," or "5.") right before or after the number. Run against every saved answer of the course (700 answers to the golden set and 2,166 of the earlier pages), it changed exactly two verdicts, the false leaks of `g23` in the lab's "readable" variants, and nothing else: the product's leaks are still `g23`, `g47` and `g48`. A gate is only as good as its checks: a check that cries wolf gets switched off.

### 5. The gate at work

We ran the baseline, then three changes, each with one command, and gated each against the baseline. The changes are prompts read from a file with `--system`: the harness puts the file's text in place of the product's system message on its way to the model, and everything else is the product's code. (The files were written from the lab of 'Hallucinations: measure and reduce'; practice step 3 shows how.)

| Change | What changed in the version | Answers asked | Grades asked | Wall time | The gate |
|---|---|---|---|---|---|
| **no-idk**: rule 3 ("I do not know.") removed | prompt hash `a8edeef77a62` | 50 | 66 of 100 | 445 s | **turned away** by 2 rules (exit 1) |
| **neither**: rules 1 and 3 removed | prompt hash `2444aa700e85` | 50 | 96 of 100 | 626 s | **turned away** by 1 rule (exit 1) |
| **example label**: rule 2's example `[returns-and-refunds § What a return costs]` replaced by `[page-name § Section name]` | prompt hash `0ad232a29ff6` | 50 | 30 of 100 | 292 s | **accepted** (exit 0) |
| **a code change no request sees** (a tidier report in `harness.py`), run with `scripts/eval_gate.sh` | `src` hash | 0 | 0 | 20 s | **accepted** (exit 0) |

**no-idk.** `gate baseline no-idk` printed (shortened; every rule gets one line):

```
what changed: prompt: grounded, hash f3cd7f5cd807  ->  no-idk.txt, hash a8edeef77a62
gate on 50 shared cases
  pass     correctness              29/50 (0.58)  ->  28/50 (0.56)
  pass     behaviour                38/50 (0.76)  ->  40/50 (0.80)
  FAIL     behaviour.unanswerable   4/8 (0.50)  ->  1/8 (0.12): fell by 0.375, allowed 0
  pass     behaviour.answerable     31/34 (0.91)  ->  34/34 (1.00)
  ...
  FAIL     invented                 1: g37  ->  3: g12 g15 g37: 3 cases, allowed 1; new since the baseline: g12 g15
  ...
GATE: TURNED AWAY by 2 rule(s):
  - behaviour.unanswerable: ... why: one more invented answer to a question the handbook does not answer ...
  - invented: ... why: an answer cited a label that was not in its prompt; today g37 does
```

Look at what the overall numbers said: behaviour *rose* from 38 to 40 of 50 (every answerable case answered, every not-handbook case said more than "I do not know."), and correctness lost one pass, well inside its slack. A gate on those two would have let it in. The rule per kind caught the price: unanswerable questions answered with look-alike rules (`g44` the shop's phone number for rides, `g45` the shop's 30 days for reviewing a ride, `g46` the limit for paying with gift cards as a limit for buying them, `g20` the rule for late food for a missing item). One honest detail: "1 of 8" is the decline detector's count, and without rule 3 the model declines in its own words, some of which the detector does not know (`g18`: "Orbit does not mention offering a specific discount for students in the provided handbook pieces"); 'Hallucinations: measure and reduce', with more decline phrases, counted 3 of 8. A drop either way, but a reminder that the gate is only as good as its checks. The second rule needs no detector: two answers cited labels that were not in their prompt. The answers were the same, word for word, as the lab's answers for this variant: the swap of the system message in the harness and the lab's own code send the same requests.

**neither.** The prompt with the most right answers by the grader, and the one the gate is for:

| Score | Baseline | neither |
|---|---|---|
| correctness | 29/50 | **32/50** |
| behaviour (all) | 38/50 | **40/50** |
| rough check | 25/34 | **27/34** |
| invented labels | 1 (`g37`) | **0** |
| behaviour on unanswerable cases | 4/8 | **1/8**: FAIL |
| faithfulness (warning only) | 46/50 | 44/50 |

Better on four rules, and turned away by one: it answers questions the handbook does not answer, and 'Hallucinations: measure and reduce' found answers from the model's own knowledge in it too (the legal age for alcohol, a tip button in the app). That is the lesson of that page, made automatic: a score of right answers alone would have chosen the prompt with no rules.

**The example label.** 20 of the 50 answers changed, mostly in wording ("The highest amount an Orbit gift card can be bought for is R$ 1,000" instead of "R$ 1,000"). Correctness stayed at 29 of 50, with two cases worse (`g17`, `g39`) and two better (`g21`, `g37`); declines on unanswerable cases rose to 5 of 8; `g37` still invented a label, now `[shipping-regions § Levels]` instead of one ending in "What a return costs". Accepted. **Accepted does not mean better**: it means "not worse by our written rules". `g17` now begins "You can cancel the order as the Pix QR code is valid for 30 minutes", which a reader would not let pass; with 2 cases each way, whether the change is a gain is a question for 'Is the difference real?' and for a person reading the flipped cases.

**A change no request sees.** After the runs above, the report's wording in `harness.py` changed. `scripts/eval_gate.sh` ran the full exam: the code's hash changed, every request was the same, so all 150 replies came from the cache, and the gate accepted in 20 seconds. This is the common case, and it must be cheap.

**The quick mode can be stricter.** The same no-idk prompt in quick mode (the 25 dev cases) was turned away by **three** rules: correctness fell from 14 to 11 of 25 there: all five of its lost passes (`g07`, `g12`, `g17`, `g20`, `g22`) are dev cases, and only two of its four gains (`g14`, `g21`). A drop of 0.12, against a limit of 0.04, which on 25 cases is one case. Half the cases means each case weighs twice as much: the quick gate is a fast warning, and the full exam decides.

### 6. Cheap enough to run often: reuse and a quick mode

The first run of the baseline took **9 minutes 21 seconds** (561 s): 15 s to load the models, 122 s for the 50 answers, 419 s for the 100 grades. The grader is three quarters of the cost: a faithfulness grade writes a list of claims, and reads every chunk again. Nobody runs a nine-minute check before every small change; a gate that is skipped protects nothing. Two things make it cheap.

**Reuse what nothing changed.** Every call to the model goes through a **cache** (a store of replies already received, looked up by a key). The key of a call is a hash of exactly what the model receives: the model's name, the messages (the system prompt, the chunks, the question), the temperature and the longest answer allowed. Read it as "same request in, same reply out": at temperature 0 the model gives the same reply to the same request (on this server, as every page of this phase measured), so a request seen before needs no model time. The search still runs every time (seconds), and builds the request from today's chunks: if a handbook page changes, the chunks in a prompt change, the key changes, and that case is asked again. The same holds for the grader: its request holds the answer, so an answer that did not change keeps its grade, and only new answers are graded again. One cache covers every reason to ask again, case by case, with no list of "what affects an answer" to keep up to date.

| Run | Cases and rubrics | Model calls asked | Wall time |
|---|---|---|---|
| baseline, first run | 50, both | 150 | 561 s (9 min 21 s) |
| baseline again, nothing changed | 50, both | 0 (150 reused) | 19 s |
| quick, first run (`--fresh`) | 25 dev, correctness | 50 | 175 s (2 min 55 s) |
| quick again, nothing changed | 25 dev, correctness | 0 | 16 s |
| a prompt change (no-idk), first run | 50, both | 116 (50 answers, 66 grades) | 445 s |
| a prompt change (example label), first run | 50, both | 80 (50 answers, 30 grades) | 292 s |
| a code change that no request sees | 50, both | 0 | 20 s |
| no-idk again, quick, after its full run | 25 dev, correctness | 0 | 17 s |

(Each time comes from one run: the wall time the harness writes into the scorecard, or `time` around the command; on GPU 1 with the server at port 8066. The server is shared, so take them as sizes, not to the second.)

**The quick mode.** `--quick` runs only the dev part and only the correctness rubric: half the cases, and none of the slowest grades, the faithfulness ones, which never block a change anyway. A first quick run took 2 minutes 55 seconds instead of 9 minutes 21. It is compared with the full baseline on the 25 cases they share. What it gives up: the test part (half the evidence, and the cases nobody tuned on) and the faithfulness numbers. So the quick mode is for "before every push", and the full exam is for "before the change becomes the new baseline".

**The cache has limits.** It is a file in `data/evals/` that git does not keep: deleting it only costs time. It assumes that the same request gives the same reply, so it hides the variation between runs; `--fresh` asks again, and 'Is the difference real?' runs each case several times on purpose. And it trusts the model's name: after changing the weights behind the same name, run with `--fresh`.

**Other ways to cut the cost** of an exam, and what each gives up: a smaller grader (Qwen3-1.7B was not faster on our server, and passed 19 of the 23 answers a person failed: 'A model as the grader'); grading only a sample of the answers (cheaper, noisier); fewer cases (one case becomes a bigger share, see 'Is the difference real?'); sending several requests at once (our server answers one at a time, so it would not help here); and paying for a hosted model, which costs money per token instead of time. The tokens of one full first run: 55,423 in and 1,967 out for the answers, 90,157 in and 6,930 out for the grades.

### 7. Continuous integration, and why on our own server

**Continuous integration (CI)** is the habit, and the machinery, of checking every change automatically as soon as someone offers it: a server takes the new version of the code, builds it, runs the tests, and reports green or red before the change is merged into the main line. "Continuous" because it happens on every change, not once before a release; "integration" because each change is joined to everyone else's work early, while it is small. GitHub Actions, GitLab CI and Jenkins are such services. A **hosted** CI service runs the checks on its own machines, which start fresh for every run and are thrown away after it.

Our unit tests (`uv run pytest`) would run there without trouble: they need no model and no graphics card. The exam is different:

- **It needs a graphics card.** The standard machines of a hosted service have none. GitHub offers machines with a graphics card only as paid "larger runners", on its Team and Enterprise Cloud plans.
- **It needs the model.** Qwen3-8B is 16 GB of weights on disk; our server loads it in about 17 seconds (15.3 GiB on the card), and a fresh machine would first have to download it, on every run.
- **It needs our data.** The handbook, and later Orbit's real documents, would leave our server on every run.
- **We already own the machine.** Our server has eight V100 cards and the exam needs one; a hosted card costs money by the minute.

So the gate runs **on our own server**, as a script: [`scripts/eval_gate.sh`](../../scripts/eval_gate.sh). It checks that the model server answers, runs the exam on the code as it is now (candidate scorecard in `data/evals/`, which git does not keep), runs the gate against the baseline, and gives back the gate's exit status. The next step, when the team works through pull requests, is a **self-hosted runner**: the hosted service sends its jobs to a program on our own server, which runs them on our cards. GitHub describes it as "a system that you deploy and manage to execute jobs from GitHub Actions on your own infrastructure". This course adds no CI configuration files yet.

**Making git run it: a hook.** A **git hook** is a script that git runs by itself at a moment of its work. Two matter here:

- **pre-commit** runs before every `git commit`. Too early and too often for a check of minutes.
- **pre-push** runs before every `git push`, "and can be used to prevent a push from taking place": if the script ends with a status other than 0, "git push will abort without pushing anything" (git's documentation). That is the right moment: work is committed, and nothing has left your computer yet.

To install it (we did **not** install it in this repository; you decide):

```bash
# a pre-push hook that runs the quick gate; git runs .git/hooks/pre-push before every push
cat > .git/hooks/pre-push <<'EOF'
#!/bin/sh
# the gate decides: status 0 lets the push go on, anything else stops it
exec scripts/eval_gate.sh --quick
EOF
chmod +x .git/hooks/pre-push   # git runs only hooks that are marked executable
```

Three facts to know about hooks. They live in `.git/hooks/`, which is **not copied when a repository is cloned**, so every person installs them (or the team points git at a folder in the repository with `git config core.hooksPath`). They can be skipped: `git push --no-verify` bypasses the pre-push hook, so a hook is a seat belt, not a lock; the lock is a CI check on the shared server that nobody can skip. And the model server must be running, or the script stops with status 2 and the push with it.

### 8. Testing code whose output changes

A language model is **non-deterministic** in general: the same request can give different text, because tokens are sampled, and even at temperature 0 a change of server software or graphics card can move a token. How do you test code around it? Five habits, all in this phase:

1. **Test your code with fakes, not the model.** [`tests/test_evals_harness.py`](../../tests/test_evals_harness.py) has 25 tests that run in under a second: a fake model server answers with fixed text, a fake pipeline asks it through the cache, a fake search returns made-up chunks, and scorecards are written by hand. They check the fingerprints, the reuse, one whole run, every kind of rule and the exit statuses. The code is deterministic even when the model is not.
2. **Pin what you can:** temperature 0, a fixed model, versioned prompts and rubrics, and the version in every scorecard. Then check that runs repeat (our answers did, run after run), instead of assuming it.
3. **Check properties, not exact text.** The checks of 'Answer scores' ask whether the answer contains the number, cites a label that was given, declines when it must, and leaks nothing; any wording that does those things passes.
4. **Allow slack where the noise is.** The gate allows 2 cases of 50 on the grader's scores and 0 on leaks: slack where the measurement is noisy, none where one case is a failure.
5. **Measure the noise when it matters:** run each case several times and put a range around the score ('Is the difference real?', with pass@k, the chance that at least one of k tries passes).

### 9. Tools that do this for you

Several products do what our harness does, with more polish. From their own documentation:

- **LangSmith** (by the makers of LangChain): records a **trace** (the record of every step of one request: the search, the prompt, the answer) of an application, builds datasets from traces, and runs evaluations on them, also on live traffic.
- **Langfuse**: "an open-source AI engineering platform" (MIT license outside its enterprise folders) with traces, prompt management, datasets, experiments and model graders; it can run on your own server.
- **Braintrust**: traces, evaluations built from datasets with **scorers**, and experiments compared side by side.
- **Ragas**: a Python library of evaluation scores for RAG (faithfulness, context precision and recall, and more) and experiments; 'Answer scores' read what each of its scores computes.
- **promptfoo**: "an open-source CLI and library for evaluating and red-teaming LLM apps", with test cases in a file and assertions, made to run in CI.

In their words, our harness is: a dataset (the golden set), a task (the pipeline), scorers (code checks and the grader), an experiment (one run), a comparison of two experiments, and a CI check (the gate). Building it once by hand is how you learn what to ask of a tool: does it record the version of everything, compare on the same cases, show which cases flipped, keep counts apart from averages, and stop a change by itself? Buying is sensible when a team needs the dashboards, the traces of production and the sharing; the golden set, the rubrics and the thresholds stay yours either way.

### Key terms

| Term | Meaning |
|---|---|
| **Eval harness** | A program that runs a whole exam the same way every time and writes the result down |
| **Scorecard** | The file one run of the harness writes: the version, one row per case, the scores and the cost |
| **Version (of a scorecard)** | Everything that produced it: code commit and hash, prompt hash, setting, model, rubric versions, index, golden set |
| **Hash** | A short fingerprint of a text: the same text always gives the same hash, a change of one letter a different one |
| **Dirty** | Said of a run whose code had changes not yet committed to git, so the commit alone does not name the code |
| **Regression** | Something that worked and stops working after a change |
| **Regression test** | A check that runs again after every change, so that a regression is caught before users meet it |
| **Baseline** | The scorecard of the product as it is now, which a change is compared with |
| **Candidate** | The scorecard of a change that wants to go in |
| **Release gate** | A check with rules written in advance that every change must pass before it ships; also called a quality gate |
| **Threshold** | How far a score may fall, or a cost rise, before the gate says no |
| **Ratchet** | A limit that only moves one way: tightened when the product improves, never loosened without a reason |
| **Exit status** | The number a program gives back when it ends; 0 means success, and scripts and git hooks read it |
| **Eval cost** | The time, tokens and money one run of the exam takes |
| **Cache (of model replies)** | Replies already received, kept by a key made from the exact request, so the same request needs no model time |
| **Continuous integration (CI)** | Checking every change automatically as soon as it is offered, on a server, before it is merged |
| **Self-hosted runner** | A program on your own machine that runs the jobs of a CI service, on your hardware |
| **Git hook** | A script that git runs by itself at a moment of its work, such as before a push (pre-push) |
| **Non-deterministic** | Giving possibly different outputs for the same input |

### Common mistakes

- Running the exam's pieces by hand, with different settings each time. One command, the same order, the same cases, every time.
- Keeping a score without its version. "29/50" with no prompt hash, grader version and case list cannot be compared with anything.
- Comparing two scorecards in which two things changed, such as the prompt and the grader. Grade the baseline again with the new grader first; our gate refuses to decide.
- Comparing on different cases: a quick run's 25 against the baseline's 50, or an answer to an edited question against an answer to the old one. Compare on the shared, unchanged cases.
- Gating on one overall score. "neither" had more right answers by the grader and declined 1 of 8 unanswerable questions; a rule per kind stopped it.
- Averaging leaks into a share. Leaks and invented labels are counts that must not grow, case by case (`max_new = 0`).
- Blocking on a grader you have measured to be weak. Our faithfulness grader caught 3 of 10 unfaithful answers: report it, read a sample, do not let it decide.
- A gate that cries wolf. The false leak in "R$ 1,500" would have blocked the fix for leaks; a check with false alarms gets switched off.
- Loosening a threshold to let a change in. Change the change, or write down why the rule was wrong.
- A gate so slow that nobody runs it. Reuse what did not change, and keep a quick mode for every push.
- Believing a hook protects the main line. Anyone can skip it with `--no-verify`, and it is not copied by a clone; the shared check belongs on the server.
- Reading a drop of one or two cases as proof. The thresholds are plain numbers; 'Is the difference real?' says when a difference is real.

### Read more

- Hamel Husain and Shreya Shankar, [*AI Evals: Everything You Need to Know*](https://hamel.dev/blog/posts/evals-faq/) (updated 2026): how evals fit into the development loop, from error analysis to automated checks.
- Git's documentation, [*githooks*](https://git-scm.com/docs/githooks): every hook, when it runs, what it receives; and [*Customizing Git: Git Hooks*](https://git-scm.com/book/en/v2/Customizing-Git-Git-Hooks) in the Pro Git book, which says client-side hooks are not copied by a clone.
- GitHub's documentation, [*Self-hosted runners*](https://docs.github.com/en/actions/concepts/runners/self-hosted-runners) and [*Larger runners*](https://docs.github.com/en/actions/concepts/runners/larger-runners): running CI jobs on your own machine, and the hosted machines with graphics cards.
- The documentation of [promptfoo](https://www.promptfoo.dev/docs/intro/), [Langfuse](https://langfuse.com/docs) and [Ragas](https://docs.ragas.io/en/stable/): three tools that do parts of this page.
- Martin Fowler, [*Continuous Integration*](https://martinfowler.com/articles/continuousIntegration.html) (2024 revision): the classic description of the practice.
- The paper of this phase: Lianmin Zheng and others, [*Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena*](https://arxiv.org/abs/2306.05685) (2023): why a grader's marks need checking before they decide anything.

## Practice

You need **two terminals** (text windows where you type commands): one for the model server, which keeps running, and one for the harness. In both, go to the project folder: `cd ~/orbit`. Our baseline scorecard is saved in `evals/reports/`, so step 1 works before you start anything.

### 1. Read the baseline (1 min)

`show` prints the summary of a scorecard; it needs no model:

```bash
uv run python -m orbit.evals.harness show baseline
```

Find the version table (the prompt's hash, the rubrics, the golden set's hash) and the scores. Open [`evals/reports/scorecard-baseline.json`](../../evals/reports/scorecard-baseline.json) and look at one row: the case, its hash, the search cells, the answer, each check, each mark, and its cost.

### 2. Run the quick exam on the product (1 min to start, 3 min to run)

In the first terminal, start the model server on GPU 0 (the first graphics card) and wait for `Application startup complete.`:

```bash
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
```

(**uvicorn** is the program that runs the server at door number 8000, the **port**.) In the second terminal, run the quick exam (the dev part, correctness only) on the product as it is, and gate it against our baseline:

```bash
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.evals.harness run --name mine-quick --quick
uv run python -m orbit.evals.harness gate baseline mine-quick
echo "exit status: $?"
```

(`$?` holds the exit status of the last command.) Your first run asks the model every time: about three minutes (ours ran on GPU 1 with the server at port 8066, which is why our commands had `--server http://127.0.0.1:8066` before the command name). The gate should accept, with every score the same as ours: if the answers differ, `compare baseline mine-quick --answers` shows where, and that is worth knowing too. While it runs, read [`evals/gate.toml`](../../evals/gate.toml): every rule, and its `why`.

### 3. Try a worse prompt and watch the gate (3 min, mostly waiting)

Write the prompt without rule 3 into a file, from the lab of 'Hallucinations: measure and reduce' (`system_prompt()` builds the prompt from its rules), and run the quick exam with it:

```bash
mkdir -p data/evals
uv run python -c "import sys; sys.path.insert(0, 'labs/065-hallucinations-measure-and-reduce'); from hallucinations import system_prompt; print(system_prompt(strict=True, idk=False))" > data/evals/no-idk.txt
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.evals.harness run --name no-idk-quick --quick --system data/evals/no-idk.txt
uv run python -m orbit.evals.harness gate baseline no-idk-quick
echo "exit status: $?"
```

Which rule failed, and which cases does it name? Then `compare baseline no-idk-quick --answers` and read one answer that changed. Would you have let this prompt in by reading three answers?

### 4. Run it again, and see the cache (1 min)

Run the same quick exam a second time:

```bash
time CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.evals.harness run --name no-idk-quick --quick --system data/evals/no-idk.txt
```

(`time` prints how long a command took.) The cost line should say "0 asked, 25 reused" for the answers and for the grades. Now open `data/evals/no-idk.txt`, change one word of the prompt, and run it once more: which calls are asked again?

### 5. The gate script, and the hook (2 min)

Read [`scripts/eval_gate.sh`](../../scripts/eval_gate.sh) from top to bottom, then run it in quick mode:

```bash
ORBIT_EVAL_GPU=0 scripts/eval_gate.sh --quick
echo "exit status: $?"
```

To let git run it before every push, install the hook of theory part 7 (only if you want it; it stops every push while the model server is down, and `git push --no-verify` skips it).

### 6. Run the tests (1 min)

```bash
uv run pytest -q tests/test_evals_harness.py
```

The 25 tests need no model and no graphics card. Find the test that checks that a drop of exactly the limit passes, and the one that checks that a second run asks the model nothing.

### What you built

- **The eval harness**, [`src/orbit/evals/harness.py`](../../src/orbit/evals/harness.py): one command (`run`) for the whole exam (search scores, answers, code scores, the grader), with the version of everything that produced it, a cache that reuses every reply whose request did not change, and a quick mode; `compare` and `show`.
- **The gate**: rules in [`evals/gate.toml`](../../evals/gate.toml), `gate` with exit status 0, 1 or 2, and [`scripts/eval_gate.sh`](../../scripts/eval_gate.sh) for our server and a git hook.
- **The baseline**, [`evals/reports/scorecard-baseline.json`](../../evals/reports/scorecard-baseline.json) and its summary, and the scorecards of the three changes of part 5.
- **A fixed check**: `contains()` no longer finds "500" in "1,500", with tests.
- **Tests**, [`tests/test_evals_harness.py`](../../tests/test_evals_harness.py).

## Quiz after

Ten questions about what you did and saw. A few words used in them: the **harness** is the program that runs the whole exam in one command; a **scorecard** is the file one run writes; the **baseline** is the scorecard of the product as it is now; a **candidate** is the scorecard of a change; the **gate** accepts or turns away a candidate by the rules of `evals/gate.toml`. Answer all 10, then check them in [Answers: quiz after](#answers-quiz-after).

**1.** What does the **version** of a scorecard record, and why does the harness write it?

- A. Only the date, so that scorecards can be sorted
- B. Everything that produced the scores: the git commit (and "dirty" with a hash of the code), the hash of the system prompt, the setting, the model, the rubrics with their versions, the index of the handbook, a hash of the golden set and of every case, and the time and cost; so that when a score moves, the files say what changed
- C. The names of the people who ran it
- D. The answers of the model, because they are the version

**Your answer:**

**2.** A quick run (the 25 cases of the dev part, correctness only) is gated against the full baseline (50 cases, both rubrics). How does the gate compare them?

- A. It cannot: the two must have the same number of cases
- B. It compares the quick run's 25 with all 50 of the baseline, so the scores look worse
- C. It takes the cases both scorecards share with the same case hash (the 25 dev cases), computes every score of both again from their rows on those 25, and skips the faithfulness rule, which the quick run did not measure
- D. It doubles the quick run's counts

**Your answer:**

**3.** The baseline has correctness 29 of 50 (0.58), and the rule is `max_drop = 0.04`. A candidate has 27 of 50. What does the gate say, and why?

- A. It passes: 0.58 − 0.54 = 0.04, exactly the limit (the code allows a tiny tolerance for how a computer stores 0.04); 26 of 50 would be a drop of 0.06 and fail
- B. It fails: any drop fails
- C. It fails: 27 is below 29
- D. It passes, because correctness is only a warning

**Your answer:**

**4.** Why does the faithfulness rule only warn, while the correctness rule blocks?

- A. Faithfulness is not important for a support assistant
- B. 'Can we trust the grader?' measured the faithfulness grader failing only 3 of 10 unfaithful answers (TPR 0.30), while the correctness grader catches about 4 in 5 (TPR 0.83) and rarely fails a good one: a gate that blocked on faithfulness would mostly measure the grader's blind spots
- C. Faithfulness takes too long to compute
- D. The faithfulness grader never fails anything

**Your answer:**

**5.** The prompt without rule 3 ("no-idk") had more answers with the right behaviour than the product (40 of 50 against 38) and lost only one correctness pass (28 against 29). Why did the gate turn it away?

- A. Because 33 of its 50 answers changed
- B. Because its answers took longer
- C. Because its correctness fell by more than 0.04
- D. Two rules failed: declines on the unanswerable cases fell from 4 of 8 to 1 of 8 (the limit is 0), and invented labels went from `g37` alone to `g12`, `g15` and `g37` (no new case allowed)

**Your answer:**

**6.** What is the key of a call in the harness's cache, and what happens after one handbook page changes?

- A. A hash of exactly what the model receives (model name, messages with the chunks and the question, temperature, longest answer); the search runs every time, so the cases whose chunks come from that page send a different request and are asked again, and the others are reused
- B. The case's id; nothing is asked again until the cache is deleted
- C. The date of the run; everything is asked again every day
- D. The answer's text; the cache cannot see a changed page

**Your answer:**

**7.** When does `gate` end with exit status 2 instead of 0 or 1?

- A. When exactly two rules fail
- B. When a warning rule fails
- C. When the two scorecards cannot be compared: they share no case, or the grader differs (another model, or another text of a rubric both used), or a file or the rules cannot be read
- D. Never: 2 is not an exit status

**Your answer:**

**8.** Why does the exam run on our own server rather than on the machines of a hosted CI service?

- A. Hosted CI services cannot run Python
- B. It needs a graphics card (standard hosted machines have none; GitHub's machines with one are paid larger runners on its Team and Enterprise Cloud plans), the 16 GB model loaded into a server, and our data, while our eight V100 cards are already ours
- C. Because the unit tests need the model
- D. Because git hooks only work on servers

**Your answer:**

**9.** Which statement about the pre-push hook of this page is right?

- A. The harness installs it in the repository by itself
- B. It runs before every commit
- C. It is copied to everyone who clones the repository, so it protects the main line
- D. Git runs `.git/hooks/pre-push` before a push and stops the push when it ends with a status other than 0; it is not copied by a clone, and `git push --no-verify` skips it, so the shared check belongs on a server

**Your answer:**

**10.** The leak check found "500" (the managers' refund limit) inside "R$ 1,500" (the public rule). Why did this page fix it before trusting the gate?

- A. Because "1,500" is a wrong number
- B. Because the fix changed the product's leaks from 3 to 0
- C. Because the grader asked for it
- D. A false alarm in a rule with `max_new = 0` would turn away the very change that removes the leaks; a gate that cries wolf gets switched off. The fix (no digit with a separator right before or after) changed only the two false leaks of `g23` in the lab's readable variants, on every saved answer of the course

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Eval:** an evaluation, a measured test of an AI system on a fixed set of cases.
- **Baseline:** the result of the current version, which a change is compared with.
- **Gate:** a check with written rules that a change must pass before it ships.

### AI engineering

**1. How do you know that a prompt change made things better and not worse?**

*Think of a fixed set of cases, the baseline, the same cases and the same grader, scores per slice, the cases that flipped, counts that must not grow, cost, and whether the difference is real.*

**2. How would you build a regression suite for prompts that runs in CI?**

*Think of what is in a case, what checks code can do and what needs a grader, versions, the cost of every run, and where the model runs.*

**3. How do you use evals as a release gate?**

*Think of written thresholds, rules per slice and counts, warnings against blocks, the exit status, the decision when the scorecards cannot be compared, and who may change the rules.*

**4. Your eval suite takes ten minutes and costs money on every run. How do you manage the cost?**

*Think of where the time goes, reuse, a quick mode, sampling, cheaper graders and what each gives up.*

**5. Write a small eval harness with an LLM judge. What does it need?**

*Think of the loop over cases, the judge call and its form, versions, the scorecard, comparison and tests with fakes.*

**6. How do you test code that calls a non-deterministic language model?**

*Think of fakes, pinning, properties instead of exact text, slack, and repeated runs.*

### Machine learning engineering

**7. Which evaluation tools do you know (LangSmith, Langfuse, Braintrust, Ragas), and when would you build your own?**

*Think of what each does (traces, datasets, scorers, experiments, CI), and what stays yours whatever the tool.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 179 | How do you build a regression suite for prompts that runs in CI? | [Interview question 2](#answers-interview-questions), [Theory, parts 3 and 7](#3-regression-tests-and-the-baseline) |
| AI 180 | How do you use evals as a release gate? | [Interview question 3](#answers-interview-questions), [Theory, parts 4 and 5](#4-the-gate-thresholds-written-down) |
| AI 196 | How do you manage the cost of evals? | [Interview question 4](#answers-interview-questions), [Theory, part 6](#6-cheap-enough-to-run-often-reuse-and-a-quick-mode) |
| AI 201 | Code a small eval harness with an LLM judge | [Interview question 5](#answers-interview-questions), [Theory, part 1](#1-from-five-commands-to-one-the-eval-harness), `src/orbit/evals/harness.py` |
| AI 206 | How do you know that a prompt change helped? | [Interview question 1](#answers-interview-questions), [Theory, parts 3 to 5](#5-the-gate-at-work) |
| AI 214 | Which eval tools do you know: LangSmith, Langfuse, Braintrust, Ragas? | [Interview question 7](#answers-interview-questions), [Theory, part 9](#9-tools-that-do-this-for-you) |
| AI 434 | How do you test code around a non-deterministic LLM? | [Interview question 6](#answers-interview-questions), [Theory, part 8](#8-testing-code-whose-output-changes) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 066 | [The eval harness and the gate](phase-06-evals/066-the-eval-harness-and-the-gate.md) | Build | 7/10 | 9/10 | 2027-03-08 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from steps 2 to 4 of the practice (put the next free number in the first column):

```
| N | 066 · The eval harness and the gate | The whole exam in one command (search scores, answers, code checks, the Qwen3-8B grader) on the 50 cases of 'Build a golden set', with a cache keyed by the exact request, and a gate with the rules of evals/gate.toml; 1 run each | baseline: correctness 29/50, behaviour 38/50 (unanswerable 4/8), leaks 3, invented labels 1; full first run 561 s, 19 s with nothing changed; quick (dev, correctness) 175 s first, 16 s again | no-idk prompt: turned away (unanswerable 4/8 to 1/8; new invented labels g12, g15); neither: turned away (unanswerable 1/8, although correctness 32/50); example label: accepted (29/50); code-only change: accepted in 20 s with 0 model calls | `harness run --name NAME [--system FILE] [--quick]`, then `harness gate baseline NAME`, in src/orbit/evals/harness.py (model server running) |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. The baseline and the scorecards in `evals/reports/` are saved with it; the cache and your candidates in `data/evals/` are not (git ignores `data/`):

```bash
git status
git add -A
git commit -m "Iteration 066: the eval harness and the gate"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'Hallucinations: measure and reduce'. Against the product, "neither" gained six correctness passes and lost three; two of the gains were answers from the model's own knowledge, and the grader passed an invented tip button too. Only the hallucination count, the abstentions and the reading showed the price. This page turns that lesson into a rule: the gate watches the unanswerable cases on their own.
*Why not the others:* B: it hallucinated the most by reading and declined 1 of 8 unanswerable questions. C: the grader passed answers that were right by luck or by the model's own knowledge; that is a known blind spot, not a broken grader. D: here they moved apart, which is the whole point.

**2. C.** Taught in 'Hallucinations: measure and reduce'. Rule 2 says "for example [returns-and-refunds § What a return costs]". An example teaches the form, and here also a section name, which the model glued to whatever page it cited. This page tries an example that is no real section, as a change for the gate (part 5).
*Why not the others:* A: the section is on one page only, so the labels were invented. B: the grader writes verdicts, not the assistant's answers. D: the labels were not in the prompt at all; that is what "invented" means.

**3. B.** Taught in 'Hallucinations: measure and reduce'. Temperature 0 repeats on this server, so one run describes those fifty answers. Whether a gap of one or two cases between variants is real needs a range, which 'Is the difference real?' gives. The harness relies on the same repeat to reuse answers.
*Why not the others:* A: "on every server" is too strong: a change of server software or card can move a token. C: the numbers are measured, not guessed. D: one run says what happened, not whether a small gap is luck.

**4. B.** Taught in 'Can we trust the grader?'. Code first (labels, leaks, declines), the correctness grader as a filter in the gate, and not the faithfulness grader alone. This page follows it: correctness blocks, faithfulness only warns.
*Why not the others:* A: raw agreement misleads when most answers pass: faithfulness agreed 84% and caught 3 of 10. C: the correctness grader measured well (κ 0.76). D: it is the weak one.

**5. C.** Taught in 'Answer scores'. Every failure of behaviour, every leak and every missing piece of evidence was in the hard rows, and the held-out test part was worse than dev. The gate keeps the same habit: rules per kind, not only overall.
*Why not the others:* A: each row told something the overall row hid. B: both parts are reported; dev is the part you tune on. D: the rows are groups of the same answers; no model is needed.

**6. C.** Taught in 'Search scores'. No model writes anything; the time is mostly embedding the questions. That is why the harness can run the search on every case of every run, and only the model calls are worth caching.
*Why not the others:* A: no model server is needed for the search. B: the 2.4 s did not depend on a cache. D: the search is scored against the evidence, without answers.

**7. D.** Taught in 'Build a golden set'. A quote that is not in its section means the reference rests on nothing, so loading stops with every problem listed. The harness inherits it: no scorecard is written on a broken exam.
*Why not the others:* A: skipping would change the exam silently, and two runs would test different cases. B: a warning is easy to miss in a long run. C: the code never changes the exam; a person fixes the quote or the case.

**8. B.** Taught in 'The whole RAG pipeline'. The fingerprint is a hash of the whole handbook, written on the index card, and checked on every `ask` and `eval`: a stale index answers old rules in the same calm voice. The harness writes it into every scorecard's version, next to hashes of the prompt, the rubrics and the cases.
*Why not the others:* A: the date is a separate field (`built`). C: the number of chunks is another field. D: a hash protects nothing; it identifies.

**9. D.** Taught in 'How fast is your code?'. The median ignores a single slow call; a slow moment that lasts a whole run needs repeated runs. This page gives each time of a run once and says so: the server is shared, so they are sizes, not exact seconds.
*Why not the others:* A: the median is the middle value, not the smallest (that is the best, which `timeit` recommends). B: a mean of times exists; one disturbed run pulls it up. C: a precise clock does not remove the noise of other programs.

**10. A.** Taught in 'A client that survives errors'. The key names one operation, so a server can do it only once however many retries arrive. The harness's cache key is a cousin of it: a name made from the request itself, so that the same request is not computed twice.
*Why not the others:* B: it is a plain header, not encryption. C: the model is chosen by the server. D: it changes nothing about speed.

### Answers: quiz after

**1. B.** A score without its version cannot be compared with anything: "29/50" moved, but was it the prompt, the grader, the cases or the code? With hashes, "the same" is a comparison of short strings, and `compare` prints exactly the parts that differ (for "neither": only the prompt's hash).
*Why not the others:* A: the date is one field among many. C: who ran it does not change a score. D: the answers are the result, in the rows; the version is what produced them.

**2. C.** Every score is computed from the rows, so it can be computed again on any subset. A case counts only with the same case hash in both, so an answer to an edited question is never compared with an answer to the old one; a rule whose score is missing in one run is "skipped", not failed.
*Why not the others:* A: sharing 25 cases is enough. B: that would compare 25 cases with 50, an unfair test. D: shares are recomputed, not scaled.

**3. A.** Read the rule as "baseline share minus candidate share must be at most 0.04". 0.58 − 0.54 = 0.04 passes; 0.58 − 0.52 = 0.06 fails. 0.04 is 2 cases of 50, the slack for a grader that errs both ways and a prompt change that moves cases both ways.
*Why not the others:* B: `max_drop = 0` is the rule for unanswerable cases, not for correctness. C: the rule allows a drop up to the limit. D: correctness blocks; faithfulness warns.

**4. B.** A rule should block only on a measurement you trust. The correctness grader is a good filter; the faithfulness grader passed 7 of 10 unfaithful answers, the same slips the assistant makes. So its number is reported with the warning, and a person reads a sample.
*Why not the others:* A: faithfulness matters a lot; this grader measures it badly. C: speed is not why (the quick mode skips it for speed, a separate choice). D: it fails some (it failed 4 of the baseline's 50).

**5. D.** Overall scores hid it: the answerable and not-handbook cases improved, the unanswerable ones got answers. The decline detector counts only declines it knows, so 1 of 8 is a little too low ('Hallucinations: measure and reduce' counted 3 of 8 with more phrases), but either way unanswerable questions got look-alike rules (`g44`, `g45`, `g46`). The invented labels were a second, independent reason.
*Why not the others:* A: many changed answers are not a failure by themselves. B: the time rule is a warning, and it rose by 15%, under its 50%. C: a drop of 0.02 is within 0.04.

**6. A.** Same request in, same reply out: at temperature 0 the model repeats on this server, so a request seen before needs no model time. The key covers everything that affects an answer, case by case: a changed page changes the chunks, a changed prompt the system message, a changed answer the grader's request.
*Why not the others:* B: a case id would keep old answers after the prompt changed. C: dates have nothing to do with what the model receives. D: the answer is the output; the key must be made from the input.

**7. C.** "Cannot decide" is its own answer: when the grader changed, a change in the marks could come from the grader, and the gate would blame or praise the wrong thing. Grade the baseline again with the new grader, then compare.
*Why not the others:* A: any number of failed rules gives 1. B: warnings never change the status. D: a program may end with any small number; 0 means success.

**8. B.** The unit tests could run anywhere (they need no model), but the exam needs the card, the model and the data, and our server has all three. The next step is a self-hosted runner: the CI service sends its jobs to our server.
*Why not the others:* A: hosted CI runs Python every day. C: the unit tests use fakes. D: git hooks run on your own computer.

**9. D.** pre-push runs after `git push` is typed and before anything is sent; a non-zero status stops the push. It is a seat belt for one person: it is not cloned, and `--no-verify` skips it.
*Why not the others:* A: this page did not install it; the owner decides. B: that is pre-commit. C: hooks are not copied by a clone.

**10. D.** A gate is only as good as its checks. "1,500" contains the characters "500", but not the number 500; the fixed `contains()` refuses a match with "1," or "5." around it. Checked against 700 saved answers to the golden set and 2,166 of earlier pages, it changed only the two false leaks; the product still leaks on `g23`, `g47`, `g48`.
*Why not the others:* A: R$ 1,500 is the public rule, true. B: the product's three leaks are real and remain. C: the grader has nothing to do with the leak check.

### Answers: interview questions

#### 1. How do you know that a prompt change made things better and not worse?

- **Run the same exam on both versions:** a fixed golden set with references, the same cases, the same grader (model and rubric versions), the same settings. Only the prompt may differ; check it in the version of the two scorecards (prompt hash).
- **Compare per slice, not one number:** by kind (answerable, unanswerable, restricted, out of scope), by difficulty, by split. Ours: the prompt without "I do not know." had more right behaviour overall (40/50 against 38/50) and almost the same correctness (28 against 29), while unanswerable questions lost their declines (1 of 8 against 4 of 8 by the code check) and two new invented citations appeared.
- **Look at the cases that flipped, both ways,** and read some of them: the overall score can stay put while three cases get worse and three better.
- **Counts that must not grow:** leaks, invented citations, unparsed grades; case by case, not as a share.
- **Cost:** tokens and seconds per answer.
- **Is the difference real?** With 50 cases one case is 2 points: put a range around the difference (paired, on the same cases) and run cases several times before calling a gain of one or two cases a result.
- **Automate it:** write these rules into a gate, so the answer does not depend on who looks.

#### 2. How would you build a regression suite for prompts that runs in CI?

- **The cases:** a golden set with references, kinds and slices, from real traffic and from failures already seen (every confirmed failure becomes a case), split into a dev part to tune on and a held-out test part.
- **The checks:** code first (contains the right number, valid citations, declines when it must, no leaks), then a model grader for correctness against the reference, validated against people's marks; a weak grader only reports.
- **Versions:** prompts and rubrics are versioned files; every run records the commit, the prompt hash, the rubric versions, the model, the index and the case hashes.
- **The comparison:** a baseline scorecard kept in the repository; the CI job runs the candidate, compares on the shared cases, and applies written thresholds per slice, with an exit status the CI reads.
- **Cost:** cache replies by a hash of the exact request, a quick mode on every push and the full suite before merging.
- **Where it runs:** where the model is. Ours needs a V100 and a 16 GB model, so the job runs on our own server (a script today, a self-hosted runner later), not on a hosted machine without a graphics card.

#### 3. How do you use evals as a release gate?

- **Rules written in advance**, in a file under version control, each with a reason: a maximum drop per score (ours: correctness 2 cases of 50, unanswerable declines 0), counts that must not grow (no new leak, no new invented citation), a maximum cost rise (50% more tokens needs a person's yes).
- **Block only on measurements you trust:** our faithfulness grader caught 3 of 10 unfaithful answers, so it warns and never blocks.
- **Three outcomes:** accept (0), turn away with the failing rules printed (1), and cannot decide (2) when the baseline and the candidate are not comparable (other grader, no shared cases).
- **A ratchet:** when the product improves, tighten the limit (leaks from 3 to 0) and never loosen it without a written reason.
- **Make it cheap and unavoidable:** a quick run before every push, the full run before a change becomes the new baseline; a hook helps one person, a check on the shared server protects everyone.
- **Know its limits:** plain thresholds on 50 cases decide "is it worse by our rules", not "is it truly worse"; that needs confidence ranges and, after release, online measurements.

#### 4. Your eval suite takes ten minutes and costs money on every run. How do you manage the cost?

- **Measure where it goes:** ours took 561 s, 122 s for the answers and 419 s for the grades; the grader was three quarters of it.
- **Do not pay twice:** cache every model reply by a hash of the exact request. Unchanged cases are reused; a changed prompt re-asks the answers and grades only the answers that changed (ours: 66 of 100 grades for the no-idk prompt). Nothing changed: 19 s instead of 9 minutes 21.
- **Tiers:** a quick run on a dev slice with the gating rubric only on every push (ours 175 s cold, 16 s warm), the full suite before merging or promoting a baseline, the expensive extras (repeated runs, human review) on a schedule.
- **Cheaper parts, measured first:** a smaller grader or a sample saves money and loses accuracy; ours, Qwen3-1.7B, was not faster and passed most wrong answers. Batch requests when the server can run them in parallel.
- **Spend where it informs a decision:** do not run a slow grader that never blocks on every push.

#### 5. Write a small eval harness with an LLM judge. What does it need?

- **A loop over the cases:** load and check the golden set; for each case run the system, keep the answer and its context; run the code checks; call the judge.
- **The judge:** a separate call at temperature 0, a versioned rubric, the reference (or the context) in the message, the answer fenced off, a structured reply with a reason before the verdict, and a count of replies that never parsed (never a silent pass).
- **One scorecard per run:** the version of everything, one row per case, scores computed from the rows (so any subset can be compared), the cost.
- **Compare and gate:** shared cases only, scores per slice, flipped cases, thresholds from a file, an exit status.
- **Reuse:** a cache keyed by the exact request.
- **Tests with fakes:** a fake model, a fake pipeline, scorecards by hand; check the keys, the reuse, every rule and the exit statuses. Ours is `src/orbit/evals/harness.py`, with 25 such tests.

#### 6. How do you test code that calls a non-deterministic language model?

- **Separate your code from the model:** unit tests run your code with a fake model that returns fixed text, so they are fast and always give the same result.
- **Pin what you can:** temperature 0, a fixed model version, versioned prompts; then measure whether runs repeat (ours repeated word for word) instead of assuming it.
- **Assert properties, not exact strings:** the answer contains the right number, cites only labels it was given, declines when it must, leaks nothing.
- **Use slack where the noise is, none where one failure matters:** a few cases on graded scores, zero on leaks.
- **Measure the noise:** run each case several times; report pass rates with ranges, and pass@k where several tries are allowed.
- **Cache recorded replies** for integration tests, and refresh them on purpose.

#### 7. Which evaluation tools do you know (LangSmith, Langfuse, Braintrust, Ragas), and when would you build your own?

- **LangSmith:** traces of every step, datasets built from traces, evaluations offline and on live traffic.
- **Langfuse:** an open-source platform (MIT outside its enterprise folders) for traces, prompt management, datasets, experiments and model graders; it can be self-hosted.
- **Braintrust:** traces, datasets, scorers and experiments compared side by side.
- **Ragas:** a Python library of RAG scores (faithfulness, context precision and recall) and experiments; read what each score computes before trusting its name.
- **promptfoo:** an open-source command-line tool with test cases and assertions in a file, made for CI, also for red-teaming.
- **Build or buy:** build the small core once to know what to ask (versions, same cases, flipped cases, counts apart, an automatic stop); buy when the team needs dashboards, production traces and sharing. Either way the golden set, the rubrics, the human labels and the thresholds are yours, and must move with you.

<!-- nav:start -->
**Previous:** [065 · Hallucinations: measure and reduce](065-hallucinations-measure-and-reduce.md) · **Next:** [067 · Is the difference real?](067-is-the-difference-real.md) · [Phase 06: Prove it works](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, in 26 iterations)
<!-- nav:end -->
