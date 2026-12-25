# 026 · How to read a paper

`ML` · `Review` · [Phase 02: One model, end to end](README.md) · 30 minutes

**Goal:** learn to read a research paper the way researchers do, in three passes instead of from the first word to the last, and practice on the paper of this phase, Pedro Domingos's *A Few Useful Things to Know About Machine Learning* (2012). You write your notes on it into `interview/papers/`: the first pass, the claims with their evidence, what you would question, and a retelling of three minutes that you can give in an interview.

**You will learn:** what a research paper is, where papers appear and what peer review does and does not promise; Keshav's three-pass method and the "five Cs" that end the first pass; how to tell a claim from its evidence, and which questions to ask about any result; what an ablation is, with the one we ran on our own prompts and one from a famous paper; what arXiv is and how to read its numbers; the twelve lessons of Domingos's paper, each tied to something you have already seen in Orbit; and how to retell a paper in three minutes.

**Words you need first:**

- **Baseline:** the simplest sensible prediction, scored before any model, to set the bar ('The first prediction'). Ours, "every order arrives on time", is right on 93.23% of the 96,470 delivered orders and catches none of the 6,534 late ones (6.77%).
- **Accuracy:** right predictions divided by all predictions. It misleads when the answer you care about is rare.
- **Test set (the exam):** examples that a model never sees while it learns, kept apart to score it at the end. 'Look before you model' sets aside the newest orders this way.
- **Prompt, eval set:** the text sent to a language model ('Prompting techniques'), and a small fixed set of your own tasks with known right answers, used to score prompts or models ('Thinking models and choosing a model').
- **PDF:** a file format for documents that look the same on every screen and printer. Most papers are read as PDF files.

> **From Kenji, head of the machine learning platform:** Every week someone posts a link to a new paper in our team chat with "we should do this". Last quarter we spent two weeks on a trick from one of them, and on our own orders it gained nothing: the paper had tested it on very different data. Before our reading group on Friday, read the classic that half the team keeps quoting, Domingos's "A Few Useful Things to Know About Machine Learning", retell it to us in three minutes, and tell us which of its claims you would check on our late orders before you believe them.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 review questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read how to read a paper, and what this phase's paper says | 5 min |
| [Practice](#practice) | First pass on the paper, one claim checked, your questions, the three-minute retelling | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about this page, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

The theory is longer than five minutes if you read every word. Read parts 2, 3 and 4 carefully; skim the table of part 6, because the practice sends you back to it.

## Quiz before

All 10 questions come back to what earlier iterations taught. Reading a paper well means asking "compared with what?", "on which data?" and "is the difference bigger than luck?", and you have met each of these questions already: the baseline and the label ('The first prediction'), honest scoring of prompts ('Prompting techniques') and of models ('Thinking models and choosing a model'). Two questions come from further back: estimates against measurements ('Indexes and query plans') and how to explain a result to someone who decides ('Review: talking to a model'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 026` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **baseline** is the simplest sensible prediction, scored before any model; **accuracy** is right predictions divided by all predictions; a **label** is the right answer of an example (for our orders, late = 1 or on time = 0); a **prompt** is the text sent to a language model.

**1.** *(review: 'The first prediction')* A colleague writes in the team chat: "My new model is right 94% of the time on our delivered orders!" What do you ask first?

- A. Which programming language the model is written in
- B. What the baseline "every order arrives on time" scores on the same orders (93.23%), and how many of the 6,534 late orders the model catches
- C. How long the model took to train
- D. Nothing: 94% is an excellent score for any task

**Your answer:**

**2.** *(review: 'The first prediction')* The late-delivery model must predict at the moment of the purchase. Which column of `orders` may it use as an input?

- A. `order_delivered_customer_date`, the day the customer received the parcel
- B. `order_delivered_carrier_date`, the day the seller handed the parcel to the delivery company
- C. `late`, the label itself
- D. `order_estimated_delivery_date`, the promised day, which the shop shows to the customer at the purchase

**Your answer:**

**3.** *(review: 'The first prediction')* In another shop, 10% of the orders arrive late. A random guess calls 10% of the orders "late", picked without looking at them. About what accuracy should it expect? (The formula from that page: p × p + (1 − p) × (1 − p), where p is the share of late orders.)

- A. 10%
- B. 82%
- C. 90%
- D. 99%

**Your answer:**

**4.** *(review: 'The first prediction')* Compared minute by minute, 7,826 orders count as late; compared day by day, 6,534. What does this teach?

- A. A label is a decision: one small choice moved the size of the problem by a fifth, so the definition must be written down, tested and agreed, not guessed
- B. The database stores the dates wrongly
- C. The minute-by-minute count is always the right one, because it is more precise
- D. The two counts differ only by chance, and a second run would make them equal

**Your answer:**

**5.** *(review: 'Prompting techniques')* The few-shot prompt shows three solved examples before the real question. Why must these examples never be taken from the 20 questions of the exam?

- A. Because the model refuses to read the same text twice
- B. Because a question the model was shown with its answer gets a free right answer, so the score would lie: this is called leakage
- C. Because examples from the exam make the prompt too long for the context window
- D. It does not matter where the examples come from, as long as both labels appear

**Your answer:**

**6.** *(review: 'Prompting techniques')* When the model ignores an instruction, that page's steps say: change one thing at a time, then score the whole exam again. Why one thing at a time?

- A. Because the model server accepts only one change per hour
- B. Because changing several things at once is forbidden by the chat template
- C. Because if you change two things and the score moves, you cannot tell which change did it, or whether one helped and the other hurt
- D. Because a prompt may contain only one instruction

**Your answer:**

**7.** *(review: 'Thinking models and choosing a model')* The lab asked 8 hard questions 3 times each, so a row has 24 answers. One answer more or less changes the score by about how many percentage points?

- A. 1
- B. 2
- C. About 4
- D. 12.5

**Your answer:**

**8.** *(review: 'Thinking models and choosing a model')* What does it mean that a public benchmark (a fixed test set used to compare models) is **saturated**?

- A. The best models all score close to 100%, so the benchmark no longer tells them apart, and a newer, harder one replaces it
- B. Its questions and answers leaked into the training text of the models
- C. It has too many questions to run on one graphics card
- D. Nobody uses it any more because it is too hard

**Your answer:**

**9.** *(review: 'Indexes and query plans')* The plan of a query, from `EXPLAIN`, expected 76 rows; `EXPLAIN ANALYZE` showed 26. What is the difference between the two commands?

- A. `EXPLAIN ANALYZE` only formats the plan more nicely
- B. `EXPLAIN` runs the query twice and gives the average
- C. Both run the query, but `EXPLAIN ANALYZE` also updates the statistics
- D. `EXPLAIN` shows the planner's estimates without running the query; `EXPLAIN ANALYZE` runs it and writes, next to every estimate, what really happened

**Your answer:**

**10.** *(review: 'Review: talking to a model')* You explain a model's result to someone who decides, such as Sam from finance. In which order did that page say to put it?

- A. First how the model works inside, then the numbers, then the recommendation
- B. Every number you measured, in a table, and let them decide
- C. The recommendation first, then the numbers in their units (seconds, money, right answers out of so many), then the risk
- D. The risk first, so that nobody can blame you later

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a research paper is, how to read one quickly and well, how to judge what it claims, and what the paper of this phase says. Every new word is explained the first time it appears.

### 1. What a research paper is

A **research paper** is a document in which researchers report something new, so that others can check it and build on it: a new method with experiments, a measurement, a proof, or a summary of what a whole field has learned. Think of the lab report you write at school after an experiment, written for experts instead of a teacher.

Where a paper appears is called its **venue**:

- a **journal**, which publishes papers in issues, like a magazine for researchers;
- a **conference**, a meeting where accepted papers are presented and printed together; in machine learning most new work goes to conferences such as NeurIPS, ICML and ICLR;
- a **magazine** for a wide audience of professionals, such as *Communications of the ACM* (CACM), the magazine of the ACM (the Association for Computing Machinery, a large society of computer scientists).

Before a journal or a conference publishes a paper, other researchers in the same field read it and judge it: this is **peer review** ("peers" are people of the same rank). They can ask for changes, or reject the paper. Peer review is a filter, not a guarantee: reviewers read and judge, but they rarely have the time or the data to repeat the experiments. A **preprint** is a version of a paper posted publicly before peer review, or without it. Most new machine learning papers appear first as preprints, on arXiv (part 5).

Most papers that report new work have the same parts, in this order:

| Part | What it holds |
|---|---|
| Title and authors | What the paper is about, who wrote it, where they work |
| **Abstract** | The whole paper in one paragraph, usually 150 to 250 words: the problem, what the authors did, the main result |
| Introduction | Why the problem matters, and the paper's contributions, often as a list |
| Related work | What others have done, and how this paper differs |
| Method | What the authors built or propose |
| Experiments or results | The measurements, in tables and figures |
| Discussion, limitations | What the results mean, and where they stop holding |
| Conclusion | The main points once more, and future work |
| References | The papers it builds on, numbered |

A news article works the same way: the headline and the first paragraph tell the whole story, and the details come below. That is why a fast first reading uses the top and the bottom of a paper (part 2).

Not every paper reports an experiment. A **review article** (or **survey**) collects what a field has learned and brings little new evidence of its own. The paper of this phase is one: *A Few Useful Things to Know About Machine Learning*, by Pedro Domingos, a professor at the University of Washington, published in *Communications of the ACM*, volume 55, number 10, October 2012, pages 78 to 87, in the magazine's section "review articles". It is 10 pages long, about 7,500 words without its 25 references. It has no abstract: a one-line subtitle ("Tapping into the 'folk knowledge' needed to advance machine learning applications") and a box of three "key insights" do the abstract's job. **Folk knowledge** is what people in a trade know from experience but rarely write down; the paper's promise is to write it down. The author keeps a free copy on his university page (link in [Read more](#read-more)).

### 2. Read in three passes

A paper is not a novel. Reading it from the first word to the last, at the same slow speed, wastes hours on papers that turn out to be useless to you, and drowns you in details before you know what the paper is about. S. Keshav's two-page article *How to Read a Paper* (ACM SIGCOMM Computer Communication Review, volume 37, number 3, July 2007) gives a method that researchers have passed on ever since: read a paper in up to **three passes**, each with its own goal, and after each pass decide whether the next one is worth it.

An everyday picture: buying a used car. First you walk around it for five minutes, and most cars are rejected there. The ones that pass get a test drive of an hour. Only the car you are about to buy goes to a mechanic, who takes the engine apart.

| Pass | Time | What you read | What you can do after it |
|---|---|---|---|
| **1. The bird's-eye view** | 5 to 10 minutes | The title, the abstract and the introduction, carefully. Then only the headings of the sections. Then the conclusions. Then a glance over the references, noticing the ones you know | Answer the five Cs (below), and decide whether to read on |
| **2. The content** | Up to an hour | The whole paper with care, but skip the proofs. Look hard at the figures and graphs. Write the key points in the margin. Mark the references you want to read later | Retell the main points of the paper, **with the evidence for each**, to someone else |
| **3. The depth** | 4 to 5 hours for a beginner, about an hour with experience | Everything. **Re-create the work in your head**: make the same assumptions as the authors and rebuild what they did. Challenge every assumption | Rebuild the structure of the paper from memory, and name its strong and weak points, its hidden assumptions and the problems in its experiments |

**The five Cs**, which you should be able to answer after the first pass:

1. **Category:** what kind of paper is it? A measurement, a new method, a description of a system, a review article?
2. **Context:** which other papers is it related to, and which ideas does it rest on?
3. **Correctness:** do its assumptions look valid?
4. **Contributions:** what are its main new things?
5. **Clarity:** is it well written?

For Domingos's paper, the category alone tells you a lot: a review article in a magazine, written by one experienced researcher, so expect lessons, arguments and examples, and few new experiments. That shapes what you look for in the second pass.

**What to look at in the figures** (pass 2, in Keshav's words "pay special attention to graphs"): are the axes labeled? Are the results shown with **error bars**, small lines around each point that show how much the result varies from run to run, so that you can see whether a difference is bigger than luck? Missing labels and missing error bars, Keshav writes, separate rushed work from excellent work.

**The third pass in this course** is often real, not only in your head: the `scratch` library rebuilds methods by hand and checks them against the reference library. That is "re-create the work" with code.

**How deep for an interview?** The second pass is enough for most papers you mention. For the one or two papers you put forward as "a paper I read recently", go further: know one figure or table well, and have an opinion about one weakness.

Keshav also uses the passes to survey a whole new field: find three to five recent papers, do one pass on each, read their related work, and follow the papers and authors that keep coming back.

### 3. Claim and evidence

A **claim** is a sentence that a paper wants you to believe: "method X is more accurate than method Y", "more data helps more than a better algorithm". The **evidence** is what supports it. The most useful habit of a reader is to put every important claim next to its evidence and name what kind of evidence it is. Here are the kinds, from the strongest for us to the weakest, with an example of each from the course or from Domingos's paper:

| Kind of evidence | Example | The question to ask |
|---|---|---|
| A measurement on data like yours | Our baseline: 93.23% accuracy on all 96,470 delivered Orbit orders ('The first prediction') | Same data, same metric, same split? |
| An experiment on other data, repeated, with error bars | Domingos's Figure 2: a simple learner (naive Bayes, which assumes that every feature counts on its own) against a learner of IF-THEN rules (C4.5rules), on made-up data with 64 yes/no features, each curve the average of 100 runs, error bars of two standard deviations (a measure of spread, see part 4) | Is their data like ours? |
| A proof | The paper's section on theoretical guarantees: a formula for how many examples are enough | Do its assumptions hold here? The paper itself says such bounds are "usually extremely loose" |
| A reference to another paper | "See Domingos and Pazzani for details" | The evidence lives elsewhere: mark it in pass 2 |
| A single example or story | The Netflix Prize: the winner and the runner-up were both "stacked ensembles of over 100 learners" | One case: would it repeat? |
| Experience or opinion | "A dumb algorithm with lots and lots of data beats a clever one with modest amounts of it", which the author calls "a rule of thumb" | Who says so, and from what experience? |

None of these kinds is worthless. A review article is made mostly of the last four by design, and its value is the author's experience. What matters is that you can say which kind supports each claim, and so how much weight it can carry.

**The questions to ask about any result:**

1. **Compared with what?** Is there a baseline? A score alone means nothing: on our orders, 93% is exactly what doing nothing scores.
2. **On which data?** Is it like ours: the same kind of examples, the same share of rare answers?
3. **Was the test data kept apart?** Was anything tuned on the data that the final score comes from?
4. **How big is the gap, compared with the noise?** How many test examples, how many runs, error bars? On our exam of 20 prompts, one question is worth 5 percentage points ('Prompting techniques').
5. **How many things were tried?** The best of many tries looks better than it is (below).
6. **Which part causes the gain?** That is the job of an ablation (part 4).
7. **Would it hold here,** on our orders, our customers, our server?

**The best of many tries.** Domingos gives an example in his section on overfitting. A mutual fund (a pot of money that a manager invests) beats the stock market ten years in a row. Impressive? Suppose there are 1,000 funds, and each has a 50% chance of beating the market in any year, by pure luck. The chance that at least one of them wins ten years in a row is:

```
P(at least one) = 1 − (1 − 0.5^10)^1000
```

Read it out loud: "one minus, one minus one-half to the power ten, all to the power one thousand". From the inside out:

- 0.5^10 = 0.5 × 0.5 × ... (ten times) = 1 ÷ 1,024 ≈ 0.001: the chance that one given fund wins ten years in a row by luck.
- 1 − 0.5^10 ≈ 0.999: the chance that this fund does *not* manage it.
- (1 − 0.5^10)^1000 ≈ 0.377: the chance that *none* of the 1,000 funds manages it (the funds are independent, so the chances multiply).
- 1 − 0.377 = 0.62: the chance that at least one does.

So it is more likely than not that some fund shows a perfect ten-year record by luck alone. This is the problem of **multiple testing**: the more things you try, the more likely one of them looks excellent by chance. In our course, 8 prompts were scored on the same 20 questions, and the best one, `few_shot_cot`, got 18. Part of its lead may be the luck of being the best of eight; the honest next step is to score it on fresh questions. Domingos names two cures: correct the statistical tests for the number of things tried, or control the **false discovery rate** (the share of "discoveries" that are flukes). 'Is the difference real?' comes back to this with real tests.

### 4. Ablation: take one part out

A new method in a paper usually brings several changes at once. The results table shows that the whole bundle beats the baseline. But which change did the work? An **ablation** answers this: take **one** part out, keep everything else the same, and measure again. The drop is what that part contributed. A paper's set of such runs is its **ablation study**, usually one table. The word comes from medicine, where "ablation" means removing tissue.

An everyday picture: your cake rises beautifully and you want to know why. Bake it once without the eggs, once without the baking powder, keeping everything else the same. The cake that stays flat tells you which ingredient mattered.

**Our own ablation.** You ran one in 'Prompting techniques' without calling it that. The prompt `few_shot_cot` has two additions to the plain `clear` prompt: three solved examples, and reasoning before the answer. The other prompts remove one addition, or both, or one more sentence (we checked in `labs/005-prompting-techniques/prompts.py` that each prompt is built from the same parts):

| Prompt | Solved examples | Reasoning first | Role sentence | Right of 20 | Change against the full prompt |
|---|---|---|---|---|---|
| `few_shot_cot` (the full prompt) | yes | yes | yes | 18 | |
| `chain_of_thought` | **removed** | yes | yes | 16 | −2 |
| `few_shot` | yes | **removed** | yes | 14 | −4 |
| `clear` | **removed** | **removed** | yes | 13 | −5 |
| `clear_no_role` | **removed** | **removed** | **removed** | 12 | −6 |

The numbers come from the saved results of that lab, and this command counts them again (no graphics card needed):

```bash
uv run python -c "
import json  # reads the file of results that the lab of 'Prompting techniques' saved
results = json.load(open('labs/005-prompting-techniques/results.json'))
for name in ['few_shot_cot', 'chain_of_thought', 'few_shot', 'clear', 'clear_no_role']:
    right = sum(case['right'] for case in results[name])  # True counts as 1, False as 0
    print(f'{name:18} {right}/20')
"
```

How to read it:

- **Removing the reasoning cost 4 questions, removing the examples cost 2.** On this exam, the reasoning carries more of the gain.
- **The noise is large.** One question is 5 percentage points, so the role sentence's one question (13 against 12) is too small to tell from chance, and even 2 questions is a weak signal. An ablation is a measurement, and it obeys part 3: how big is the gap, compared with the noise?
- **The parts work together.** Added to `clear` alone, the examples gained 1 question (13 to 14). Added on top of the reasoning, they gained 2 (16 to 18), and the reasoning got shorter: 53 tokens per reply instead of 116, because the examples showed the shape of good reasoning. When the effect of one part depends on another, it is called an **interaction**, and it is why a good ablation removes each part from the full system, rather than only adding parts to the empty one.

**An ablation in a famous paper.** The chain-of-thought paper (Jason Wei and others, 2022; it appears in the reading list of 'Thinking models and choosing a model') asked *why* reasoning helps, and tested three guesses by removing everything else. Its Table 6, for the language model LaMDA with 137 billion parameters, on GSM8K (the benchmark of school maths word problems):

| Prompt | Problems solved |
|---|---|
| Standard prompting (examples with answers only) | 6.5% |
| Chain of thought (examples with reasoning, then the answer) | 14.3% |
| Ablation: an equation only, instead of reasoning in words | 5.4% |
| Ablation: dots of the same length as the equation, to give the model the same extra tokens without any reasoning | 6.4% |
| Ablation: the reasoning written *after* the answer | 6.1% |

Each ablation keeps one supposed reason for the gain and removes the rest, and none of them comes close to 14.3%. So the gain needs reasoning in words, written *before* the answer. This is the rule you met in 'Prompting techniques' ("answer last, not first"), now with the paper's evidence behind it. The paper also gives a ± after each number: the **standard deviation** (a measure of how far results spread around their average) over five different random orders of the examples, the same kind of brittleness you saw when `few_shot_reversed` flipped three decisions.

The thinking switch in 'Thinking models and choosing a model' was an ablation too: the same model and the same questions, with one part, the thinking, removed. It gained nothing on the easy questions (24 of 24 both ways) and 4 answers on the hard ones (17 to 21 of 24).

**A paper without an ablation** has shown that its bundle works, not why. When you read one, ask which part you would remove first.

### 5. arXiv: where new papers appear first

**arXiv** (said "archive": the X stands for the Greek letter chi) is a free website where researchers post papers, most of them before or without peer review. It was founded by Paul Ginsparg in 1991, was run by Cornell University for decades, and became an independent nonprofit organization in 2026. It holds more than 3.2 million papers in physics, mathematics, computer science, statistics and other fields. Two facts from its own pages matter most:

- **Submissions are moderated, not peer-reviewed.** Volunteer moderators check that a paper belongs to its subject and has scholarly value. Nobody checks that its results are right: the page of arXiv says the material is "not peer-reviewed by arXiv".
- **Every paper has a number**, its **identifier**, of the form `YYMM.NNNNN`: the year and the month it was first posted, then its sequence number in that month. `arXiv:2201.11903` is the chain-of-thought paper: January 2022, number 11,903 of that month. Authors can post new versions, marked `v1`, `v2` and so on (`2201.11903v6` is its sixth version), so name the version you read.

The address `arxiv.org/abs/2201.11903` opens the paper's **abstract page** (title, authors, abstract, the list of versions, a "Comments" line that often says where it was later accepted, such as "ICLR 2027"); `arxiv.org/pdf/2201.11903` opens the PDF.

Papers are sorted into categories: `cs.LG` is machine learning, `cs.CL` is computation and language (where most papers on language models go), `stat.ML` is machine learning from the side of statistics. How many arrive? On 25 December 2026, the list of recent papers in `cs.LG` showed **1,494 entries for the five days from 21 to 25 December**, 177 of them on the 25th. Nobody reads that. The first pass of part 2 is how you survive it: titles and abstracts decide which few papers get a second pass.

A preprint on arXiv is a claim made in public, with its evidence attached and not yet checked by peers. Read it with the questions of part 3, and look for whether a later version was accepted at a venue.

### 6. The paper of this phase: twelve lessons

Domingos writes for people who build machine learning systems. He looks at **classification**, as we do: a classifier takes the values of an example's features (its input columns) and outputs a class, such as "spam" or "not spam", or for us "late" or "on time". Then he gives twelve lessons, one per section. The headings are his; the last column says where you have met the idea in this course.

| # | Lesson (heading) | What it says, in one line | Where you met it |
|---|---|---|---|
| 1 | Learning = representation + evaluation + optimization | Every learner is three choices: which rules it can express, how it scores them, and how it searches for the best one. His table of ways to score includes both accuracy and precision and recall | Scoring is a choice: accuracy gave "always on time" 93.23% for catching nothing ('The first prediction') |
| 2 | It's generalization that counts | Doing well on the training examples is easy (memorize them); the test is new examples. Set test data aside from the start, and do not tune on it | 'Look before you model' sets the newest orders aside as an exam; the few-shot examples were kept out of the 20 exam questions ('Prompting techniques') |
| 3 | Data alone is not enough | No learner can generalize without assumptions beyond the data. "Learners combine knowledge with data to grow programs", like farmers combine seeds with nutrients | Our label "late by the day, not by the minute" is knowledge we put in: 6,534 late orders instead of 7,826 |
| 4 | Overfitting has many faces | A classifier that is 100% right on training data and 50% on test data, when one that is 75% right on both was possible, has overfit. Its two causes are bias (learning the same wrong thing again and again) and variance (learning random quirks of the sample); and the trap of multiple testing | The best of 8 prompts on the same 20 questions (part 3) |
| 5 | Intuition fails in high dimensions | With many features, a fixed set of examples covers a tiny part of all possible inputs; more features can hurt | Our first model uses three columns, on purpose |
| 6 | Theoretical guarantees are not what they seem | Bounds on how many examples are needed are usually very loose; they help understanding, not decisions | |
| 7 | Feature engineering is the key | "Easily the most important factor is the features used"; most of the effort goes into gathering, cleaning and building features | Phase 01 was all about getting the shop's data right; 'The first model, end to end' adds distance and weight |
| 8 | More data beats a cleverer algorithm | As a rule of thumb, a simple algorithm with much data beats a clever one with little; try the simplest learners first | The baseline first, then a small ready-made model |
| 9 | Learn many models, not just one | Combining many models usually beats the best single one: bagging (many models on random samples of the data, then a vote), boosting (each new model focuses on the examples the earlier ones got wrong), stacking (a model that learns how to combine the others) | The phase *Trees, forests and boosting*, later in the course |
| 10 | Simplicity does not imply accuracy | Of two models equally good on training data, the simpler is not always better on new data; prefer simple because it is easier to understand, not because it is more accurate | |
| 11 | Representable does not imply learnable | That a kind of model *could* express the right rule does not mean it will *find* it, with limited data and time | |
| 12 | Correlation does not imply causation | Learners find what goes together, not what causes what. To know what an action does, run an experiment, for example by randomly assigning visitors to two versions of a website | Will warning customers early make them less angry? Only an experiment can say: the phase *Experiments in depth* |

Two details worth knowing for the retelling. First, his bare-bones decision tree (Algorithm 1 in the paper), when no feature helps, predicts "the most frequent class": that is our baseline, "always on time", inside a textbook algorithm. Second, his Figure 2 is the paper's only experiment, and it supports lesson 4: with up to 1,000 examples, the simple naive Bayes beats the rule learner *even though the true rule is a set of rules*, because "strong false assumptions can be better than weak true ones" when data is scarce.

### 7. What to question in this paper

Liking a paper and questioning it go together. Interviewers want both: what you liked, and where you would push back. Here are points that the text supports (we searched the paper's text for the words in the second point):

1. **Most of its evidence is experience.** It is a review article: one experiment (Figure 2, on made-up data), one competition story, and the author's long experience. That is fine for lessons, but each lesson is a hypothesis for *your* data, not a measured fact about it.
2. **It never mentions rare classes.** The words "imbalance", "rare" and "baseline" do not appear in it, and its Figure 2 scores by accuracy. On our orders, where 6.77% are late, accuracy rewards doing nothing (93.23%). Lesson 1 lists precision and recall as a choice, but the paper does not warn that accuracy can be empty.
3. **Its test sets are random, and our orders live in time.** For cross-validation (scoring a model several times, each time on a different part of the data held out from training), it suggests "randomly dividing your training data into (say) 10 subsets". That assumes the examples do not depend on time. Orders do: seasons, promises and carriers change. A random split would let the model learn from next month to predict last month, so we split by time ('Look before you model').
4. **"More data beats a cleverer algorithm" has a limit in its own figure.** In Figure 2, naive Bayes levels off at about 70% (the paper says so itself): a model of fixed size can use only so much data. Read the rule of thumb with that caveat, which the paper also gives.
5. **It is from 2012.** It calls learning "deeper representations" (models with more layers between input and output) "one of the major research frontiers". Every language model in this course is such a deep model. Is feature engineering still "the key" when a network learns its own features from text? For tables like our orders, the course will measure it; for text, the later phases will show how far learned features go.
6. **An apparent contradiction, worth explaining.** Lesson 10 says simplicity does not imply accuracy; lesson 8 says try the simplest learners first. They agree once you see why: start simple because it is cheaper and easier to understand, not because it will be more accurate.

### 8. Retell it in three minutes, and keep notes

"Tell me about a paper you read recently. What did you like about it?" is asked in about 35 of 100 AI engineering interview loops, and in about 10 of 100 machine learning ones (25 of 100 at research labs), say the question banks. The interviewer listens for four things: that you really read it, that you can tell its claims from its evidence, that you connect it to your own work, and that you have an opinion.

Three minutes out loud is about 390 words, at the 130 words a minute measured in 'Review: talking to a model'. A shape that fits:

| Part | What you say | Time |
|---|---|---|
| 1. What it is | Title, author, year, venue, kind of paper, in one sentence | 10 s |
| 2. The problem | Why it was written: what goes wrong without it | 20 s |
| 3. Two or three ideas | The ideas you found most useful, each **with its evidence** and its kind | 70 s |
| 4. Where I saw it | One idea met in your own work, with a number | 30 s |
| 5. What I would question | One weakness, and how you would test it | 30 s |
| 6. What I liked, what I did | Why it stays with you, or what you changed because of it | 20 s |

An opening for Domingos, to make the shape concrete: "Pedro Domingos's *A Few Useful Things to Know About Machine Learning* is a short review article from 2012 in *Communications of the ACM*: twelve lessons from practice that textbooks leave out." Then the problem: projects take longer than needed because this knowledge is not written down.

**For AI interviews, keep a second, recent paper.** The AI bank asks for "a recent AI paper or development you care about", and a 2012 paper is not recent. Good candidates from what you have already done: the chain-of-thought paper (2022, part 4), whose ablation matches our own measurement, or the *Qwen3 Technical Report* (2025), about the model on our server. The same notes template works for both.

**Keep notes, one file per paper,** in `interview/papers/`. Notes written after each pass are what you reread the evening before an interview; a paper read once and never written about is gone in a month. The practice starts the first file.

### Key terms

| Term | Meaning |
|---|---|
| **Research paper** | A document in which researchers report something new (a method, a measurement, a proof or a summary of a field) so that others can check it and build on it |
| **Venue** | Where a paper is published: a journal, a conference, or a magazine |
| **Peer review** | The reading and judging of a paper by other researchers before a journal or conference publishes it; a filter, not a proof that the results are right |
| **Preprint** | A version of a paper posted publicly before peer review, or without it |
| **Abstract** | The summary of a whole paper in one paragraph at its top: the problem, what was done, the main result |
| **Review article** | A paper that collects what a field has learned, with little new evidence of its own; also called a survey |
| **Three-pass reading** | Keshav's method: a bird's-eye pass of 5 to 10 minutes, a pass of up to an hour for the content, and a deep pass that re-creates the work |
| **The five Cs** | What the first pass should answer: category, context, correctness, contributions, clarity |
| **Claim** | A sentence that a paper wants you to believe, such as "X is more accurate than Y" |
| **Evidence** | What supports a claim: a measurement, an experiment, a proof, a reference, an example or experience |
| **Error bar** | A small line around a point in a graph that shows how much the result varies between runs |
| **Multiple testing** | The problem that the more things you try, the more likely one of them looks excellent by chance |
| **Ablation** | Removing one part of a system, keeping everything else the same, and measuring again, to see what that part contributed |
| **Ablation study** | The set of ablation runs in a paper, usually one table |
| **Interaction** | When the effect of one part depends on another part, so that the parts help more, or less, together |
| **arXiv** | A free website where researchers post papers, moderated but not peer-reviewed, each with an identifier of the form YYMM.NNNNN |

### Common mistakes

- Reading a paper from the first word to the last, at one slow speed, before knowing whether it is worth it.
- Taking a claim as a fact because it is in a paper, or on arXiv. Ask which kind of evidence supports it.
- Copying a paper's headline number into a plan without asking: compared with what, on which data, and would it hold on ours?
- Trusting a difference smaller than the noise: one question of 20 is 5 percentage points.
- Forgetting how many things were tried before the winner was reported.
- Reading the results table and skipping the ablation, or not noticing that there is none.
- Retelling a paper as a list of its sections, with no evidence, no link to your work and no opinion.
- Saying "a paper I read recently" about a paper you only know from a summary. Interviewers ask one detail, and it shows.
- Citing an arXiv paper without its version, or as if it were peer-reviewed.

### Read more

- Pedro Domingos, [*A Few Useful Things to Know About Machine Learning*](https://homes.cs.washington.edu/~pedrod/papers/cacm12.pdf), Communications of the ACM 55(10), 2012: the paper of this phase, the author's free copy (10 pages).
- S. Keshav, [*How to Read a Paper*](http://ccr.sigcomm.org/online/files/p83-keshavA.pdf), ACM SIGCOMM Computer Communication Review 37(3), 2007: the three passes, in two pages, on the journal's own site. A later version by the author, three pages long, is kept on a [Stanford course page](https://web.stanford.edu/class/ee384m/Handouts/HowtoReadPaper.pdf).
- Jason Wei and others, [*Chain-of-Thought Prompting Elicits Reasoning in Large Language Models*](https://arxiv.org/abs/2201.11903) (2022): look at section 3.3 and Table 6, the ablation of part 4.
- arXiv, [*About arXiv*](https://info.arxiv.org/about/index.html) and [*Understanding the arXiv identifier*](https://info.arxiv.org/help/arxiv_identifier.html): who runs it, what moderation means, and how the numbers work.
- arXiv, [recent papers in machine learning (cs.LG)](https://arxiv.org/list/cs.LG/recent): practice the first pass on the titles of one day.

## Practice

Everything here is reading and writing: no database, no graphics card. You need a browser for the paper and an editor for your notes. What you write goes into the `interview/` folder (the place for everything you prepare for the interview itself), in the new folder [`interview/papers/`](../../interview/papers/README.md). Three files are ready there:

- [`interview/papers/README.md`](../../interview/papers/README.md): what the folder is for, and the list of papers with their notes.
- [`interview/papers/template.md`](../../interview/papers/template.md): the empty template for any paper, with short prompts in *italics* where you write.
- [`interview/papers/domingos-2012-a-few-useful-things.md`](../../interview/papers/domingos-2012-a-few-useful-things.md): the notes for this phase's paper. The facts about the paper (authors, venue, link) are filled in; everything else is yours. Write in plain words, and only what you think.

These are Markdown files: plain text with a few marks, such as `#` for a heading and `|` for the columns of a table.

### 1. The first pass (3 min)

Open the paper: [homes.cs.washington.edu/~pedrod/papers/cacm12.pdf](https://homes.cs.washington.edu/~pedrod/papers/cacm12.pdf) (a **PDF**, a document file your browser can show). Do Keshav's first pass, in this order, and do not read anything else yet:

1. The title, the one-line subtitle, and the box **key insights** on the first page (this paper's stand-in for an abstract).
2. The first two paragraphs (the introduction).
3. The twelve section headings, from "Learning = Representation + Evaluation + Optimization" to "Correlation Does Not Imply Causation". They are in bold, larger letters, inside the columns.
4. The short **Conclusion** on the last page.
5. A glance at the 25 references: how many do you recognize? (*Machine Learning* by Mitchell, the textbook of 1997, is a common one.)

Then open the notes file and fill in **Pass 1**: the date, and one line for each of the five Cs (**category**: what kind of paper; **context**: what it builds on; **correctness**: do the assumptions look valid; **contributions**: what is new; **clarity**: is it well written). One line each is enough.

### 2. One lesson and one figure, second-pass style (3 min)

The full second pass takes up to an hour; today you do it on one piece.

1. Choose one lesson from the table in [theory part 6](#6-the-paper-of-this-phase-twelve-lessons) that you have met in Orbit. "It's generalization that counts" and "Overfitting has many faces" are good first choices. Read that section of the paper, about half a column.
2. Find **Figure 2** on page 4 of the PDF (page 81 of the magazine). Check what Keshav asks: are the axes labeled (what is on each axis?), are there error bars, what data is it, how many runs? The answers are in the figure and in its footnote "a" on the next page.
3. In the notes, fill in two rows of the **Claims and evidence** table: one claim from your lesson and the claim of Figure 2, each with its evidence and the kind of evidence (the kinds are in [theory part 3](#3-claim-and-evidence)).

### 3. What you would question (1 min)

Under **What I would question**, write one or two points in your own words. Use [theory part 7](#7-what-to-question-in-this-paper) if you are stuck, but choose the point you would really defend in a conversation, and say how you would test it on Orbit's orders.

### 4. Write the three-minute retelling (2 min)

Under **Three-minute retelling**, write short notes for the six parts of [theory part 8](#8-retell-it-in-three-minutes-and-keep-notes): what it is, the problem, two or three ideas with their evidence, where you saw one in Orbit (with a number: 6.77% late, 93.23% for doing nothing, 18 against 14 when the reasoning was removed), what you would question, what you liked. Notes are enough: in an interview you speak, you do not read.

To count the words of that part:

```bash
sed -n '/^## Three-minute retelling/,/^## Versions/p' interview/papers/domingos-2012-a-few-useful-things.md | wc -w
```

- `sed -n '/A/,/B/p' file`: print only the lines from the one that matches A to the one that matches B, here the part **Three-minute retelling** with its two headings and the guiding text (about 60 words: subtract them, or delete the guiding text once you have written yours).
- `|` passes those lines to the next command; `wc -w` counts the words.

Full sentences for three minutes would be about 390 words; notes are much shorter.

### 5. Say it out loud (1 min)

Start a timer on your phone and give the retelling out loud, from the notes, as if Kenji's reading group were listening. Stop at three minutes even if you are not finished: the part you did not reach is the part to shorten. Write the seconds in the **Versions** table at the bottom of the notes. Then add the paper to the list in [`interview/papers/README.md`](../../interview/papers/README.md), with the passes you have done.

### What you built

- A folder for your paper notes, with a template for every later paper: [`interview/papers/`](../../interview/papers/README.md)
- Your notes on Domingos's paper after the first pass: the five Cs, two claims with their evidence, what you would question, and a three-minute retelling, timed once: [`interview/papers/domingos-2012-a-few-useful-things.md`](../../interview/papers/domingos-2012-a-few-useful-things.md)
- A way to read any paper in three passes, a checklist of seven questions for any result, and a first ablation table read from Orbit's own results

**For the product:** nothing new in the code. The habit matters more than the files: from now on, every phase names a paper, and every claim brought to Orbit, from a paper or from a colleague, gets the questions of theory part 3.

## Quiz after

These questions are about what you read and did on this page. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **research paper** reports something new so that others can check it; a **claim** is what a paper wants you to believe, and its **evidence** is what supports it; an **ablation** removes one part and measures again; **arXiv** is the free website where most new papers appear first, without peer review.

**1.** What do you read in the first pass of Keshav's method?

- A. Every word, slowly, from the first page to the last
- B. Only the figures and the tables
- C. The title, the abstract and the introduction carefully, then only the section headings, then the conclusions, then a glance at the references: 5 to 10 minutes
- D. The references first, then the proofs

**Your answer:**

**2.** Domingos's paper is in the "review articles" section of *Communications of the ACM*. Which of the five Cs does that answer, and what does it tell you to expect?

- A. Clarity: it will be well written, because a magazine edited it
- B. Correctness: it must be right, because it was published
- C. Contributions: it brings a new algorithm with experiments
- D. Category: it collects lessons from a field, so expect experience, arguments and examples, and few new experiments of its own

**Your answer:**

**3.** What is the goal of the third pass?

- A. To check the spelling of the paper
- B. To read the abstract a second time
- C. To re-create the work: make the same assumptions as the authors, rebuild what they did, challenge every assumption, and come out able to name the paper's strong and weak points
- D. To count the references

**Your answer:**

**4.** The paper says that "a dumb algorithm with lots and lots of data beats a clever one with modest amounts of it". What kind of evidence supports this claim in the paper?

- A. Experience: the author calls it "a rule of thumb", argues for it, and runs no experiment on it; his own Figure 2 even shows naive Bayes levelling off at about 70%
- B. A proof with loose bounds
- C. A measurement on Orbit's orders
- D. The Netflix Prize, which was won by the simplest algorithm

**Your answer:**

**5.** Figure 2 compares naive Bayes with a rule learner on made-up data with 64 yes/no features: each curve is the average of 100 runs, with error bars of two standard deviations. What is the fair reading?

- A. It proves that naive Bayes is the best learner for Orbit's late orders
- B. It is a repeated experiment with error bars, good evidence that a learner with strong false assumptions can win when examples are few; it does not show the same on data like ours
- C. It is worthless, because the data is made up
- D. It shows that more data always helps every learner equally

**Your answer:**

**6.** In our own prompts, `few_shot_cot` got 18 of 20; without its reasoning (`few_shot`) 14; without its examples (`chain_of_thought`) 16. What does this ablation tell you?

- A. On this exam, the reasoning carries more of the gain than the examples; but one question is 5 percentage points, so the smaller differences are weak evidence
- B. The examples are useless and should be removed
- C. The reasoning and the examples each add exactly the same, wherever they are added
- D. Nothing: an ablation needs at least 1,000 questions

**Your answer:**

**7.** In the chain-of-thought paper, standard prompting solved 6.5% of the GSM8K problems, chain of thought 14.3%, and the ablation "reasoning written after the answer" 6.1%. What does this show?

- A. That the model needs more tokens, whatever they contain
- B. That writing an equation is better than reasoning in words
- C. That the paper made a mistake, because reasoning should help wherever it is written
- D. That the reasoning helps only when it is written before the answer, so the answer can use it; the same rule as "answer last" in our own prompts

**Your answer:**

**8.** Out of 8 prompts scored on the same 20 questions, the best one got 18. Why should you be careful with that number?

- A. Picking the best of many tries on the same small exam adds luck to the winner's score (multiple testing): check it on fresh questions before trusting the lead
- B. Because 18 is too high to be possible
- C. Because the best prompt is always the longest one
- D. Because only peer-reviewed numbers can be trusted

**Your answer:**

**9.** You see the reference `arXiv:2201.11903v6`. What does it tell you?

- A. The paper was peer-reviewed in November 2022 and is on page 11,903
- B. It was first posted in January 2022, as number 11,903 of that month, and you are looking at its sixth version; arXiv moderates papers but does not peer-review them
- C. It is the 6th paper of the year 2201
- D. It was rejected 6 times before arXiv accepted it

**Your answer:**

**10.** Which plan fits a three-minute retelling of a paper in an interview?

- A. Read the abstract out loud
- B. List the paper's sections in order, with a sentence about each
- C. Explain every formula of the paper in detail
- D. What it is in one sentence; the problem; two or three ideas, each with its evidence; where you saw one in your own work, with a number; one thing you would question; what you liked

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes (question 1 in three), then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Research paper:** a document that reports something new (a method, a measurement, a summary of a field) so that others can check it and build on it.
- **Claim and evidence:** what a paper wants you to believe, and what supports it (a measurement, an experiment, a proof, an example, experience).
- **Ablation:** removing one part of a system, keeping the rest the same, and measuring again, to see what that part contributed.
- **Baseline:** the simplest sensible prediction, which every model must beat; for Orbit's late orders, "always on time", 93.23% accuracy and no late order caught.

### Machine learning and AI engineering

**1. Tell me about a paper you read recently. What did you like about it?**

*Use the six parts: what it is, the problem, two or three ideas with their evidence, where you saw one in your work (with a number), what you would question, what you liked. For an AI role, have a recent AI paper ready too.*

**2. How do you read research papers, and how do you keep up with the field?**

*Think of three passes with a decision after each, the first pass as a filter for the flood (1,494 machine learning entries on arXiv in five days), and notes after each pass.*

**3. What is an ablation study, and why does a paper need one?**

*Think of the cake without the eggs, our prompts without the reasoning (18 to 14) and without the examples (18 to 16), and what a paper without an ablation has and has not shown.*

**4. A paper says its new method improves accuracy by two points. How do you decide whether to use it at Orbit?**

*Go through the questions: compared with what, on which data, how big against the noise, how many things tried, which part causes the gain, would it hold on our data. Then: a small test on our own data, against our baseline.*

**5. Which lesson from Domingos's paper have you seen in your own work?**

*Pick one with a number: accuracy and the 6.77% of late orders, keeping the test data apart and splitting by time, or the best of many prompts.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the question below. Ask yourself it. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 115 · ML 491 | Tell me about a recent paper (or development in AI) that you care about: what is it about, and what did you like about it? | [Interview question 1](#answers-interview-questions), [Theory, parts 6 to 8](#6-the-paper-of-this-phase-twelve-lessons) and [Practice, step 4](#4-write-the-three-minute-retelling-2-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 026 | [How to read a paper](phase-02-first-model/026-how-to-read-a-paper.md) | Review | 6/10 | 9/10 | 2027-01-20 |
```

2. Nothing new was measured in this iteration (the ablation table reads the results of 'Prompting techniques' again), so there is no row for the [scoreboard](../../docs/scoreboard.md).

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git add -A` also takes your new notes in `interview/papers/`:

```bash
git status
git add -A
git commit -m "Iteration 026: how to read a paper, notes on Domingos (2012)"
git push
```

**Later:** finish the second pass on Domingos when you have an hour, and fill in the rest of the claims table. Every later phase names a paper; start a new file from the template for each one you read.

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'The first prediction', theory parts 3 to 5. A score means something only next to the baseline on the same data: "always on time" is right 93.23% of the time and catches no late order. 94% is less than one point above doing nothing, and the number of late orders caught tells whether the model does anything useful. This is the first question of theory part 3 of this page: "compared with what?"
*Why not the others:* A: the language says nothing about how good the predictions are. C: training time matters for cost, not for whether 94% is good. D: for our orders, 93.23% is the do-nothing score, so 94% may be almost nothing.

**2. D.** Taught in 'The first prediction', theory part 2. The model may only use what is known at the moment of the prediction. The promised date is shown to the customer at the purchase, so it is known; the delivery and carrier dates come days later, and the label is the answer itself.
*Why not the others:* A: the delivery date is what the label is computed from, and it does not exist at the purchase. B: the carrier date is also in the future at the purchase. C: using the label as an input is the most direct leakage there is.

**3. B.** Taught in 'The first prediction', theory part 5. With p = 0.1: 0.1 × 0.1 + 0.9 × 0.9 = 0.01 + 0.81 = 0.82, or 82%. The first part is "late and guessed late", the second "on time and guessed on time". It is lower than the 90% of "always on time", although it catches some late orders.
*Why not the others:* A: 10% is the accuracy of "always late". C: 90% is the accuracy of "always on time". D: no guess that ignores the orders can reach 99% here.

**4. A.** Taught in 'The first prediction', theory part 2. The promised date has no time of day (always midnight), so a parcel that came at 15:00 on the promised day looks late minute by minute. The 1,292 orders between the two counts are exactly those. The choice is a decision, and it changes the size of the problem by a fifth.
*Why not the others:* B: both dates are stored as the shop gave them; the trap is in comparing them. C: more precise is not more right: the promise was a day, not a minute. D: both counts are exact counts of the same data; nothing random is involved.

**5. B.** Taught in 'Prompting techniques', theory part 3. A model tested on a question it has seen with its answer gets that point for free, and the score no longer measures what it does on new questions. Domingos's second lesson says the same for any learner: keep the test data apart.
*Why not the others:* A: models read repeated text without trouble. C: three examples add a few hundred tokens, far below the context window. D: covering both labels matters too, but it does not cure leakage.

**6. C.** Taught in 'Prompting techniques', theory part 6. With two changes at once, a better score cannot be pinned on either one, and one change could even hide the harm of the other. Changing one thing at a time is the idea behind an ablation (part 4 of this page), done while fixing a prompt.
*Why not the others:* A and B: no such limits exist; you could change everything at once, you would only learn nothing from it. D: prompts contain many instructions.

**7. C.** Taught in 'Thinking models and choosing a model', theory part 5. One answer of 24 is 1 ÷ 24 ≈ 0.042, about 4 percentage points. So 17 against 18 of 24 is a single answer, and only large differences mean something on such a small eval set.
*Why not the others:* A and B: those would need 100 or 50 answers. D: 12.5 points would be one answer of 8, if each question were asked only once.

**8. A.** Taught in 'Thinking models and choosing a model', theory part 5. When the best models all score near 100%, the benchmark cannot separate them any more, and the field moves to a harder one. Reading a paper, ask whether its benchmark still tells models apart.
*Why not the others:* B: that is contamination, a different limit of benchmarks. C: size has nothing to do with it. D: it is the opposite: saturated benchmarks are too easy.

**9. D.** Taught in 'Indexes and query plans', theory parts 2 and 3. `EXPLAIN` shows the plan the planner chose with its estimates; `EXPLAIN ANALYZE` runs the query and adds what really happened. An estimate is a claim; the actual run is the evidence. Comparing the two is the first check on a slow query, and the same habit is the heart of reading a paper.
*Why not the others:* A: it adds measured times, rows and loops, not formatting. B: `EXPLAIN` does not run the query at all. C: statistics are updated by the separate command `ANALYZE`, not by `EXPLAIN ANALYZE`.

**10. C.** Taught in 'Review: talking to a model', theory part 5. People who decide want the recommendation, then the numbers in units they use, then the risk. The retelling of a paper follows the same respect for the listener: the point first, the evidence next, the doubt at the end.
*Why not the others:* A: the inside of the model comes last, if at all. B: a table of every number leaves the work of deciding to them. D: the risk belongs in the answer, but after the recommendation and its numbers.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. C.** The first pass is a bird's-eye view of 5 to 10 minutes: title, abstract and introduction with care, then only the headings, then the conclusions, then a glance at the references. After it you can answer the five Cs and decide whether the paper deserves a second pass.
*Why not the others:* A: that is the slow habit the method replaces. B: the figures are the heart of the second pass. D: references get a glance in the first pass, and proofs are skipped even in the second.

**2. D.** "Review article" answers the **category**: the paper collects lessons from a field. So you expect experience, arguments and examples, and you do not expect a new experiment behind every claim, which changes how you weigh each one.
*Why not the others:* A: clarity is judged by reading, not by the venue. B: publication, even after review, does not make every claim right. C: it brings no new algorithm; its contribution is the lessons.

**3. C.** In the third pass you re-create the work under the authors' assumptions, challenge every assumption, and compare your version with theirs. That is how you find the paper's hidden assumptions and weak points. It takes a beginner four to five hours; in this course, the `scratch` library does it with code.
*Why not the others:* A and D: neither is the point of any pass. B: the abstract belongs to the first pass.

**4. A.** The paper calls it "a rule of thumb" and supports it with argument, not with an experiment. Its own Figure 2 adds a caveat, which the paper states: naive Bayes levels off at about 70%, because a model of fixed size can use only so much data.
*Why not the others:* B: the section on guarantees is about how many examples are needed, not about this rule. C: the paper knows nothing about Orbit. D: the Netflix Prize was won by stacked ensembles of over 100 learners, the opposite of a simple algorithm.

**5. B.** An experiment repeated 100 times, with error bars, is good evidence for what it tests: with few examples, a learner with strong but false assumptions can beat one with weak true ones. It was run on made-up data, so it does not tell you what happens on our orders: that needs a test on our data.
*Why not the others:* A: nothing in the paper is about late orders. C: made-up data is the right tool to control the true rule; it limits how far the result carries, it does not make it worthless. D: the figure shows the two learners behaving differently as data grows.

**6. A.** Taking the reasoning out cost 4 questions, taking the examples out cost 2: on this exam the reasoning matters more. But one question is 5 percentage points, so 2 questions is weak evidence, and 1 question (the role sentence) is noise.
*Why not the others:* B: the examples added 2 questions on top of the reasoning and made it shorter. C: they interact: the examples gained 1 question without the reasoning and 2 with it. D: a small ablation is weak, not useless; it says how large differences must be to count.

**7. D.** Reasoning after the answer scored about the same as no reasoning (6.1% against 6.5%), far below 14.3%. So the gain needs the reasoning to come first, where the answer can build on it. Our own rule from 'Prompting techniques', "answer last, not first", rests on the same idea.
*Why not the others:* A: the "dots" ablation gave the extra tokens without reasoning, and scored 6.4%. B: "equation only" scored 5.4%, below standard prompting on GSM8K. C: the ablation was designed to test exactly that guess, and the result is a finding, not a mistake.

**8. A.** The more prompts you score on the same questions, the more likely the best one is partly lucky: Domingos's 1,000 funds, of which at least one beats the market ten years running with a chance of 0.62. Score the winner on new questions before you trust its lead.
*Why not the others:* B: 18 of 20 is a normal score. C: length has nothing to do with it. D: peer review does not cure multiple testing either; only fresh data or a corrected test does.

**9. B.** `YYMM.NNNNN`: 22 is the year, 01 the month, 11903 the number within that month; `v6` is the sixth version. arXiv's moderators check that a paper fits its subject and has scholarly value; nobody checks that its results are right.
*Why not the others:* A: arXiv does no peer review, and the number is not a page. C: 2201 is year 22 and month 01, not a year. D: versions are the authors' own updates, not rejections.

**10. D.** The six parts give the interviewer what they listen for: that you read it, that you know its claims and their evidence, that you link it to your own work with a number, and that you have an opinion. Three minutes is about 390 words out loud.
*Why not the others:* A: reading the abstract shows nothing of your own. B: a list of sections has no evidence, no link and no opinion. C: formulas eat the three minutes; keep one if it matters, and say it in words.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Tell me about a paper you read recently. What did you like about it?

A model in the six parts (about three minutes out loud). Use it to check yours, not to learn it by heart: an interviewer asks one detail, and only your own reading survives it.

- **What it is:** "Pedro Domingos, *A Few Useful Things to Know About Machine Learning*, a ten-page **review article** in *Communications of the ACM*, 2012."
- **The problem:** "Textbooks teach algorithms, but much of what decides whether a project succeeds is **folk knowledge** that nobody writes down, so projects take longer than they should. He writes down twelve lessons."
- **Ideas with evidence:**
  - "Learning is three choices: **representation**, **evaluation**, **optimization**. The evaluation is a choice you make, not a given; his table lists accuracy next to precision and recall."
  - "**Generalization** is what counts: the test is new data, so keep test data apart from the start and do not tune on it. That one is experience, not an experiment, but every competition story backs it."
  - "Strong false assumptions can beat weak true ones when data is scarce. This one has an experiment: his Figure 2, 100 runs with error bars, where naive Bayes beats a rule learner up to 1,000 examples even though the true rule is a set of rules."
- **Where I saw it:** "On my late-delivery project, 6.77% of orders are late, so 'always on time' scores 93.23% accuracy and catches none. Lesson one in practice: accuracy was the wrong evaluation. And when I compared eight prompts on 20 questions, the best-of-eight result is exactly his **multiple testing** warning."
- **What I would question:** "It never mentions **class imbalance** or baselines, and it recommends random cross-validation; for orders in time I split by time instead, because a random split lets the model learn from the future. And some advice is from 2012: he calls deep representations a research frontier."
- **What I liked:** "It is short, plain, and every lesson turned into a check I now run. I reread it when a project goes wrong."

**For an AI role**, add or swap a recent paper. The chain-of-thought paper (Wei and others, 2022) works well: the claim (reasoning steps in the prompt raise accuracy on multi-step problems), the evidence (on GSM8K with LaMDA 137B, 6.5% to 14.3%), the **ablation** (equation only 5.4%, dots 6.4%, reasoning after the answer 6.1%, so the reasoning must come first and in words), your own replication in miniature (on Orbit's refund exam, removing the reasoning dropped 18 of 20 to 14), and what you would question (results on large models of 2022; the gains depend on the order of the examples, ± over five orders; today's thinking models do it on their own, at a cost in tokens you measured).

#### 2. How do you read research papers, and how do you keep up with the field?

- **Triage first.** Far more papers appear than anyone can read: arXiv listed 1,494 machine learning entries in five days of December 2026. I scan titles and abstracts from a few sources and pick a handful.
- **Three passes** (Keshav, 2007): a first pass of 5 to 10 minutes (title, abstract, introduction, headings, conclusions, references) to answer the **five Cs** (category, context, correctness, contributions, clarity) and decide; a second pass of up to an hour for the content and the figures (labeled axes, **error bars**, baselines, **ablations**), until I can retell it with its evidence; a third pass only for papers I will build on, where I re-create the work, often in code.
- **Read critically:** for every key claim, the evidence and its kind; compared with what, on which data, gap against noise, how many things were tried.
- **Write it down:** one short note per paper with a three-minute summary and my doubts. That is what I reread, and what I use in discussions.
- **Try the important ones:** a small reproduction on our own data tells me more than a second reading.

#### 3. What is an ablation study, and why does a paper need one?

- An **ablation** removes one component of a system, keeps everything else fixed, and measures again; the drop is that component's contribution. An **ablation study** is the table of such runs.
- **Why:** a new method usually changes several things at once. The main table shows the bundle beats the baseline; only the ablation shows which part is responsible. Without it, you might copy three changes when one does all the work, or keep a part that does nothing and costs latency.
- **Example from my work:** a prompt with solved examples and reasoning got 18 of 20 on a refund exam; without the reasoning 14, without the examples 16, without both 13. The reasoning carried most of the gain. The parts also **interact**: the examples added 1 question alone and 2 on top of the reasoning, because they taught the shape of the reasoning.
- **Example from a paper:** the chain-of-thought paper removed the words (equation only), the reasoning (dots of the same length), and the order (reasoning after the answer); none recovered the gain, which located it in step-by-step reasoning written before the answer.
- **Read it with care:** compare the drops with the noise (one question of 20 is 5 points), ablate from the full system, and ask about parts that were never ablated.

#### 4. A paper says its new method improves accuracy by two points. How do you decide whether to use it at Orbit?

- **Compared with what?** Two points over which baseline, and is that baseline strong and fairly tuned? On our late orders, accuracy itself is suspect: doing nothing scores 93.23%.
- **On which data?** Is their data like ours: tables or text, the share of rare classes, examples ordered in time? A trick tested on different data may gain nothing on ours.
- **Is two points real?** How large is the test set, how many runs, are there error bars or a statistical test? How many variants did they try before reporting the best (**multiple testing**)?
- **What causes the gain?** Is there an **ablation**? Maybe one cheap part gives most of it.
- **What does it cost?** Training time, serving latency, complexity, people's time to maintain it.
- **Then test it ourselves:** a small experiment on our own data, with our time-based split, against our current baseline and model, on the metric the business cares about (late orders caught, not raw accuracy). Adopt it only if the gain survives, and write the decision down with its numbers.

#### 5. Which lesson from Domingos's paper have you seen in your own work?

- **Evaluation is a choice** (lesson 1): on Orbit's orders, 6.77% arrive late, so "always on time" scores 93.23% accuracy and catches none. I now report every model next to the baseline and next to the late orders it catches, and later with precision and recall.
- **It's generalization that counts** (lesson 2): I set aside an exam the model never sees. Here I went beyond the paper: it suggests random splits, but orders change over time, so the exam is the newest orders, which is how the model will be used.
- **Overfitting has many faces** (lesson 4): choosing the best of eight prompts on the same 20 questions is a small case of multiple testing; the winner needs fresh questions before I trust its lead.
- Pick one, tell it with the number, and say what you changed because of it.

---

<!-- nav:start -->
**Previous:** [025 · Drill: two numbers that add up](025-drill-two-numbers-that-add-up.md) · **Next:** [027 · Review: the whole loop, small](027-review-the-whole-loop-small.md) · [Phase 02: One model, end to end](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant answers from the handbook and shows where it found the answer.* (The whole RAG pipeline, in 6 iterations)
<!-- nav:end -->
