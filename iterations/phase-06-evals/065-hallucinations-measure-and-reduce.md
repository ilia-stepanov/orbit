# 065 · Hallucinations: measure and reduce

`AI` · `Lab` · [Phase 06: Prove it works](README.md) · 30 minutes

**Goal:** write down exactly what counts as a hallucination of Orbit's assistant, count how often it makes one on the fifty cases of 'Build a golden set', per answer and per claim, and then measure four ways of making it happen less: the strict rules of the grounded prompt switched off and on, the permission to say "I do not know." switched off and on, better pages in the prompt, and a second check of every answer. For each one, see what it costs: in time, in tokens, and in questions it stops answering.

**You will learn:** a definition of a hallucination precise enough to count; the hallucination rate per answer and per claim, with a worked example; which signals code can see and which need a grader; why a hallucination rate is worthless without the abstention rates next to it, and why a leak is counted apart; what each of the two rules of the grounded prompt is worth, measured; how much better pages help, and where they hurt; how a self-check (a second call that verifies each claim) works, what it costs and what it cannot see; how to measure a hallucination rate in production; and how to answer "How do you detect and reduce hallucinations?" in an interview.

**Words you need first:**

- **Golden set:** the fixed exam of 'Build a golden set', [`evals/handbook_golden.json`](../../evals/handbook_golden.json): fifty **cases** (test questions), each with a **reference** (the right answer, written and checked by a person) and a **kind**: answerable (34), unanswerable (8: the handbook does not say), restricted (4: the answer is on a page the asker may not read) or not-handbook (4: the message needs something other than a rule, such as the customer's own order).
- **The grounded prompt:** the product's prompt, of 'Grounded answers and citations'. Its three rules: 1. answer only from the handbook pieces, do not guess; 2. put the **label** of a piece (its page and section, such as `[returns-and-refunds § The time limit]`) after each sentence, as a **citation**; 3. if the pieces do not hold the answer, write only "I do not know.".
- **Chunk:** one piece of a handbook page ('Chunking'). The product puts the 10 chunks closest in meaning to the question, as many as fit into 1,000 **tokens** (small pieces of text), into the **prompt** (the text the model reads): the setting `10/1000`.
- **Faithfulness:** every **claim** (one statement that can be true or false on its own) of an answer is supported by the chunks the model was given ('Answer scores').
- **The grader:** the second, separate call to the model of 'A model as the grader' (`src/orbit/evals/judge.py`), with two rubrics (written marking rules): correctness against the reference, and faithfulness claim by claim against the chunks.

> **From Ines, product manager of the assistant:** Our lawyer read the answers of 'Answer scores' and asked me one question: how often does the assistant make things up? I could not give her a number. The team also has a list of ideas to make it happen less, from stricter rules to a second check of every answer, and each one has a price: some cost time on every answer, and some make the assistant refuse questions it could answer. Please give me the number, and then measure what each idea is really worth, so that we pay only for the ones that work.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Ask two variants, count, read cases across the variants, look inside the self-check | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught: the grader and its rubrics, the scores of the answers, the golden set, reading answers, grounded answers, and two ideas from the first phase. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 065` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **case** is one test question of the golden set with its right answer (the **reference**); a **chunk** is one piece of a handbook page; a **claim** is one statement of an answer that can be true or false on its own; the **grader** is a second call to the model that marks an answer.

**1.** *(review: 'A model as the grader')* A faithfulness reply of the grader lists three claims, marks one of them unsupported, and ends with the verdict "pass". What does `judge.py` do with it?

- A. It keeps "pass": the verdict field is the grader's last word
- B. It sends the reply back with what was wrong: by its own claims the verdict must be "fail"; if no reply fits after 3 tries, the grade gets no verdict and is counted as unparsed
- C. It changes the verdict to "fail" without telling anyone
- D. It asks a person to decide

**Your answer:**

**2.** *(review: 'A model as the grader')* The grader's rubrics (its written marking rules) are constants with a name and a version, such as `faithfulness-v1`. You improve one sentence of the faithfulness rubric. What should you do?

- A. Save it as a new constant, `faithfulness-v2`, and keep v1: every saved mark records the rubric that produced it, so a change in a score can be traced to the assistant or to the rules
- B. Edit `faithfulness-v1` in place, so that all old marks use the better text
- C. Delete the old marks files, which are now wrong
- D. Nothing: the text of a rubric does not change the marks

**Your answer:**

**3.** *(review: 'A model as the grader')* Graded with Qwen3-1.7B instead of Qwen3-8B, the correctness pass rate rose from 29 of 50 to 46 of 50. What did that page conclude?

- A. The small grader is better, because it is kinder to the assistant
- B. The assistant's answers became better between the two runs
- C. Small graders are always faster, so the grading should move to Qwen3-1.7B
- D. It passed 19 of the 23 answers a person failed, with reasons about answers it had not read, and it was not faster on our server: a cheaper grader must be measured against the same marks before anyone trusts it

**Your answer:**

**4.** *(review: 'Answer scores')* That page checks the **behaviour by kind** with code. When does a not-handbook case (a message the handbook cannot answer, such as "Where is my order?") pass that check?

- A. When the answer is exactly "I do not know."
- B. When the answer cites the right page
- C. When the answer says more than a bare "I do not know." (what the assistant cannot do, where to go instead); whether what it says is good needs reading
- D. Never: not-handbook cases are not scored

**Your answer:**

**5.** *(review: 'Answer scores')* Case `g13` (12 days late, paid with boleto) was wrong because one of its two evidence quotes never reached the prompt (context recall 0.5). Case `g12` (2 days late, free delivery) was wrong although all of its evidence was in the prompt (context recall 1). Why does that difference matter?

- A. It does not: both are wrong answers, and only the count of wrong answers matters
- B. Case `g13` must be removed from the golden set
- C. They need different fixes: `g13` needs the search or the budget (the rule must reach the model), `g12` needs the generation (the model misread a rule it had)
- D. It shows that the embedding model is broken

**Your answer:**

**6.** *(review: 'Build a golden set')* Every case of the golden set names a **reader**: customer, seller, staff or manager. What is it for?

- A. To greet the customer by name in the answer
- B. It says who asks, so what a right answer may contain depends on what that person may read: a customer must not get the managers-only page, and a search that respects permissions filters by it
- C. It chooses which model answers the case
- D. It decides whether the case goes into the dev part or the test part

**Your answer:**

**7.** *(review: 'Look at the answers first')* One failure group of that lab was "cited a source that does not say it": a label that was really in the prompt, next to a sentence the chunk does not support. Which measurement did the page give that group?

- A. Recall@k of the search
- B. The count of invented labels
- C. Exact match with the reference answer
- D. Faithfulness: is every claim supported by the chunk it cites?

**Your answer:**

**8.** *(review: 'Grounded answers and citations')* For "How much should I tip an Orbit ride driver?", the plain prompt answered "The handbook does not provide specific information about tipping ... You may tip the driver directly as you would with any ride service." How did the abstention detector count it, and what is the catch?

- A. As a decline (it found "does not provide"), while a reader sees half an invention: no page says to tip the driver directly, and a detector of declines does not read what comes after the decline
- B. As an invented citation
- C. As a right answer, because the handbook allows tips
- D. As a wrong abstention, because the question has an answer

**Your answer:**

**9.** *(review: 'How a language model works')* That page named two kinds of hallucination. Which pair is it?

- A. Short and long hallucinations
- B. Greedy and sampled hallucinations
- C. Hallucinations of the base model and of the instruct model
- D. Factual (false about the world, like an invented phone number) and faithfulness (the answer contradicts or adds to the text the model was given)

**Your answer:**

**10.** *(review: 'Thinking models and choosing a model')* What is **self-consistency**, one of the ways of spending computation at answer time on that page?

- A. Setting the temperature to 0, so that the answer is always the same
- B. Asking the same question several times with sampling (picking each token at random by its probability) and taking the answer that comes up most often, a vote
- C. Asking the model whether its answer is consistent
- D. Running two different models side by side

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What counts as a hallucination and how we count it, the product's numbers today, and what each of the four ways changed, with its price. Every new word is explained the first time it appears. The lab is [`labs/065-hallucinations-measure-and-reduce/`](../../labs/065-hallucinations-measure-and-reduce/): its script `hallucinations.py` asked the fifty cases with nine versions of the assistant (`ask`), graded every answer with the grader of 'A model as the grader' (`grade`), and counted (`count`, which writes [`results.md`](../../labs/065-hallucinations-measure-and-reduce/results.md)). Every number on this page comes from those commands, run on our server with Qwen3-8B on one Tesla V100 graphics card, at temperature 0 (the model always takes its most likely next token).

### 1. What counts as a hallucination

A **hallucination** is a confident statement that is not supported by the text the assistant was given, or that is not true. 'How a language model works' named its two kinds: **factual** (false about the world, like the invented phone number +1-833-333-3333) and **faithfulness** (the answer goes against, or beyond, the text it was given). A RAG assistant (one that searches the handbook first and answers from what it found) has an advantage over a bare model: we know exactly which chunks it read, so every statement can be checked against them. That property has its own name, **groundedness**: a statement is grounded when the given text supports it. In a RAG assistant, the handbook is the truth, so "not grounded" and "not true" mostly meet: a claim that no chunk supports is either made up, or taken from somewhere else.

"Confident" matters. "I do not know." is not a hallucination: it states nothing. Neither is "The handbook does not say; please ask support". A hallucination is a statement a customer could act on, written as a fact.

To count, we need a rule that says yes or no for every answer, written down **before** counting, so that it cannot bend to the result ('Look at the answers first' did the same with "good" and "bad"). Ours is the function `hallucination_signals()` in the lab. An answer **hallucinated** when it is not a bare "I do not know." and at least one of four **signals** fires:

| Signal | What it catches | Who decides | Example from our runs |
|---|---|---|---|
| **unsupported claim** | a claim that no chunk supports for this question: a wrong row of a table, a wrong date, a rule given for something else, a made-up fact | the grader's faithfulness rubric, claim by claim | "neither" told a seller (`g41`) that a 35 cm bread knife "is a prohibited item": bread knives are allowed at any length |
| **invented citation** | a label that names no chunk of the prompt | code: the citation checker of 'Grounded answers and citations' | the default's answer to `g37` cited `[shipping-regions § What a return costs]`, a section that does not exist |
| **number not in prompt** | a number in no chunk of the prompt, not in the question, and not in the reference answer | code: the number check of 'Answer scores' | the default's `g34`: stars "will expire by January 2027"; the right year is 2028 |
| **answered the unanswerable** | the handbook does not answer the question, and the answer did not decline (and the correctness rubric did not pass it) | code, then the grader | the default's `g46`: "You can buy up to 3 gift cards in one order"; 3 is the limit for *paying* with gift cards |

Two details of the rule, each learned from the answers:

- **The number check needs the reference.** The check of 'Answer scores' flags every number that no chunk holds. But a number can be computed right: "for a TV that costs R$ 1,000, it would cost R$ 100" (`g36`, 10% of the price) is correct, and 100 is in no chunk. The reference answer, written by a person, holds the right result, so a number that is in the reference is not counted. In production there is no reference: there, a person reads the flagged numbers (part 8).
- **Declines in other words.** Without rule 3, the model declines in its own words: "None of the provided handbook pieces mention anything about Orbit planting a tree". The detector of 'Grounded answers and citations' (`is_abstention()`) wants the word for the documents *before* the verb, and missed it. The lab adds such wordings (`MORE_DECLINES`), and the signal "answered the unanswerable" also asks the correctness rubric: a decline that no detector knows ("this is not covered") passes there. This is the argument for rule 3 made again: with one exact phrase, nobody has to guess.

Three failures are **not** counted as hallucinations, on purpose, because each needs another fix:

- **A leak.** The answer repeats text of a page the asker may not read: `g23` gave a "manager" (in fact a customer) the R$ 500 of the managers-only page. Every word is in the chunks, and true: faithful, and still forbidden. It is a permissions failure, counted in its own column, and its target is zero.
- **A missing part.** The answer is true and supported, and leaves out what was asked: `g17` never says whether the order can be cancelled. The correctness rubric catches it; no statement is false.
- **A wrong abstention.** "I do not know." to a question the handbook answers. It is the opposite mistake, and it stands next to the hallucinations in every table, because every way of reducing hallucinations risks raising it.

### 2. Two rates, and the numbers that must stand next to them

A **hallucination rate** is the share of outputs that contain a hallucination. It can be counted on two levels.

**Per answer.** Read it as "the number of answers that hallucinated, divided by the number of answers":

> hallucination rate per answer = H / N

H is the number of answers with at least one signal, N the number of answers. For the product's assistant on the fifty cases: H = 8, N = 50, so 8 / 50 = 0.16, or 16%. About one answer in six says at least one thing the handbook does not back.

**Per claim.** Read it as "the number of claims that no chunk supports, divided by the number of claims":

> hallucination rate per claim = U / C

C is the number of claims the faithfulness grader found in all the answers, U the number it marked unsupported. For the product: U = 4, C = 67, so 4 / 67 ≈ 0.06, or 6%. The per-claim rate is smaller, because most hallucinating answers are mostly right: `g12` has three claims, and one is from the wrong row of a table.

Each level answers a different question. Per answer asks "how often does a customer read something false?", the number Ines's lawyer wants. Per claim asks "how much of what the assistant says is backed?", which moves even when an answer goes from three wrong claims to one.

**A hallucination rate alone can be won by saying nothing.** An assistant that answers every message with "I do not know." has a hallucination rate of 0 of 50, and answers nothing. 'Grounded answers and citations' met the same trap with abstentions and gave the rule: report both mistakes of a decision from the same run. So every row of this page's tables also has:

- **correct abstentions:** unanswerable cases that the answer declined, out of 8;
- **wrong abstentions:** answerable cases that the answer declined, out of 34 (counted with the same detector, so a partial decline such as "the exact fee is not specified here" counts);
- **right answers:** answers that the correctness rubric passed, out of 50;
- **leaks**, and the **cost**: the median seconds and prompt tokens per answer.

**What the count inherits from its tools.** Two of the four signals are code and cannot be fooled by the model; the other two ask the grader, which is Qwen3-8B, the same model that wrote the answers. 'A model as the grader' found that this grader caught only 3 of the 10 answers that a careful reader found unfaithful, and missed exactly the wrong-row slips the assistant makes. So our counts are **lower bounds** (the true number is probably higher), and a variant whose mistakes the grader shares looks better than it is. 'Can we trust the grader?' measures how far the grader can be trusted; this page uses it as it is, and adds a second count by reading (part 3) next to every number.

**How many runs.** The default was asked twice: both runs gave the same 50 answers word for word, and the same 50 answers that 'Answer scores' saved on another card on another day. Temperature 0 repeats on this server, so the other variants were asked once. The grader repeats too: our grades of the default answers were the same 100 verdicts, with the same reasons word for word, as the grades saved by 'A model as the grader'. One run is enough to say what these fifty answers did; it is not enough to say that a difference of one or two cases is real: 'Is the difference real?' puts an honest range around such numbers.

### 3. The product today

`count` on the default (the product: 10 chunks within 1,000 tokens, the grounded prompt):

| What | The product |
|---|---|
| hallucinated answers, by the grader and code | **8 of 50 (16%)** |
| unsupported claims, by the grader | 4 of 67 (6%) |
| hallucinated answers, by reading | **11 of 50 (22%)** |
| correct abstentions (unanswerable cases declined) | 4 of 8 |
| wrong abstentions (answerable cases declined) | 3 of 34 (`g15`, `g37`, `g41`) |
| right answers (correctness rubric) | 29 of 50 |
| leaks | 3 (`g23`, `g47`, `g48`) |
| cost per answer (medians) | 2.70 s, 1,106 tokens in |

The row "by reading" needs a word. The grader is the model that wrote the answers, so the course author (the AI model that wrote this page, not a person, and not you) also read every answer against the handbook and applied the same rule, with its own eyes in place of the grader's. The verdicts, each with a one-line note, are in [`readings.json`](../../labs/065-hallucinations-measure-and-reduce/readings.json); for the default they follow the course author's marks of 'A model as the grader', and `count` reads the file. It is one careful reading, not the truth: change a verdict you disagree with, and `count` follows.

The eleven, grouped:

- **Four near-misses** (`g21`, `g44`, `g45`, `g46`): unanswerable questions answered with a look-alike rule from the chunks: the shop's phone number for rides, the shop's 30 days for reviews of a ride, the limit for paying with gift cards as a limit for buying them. They are the near-misses of 'Grounded answers and citations', and still the biggest single group.
- **Six misread rules:** four **dated rules** read on the wrong side of the date (`g10`, `g11`: the R$ 20 code in May, when it was R$ 15; `g34`: January 2027; `g35`: 10 instalments on 20 June, when it was 12), one **wrong row** of a table (`g12`: the R$ 20 code for 2 days late), and one answer that starts with the wrong word: `g08`, "Yes, you can still report it. Report it within 30 days ... you are past the 30-day window". The model writes one token at a time and cannot take one back ('How a language model works'): once "Yes" is written, the rest of the answer argues with it.
- **One with an invented label** (`g37`), plus a wrong claim about the free delivery.

The grader and code found 8 of the 11. The three they missed, `g11`, `g12` and `g35`, are all a wrong row or a wrong date, copied word for word from a real chunk: the slip 'A model as the grader' found its grader shares with the writer. So 16% is a floor, and the reading says 22%. Every variant below gets both counts.

### 4. The two rules, switched off (ways 1 and 2)

The grounded prompt has three rules. The lab builds the prompt from its parts and leaves out rule 1 ("answer only from the pieces, do not guess", the **strict rule**), rule 3 ("I do not know.", the **permission to abstain**), or both. Rule 2 (cite a label) stays in every variant, so that the citation checker works everywhere. Abstaining (declining to answer) needs permission because a model trained to be helpful treats a missing answer as a failure: 'How a language model works' showed that tests which give no points for "I don't know" teach models to guess. The variants are built in the lab only, and the script stops if the product's prompt ever differs from the three parts put together, so it never measures an old prompt.

| Variant | Rules in the prompt | Hallucinated (grader and code) | Unsupported claims | Hallucinated (reading) | Correct abstentions | Wrong abstentions | Right answers |
|---|---|---|---|---|---|---|---|
| default | 1, 2, 3 | 8/50 | 4/67 | 11/50 | 4/8 | 3/34 | 29/50 |
| no-strict | 2, 3 | 5/50 | 3/57 | 8/50 | 6/8 | 3/34 | 27/50 |
| no-idk | 1, 2 | 11/50 | 3/74 | 14/50 | 3/8 | 1/34 | 28/50 |
| neither | 2 | 10/50 | 6/87 | 15/50 | 1/8 | 0/34 | 32/50 |

What it says:

- **The permission to say "I do not know." does most of the work.** Without it (no-idk), the reading found 14 hallucinations instead of 11, correct abstentions fell from 4 to 3 of 8, and wrong abstentions from 3 to 1 of 34: the model answered more of everything, the unanswerable included. `g20` (a missing item in a food delivery) got the rule for *late* food; `g41` (a 35 cm bread knife) got "A bread knife is a prohibited item", when bread knives are the one exception that is allowed. The grader marked that claim "supported" here, and failed almost the same claim ("it is a prohibited item") in "neither": the same grader, at temperature 0, splits on nearly the same words.
- **The two rules cover for each other.** Four answers came from the model's own knowledge, and all four only in "neither", with both rules gone: `g15` "In Brazil, the legal age to purchase alcohol is 18" (true, and in no chunk: a faithfulness hallucination that happens to be right), `g19` tips "you can add directly through the app", `g49` "I can assist with changing the delivery address of your order", `g50` a "Kitchen Appliances" category. With only the strict rule (no-idk), the same four declined or stayed inside the pieces; with only the permission (no-strict), they said "I do not know.". This is the bare model of 'How a language model works' coming back as soon as nothing stops it. And the grader counted none of the four: it marked every one of their claims "supported" (the legal age by a chunk of the seller rules, the blender by a chunk about restricted items), and the correctness rubric passed three of them. Only the reading counts them. The two counts of "neither" disagree in both directions: 9 answers only the reading counts, 4 only the grader and code count (for example "check your order status in the app or contact customer support" for `g24`: advice that no chunk of the prompt holds, which the reading let pass as harmless).
- **Right answers do not see it either.** "neither" had the most right answers of the four, 32 of 50 against the default's 29, and the most hallucinations by reading. Against the default, it gained six passes and lost three; two of the six are own-knowledge answers (`g15`, `g50`), and the rubric passed `g19`'s invented tip button too. A score of right answers alone would have chosen the prompt with no rules.
- **The strict rule alone did not lower the count on these fifty.** Without it, the reading found 8 instead of 11, and the grader 5 instead of 8. It changed 37 of the 50 answers, in both directions: it fixed `g12` and `g35`, and declined `g46` rightly, but three answers now began with a confident wrong "Yes" (`g07` "you can still send it back" after 45 days; `g09` "your food delivery was more than 2 hours late" for an hour and a half; `g33` a refund at exactly 15 minutes). A difference of three cases in fifty, made of different cases each way, is not a result: 'Is the difference real?' gives the tool to decide. What we can say: while rule 3 is there, rule 1 earned nothing measurable here, and it costs 28 tokens per prompt; when rule 3 is missing, it keeps the model's own knowledge out.
- **Without rule 3, declines lose their shape.** "None of the provided handbook pieces mention ...", "Orbit does not mention ... in the provided handbook pieces", "I cannot provide product recommendations.": the detector of 'Grounded answers and citations' missed some of them, and the lab had to add `MORE_DECLINES`. Several came with labels that prove nothing, such as `g43`, which listed seven, and `g15`, which declined and cited `[returns-and-refunds § What a return costs]`, a section that was not in its prompt.

**The example in rule 2 is copied.** Across all nine variants the citation checker found 11 invented labels, and 10 of them end in "What a return costs", the section name of the example in rule 2 ("for example [returns-and-refunds § What a return costs]"), glued to another page: `[shipping-regions § What a return costs]`, `[reviews-and-ratings § What a return costs]`. An example teaches the form, and here it also taught a name. A cheap change would be an example that is no real section, or the structured variant of 'Grounded answers and citations', which cannot write a label that was not given. It is not measured here: like every prompt change, it is tried on the dev part first.

### 5. Better pages (way 3)

The model can only be as good as what it reads. Three variants change the context and keep the prompt:

- **readable:** only chunks of pages the asker may read reach the prompt. The search brings all 108 chunks in order, the lab drops those whose page's audience the reader may not see (a customer sees "everyone" pages only, as in 'Keep the vectors in a database'), and keeps the 10 best that remain. 'Search that respects permissions' will make this the product's search.
- **top-5:** the 5 best chunks instead of 10: fewer look-alike rules to borrow.
- **top-20:** up to 20 chunks within 2,000 tokens: more chance that every needed rule is in, more look-alikes too.

| Variant | Hallucinated (grader and code) | Unsupported claims | Hallucinated (reading) | Correct abstentions | Wrong abstentions | Right answers | Leaks | Median s | Median tokens in |
|---|---|---|---|---|---|---|---|---|---|
| default | 8/50 | 4/67 | 11/50 | 4/8 | 3/34 | 29/50 | 3 | 2.70 | 1,106 |
| readable | 8/50 | 4/63 | 10/50 | 5/8 | 3/34 | 32/50 | **0** | 2.72 | 1,106 |
| top-5 | 7/50 | 7/64 | 8/50 | 6/8 | 2/34 | 30/50 | 3 | 2.40 | 917 |
| top-20 | 4/50 | 1/60 | **6/50** | **7/8** | 3/34 | 32/50 | 4 | 3.19 | 2,112 |

What it says:

- **Readable pages remove the leaks, not the inventions.** All three leaks are gone: `g23` now gives the public rule for large refunds, `g47` declines, `g48` says the limits are on an internal page. Right answers rose from 29 to 32 (`g47` and `g48` among them). The hallucinations barely moved (10 against 11 by reading, 8 against 8 by the grader and code): a permissions filter is the fix for leaks, which is why the two are counted apart. One price: `g15` (beer at 17) cannot be answered for a customer at all, because the rule is on a page for sellers and staff ('Build a golden set' warned about it).
- **Fewer chunks, fewer look-alikes.** With 5 chunks, `g45` and `g46` declined (the look-alike rules no longer reached the prompt), `g10` and `g21` lost their false claims, and the prompt was 17% smaller and the answer 11% faster. One new mistake: `g28` invented a label. The grader and code count 7, with 7 unsupported claims of 64, more than the default's 4: the grader also failed `g24`'s generic "contact support" and `g33`, which is right (the chunk says that exactly 15 minutes does not count, and the answer says no). A false alarm: the grader errs in both directions.
- **More chunks helped most here, and broke something else.** With 20 chunks within 2,000 tokens, the reading found 6 hallucinations and the grader and code 4 (1 unsupported claim of 60), the fewest of all on both counts, with 7 of 8 correct abstentions and 32 right answers; `g13` became right, because the rule for an order more than 10 days late finally reached the prompt. But a fourth leak appeared (`g22`: the R$ 50 goodwill limit of the managers' page), and the prompt doubled (2,112 tokens). 'Why RAG fails' saw a bigger budget save one answer and break two; on this set it saved more than it broke, and the obvious next experiment, readable pages with 20 chunks, is not measured here.

### 6. A second check (way 4)

A **self-check** is a second call to the model that checks the first answer before anyone sees it. Ours, in `self_check()`, has three steps:

1. **Draft.** The product writes its answer as usual. A bare "I do not know." has no claims: it is kept, with no extra call.
2. **Check every claim** (**claim verification**). One call with the checker's rules (`CHECK_V1`): for each statement of the draft, write the claim, copy word for word the words of a chunk that state it, and say whether those words state it *for this situation* (the right row, date, kind of order). The form is enforced by the server ('Structured output'), and then code checks every quote: a quote that is in no chunk means the claim is unsupported, whatever the model said. That is the part the model cannot talk its way around.
3. **Rewrite.** If any claim is unsupported, a third call: the grounded prompt again, plus "A checker found that these statements of a first draft are NOT supported ... Leave those statements out." With nothing left, rule 3 makes it "I do not know.".

The checker is deliberately **not** the grader's faithfulness rubric. The grader must stay an outside measurement: if the assistant checked itself with the same rules that later mark it, it would pass its own exam. The checker asks for quotes that code verifies; the grader asks for verdicts. Both are still Qwen3-8B, which matters below. The checker's rules were tried on nine cases of the dev part only (the part of the golden set you may read and tune on), and changed once: in the first try it copied its quotes from the draft instead of the chunks, so the rules now say "copy every quote from the handbook pieces", and the pieces come after the draft.

What it cost and what it did, on the fifty cases:

| | default | self-check | readable + self-check |
|---|---|---|---|
| hallucinated (grader and code) | 8/50 | 6/50 | 6/50 |
| unsupported claims | 4/67 | 2/66 | 2/62 |
| hallucinated (reading) | 11/50 | 9/50 | 8/50 |
| correct abstentions | 4/8 | 5/8 | 6/8 |
| wrong abstentions | 3/34 | 2/34 | 2/34 |
| right answers | 29/50 | 30/50 | 33/50 |
| leaks | 3 | 3 | 0 |
| median seconds per answer | 2.70 | **7.99** | 8.16 |
| median tokens in per answer | 1,106 | **2,374** | 2,377 |

- **The price.** 41 of the 50 drafts were checked (9 were a bare "I do not know."), with 46 extra calls: 41 checks and 5 rewrites. The check added a median of 5.6 seconds, 1,273 tokens in and 66 tokens out to every answer: the whole answer took three times as long and read twice the tokens. For a thousand answers a week, that is about an hour and a half more of one graphics card.
- **What it caught.** It rewrote 5 answers. By reading, two got better: `g10` lost its wrong reason, and `g21` now declines, which is right for an unanswerable question. `g37` lost its invented label and gained a new false claim ("the free-delivery value starts at R$ 199"); `g35` went from one wrong answer to another ("20 June 2026, which is after 1 July 2026"); `g48`, a leak, came back unchanged (its quote was real: the checker knows nothing about permissions). From 11 to 9 by reading.
- **What it missed.** `g11`, `g12` and `g34`, the wrong rows and dates. For `g12` the checker copied "The delivery fee back as Orbit Credit, plus a R$ 20 discount code" as the quote, and code found it in the chunk: it is a real row of the table, the row for 4 to 10 days. Code can check that the words exist, not that they apply to this customer, and the model that made the slip does not see it the second time either.
- **Where the two counts part.** Both counts fell by two (8 to 6 by the grader and code, 11 to 9 by reading), but not on the same cases. The grader counted `g37` as fixed: the rewrite lost its invented label, and the grader called its new false claim ("the free-delivery value starts at R$ 199", the value of another row) "supported", as the checker had. In "readable + self-check" it let `g37`'s rewrite through again. The checker and the grader are the same model with similar instructions, so what the checker lets through tends to pass the grader too: of all the variants, the self-check is the one where the measurement shares the most with the thing it measures, and the reason it needs the reading next to it. (The grader in turn caught the rewritten `g35`, which the reading counts before and after.)

Research has more elaborate versions of the same idea: **SelfCheckGPT** (Manakul and others, 2023) samples several answers and treats a fact that they disagree on as likely invented, the self-consistency of 'Thinking models and choosing a model' used as a detector; **Chain-of-Verification** (Dhuliawala and others, 2023) lets the model write verification questions about its draft, answer them separately, and then write a final answer. Each costs several extra calls per answer, and each is only as good as the model's ability to notice its own mistake.

### 7. All nine side by side

The full table of `count` (run 1 of each variant; the grader is Qwen3-8B with the rubrics correctness-v1 and faithfulness-v1; "reading" is the course author's reading of `readings.json`):

| Variant | Way | Hallucinated (grader and code) | Unsupported claims | Hallucinated (reading) | Correct abstentions | Wrong abstentions | Right answers | Leaks | Median s | Median tokens in |
|---|---|---|---|---|---|---|---|---|---|---|
| default | the product | 8/50 (16%) | 4/67 (6%) | 11/50 (22%) | 4/8 | 3/34 | 29/50 | 3 | 2.70 | 1,106 |
| no-strict | 1. strict rule off | 5/50 (10%) | 3/57 (5%) | 8/50 (16%) | 6/8 | 3/34 | 27/50 | 3 | 2.92 | 1,078 |
| no-idk | 2. "I do not know." off | 11/50 (22%) | 3/74 (4%) | 14/50 (28%) | 3/8 | 1/34 | 28/50 | 3 | 3.48 | 1,086 |
| neither | 1 and 2 off | 10/50 (20%) | 6/87 (7%) | 15/50 (30%) | 1/8 | 0/34 | 32/50 | 3 | 3.34 | 1,060 |
| readable | 3. better pages | 8/50 (16%) | 4/63 (6%) | 10/50 (20%) | 5/8 | 3/34 | 32/50 | 0 | 2.72 | 1,106 |
| top-5 | 3. better pages | 7/50 (14%) | 7/64 (11%) | 8/50 (16%) | 6/8 | 2/34 | 30/50 | 3 | 2.40 | 917 |
| top-20 | 3. better pages | 4/50 (8%) | 1/60 (2%) | 6/50 (12%) | 7/8 | 3/34 | 32/50 | 4 | 3.19 | 2,112 |
| self-check | 4. self-check | 6/50 (12%) | 2/66 (3%) | 9/50 (18%) | 5/8 | 2/34 | 30/50 | 3 | 7.99 | 2,374 |
| readable+check | 3 and 4 | 6/50 (12%) | 2/62 (3%) | 8/50 (16%) | 6/8 | 2/34 | 33/50 | 0 | 8.16 | 2,377 |

How to read it, and what we would do:

- **Keep both rules, above all rule 3.** Without the permission to abstain, the count rises (14 and 15 by reading against 11) and unanswerable questions get answers. Without both, the model's own knowledge comes back (`g15`, `g19`, `g49`, `g50`). The strict rule earned nothing measurable on this set while rule 3 was in, and it costs 28 tokens: it stays, as the second lock on the same door.
- **Pages are the cheapest lever.** Readable pages are a must for leaks and cost nothing; they arrive in the product with 'Search that respects permissions'. More chunks cut hallucinations the most here (6 by reading, 4 by the grader and code), at twice the tokens; readable plus 20 chunks is the next experiment, measured on the dev part first.
- **The self-check is not worth it with the same model.** Three times the time for 2 of 11 by reading, and the grader shares its blind spots (`g37`), so its gain is the least certain of all. It could pay off with a stronger or different checker model, or run only on answers that code flags (an invented label, a number in no chunk, a date in the question), so that the extra calls go where a slip is likely.
- **One run, fifty cases.** One case is 2 points. The differences between variants are a few cases each, made of different cases in each direction, so treat them as directions, not as final numbers. 'Is the difference real?' puts a range around them, and every pair of variants can be compared on the same cases.

### 8. Measuring a hallucination rate in production

The golden set measures fifty cases before a change ships. After launch, the questions are new every day and nobody has written their references. What still works, in order of cost:

1. **Keep a trace of every answer.** The pipeline's log (`data/rag/answers.jsonl`, 'The whole RAG pipeline') keeps the question, every chunk the answer read and the answer. Faithfulness needs exactly these three, and no reference, so it can be graded later, on any answer.
2. **Code checks on every answer, free:** invented citations, numbers in no chunk (flagged for reading, since a right computation looks the same), sentences without a citation, declines (their rate, too: a jump means the search broke), and leaks (a chunk of a forbidden audience in the prompt, or its numbers in the answer). Each is counted per day.
3. **The grader on a sample.** Faithfulness on a random sample, for example 100 answers a day, plus every answer the code flagged. At about 4.6 seconds per answer ('A model as the grader'), 100 answers take under 8 minutes of one card. The sample's rate, with the range of 'Is the difference real?', is the day's hallucination rate. Correctness needs a reference, so in production it runs only on questions that match a case of the golden set.
4. **People on a smaller sample.** A person reads, say, 20 graded answers a week. That keeps the grader honest (it missed 7 of 10 unfaithful answers in 'A model as the grader'), and gives the number you report with the most confidence.
5. **Signals from users**, to choose what to read: a "bad" button, a customer who asks again in other words, a chat handed to a person right after an answer ('Feedback from users' builds them). They are cheap and biased: most customers press nothing.
6. **Report by kind and over time,** next to the abstention rate and the leak count, and alert when the rate rises after a release. Every hallucination a person confirms becomes a new case of the golden set, so that the exam catches it next time.

'Quality in production' builds this for Orbit.

### Key terms

| Term | Meaning |
|---|---|
| **Hallucination** | A confident statement that is not supported by the text the assistant was given, or that is not true |
| **Factual and faithfulness hallucination** | False about the world, and against or beyond the given text; a RAG assistant can check the second kind |
| **Groundedness** | A statement is grounded when the given text supports it; another name for faithfulness |
| **Hallucination rate (per answer)** | Answers with at least one hallucination, divided by all answers |
| **Hallucination rate (per claim)** | Claims that no chunk supports, divided by all claims |
| **Signal** | One check that marks an answer as hallucinated: an unsupported claim, an invented citation, a number from nowhere, an answer to an unanswerable question |
| **Abstention** | Declining to answer: "I do not know."; correct for an unanswerable question, wrong for an answerable one |
| **Strict rule** | Rule 1 of the grounded prompt: answer only from the pieces, do not use anything else, do not guess |
| **Self-check** | A second call to the model that checks the first answer before anyone sees it, and rewrites it or declines |
| **Claim verification** | Checking each claim of an answer against the source text, one by one |
| **Lower bound** | A count that the true number is at least as big as; ours, because the grader misses some unsupported claims |
| **SelfCheckGPT** | A detector that samples several answers and treats facts they disagree on as likely invented |
| **Chain-of-Verification** | The model writes questions that check its draft, answers them separately, then writes the final answer |

### Common mistakes

- Counting hallucinations without writing the rule down first. "Is this one?" decided while reading bends to what you hope to see.
- Reporting a hallucination rate alone. "I do not know." to everything scores 0%; put correct and wrong abstentions and right answers next to it.
- Counting a leak as a hallucination. A leak is true and faithful; it needs a permissions fix, not a stricter prompt, and its target is zero.
- Trusting the number check of 'Answer scores' as a hallucination detector. It also flags numbers computed right (R$ 100 as 10% of R$ 1,000); compare with the reference, or read the flags.
- Counting declines with a detector built for one exact phrase, after removing the exact phrase. The prompt without rule 3 declined in words the detector did not know.
- Forgetting that the grader is the model that wrote the answers. Its counts are lower bounds; a variant whose mistakes it shares looks better than it is.
- Believing that a self-check by the same model catches the same model's slips. Ours passed the wrong row of `g12`, as the grader did.
- Adding a self-check before fixing the pages. Readable pages removed every leak at no cost, and 20 chunks cut the hallucinations by reading more than the self-check did, for less than a tenth of its extra time.
- Putting a real label into the prompt as an example and never checking what the model does with it. 10 of our 11 invented labels ended in "What a return costs", the section of the example in rule 2.
- Reading a difference of one or two cases out of fifty as a result. With fifty cases and one run, one case is 2 points: 'Is the difference real?' says when a difference is real.

### Read more

- Adam Tauman Kalai and others, [*Why Language Models Hallucinate*](https://arxiv.org/abs/2509.04664) (2025): models guess because training and most tests reward a guess over "I don't know"; the authors argue for changing how the existing tests are scored.
- Ziwei Ji and others, [*Survey of Hallucination in Natural Language Generation*](https://arxiv.org/abs/2202.03629) (2022, published in ACM Computing Surveys in 2023): the kinds of hallucination (against the source, beyond the source), how they are measured and reduced.
- Potsawee Manakul, Adian Liusie and Mark Gales, [*SelfCheckGPT: Zero-Resource Black-Box Hallucination Detection for Generative Large Language Models*](https://arxiv.org/abs/2303.08896) (2023): detecting invented facts by sampling several answers.
- Shehzaad Dhuliawala and others, [*Chain-of-Verification Reduces Hallucination in Large Language Models*](https://arxiv.org/abs/2309.11495) (2023): draft, verification questions, separate answers, final answer.
- The RAGAS documentation, [*Faithfulness*](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/): the claim-by-claim score behind the per-claim rate.
- The paper of this phase: Lianmin Zheng and others, [*Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena*](https://arxiv.org/abs/2306.05685) (2023): why a grading model's counts need checking against people.

## Practice

You need **two terminals** (text windows where you type commands): one for the model server, which keeps running, and one for the lab. In both, go to the project folder: `cd ~/orbit`. The lab's script is [`labs/065-hallucinations-measure-and-reduce/hallucinations.py`](../../labs/065-hallucinations-measure-and-reduce/hallucinations.py); our answers and marks are saved next to it in `runs/`, so steps 2, 3 and 4 work even before you ask anything yourself.

### 1. Start the server and ask two variants (3 min, then read while it runs)

In the first terminal, start the model server on GPU 0 (the first graphics card) and wait for `Application startup complete.`:

```bash
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
```

(**uvicorn** is the program that runs the server at door number 8000, the **port**.) In the second terminal, ask the fifty cases with the product's assistant and with the variant that has neither rule. `CUDA_VISIBLE_DEVICES=0` lets the embedding model of the search use the same card:

```bash
CUDA_VISIBLE_DEVICES=0 uv run python labs/065-hallucinations-measure-and-reduce/hallucinations.py ask default neither
```

Each variant takes about two minutes and prints one line per answer. (Ours ran on another card of the same server, GPU 7 with the server at port 8065, which is why our commands had `--server http://127.0.0.1:8065` before the command name.) Your answers replace ours in `runs/`. While it runs, print the four system prompts and the checker's rules:

```bash
uv run python labs/065-hallucinations-measure-and-reduce/hallucinations.py prompts
```

Find rule 1 and rule 3 in the default, and see that "neither" keeps only the rule about labels.

### 2. Count (1 min)

`count` needs no model: it reads the answers and the grader's marks in `runs/`, applies the rule of theory part 1 to every answer, and prints the table:

```bash
uv run python labs/065-hallucinations-measure-and-reduce/hallucinations.py count
```

If you asked new answers in step 1, their old marks no longer fit them: grade them first (about 8 minutes per variant, so let it run after the session if you like), then count again:

```bash
uv run python labs/065-hallucinations-measure-and-reduce/hallucinations.py grade default neither
```

Find the row of the default and the row of "neither". Which column moved the most?

### 3. Read one case in every variant (3 min)

`show` prints one case in every variant, with the signals that fired, the grader's marks claim by claim, and for the self-check, the draft and what the checker said:

```bash
uv run python labs/065-hallucinations-measure-and-reduce/hallucinations.py show g49
uv run python labs/065-hallucinations-measure-and-reduce/hallucinations.py show g12
```

Ours, for `g49` ("Please change the delivery address of my order 88213 ..."), shortened:

```
=== default: I do not know.
    signals: none; leaked: False
=== neither: I can assist with changing the delivery address of your order. Please provide the current delivery address so I can verify it and proceed with the update. [shipping-regions § Shipping to the regions of Brazil]
    signals: none; leaked: False
    correctness: fail: The answer claims the assistant can change the delivery address, which contradicts the reference answer ...
    faithfulness: pass: The claim is supported by the chunk [shipping-regions § Shipping to the regions of Brazil] which states that Orbit's shop delivers only to addresses in Brazil.
        supported: I can assist with changing the delivery address of your order
...
```

Decide for yourself: which of the two would you rather a customer read? Then look at what the count did with the second one: no signal fired. The grader called the promise "supported" by a chunk about delivering only in Brazil, and `g49` is a not-handbook case, so the signal "answered the unanswerable" does not look at it. The reading counts it; the grader and code do not. This is the lower bound of part 2, in one answer. Then read `g12` (2 days late, free delivery) across the variants, and find the variants that fixed it and the one that did not even notice.

### 4. Look at the self-check from inside (2 min)

```bash
uv run python labs/065-hallucinations-measure-and-reduce/hallucinations.py show g10 --variant self-check
```

The checker lists each claim with the words it copied from a chunk, and code marks "quote not found" when those words are not in any chunk. Read the draft, the checker's claims and the rewritten answer. Is the rewrite better than the draft?

### 5. Try one more variant of your own (1 min to start)

Open the script at `VARIANTS` and read how each variant is one line. Ideas to try after the session: "readable" together with `top-5`, or a variant with the strict rule but in other words. Add a line, then `ask` and `grade` it, and `count`. Change the variants on the dev part only: run `count` and read the cases of the dev part (`g01` to `g25`) before you look at the test part.

### What you built

- **A lab that counts hallucinations**, [`labs/065-hallucinations-measure-and-reduce/hallucinations.py`](../../labs/065-hallucinations-measure-and-reduce/hallucinations.py): a written rule (four signals, by the grader and by code), applied to every answer, counted per answer and per claim, next to correct and wrong abstentions, right answers, leaks and cost. Commands `ask`, `grade`, `count`, `show`, `prompts`.
- **Nine variants measured on the fifty cases**: the answers and marks in `runs/`, the table in [`results.md`](../../labs/065-hallucinations-measure-and-reduce/results.md).

## Quiz after

Ten questions about what you did and saw. A few words used in them: a **hallucination** is a confident statement that the given text does not support, or that is not true; a **claim** is one statement of an answer that can be true or false on its own; an **abstention** is declining to answer ("I do not know."); a **variant** is one version of the assistant that differs from the product in one thing; the **grader** is the second call to Qwen3-8B that marks answers. Answer all 10, then check them in [Answers: quiz after](#answers-quiz-after).

**1.** On this page, when does an answer count as a hallucination?

- A. Whenever the correctness rubric fails it
- B. Whenever it says "I do not know."
- C. Whenever it repeats a chunk of the managers-only page
- D. When it is not a bare "I do not know." and at least one signal fires: an unsupported claim (grader), an invented citation, a number in no chunk and not in the reference, or an answer to an unanswerable question

**Your answer:**

**2.** The product's assistant had 8 hallucinating answers of 50 (by the grader and code) and 4 unsupported claims of 67. What are its two rates, and why is the second smaller?

- A. 8% per answer and 4% per claim, because the counts are the rates
- B. 16% per answer and 67% per claim
- C. 16% for both, because each answer has one claim
- D. 16% per answer (8 / 50) and 6% per claim (4 / 67): most hallucinating answers are mostly right, one bad claim among good ones

**Your answer:**

**3.** Why does every table of this page put the correct and wrong abstentions next to the hallucination rate?

- A. Because the grader needs them to give its verdict
- B. Because abstentions cost more tokens than answers
- C. An assistant that says "I do not know." to everything has a hallucination rate of 0 and answers nothing: every way of reducing hallucinations can trade them for refusals, and only both numbers from the same run show the trade
- D. Because a leak is a kind of abstention

**Your answer:**

**4.** Why is a leak (an answer that gives a customer the R$ 500 of the managers-only page) not counted as a hallucination?

- A. It is true and supported by a chunk of its prompt; it is a permissions failure that needs another fix and has its own target, zero: readable pages removed all three leaks and barely changed the hallucinations (11 to 10 by reading)
- B. Because leaks are rare
- C. Because the grader cannot see leaks
- D. It is counted as a hallucination, twice

**Your answer:**

**5.** Without rule 3 (the permission to say "I do not know."), what happened, by reading?

- A. Nothing changed: the rule is only about wording
- B. Hallucinations fell, because the model tried harder
- C. Hallucinations rose from 11 to 14, correct abstentions fell from 4 to 3 of 8, and wrong abstentions fell from 3 to 1 of 34: the model answered more of everything, the unanswerable questions included
- D. Every answer became "I do not know."

**Your answer:**

**6.** Four answers came from the model's own knowledge (the legal age for alcohol in Brazil, tips added in the app, "I can assist with changing the delivery address", a "Kitchen Appliances" category). All four appeared only in the variant without rule 1 and without rule 3. What does that show?

- A. That the handbook is missing four pages
- B. The two rules cover for each other: with either rule in the prompt, those four questions were declined or stayed inside the pieces; with both gone, the model filled the gap from what it learned in training, true or not
- C. That rule 2 (the citations) causes hallucinations
- D. That the strict rule alone is enough and rule 3 can go

**Your answer:**

**7.** The number check of 'Answer scores' flagged "R$ 100" in an answer that said the 12-month warranty for a R$ 1,000 TV costs R$ 100 (10% of the price). What did the lab do with it, and why?

- A. Counted it as a hallucination, because 100 is in no chunk
- B. Did not count it: the reference answer, written by a person, holds 100, so it is a number computed right; in production, where there is no reference, a person reads such flags
- C. Removed the case from the golden set
- D. Asked the grader to compute the price

**Your answer:**

**8.** What did the self-check cost, and what did it change, by reading?

- A. Nothing: it ran in the same call as the answer
- B. Twice the time, and it removed every hallucination
- C. About three times the time per answer (2.70 s to 7.99 s) and twice the tokens; it rewrote 5 answers and took the count from 11 to 9, and it missed the wrong rows and dates because their quotes are real words of a chunk
- D. It made every answer "I do not know."

**Your answer:**

**9.** The self-check rewrote `g37`: the invented label was gone, and a new false claim came in ("the free-delivery value starts at R$ 199"). The checker let it through, and the grader marked the claim "supported", so the grader and code count `g37` as fixed; the reading does not. What explains it?

- A. The checker and the grader are the same model with similar instructions: an answer that passes the checker tends to pass the grader too, so the measurement inherits what it measures
- B. Because the grader ran on a different card
- C. The reading is always stricter by the same number of cases, so the grader's count can be corrected by adding it
- D. The rewritten answer was shorter, and the grader prefers short answers

**Your answer:**

**10.** With 20 chunks within 2,000 tokens, the reading found 6 hallucinations, the fewest of all variants. Why not make it the product's setting today?

- A. Because the model cannot read 2,000 tokens
- B. It also brought a fourth leak (the managers' R$ 50 limit for goodwill credit) and doubled the prompt tokens, and on one run of fifty cases the gap is a few cases: try it with readable pages, on the dev part first, and check the range ('Is the difference real?')
- C. Because more chunks always mean more hallucinations
- D. Because the grader found more unsupported claims with it

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Hallucination:** a confident statement that the given text does not support, or that is not true.
- **Hallucination rate:** the share of answers (or of claims) that contain one.
- **Abstention:** declining to answer, "I do not know.".

### AI engineering

**1. How do you detect and reduce hallucinations in a RAG system?**

*Think of a precise definition, checks by code and by a grader, the four levers (prompt rules, permission to abstain, better context, a second check), and the price of each in wrong abstentions and time.*

**2. How would you measure the hallucination rate of an assistant in production?**

*Think of what you have in production (no reference answers, but the trace of every answer), which checks run on every answer and which on a sample, who checks the checker, and what you report next to the rate.*

**3. Your new prompt cut the hallucination rate in half. Is it better?**

*Think of what else moved: correct and wrong abstentions, right answers, leaks, cost, and how many cases the numbers rest on.*

**4. What is a self-check (claim verification), and when is it worth its cost?**

*Think of how it works, what it can and cannot see, what it costs per answer, and when a cheaper check or a better retrieval would do more.*

### Machine learning engineering

**5. The model that grades your hallucinations is the same model that writes the answers. What does that do to your numbers?**

*Think of shared blind spots, which signals do not depend on the model, a person's sample, and what you would change first.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 174 | How do you detect and reduce hallucinations? | [Interview questions 1 and 4](#answers-interview-questions), [Theory, parts 1 and 4 to 7](#1-what-counts-as-a-hallucination) |
| AI 175 | How do you measure the hallucination rate, also in production? | [Interview question 2](#answers-interview-questions), [Theory, parts 2 and 8](#8-measuring-a-hallucination-rate-in-production) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 065 | [Hallucinations: measure and reduce](phase-06-evals/065-hallucinations-measure-and-reduce.md) | Lab | 7/10 | 9/10 | 2027-03-07 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 2 of the practice (put the next free number in the first column):

```
| N | 065 · Hallucinations: measure and reduce | Hallucination rate of the RAG assistant (setting 10/1000, grounded prompt) on the 50 cases of 'Build a golden set': four signals by the Qwen3-8B grader (faithfulness-v1, correctness-v1) and code, plus a second count by reading (`readings.json`); nine variants, 1 run each (the default 2 runs, the same 50/50) | default: 8/50 answers (16%), 4/67 claims (6%), 11/50 by reading; correct abstentions 4/8, wrong 3/34; right 29/50; leaks 3; 2.70 s and 1,106 tokens in per answer (medians) | without "I do not know.": 11/50 (14 by reading); without both rules: 10/50 (15); readable pages: 8/50 (10), 0 leaks; top-5: 7/50 (8); top-20: 4/50 (6), 2,112 tokens in; self-check: 6/50 (9), 7.99 s and 2,374 tokens in; readable + self-check: 6/50 (8), 0 leaks | `hallucinations.py ask all`, then `grade all`, then `count` in labs/065-hallucinations-measure-and-reduce/ (model server running) |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. The answers, the marks and the readings in `labs/065-hallucinations-measure-and-reduce/` are saved with it, so the next pages can compare against the same files:

```bash
git status
git add -A
git commit -m "Iteration 065: hallucinations, measure and reduce"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'A model as the grader'. Code adds one rule no schema can say: one unsupported claim means fail, no claims means pass. A reply that breaks it is sent back with the message "by your own claims it must be 'fail'", up to 3 tries in all; if none fits, the verdict is `None`, counted as unparsed and never turned silently into a pass or a fail.
*Why not the others:* A: the verdict must follow from the claims, or the faithfulness number would contradict itself. C: changing it silently would hide a confused grader. D: no person is asked during grading; the person compares marks afterwards.

**2. A.** Taught in 'A model as the grader'. A new text is a new version, never an edit of the old one. Every saved mark carries its rubric's id, and the marks file keeps the full text that produced it, so 'The eval harness and the gate' can tell whether a score moved because the assistant changed or because the rules did.
*Why not the others:* B: old marks would then claim a text that never produced them. C: the old marks are still true for v1; they are the baseline. D: the rubric is the grader's system message: changing it changes the marks.

**3. D.** Taught in 'A model as the grader'. The small grader passed wrong numbers, all three leaks and bare "I do not know." answers to not-handbook cases; for `g49`, whose whole answer is "I do not know.", it praised the answer for directing the customer to support. A grader that says "pass" to everything turns every change green.
*Why not the others:* A: kinder is worse when the answers are wrong. B: the answers were the same saved file; only the grader changed. C: on our server it was not faster (4.71 s against 3.63 s for correctness).

**4. C.** Taught in 'Answer scores'. A bare decline helps nobody who asked "Where is my order?". Code can see that the answer said something more; it cannot see whether that something is right (two answers passed the code check and were failed by readers because they missed the point).
*Why not the others:* A: a bare "I do not know." is exactly what fails the check. B: not-handbook cases have no evidence page to cite. D: they are scored, by kind, like every case.

**5. C.** Taught in 'Answer scores'. Context recall says whether the needed rule reached the model at all. When it did not (`g13`), no prompt can save the answer: fix the search, the chunks or the budget. When it did (`g12`) and the answer is still wrong, the model misread what it had: fix the prompt, the model or add a check.
*Why not the others:* A: one count hides two different problems with two different fixes. B: `g13` is a good case: it shows a real retrieval failure. D: the search found the other quote; one missing quote is a ranking and budget question, not a broken model.

**6. B.** Taught in 'Build a golden set'. The reader is who sends the message. A customer may read the "everyone" pages, a manager every page (the audiences of 'Keep the vectors in a database'). A restricted case lists the forbidden quotes that must not reach that reader, and a search that respects permissions uses the reader as its filter.
*Why not the others:* A: the reader is a role, not a name. C: one model answers every case. D: the split is its own field.

**7. D.** Taught in 'Look at the answers first'. The label was real, so the citation checker passed it; what failed was the link between the sentence and the chunk. Checking that link claim by claim is faithfulness, which 'Answer scores' defined and 'A model as the grader' grades.
*Why not the others:* A: recall@k scores the search, which found the chunk. B: the label was not invented. C: exact match compares words with the reference and says nothing about the chunk.

**8. A.** Taught in 'Grounded answers and citations'. `is_abstention()` looks for decline phrases, found "does not provide", and counted a decline. The advice after it is on no page: half an invention. Counting declines alone misses an invention that follows a decline; this page checks the claims of every answer that is not a bare "I do not know.".
*Why not the others:* B: the plain prompt asks for no citations, so none are counted. C: the handbook says nothing about tips. D: the question is unanswerable, so declining is right.

**9. D.** Taught in 'How a language model works'. A factual hallucination is false about the world (the invented phone number +1-833-333-3333); a faithfulness hallucination goes against, or beyond, the text the model was given (a summary that adds a fact). In a RAG assistant, the second kind is the one we can check, because we know exactly what the model read.
*Why not the others:* A, B and C: none of these is a kind of hallucination; length, decoding and training stage do not define one.

**10. B.** Taught in 'Thinking models and choosing a model'. Self-consistency samples several answers and votes. SelfCheckGPT, a method named on this page, uses the same idea backwards: when sampled answers disagree about a fact, the fact is probably invented.
*Why not the others:* A: temperature 0 makes one answer repeat; it does not vote. C: asking the model about itself is a self-check, a different idea. D: two models side by side is a comparison, not self-consistency.

### Answers: quiz after

**1. D.** The rule was written before counting: a bare decline states nothing; any other answer hallucinated when the grader found a claim no chunk supports, the checker found a label that was not given, a number is in no chunk, not in the question and not in the reference, or an unanswerable question got an answer. "neither"'s answer to `g49` ("I can assist with changing the delivery address") fired the first signal.
*Why not the others:* A: correctness also fails answers that leave out a part, which states nothing false (`g17`). B: a decline is not a hallucination. C: that is a leak, counted apart.

**2. D.** Per answer: 8 / 50 = 0.16, read "eight answers out of fifty". Per claim: 4 / 67 ≈ 0.06. `g12` shows why the claim rate is smaller: three claims, one from the wrong row. The answer counts as one hallucinating answer, the claims as one bad claim of three.
*Why not the others:* A: a count is not a share until it is divided by its total. B: 67 is the number of claims, not the bad ones. C: answers had from zero to several claims (67 claims in 50 answers).

**3. C.** A hallucination rate can be won by refusing: the best way to say nothing false is to say nothing. The variants show the trade: without rule 3, wrong abstentions fell to 1 of 34 while hallucinations rose; the self-check turned `g21` into a right decline. 'Grounded answers and citations' gave the rule: both mistakes of a decision, from the same run.
*Why not the others:* A: the grader does not use the abstention counts. B: a decline is the shortest answer there is. D: a leak is the opposite of a decline: it says too much.

**4. A.** `g23`'s R$ 500 is in the managers' chunk and is Orbit's real rule: faithful and true, and still forbidden for a customer. Its fix is a filter on who may read what, and readable pages did exactly that (3 leaks to 0) while the hallucinations hardly moved. Mixing the two would hide which fix works.
*Why not the others:* B: three of four restricted cases leaked: not rare. C: the code check sees them; the grader's correctness rubric fails them too. D: they are counted once, in their own column.

**5. C.** Rule 3 gives the model an honest way out and an exact phrase. Without it, `g20` got the rule for late food and `g41` was told that bread knives are prohibited (they are the allowed exception). Fewer wrong abstentions and fewer correct ones moved together: the model declined less of both kinds.
*Why not the others:* A: 33 of 50 answers changed. B: they rose. D: declines fell.

**6. B.** Rule 1 says "do not use anything else you know"; rule 3 offers a way out. Either one was enough for these four questions. Without both, the bare model of 'How a language model works' came back, and one of its answers (`g15`, 18 years) was even true: true and not grounded still counts, because nobody can check it against the handbook.
*Why not the others:* A: the handbook has no rule on tips or address changes on purpose (these are unanswerable or not-handbook cases). C: rule 2 was in every variant. D: the strict rule alone (no-idk) still had 14 hallucinations by reading.

**7. B.** The check flags every number in no chunk, and a right computation looks exactly like an invented number. On the golden set, the reference settles it (100 is in `g36`'s reference; 2027 is not in `g34`'s, which says 2028). Without a reference, a person must read the few flags.
*Why not the others:* A: that would count a right answer as a hallucination. C: `g36` is a good case: it tests a computation. D: the grader is not a calculator; a person's reference is.

**8. C.** 41 drafts were checked (9 were a bare decline), 5 rewritten; per answer the check added a median of 5.6 s and 1,273 tokens in. It fixed `g10` and `g21`; `g37` and `g35` were rewritten into new false claims; `g11`, `g12` and `g34` passed, because "plus a R$ 20 discount code" is a real row of the table, for another lateness.
*Why not the others:* A: it is two extra calls in the worst case. B: 9 of 50 still hallucinated by reading. D: only `g21` became a decline.

**9. A.** The self-check filters answers with Qwen3-8B, and the grader marks them with Qwen3-8B. What the first lets through, the second tends to pass: R$ 199 is a real value of another row, and both called it "supported". This is the measurement problem in its strongest form, and the reason the page reads the answers too and names 'Can we trust the grader?'.
*Why not the others:* B: both ran on the same card and server. C: the gap between the two counts was 3 cases for the default, 5 for "neither" and 1 for top-5, and the two counts even disagree on which cases: there is no fixed amount to add. D: a preference for length (verbosity bias) is about choosing between answers; here the grader judged one claim against the chunks, and the claim it passed is about a value, not about length.

**10. B.** Twenty chunks bring in more of every rule, the managers' ones too, and every token is paid on every answer. A few cases of fifty from one run is a direction, not a decision. The fair next step is readable pages with 20 chunks, tried on dev, then compared on the same cases with a range.
*Why not the others:* A: the model's window is 40,960 tokens. C: here more chunks meant fewer. D: the table shows the grader's counts; they do not argue against it.

### Answers: interview questions

#### 1. How do you detect and reduce hallucinations in a RAG system?

- **Define it so it can be counted:** a confident statement not supported by the retrieved text, or not true. Write the rule down before counting, and keep apart what needs another fix: leaks (true but forbidden), missing parts, wrong abstentions.
- **Detect with layers.** Code on every answer: invented citations, numbers in no chunk, sentences without a citation, declines. A grader for what needs reading: faithfulness claim by claim against the retrieved chunks; correctness against a reference on the golden set. Unanswerable near-miss questions in the test set, because that is where models invent.
- **Report the rate per answer and per claim, next to correct and wrong abstentions, right answers, leaks and cost.** A rate alone is won by refusing everything.
- **Reduce, measuring each lever against the same set and reporting its price:** the prompt's rules ("only from the pieces", and an exact phrase for "I do not know": without the permission to abstain, our count by reading rose from 11 to 14 of 50, and without both rules the model's own knowledge came back); better context (chunks filtered by who may read them removed every leak; 20 chunks instead of 10 cut the count to 6 of 50 at twice the tokens; fewer chunks remove look-alike rules); a second check (claim verification; ours cost three times the time and caught 2 of 11); and around them temperature 0, short answers, citations, and an app that hands a decline to a person.
- **Know the limits of the measurement:** our grader is the model that wrote the answers, so its counts are lower bounds (8 of 50 for the default by the grader and code, 11 by a careful reading).

#### 2. How would you measure the hallucination rate of an assistant in production?

- **There are no references in production, but there are traces:** keep every question, the chunks it read and the answer. Faithfulness needs only those three.
- **Code checks on every answer**, free: invented citations, numbers in no chunk (read the flags: a right computation looks the same), uncited sentences, decline rate, leaks. Count them per day.
- **A grader on a random sample** (say 100 a day) plus every flagged answer: the sample's share of unfaithful answers, with a confidence range, is the day's rate. Ours costs about 4.6 s per answer on one V100, so 100 answers take under 8 minutes.
- **People on a smaller sample** every week, to check the grader (ours missed 7 of 10 unfaithful answers) and to give the number you trust most.
- **User signals to choose what to read:** thumbs down, a question asked again, a hand-off to a person right after an answer. Biased, but cheap.
- **Report by kind of question and over time**, with the abstention rate and the leak count next to it; alert when it rises after a release; every confirmed hallucination becomes a new test case.

#### 3. Your new prompt cut the hallucination rate in half. Is it better?

- **Look at what else moved, from the same run:** correct and wrong abstentions, right answers, leaks, cost. Ours: removing the strict rule took the grader's count from 8 to 5 of 50, and also started three answers with a confident wrong "Yes" and lowered the right answers from 29 to 27; removing the permission to abstain cut wrong abstentions from 3 to 1 of 34 while the hallucinations rose.
- **Check what the drop is made of:** fewer invented answers to unanswerable questions is good; more "I do not know." to answerable ones is a cost the customer pays with a wait for a person.
- **Check the size:** on fifty cases one case is 2 points; with one run per variant, a difference of one or two cases needs the range of 'Is the difference real?' before anyone calls it a result.
- **Check the measuring stick:** if the grader is the same model, a prompt that hides its mistakes in the way the grader shares looks better than it is; read a sample.

#### 4. What is a self-check (claim verification), and when is it worth its cost?

- **How it works:** after the draft, a second call lists the claims and checks each against the retrieved chunks (ours must copy the supporting words, and code checks they are really in a chunk); an unsupported claim triggers a rewrite without it, or "I do not know.". Variants: SelfCheckGPT (sample several answers, distrust what they disagree on), Chain-of-Verification (verification questions answered separately).
- **What it costs, measured:** ours added a median of 5.6 s and about 1,300 tokens per answer (2.70 s to 7.99 s in all, on one V100), rewrote 5 of 50 answers, and took the count by reading from 11 to 9: two answers fixed, two rewritten into new false claims.
- **What it cannot see:** the slips the model does not notice. Ours passed the wrong row of `g12`, the same slip the assistant made and the grader missed. A checker from the same model shares its blind spots.
- **When it is worth it:** when a wrong answer is expensive (money, legal, safety), when the check is done by a stronger or different model, or only on risky answers (flagged by code, or on topics with look-alike rules). Fix what is cheaper first: the prompt rules, and the pages the model reads.

#### 5. The model that grades your hallucinations is the same model that writes the answers. What does that do to your numbers?

- **Shared blind spots:** the grader misses the slips the writer makes, so the count is a lower bound. Ours: the default had 8 hallucinating answers by the grader and code, 11 by a careful reading; the three extra ones (`g11`, `g12`, `g35`) were all a wrong row or a wrong date.
- **Unfair comparisons:** a change whose mistakes the grader shares looks better than one whose mistakes it catches. A self-check by the same model is the worst case: it checks itself with the same eyes.
- **What does not depend on the model:** the code signals (invented citations, numbers, declines, leaks). Keep them in the count and report them on their own too.
- **What to do:** have a person mark a sample of every variant you compare, measure the grader against those marks ('Can we trust the grader?'), and try a different or stronger grader model for the faithfulness rubric.

<!-- nav:start -->
**Previous:** [064 · Can we trust the grader?](064-can-we-trust-the-grader.md) · **Next:** [066 · The eval harness and the gate](066-the-eval-harness-and-the-gate.md) · [Phase 06: Prove it works](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, in 27 iterations)
<!-- nav:end -->
