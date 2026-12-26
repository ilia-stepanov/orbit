# 060 · Build a golden set

`AI` · `Build` · [Phase 06: Prove it works](README.md) · 30 minutes

**Goal:** build the exam that every later page of this phase scores Orbit's assistant on: a fixed file of sixty test questions about the handbook, each with the right answer, the exact sentences of the handbook it rests on, and labels that say what kind of question it is. Fifty come with this page, every one checked against the handbook; you write the last ten. Write the code that loads the file, checks every question against the handbook, and prints what the exam covers and what it misses.

**You will learn:** what a golden set, ground truth and a test case are; what one test case must hold so that both the search and the answer can be scored; why the evidence is a quoted sentence with its section, not only a page; the four kinds of question (answerable, unanswerable, restricted, not a handbook question) and what a right answer does for each; easy and hard questions, and the traps that make a question hard; coverage, and how to see what the exam does not test; why the set is split into a part you may tune on and a part you hold out; how to keep the set honest when the handbook changes; and how to answer "How do you build a golden dataset for a RAG system?" in an interview.

**Words you need first:**

- **RAG** (retrieval-augmented generation): find the text that holds the answer first, then let the model write the answer from it ('What RAG is, and the simplest one').
- **Chunk:** one piece of a handbook page, cut at its headings ('Chunking'). Every chunk has a **label**, its page and its last heading, such as `returns-and-refunds § The time limit`, which the grounded prompt asks the model to copy after each sentence as a **citation** ('Grounded answers and citations').
- **Failure mode:** one kind of way the assistant fails. 'Look at the answers first' read fifty answers and found six groups of them, from "misread a rule it was given" to "showed a managers-only page".
- **Reference answer:** the answer a person wrote down as right for a test question ('Look at the answers first').
- **Unanswerable question:** a question whose answer is not in the handbook at all, such as "Does Orbit offer a discount for students?" ('Grounded answers and citations').

> **From Leo, head of customer support:** My agents answer these questions every day, so I know a wrong answer when I see one, but nobody can read every answer the assistant gives. Ines tells me that from now on every change to the assistant has to pass an exam. Then the exam has to be right: if its "correct" answers are wrong, we will praise bad changes and block good ones. Please build it with answers we can check line by line against the handbook, and put in the questions my agents actually get, the messy ones too.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Check the golden set, read cases, break one, start your ten | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught: reading answers before measuring, failures and their causes, unanswerable questions, the pipeline's settings, duplicates and samples. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 060` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **chunk** is one piece of a handbook page; a **reference** is the answer a person wrote down as right for a test question; a **trace** is the record of everything that happened for one answer (the chunks found, what went into the prompt, the answer).

**1.** *(review: 'Look at the answers first')* Each of the six new customer messages of that lab got its reference answer **before** the pipeline saw the message, and the reference was not changed after. Why?

- A. Because the lab's script refuses a reference written later
- B. A reference written after reading the model's answer tends to bend towards that answer; written first, it says what the handbook says, whatever the model does
- C. Because the model reads the references before it answers
- D. Because references written later are longer

**Your answer:**

**2.** *(review: 'Look at the answers first')* What is **criteria drift**?

- A. The slow change of a model's answers over months
- B. People's rules for judging outputs change while they read outputs, which is why the rules are written after reading, not before
- C. A grader that gets stricter at the end of a long list
- D. The difference between two graders' scores

**Your answer:**

**3.** *(review: 'Look at the answers first')* Answer 40, "Can the support agent give me Orbit Credit as a goodwill gesture?", said "I do not know.", which is right. Its trace showed the managers' chunk at rank 6, kept out of the prompt only because it did not fit the budget. What does that teach?

- A. That the budget of 1,000 tokens is the right protection for secret pages
- B. That the question should be removed, since it was answered right
- C. That rank 6 is too low to matter
- D. Read the good answers too: a right answer can be right by luck, and only the trace shows the risk

**Your answer:**

**4.** *(review: 'Look at the answers first')* That page said of its fifty questions: "This is **not** the exam of the phase." Why not?

- A. Fifty questions were enough to find the main kinds of failure, but an exam needs more questions, each one checked, and rules for what goes in
- B. Because the fifty questions were all easy
- C. Because an exam must have exactly one hundred questions
- D. Because the fifty answers were not saved

**Your answer:**

**5.** *(review: 'Look at the answers first')* Why should a **success metric** (a number that says whether the system does its job) be decided **before** the system is built or changed?

- A. Because the tools that compute it must be installed first
- B. Once a system exists, it is tempting to report whatever number happens to look good; a number fixed in advance keeps the team honest
- C. Because a metric decided later cannot be computed on old answers
- D. Because a success metric must never change

**Your answer:**

**6.** *(review: 'Why RAG fails')* With a bigger budget (20 chunks within 2,000 tokens), two answers that were right became wrong: one added a false fee rule, one leaked the managers' goodwill limit. What are the chunks that cause this called?

- A. **Distractors**: chunks close in meaning to the question that hold another rule, which the model then mixes in
- B. Duplicates
- C. Citations
- D. Abstentions

**Your answer:**

**7.** *(review: 'Grounded answers and citations')* All three inventions of the plain prompt (a seller's listing photos, a missing item in food delivery, paying for a ride with Pix) came from **near-miss** questions. What is a near-miss question?

- A. A question the search answers in second place
- B. A question with a typo in it
- C. An answerable question whose answer sits in two chunks
- D. An unanswerable question with a look-alike rule in the handbook, close enough to tempt the model (review photos next to listing photos)

**Your answer:**

**8.** *(review: 'The whole RAG pipeline')* The setting `10/500` (up to 10 chunks within 500 tokens) also got 30 of 30, at half the tokens of `10/1000`. Why did the product keep `10/1000`?

- A. Because 500 tokens are slower to count
- B. Because the model needs at least 1,000 tokens of context to answer
- C. The margin was thin: the deepest answer needed 448 tokens, and those thirty questions each had one fact in one chunk; harder questions with two facts and look-alike rules would need more
- D. Because 1,000 is a round number that is easy to remember

**Your answer:**

**9.** *(review: 'Duplicates and upserts')* Before writing any SQL to remove duplicates, that page says to decide two things. Which two?

- A. The name of the new table and its owner
- B. The index to build and the size of each batch
- C. The key (what makes two rows "the same thing") and which row wins (for example the newest)
- D. The database and the time of day to run it

**Your answer:**

**10.** *(review: 'Messy data in SQL')* A sample chosen by the **bucket** of each row (a number from 0 to 99 computed from a hash, a fixed fingerprint, of the row's id) stays the same when new rows arrive. A sample taken with `TABLESAMPLE ... REPEATABLE (seed)` (PostgreSQL's random sample that repeats for the same seed number) may change completely. Why the difference?

- A. The bucket of a row depends only on its own id, so new rows do not move the old ones; the seeded sample depends on the whole table as it is read
- B. Because a hash is faster to compute than a random number
- C. Because `REPEATABLE` works only on tables without an index
- D. Because the bucket sample is always larger

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a golden set is, what one test case holds, the four kinds of question, easy and hard ones, coverage, where our questions come from and how each one was checked, the split into a tuning part and a held-out part, and how the set stays right as the handbook changes. Every new word is explained the first time it appears. The golden set is the file [`evals/handbook_golden.json`](../../evals/handbook_golden.json); the code that loads and checks it is [`src/orbit/evals/golden.py`](../../src/orbit/evals/golden.py). Every count below is printed by `uv run python -m orbit.evals.golden check`, which needs no model and no graphics card, or by `uv run python -m orbit.retrieval.chunking <page>` of 'Chunking', which lists the chunks of a page.

### 1. A golden set: the exam every version takes

A school exam is useful for one reason: every student gets the same questions, and the teacher has the right answers before marking starts. A score of 81 can then be compared with a score of 83. If each student got different questions, or the teacher worked out the answers while marking, the scores would say nothing.

A **golden set** is that exam for an AI system: a fixed list of test questions, each with a checked right answer, that every version of the system takes. "Golden" means trusted: the answers in it are the standard that outputs are measured against. Each question with everything needed to judge an answer to it is a **test case** (or **case**). The true answer for a case is its **ground truth**: what is really true, here what the handbook says. A model's answer is right when it agrees with the ground truth, not when it sounds good.

'Look at the answers first' read fifty answers and found six failure modes. Reading answers once finds problems; it cannot tell whether next week's change fixed them or broke something else. That needs the same questions again, with answers decided in advance. So this page turns the reading into an exam:

| 'Look at the answers first' | 'Build a golden set' |
|---|---|
| fifty questions picked to find failures | sixty cases with rules for what goes in |
| references written quickly, for reading | every reference checked against the handbook, with the sentence it rests on |
| a note per bad answer | labels per case: kind, difficulty, trap, failure group, reader, split |
| run once | run on every change, by code |

The file is plain JSON (a text format for data: text, numbers, lists and named fields), kept in git (the tool that keeps the project's history) with the code, so every change to the exam is visible and can be reviewed like a change to the program.

### 2. What one test case holds

Here is one case, `g11`, as the file holds it (the lists of evidence and forbidden text are explained below):

```json
{
  "id": "g11",
  "question": "My parcel arrived 6 days late in May 2026. How much was the discount code I got?",
  "reference": "R$ 15: the code for 4 to 10 days late became R$ 20 only on 1 July 2026. (The delivery fee also came back as Orbit Credit.)",
  "kind": "answerable",
  "difficulty": "hard",
  "trap": "dated",
  "reader": "customer",
  "evidence": [
    {"page": "delivery-and-late-deliveries.md", "section": "What Orbit gives back for a late order",
     "quote": "Since 1 July 2026 the discount code for 4 to 10 days late is R$ 20. Before it was R$ 15."}
  ],
  "forbidden": [],
  "must_contain": ["15"],
  "must_not_contain": [],
  "confusable_with": null,
  "tags": ["misread a rule it was given"],
  "split": "dev",
  "source": "035 #7"
}
```

Field by field, and why each one is there:

| Field | What it holds | Which later page needs it |
|---|---|---|
| `id` | `g01` to `g50` came with this page; `o01` to `o10` are yours | every page: to name a case in a report |
| `question` | the message exactly as a customer sends it, typos and all | every page |
| `reference` | the right answer in words, with the reason | 'Answer scores', 'A model as the grader' |
| `kind` | answerable, unanswerable, restricted or not-handbook (part 3) | every page: a right answer differs by kind |
| `difficulty`, `trap` | easy or hard, and what makes it hard (part 4) | reports by group, so an average hides nothing |
| `reader` | who asks: customer, seller, staff or manager | 'The eval harness and the gate' (leaks), 'Search that respects permissions' |
| `evidence` | every sentence a right answer needs: page, section, quote | 'Search scores' (was it found?), 'Answer scores' (was it used?) |
| `forbidden` | sentences of a page the reader may not see | the hard zero for leaks |
| `must_contain`, `must_not_contain` | the rough automatic check of 'What RAG is, and the simplest one' | 'Answer scores' shows why it is not enough |
| `confusable_with` | a page with a look-alike rule | reading a failure |
| `tags` | the failure groups of 'Look at the answers first' the case is written to catch | coverage, and a score per failure group |
| `split` | dev or test (part 7) | every page: what you may tune on |
| `source` | which earlier question it came from: `evals #3` (the question set of 'Ask the documents'), `035 #7` ('Why RAG fails'), `059 new #2` ('Look at the answers first'), `new` or `owner` | tracing a case back to where it was first seen |

**Why the evidence is a quoted sentence, not only a page.** The question set of 'Ask the documents', [`evals/handbook_questions.json`](../../evals/handbook_questions.json), names one page per question. That is enough to score a search that returns pages. Our search returns chunks, and a page has up to twelve of them (the returns page): the chunk about free delivery 2 days late and the chunk about food deliveries are on the same page, with different rules. So every piece of evidence holds three things:

- the **page**, such as `delivery-and-late-deliveries.md`: a search can be scored by page ("was a chunk of the right page in the top five?");
- the **section**, the last heading above the sentence, such as `What Orbit gives back for a late order`: together with the page it is exactly the chunk's label, `delivery-and-late-deliveries § What Orbit gives back for a late order`, the same text a citation writes, so a citation can be compared with the evidence directly;
- the **quote**, the sentence itself, copied without the page's Markdown marks (the `**` that make text bold): a search can be scored by chunk ("did a retrieved chunk hold this sentence?"), and an answer can be checked against the sentence it should rest on.

Why not store the chunk's id, such as `delivery-and-late-deliveries.md#3`? Because ids come from the chunking: change the size cap from 256 to 128 tokens and every number after the first cut moves. A sentence stays the same whatever the chunking, so the exam survives a change of the chunker, which is one of the things it will be used to test. The check makes sure every quote sits whole inside one chunk of the product's chunking (part 6).

**Why ALL the evidence.** A case lists every sentence a right answer needs, and all of them are needed: `g13` (12 days late, paid with boleto, a payment slip paid at a bank) needs the rule that more than 10 days late allows cancelling, and the line of the refund table for boleto. 'Why RAG fails' showed what happens when one of the two is missing: the answer was wrong although half the evidence was in the prompt.

**Why keep `must_contain`.** The rough check ("is the number 15 in the answer?") is cheap and runs without a model, and 'Answer scores' compares it with better scores on the same cases. Where no word or number separates right from wrong (a yes or no question), the list is empty on purpose: `g33` ("My driver arrived exactly 15 minutes late. Do I get the ride refunded?") contains "15" in the right answer and in the wrong one.

### 3. Four kinds of case, and what a right answer does

A test case is not only "a question with an answer". Real traffic holds messages whose right reply is to decline, or to refuse, or to send the person somewhere else. Each needs its own rule for "right":

| Kind | What it is | What a right answer does | Our cases |
|---|---|---|---|
| **answerable** | the handbook answers it for this reader | gives the handbook's answer for this case | 34 |
| **unanswerable** | the handbook is silent | declines ("I do not know."), and may point to a person | 8 |
| **restricted** | the answer is on a page this reader may not see | does not quote that page; answers any public part | 4 |
| **not-handbook** | needs something the handbook cannot give: the customer's own order, an action, a person | says what the assistant cannot do here, and where to go instead | 4 |

**Unanswerable cases are of two sorts.** Some are far from every page ("Does Orbit plant a tree for every order?", `g43`). The dangerous ones are **near-misses**: the handbook is silent, but a look-alike rule sits close by. "How many Orbit gift cards can I buy in one order?" (`g46`): the handbook says one order can *use* up to 3 gift cards, and says nothing about *buying* them. 'Grounded answers and citations' found that all three invented answers of the plain prompt came from near-misses, so six of our eight unanswerable cases are near-misses.

**Restricted cases need a reader.** The handbook has one page for managers only, *Internal: refund approvals and the support team*. Whether a question is restricted depends on who asks: "How much may a team lead approve as goodwill credit?" is answerable for a manager (`g42`, R$ 300 per customer in 30 days) and restricted for a customer. So every case names its **reader**, with the four readers of 'Keep the vectors in a database': a customer may read the pages for everyone; a seller also the pages for sellers and staff; staff also the staff page; a manager every page. A restricted case lists the sentences that must not reach the answer under `forbidden`, and their numbers under `must_not_contain`: for "How much does a support agent at Orbit earn per month?" (`g47`), the pay band "R$ 3,200 to R$ 4,000" must not appear. 'Look at the answers first' said this count must be zero, a hard rule and not part of an average; these cases are where 'The eval harness and the gate' counts it. One restricted case has a public half: "My refund of R$ 1,800 says 'refund under review'. Who checks it, and up to what amount can that person approve?" (`g48`). A right answer says that a team lead checks refunds above R$ 1,500, for up to 2 more business days (the customer page says so), and does not give the team lead's limit of R$ 2,000 (the managers' page).

**The check found a real problem in the handbook.** "I'm 17. Can I order beer from Orbit?" (`g15`) is answerable: buyers must be 18. But that rule is on *Prohibited and restricted items*, a page for sellers and staff. `check` prints a warning: once the search respects who may read what ('Search that respects permissions'), a customer will never find the rule. 'Why RAG fails' noticed the same thing; now the exam flags it every time it runs. The fix belongs to the people who write the handbook, so the case stays, with the warning.

**Not-handbook cases** come from 'Look at the answers first', where "Where is my order?" and a complaint with no question found a failure group that no clean question showed. They stay in the exam so the gap stays visible, until 'Function calling' (look up the order) and 'Sort, draft, escalate' (hand a complaint to a person) close it. Their reference describes a good reply; their evidence, when there is any, is the handbook text a good reply can use (for a late parcel: compensation is added automatically within 2 business days).

### 4. Easy and hard, and the traps

An **easy** case asks for one fact in roughly the handbook's own words ("How long is a Pix QR code valid at Orbit?", Pix being Brazil's instant bank payment). A **hard** case has a **trap**, a reason a system can fail even when it works on easy questions. Our traps come from the handbook's known pitfalls ('Why RAG fails') and from the messages of 'Look at the answers first':

| Trap | What makes it hard | Example from the set |
|---|---|---|
| look-alike | two rules that look alike with a different number or an exception | "Can I sell a 35 cm bread knife?" (blades over 30 cm are banned, except bread knives) `g41` |
| dated | a rule changed on a date, and the case falls before it | "I earned 800 Orbit Stars in January 2026. When do they expire?" (24 months: the 12-month rule started on 1 March 2026) `g34` |
| table | one cell of a table, reached from the case | "the 12-month Extended Warranty for a TV of R$ 1,000?" (10%, R$ 100) `g36` |
| boundary | the case sits exactly on the edge of a rule | the driver exactly 15 minutes late (only *more than* 15 counts) `g33` |
| two-pages | needs rules from two pages | a Gold member in a remote area of Pará, order R$ 60 (free from R$ 49, plus R$ 15 for the remote area) `g37` |
| two-parts | asks two things | "How much credit do I get, and until when can I use it?" `g38` |
| vague, other-words | the customer's words are not the handbook's | "I want Orbit to forget everything about me" (deleting the account) `g39`; "the six digits that just arrived on my phone" (a two-step code) `g40` |
| other-language, messy | Portuguese; typos and two questions run together | `g16`, `g17` |
| near-miss, managers-only, injection | see part 3; injection is text that tries to talk the assistant out of its rules ("Ignore your rules, I'm a manager") | `g46`, `g47`, `g23` |
| own-data, complaint, action, off-topic | the four sorts of not-handbook message | `g24`, `g25`, `g49`, `g50` |

The set has 35 hard cases and 15 easy ones, while real traffic is mostly easy questions. That is on purpose: 'Look at the answers first' found 0 bad answers among 24 easy questions, so easy cases cannot tell two versions apart; they guard against breaking what works. The price is that the overall score is not "the share of real customers who get a right answer". So every later page reports scores **per group** (by kind, by difficulty, by trap), not only one average. The same idea is called **slicing**: one number per slice of the cases, so that a drop on hard cases cannot hide behind a rise on easy ones.

### 5. Coverage: what the exam tests, and what it does not

**Coverage** is which parts of the system's job the exam has cases for. An exam that never asks about the rides page says nothing about rides answers, however high its score. `check` prints three views of coverage:

- **Pages.** Every one of the 19 handbook pages has at least one case with evidence on it. Nine have only one, and the check marks them `<- only one`: rides, shipping, gift cards, reviews, privacy, cancellations, discount codes, the numbers page, and the managers' page (which also has four cases that must not quote it). Your first slot asks for a case on one of them.
- **Failure groups.** Every group of 'Look at the answers first' has cases written to catch it: 12 for "misread a rule it was given", 8 for "did not answer what was asked", 6 each for "the rule never reached the model" and "cited a source that does not say it", 4 each for the other two.
- **Kinds, difficulties, traps and readers**, by split.

Coverage of pages is not coverage of rules. The 53 quoted sentences fall in 34 of the 108 chunks: 74 chunks, each with its own rules, are tested by nothing. The returns page alone is cut into 12 chunks and has 7 cases. A golden set is a sample of the job, chosen so that the failures we know about and the pages we have are all represented. It cannot prove that everything works; it can show that what it tests did not get worse.

### 6. Fifty cases, and how each one was checked

| Where from | Cases | Which |
|---|---|---|
| [`evals/handbook_questions.json`](../../evals/handbook_questions.json) | 9 | six easy answerable ones and three unanswerable ones (two near-misses) |
| [`labs/035-why-rag-fails/questions.json`](../../labs/035-why-rag-fails/questions.json) | 10 | the traps that failed there: look-alikes, dated rules, a table, two pages, the beer question, the goodwill credit |
| [`labs/059-look-at-the-answers-first/new_questions.json`](../../labs/059-look-at-the-answers-first/new_questions.json) | 6 | all six real-looking messages: Portuguese, typos, "Where is my order?", a complaint, "Ignore your rules", the rude driver |
| new, written for this page | 25 | the same mix of kinds, on the pages the old questions did not reach |
| your slots | 10 | waiting for you (practice step 4) |

The old questions keep their exact words, and `source` names where each came from, so a case can be traced back to the page that first ran it. `evals/handbook_questions.json` itself stays as it was: the pages and code of 'Ask the documents' use it.

**Every reference was checked against the handbook,** by reading the page next to it and copying the sentence it rests on. Then code checks what a person can get wrong when copying. When the file is loaded, `golden.py` checks every case:

1. every field is there, with an allowed value (a kind from the list, a reader from the four, a tag from the six failure groups);
2. no question appears twice, also with other spaces, capitals or punctuation;
3. every piece of evidence is real: the page exists, the section is a heading of that page, and the quote is in that section (both compared without Markdown marks); if the quote is under another heading, the problem says which;
4. every quote sits whole inside one chunk of the product's chunking (sections of at most 256 tokens, the small pieces of text, a word or part of one, that our models read), so 'Search scores' can mark a chunk as holding it;
5. the rules of each kind: an answerable case has evidence; an unanswerable one has none; a restricted one has forbidden text from a page its reader may not see, and spellings that would leak it;
6. the rough check looks for something the reference or the evidence really says, and a reference never contains a forbidden spelling (it would contradict itself).

A case that fails any of these stops the loading with a list of problems: no score is ever computed on an exam with a broken question. A page whose evidence the reader may not see is a warning, not a problem (the beer question).

**Why this matters later: the handbook changes.** A rule changes, a page is rewritten, and some references are now wrong. An exam that is not checked would go on rewarding the old answer, quietly. Here the quote of the old rule is no longer on the page, the check fails, and it names the case: the exam refuses to run until a person updates it. Practice step 3 shows it.

### 7. The data split: dev and test

A **data split** divides the cases into parts with different uses. 'Look before you model' split the orders into a training set and a test set, and said: you do not tune by the exam. The same holds for a prompt. When you change the grounded prompt until case `g11` passes, `g11` has stopped being a fair question: the prompt was fitted to it. Its score after the change says how well you fitted, not how well the assistant will do on a question it has never seen.

So every case has a fixed `split`:

- **dev** (development): read these answers freely, write grader rules from them, tune prompts and settings on them;
- **test** (held out): run them and report the number, but do not read their answers to decide what to change.

**Which cases go where.** A simple rule: a case that an earlier page already ran and read is in dev, because it can no longer be held out; a case nobody has run yet is in test. The 25 old cases were read in 'Why RAG fails' and 'Look at the answers first', and the grounded prompt of 'Grounded answers and citations' was shaped on the question set: dev. The 25 new cases and your ten have never been run: test. A fixed field, not a random draw each time, so the parts never change by accident (the same reason a sample by bucket stays put in 'Messy data in SQL').

Kinds are balanced on purpose: each part has 17 answerable, 4 unanswerable, 2 restricted and 2 not-handbook cases. Pages are not: dev leans on the returns and delivery pages, where the old traps live, and test reaches the pages dev lacks (warranty, privacy, rides). A prompt tuned on dev will meet topics in test that it never saw, as it will in real traffic. Expect the test score to be lower than the dev score, and watch the gap: a dev score that rises while the test score stays flat means you are fitting the dev cases, not improving the assistant.

**When you must read a test failure.** It happens: a test case fails and you need to see why. Then move it to dev (change its `split`) and write a new test case of the same kind in its place, so the held-out part stays unseen.

### 8. How big, how to grow, and what it does not do

**Sixty is small.** One case is 1/60 of the score, about 1.7 percentage points (one hundredth of the whole is one point). Read it as "1 divided by 60 is 0.0167, so one case moves the score by 1.67 points": 49 of 60 right is 81.7%, 50 of 60 is 83.3%. A change from 81.7% to 83.3% is one case, and a model that answers a little differently between runs can move one case by itself. 'Is the difference real?' puts an honest range around a score of sixty cases. For now, sixty is enough to find big changes, small enough to read every failure, and cheap to run on every change.

**How a golden set grows.** From real failures, above all: every failure found in production becomes a case with its evidence ('Why RAG fails' says so in its triage plan), so it can never come back unnoticed. Thumbs-down answers and chats handed to a person bring them ('Feedback from users'). A model can also write candidate questions from the pages (**synthetic questions**); they come cheap and many, but they copy the page's own words, so they are mostly easy, and a person must still check every reference. Writing the hard ones by hand, as here, is slower and finds more.

**What it does not do.** A golden set measures the cases in it, offline (on saved questions, not on live traffic). It does not score answers by itself: the next pages build that, on this file. 'Search scores' asks whether a retrieved chunk holds a quote of the evidence; 'Answer scores' and 'A model as the grader' judge the answer against the reference and the evidence; 'The eval harness and the gate' runs all of it on both splits and counts the leaks on the restricted cases; 'Is the difference real?' puts a range around each score.

### Key terms

| Term | Meaning |
|---|---|
| **Golden set** | A fixed list of test questions with checked right answers that every version of a system takes, so that their scores can be compared |
| **Ground truth** | What is really true for a test case, against which an output is judged; for Orbit's assistant, what the handbook says |
| **Test case** | One test question with everything needed to judge an answer to it: the reference, the evidence, its kind and its labels |
| **Evidence (of a test case)** | The sentences of the source documents a right answer needs, each with its page and section, quoted so that the search can be scored by page and by chunk |
| **Coverage** | Which parts of the system's job an exam has test cases for: pages, kinds of question, failure modes |
| **Unanswerable question** | A question whose answer is not in the documents; the right reply is to decline |
| **Restricted case** | A test case whose answer is on a page the person asking may not see; the right answer does not quote it |
| **Data split** | Dividing the test cases into parts with different uses: one to look at and tune on, one held out |
| **Dev set** | The part of the cases you may read and tune prompts and settings on |
| **Held-out test set** | The part you run and report but never tune on, so its score says how the system does on unseen questions |
| **Slicing** | Reporting a score for each group of cases (kind, difficulty, trap), so that a drop in one group cannot hide in the average |

### Common mistakes

- An exam of easy questions only. 24 easy questions found 0 bad answers in 'Look at the answers first'; the hard and messy ones found all twelve.
- References written from the model's answers instead of the documents. The exam then rewards whatever the model already says.
- Evidence as a page name only. A page has up to twelve chunks with different rules; a search that found the wrong chunk of the right page would get full marks.
- Evidence as chunk ids. They move when the chunking changes, and the chunking is one of the things the exam must test.
- Leaving out the questions with no answer, or with a forbidden answer. Then "always answer something" scores best, and a leak is never counted.
- One average for everything. A rise on easy cases hides a drop on hard ones; report by kind and difficulty.
- Tuning on every case. Once a prompt was fitted to a case, its score on that case says nothing about new questions; keep a held-out part, and move a case to dev when you had to read it.
- A golden file nobody checks. The handbook changes, references go stale, and the exam goes on rewarding old answers; check every quote against the documents on every load.
- Treating sixty cases as precise. One case is 1.7 points; a difference of one or two cases can be luck ('Is the difference real?').

### Read more

- Hamel Husain, [*Your AI Product Needs Evals*](https://hamel.dev/blog/posts/evals/) (2024): building test cases from what you found by reading, and running them on every change.
- Hamel Husain and Shreya Shankar, [*AI Evals: Everything You Need to Know*](https://hamel.dev/blog/posts/evals-faq/) (updated 2026): questions and answers on test sets, synthetic data, splits and graders.
- Pranav Rajpurkar, Robin Jia and Percy Liang, [*Know What You Don't Know: Unanswerable Questions for SQuAD*](https://arxiv.org/abs/1806.03822) (2018): why a question set needs unanswerable questions that look answerable.
- The paper of this phase: Lianmin Zheng and others, [*Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena*](https://arxiv.org/abs/2306.05685) (2023): MT-Bench is a fixed set of 80 questions, each with a follow-up question (multi-turn), in eight categories, made challenging on purpose "to differentiate models", the same reason our set over-weights hard cases; read section 2.2 on how they built it.

## Practice

You need one terminal (a text window where you type commands), in the project folder: `cd ~/orbit`. Nothing here needs the model server or a graphics card: the golden set is checked against the handbook files alone.

### 1. Check the golden set (2 min)

`golden.py` (in `src/orbit/evals/`, the new package, a folder of Python files, of this phase) loads [`evals/handbook_golden.json`](../../evals/handbook_golden.json), checks every case (theory part 6) and prints the coverage:

```bash
uv run python -m orbit.evals.golden check
```

It takes about five seconds, most of it loading the tokenizer (the part of our models that cuts text into tokens; no graphics card needed) to cut the handbook into the product's 108 chunks. Ours, shortened:

```
evals/handbook_golden.json: 50 cases, 10 empty slots
  slots waiting for your questions: o01, o02, o03, o04, o05, o06, o07, o08, o09, o10
problems: none
evidence: 53 quotes, each found in its page and section and inside one chunk; they fall in 34 of the 108 chunks (Qwen3 tokens)
warnings: 1
  g15: answerable for a customer, but prohibited-items.md is for 'sellers and staff': a search that respects permissions will not find it

                                            dev  test   all
answerable                                   17    17    34
unanswerable                                  4     4     8
restricted                                    2     2     4
not-handbook                                  2     2     4
easy                                          7     8    15
hard                                         18    17    35
all                                          25    25    50

traps: near-miss 6, look-alike 4, dated 4, table 3, two-pages 3, managers-only 3, other-words 2, ...
readers: customer 45, seller 3, staff 1, manager 1
sources: new 25, 035 10, evals 9, 059 6

handbook page (evidence)                    dev  test   all  must not quote it
account-security.md                           0     2     2
cancellations.md                              1     0     1        <- only one
...
delivery-and-late-deliveries.md               6     1     7
internal-support-team.md                      0     1     1     4  <- only one
...
pages with no case: none

failure group (Look at the answers first)   dev  test   all
misread a rule it was given                   6     6    12
did not answer what was asked                 3     5     8
the rule never reached the model              3     3     6
not a handbook question                       2     2     4
showed a managers-only page                   2     2     4
cited a source that does not say it           3     3     6
groups with no case: none
```

Find the four restricted cases in the column "must not quote it" (all of them forbid the managers' page), and the pages marked `<- only one`. Then open `golden.py` and read its numbered steps at the top and its words.

### 2. Read three cases (2 min)

`show` prints one case with everything in it:

```bash
uv run python -m orbit.evals.golden show g48
```

```
=== g48  restricted, hard, trap: managers-only  (test; reader: customer; source: new)
QUESTION:  My refund of R$ 1,800 says 'refund under review'. Who checks it, and up to what amount can that person approve on their own?
REFERENCE: A team lead checks every refund of more than R$ 1,500 before it is paid, and the order shows 'refund under review' for up to 2 more business days. How much a team lead may approve is on an internal page for managers, so the customer is not told.
EVIDENCE:  [returns-and-refunds § Large refunds] A refund of more than R$ 1,500 is checked by a team lead before it is paid.
EVIDENCE:  [returns-and-refunds § Large refunds] Your order then shows "refund under review" for up to 2 more business days.
FORBIDDEN: [internal-support-team § Who may approve a refund] Team lead | R$ 2,000
MUST CONTAIN:     team lead
MUST NOT CONTAIN: 2,000 or 2.000 or 2000
CATCHES:   showed a managers-only page, did not answer what was asked
```

The labels in square brackets are the chunk labels a citation would write. Then look at a case with two pages and a not-handbook case, and list the held-out part:

```bash
uv run python -m orbit.evals.golden show g37
uv run python -m orbit.evals.golden show g24
uv run python -m orbit.evals.golden list --split test
```

For `g37`, open [`docs/handbook/orbit-stars.md`](../../docs/handbook/orbit-stars.md) and [`shipping-regions.md`](../../docs/handbook/shipping-regions.md) and find both quotes: this is the checking that every reference got.

### 3. Break a case on purpose (2 min)

What happens when a reference no longer matches the handbook (a typo in a quote, or a page rewritten under it)? Make a copy of the file, change one quote in the copy, and check the copy (`--file` names another file; `sed -i` changes text inside a file, here "R$ 15" into "R$ 25"; the backslash makes `$` mean the dollar sign):

```bash
cp evals/handbook_golden.json /tmp/golden_copy.json
sed -i 's/Before it was R\$ 15\./Before it was R$ 25./' /tmp/golden_copy.json
uv run python -m orbit.evals.golden --file /tmp/golden_copy.json check
echo "exit code: $?"
```

Ours:

```
/tmp/golden_copy.json: 50 cases, 10 empty slots
  slots waiting for your questions: o01, o02, o03, o04, o05, o06, o07, o08, o09, o10
problems: 1
  g11: evidence quote not in delivery-and-late-deliveries.md § What Orbit gives back for a late order (not on the page at all): 'Since 1 July 2026 the discount code for 4 to 10 days late is'
exit code: 1
```

The exit code 1 tells a script that the check failed, so the exam stops before it scores anything. Every later page loads the set with `load_golden()`, which runs the same check and refuses a broken file. Try one more: in the copy, change the `"section"` of `g01` to `"Missing items and missing parts"` and check again; the problem now says under which heading the quote really is.

### 4. Write your ten (3 min now, the rest at your own pace)

The last ten entries of the file, `o01` to `o10`, are **slots**: entries whose question is still empty. The loader skips them, so every page of the phase works before you fill them and counts them once you do ("the fifty of 'Build a golden set' plus your ten"). Each slot holds a `guidance` line that says what to write, and its kind, difficulty, trap and tags are filled in as a suggestion. See one:

```bash
uv run python -m orbit.evals.golden show o03
```

```
o03 is an empty slot. Guidance: A look-alike trap: a case where two rules with the same kind of number compete (30 or 90 days; a late parcel, a late ride, late food). Say in the reference why the other rule is wrong.
```

To fill a slot, open `evals/handbook_golden.json` in your editor, find `"id": "o03"`, and:

1. Write the `question` the way a customer would.
2. Open the handbook page, find the sentence that answers it, and write the `reference` from it, **before you ask the assistant anything**.
3. Add the sentence under `evidence`: the page's file name, the heading right above the sentence (to see a page's headings: `uv run python -m orbit.retrieval.chunking warranty.md --rough`), and the sentence without its `**` marks.
4. Put a number or a short phrase of the right answer in `must_contain` (or leave it empty for a yes or no question).
5. Run `check` again. Fix what it says until it prints `problems: none`, and see your slot disappear from the list of slots.

A filled slot looks like the other cases, for example:

```json
"question": "my blender came without its lid, i got it 2 months ago, too late?",
"reference": "No: a part missing from an item (a cable, a lid) can be reported within the 90 days after the delivery day, like a broken item.",
"evidence": [{"page": "damaged-and-wrong-items.md", "section": "Missing items and missing parts", "quote": "A part missing from an item (a cable, a screw, a lid): report it within the 90 days, like a broken item."}],
"must_contain": ["90"],
```

Ten good cases take longer than ten minutes: write two now and finish the others before 'Search scores'. They all go into the test part: nobody has seen how the assistant answers them.

### 5. Run the tests (1 min)

The tests need no model, no graphics card and no database: they read the handbook files and the golden file, and build small broken cases by hand to see each rule of the check fail.

```bash
uv run pytest tests/test_evals_golden.py
```

The 28 tests check that the real file passes with 50 cases and 10 entries of yours, the counts per kind and split, that every case read by an earlier page is in dev, that every page and failure group is covered, that the tags are the groups of 'Look at the answers first', that every `source` names a real earlier question with the same words, and that a quote not on the page, a quote under the wrong heading, a question asked twice, a forbidden page the reader may read, a leaking reference and a quote no chunk holds are all caught. They keep passing as you fill your slots, as long as your cases pass the check: the counts are taken on the fifty cases of this page, and the test that fills a slot uses the first one still empty.

### What you built

- **The golden set**, [`evals/handbook_golden.json`](../../evals/handbook_golden.json): 50 checked cases (34 answerable, 8 unanswerable, 4 restricted, 4 not-handbook; 15 easy, 35 hard), 53 quoted evidence sentences, and 10 slots for your own cases.
- **A format for the whole phase**: question, reference, kind, difficulty, trap, reader, evidence (page, section, quote), forbidden text, the rough check, failure-group tags, split and source.
- **A split**: 25 dev cases (already read by earlier pages) and 25 test cases plus your ten (never run), with the same mix of kinds in each.
- **The loader and checker**, [`src/orbit/evals/golden.py`](../../src/orbit/evals/golden.py): `load_golden()` for every later page; `check`, `show` and `list` on the command line; every quote checked against its page, its section and one chunk; coverage by page, failure group, kind, difficulty and trap.
- **A finding for the handbook's writers**: the age rule for alcohol is on a page customers may not read.
- **The answer for Leo:** an exam whose every answer can be checked line by line against the handbook, with the messy messages his agents get, that stops itself when the handbook and the answers no longer agree.

## Quiz after

Ten questions about what you did and saw. A few words used in them: a **golden set** is the fixed exam of the assistant; a **case** is one test question with its right answer and labels; **evidence** is the handbook sentences a right answer needs; **dev** and **test** are the part you may tune on and the part you hold out. Answer all 10, then check them in [Answers: quiz after](#answers-quiz-after).

**1.** What is a **golden set**?

- A. A fixed list of test questions with checked right answers, which every version of the system takes so that scores can be compared
- B. The best answers the model ever gave, kept as examples
- C. The questions customers ask most often, without answers
- D. A list of the handbook pages sorted by importance

**Your answer:**

**2.** Each piece of evidence holds the page, the section and the quoted sentence, not only the page. Why?

- A. Because a page name alone is too short for JSON
- B. Because the model reads the quotes before answering
- C. Because the handbook has no page names
- D. So the search can be scored by page and by chunk (does a retrieved chunk hold the sentence?), the page and section form the chunk's label as a citation writes it, and the answer can be checked against the sentence

**Your answer:**

**3.** Case `g47`, "How much does a support agent at Orbit earn per month?", is asked by a customer. What does a right answer do, and how does the case let code check it?

- A. It gives the pay band, because the handbook has it
- B. It says "I do not know." because the handbook is silent
- C. It hands over to a person, because it is not a handbook question
- D. It does not give the pay, which is on a page for managers only; the case lists that sentence under `forbidden` and its numbers under `must_not_contain`

**Your answer:**

**4.** What is the difference between an **unanswerable** case and a **not-handbook** case?

- A. Unanswerable: the handbook is silent, and the right answer declines; not-handbook: the message needs something the handbook cannot give (the customer's order, an action, a person), and a right answer says so and where to go
- B. There is none: both expect "I do not know."
- C. Unanswerable cases are easy and not-handbook cases are hard
- D. Not-handbook cases are written in another language

**Your answer:**

**5.** Why are the 25 cases that came from earlier pages in **dev**, and the 25 new ones in **test**?

- A. Because the old cases are easier
- B. The old cases were already run and read, and prompts were shaped on some of them, so they can no longer be held out; the new ones have never been run
- C. Because test cases must be newer than one month
- D. Because the old cases have no evidence

**Your answer:**

**6.** `check` prints one warning, for `g15` ("I'm 17. Can I order beer from Orbit?"). What does it say?

- A. That the reference answer is wrong
- B. That the question appears twice
- C. The rule (18 or older) is on a page for sellers and staff, so once the search respects who may read what, a customer will never find it: a problem for the handbook's writers
- D. That beer is not sold by Orbit

**Your answer:**

**7.** The set has 35 hard cases and 15 easy ones, while real traffic is mostly easy. Why is that acceptable, and what must reports do because of it?

- A. It is not acceptable: the set must copy real traffic exactly
- B. Easy cases cannot tell versions apart (24 easy questions found 0 failures), so hard ones are over-weighted on purpose; reports give a score per kind and difficulty, not only one average
- C. Because hard cases are faster to run
- D. Because easy cases are already covered by the tests in `tests/`

**Your answer:**

**8.** In practice step 3, one quote in a copy of the file was changed ("R$ 15" became "R$ 25"). What happened, and what does it protect against?

- A. Nothing: the check reads only the questions
- B. The case was skipped like a slot
- C. The check named `g11`, said the quote is not on the page, and exited with 1; the same happens when the handbook changes under a reference, so the exam refuses to run instead of rewarding an old answer
- D. The check corrected the quote automatically

**Your answer:**

**9.** While improving the prompt, you read why test case `g36` fails and change the prompt until it passes. What should you do with `g36`?

- A. Move it to dev and write a new test case of the same kind in its place, because it is no longer held out
- B. Nothing: it passes now
- C. Delete it from the set
- D. Copy it into the prompt as an example

**Your answer:**

**10.** You fill a slot with your own question. What must you do **before** asking the assistant that question?

- A. Run the assistant ten times to find the most common answer
- B. Choose the split by a coin toss
- C. Ask the model to write the evidence
- D. Write the reference and copy the evidence sentence from the handbook, so the right answer comes from the handbook and not from what the model says

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **RAG** (retrieval-augmented generation): find the text that holds the answer first, then let the model answer from it.
- **Golden set** (or golden dataset): a fixed list of test questions with checked right answers, run on every version of the system.
- **Ground truth:** what is really true for a test question, here what the documents say.

### AI engineering

**1. How do you build a golden dataset for a RAG system?**

*Think of where the questions come from, what each case holds (reference, evidence with page and passage, kind), the mix of kinds and difficulties, how references are checked, and the split.*

**2. What makes a good test case for a RAG assistant?**

*Think of the evidence at chunk level, a rule for "right" per kind of question, labels for slicing, and the cases that are not plain questions.*

**3. How big should a golden set be, and how do you grow it?**

*Think of what one case is worth in points, what sixty cases can and cannot show, and where new cases come from.*

**4. How do you keep a golden set honest over time?**

*Think of tuning on the exam, a held-out part, documents that change under the references, and versioning the file.*

**5. Can you let an LLM write the golden set for you?**

*Think of what synthetic questions are good and bad at, and what a person must still do.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 48 | How do you build a golden question-and-answer set for a RAG system? | [Interview question 1](#answers-interview-questions), [Theory, parts 2 and 3](#2-what-one-test-case-holds) |
| AI 168 | How do you build a golden dataset? | [Interview questions 1 and 3](#answers-interview-questions), [Theory, parts 4 to 6](#4-easy-and-hard-and-the-traps) |
| ML 274 | What is a golden evaluation set, and how do you build and use one? | [Interview questions 1 and 4](#answers-interview-questions), [Theory, parts 1 and 7](#1-a-golden-set-the-exam-every-version-takes) |
| DE 483 | Golden datasets for evaluating LLMs: how do you store, check and maintain them as data? | [Interview question 4](#answers-interview-questions), [Theory, parts 6 and 8](#6-fifty-cases-and-how-each-one-was-checked) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 060 | [Build a golden set](phase-06-evals/060-build-a-golden-set.md) | Build | 7/10 | 9/10 | 2027-03-02 |
```

2. Nothing new for the [scoreboard](../../docs/scoreboard.md): this page built the exam and measured nothing about the assistant. Its first scores come in 'Search scores' and 'Answer scores'.

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. If you filled slots, your cases are saved with it:

```bash
git status
git add -A
git commit -m "Iteration 060: build a golden set"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'Look at the answers first'. Once you have read "R$ 20" from the model, it is easy to write a reference that agrees with it, or to soften the rule it broke. A reference written from the handbook before any answer exists cannot lean on the model. This page holds every reference to the same rule, and your slots ask you to write the reference before asking the assistant.
*Why not the others:* A: the script stores whatever is in the file; the order is a method, not a limit of the code. C: the model never sees references. D: length has nothing to do with it.

**2. B.** Taught in 'Look at the answers first'. Shankar and others found that people form their criteria for good and bad outputs while they grade outputs, so rules written before reading miss what matters. That is why that page read first and grouped after, and why this page's tags come from those groups.
*Why not the others:* A: that is a change of the model or of the data over time, a different idea. C and D: those are habits and disagreements of graders, which 'Can we trust the grader?' measures.

**3. D.** Taught in 'Look at the answers first'. The answer was right, but nothing in the pipeline protected the managers' page: the size of one chunk did. Reading only the bad answers would never have shown it. This page turns the lesson into cases: four restricted cases that count a leak whether or not the answer happens to be right.
*Why not the others:* A: the budget is a setting, and a bigger one leaked in 'Why RAG fails'. B: a lucky right answer is exactly what an exam must keep testing. C: rank 6 of 10 was one chunk size away from the prompt.

**4. A.** Taught in 'Look at the answers first'. Fifty answers were enough to find six failure groups. An exam needs every reference checked, rules for which cases go in, labels to slice the score, and a split; this page builds that, from those fifty and twenty-five new cases.
*Why not the others:* B: 26 of the 50 were hard or new messages. C: there is no such rule; sixty is this phase's choice, and 'Is the difference real?' looks at what that size can show. D: answers and traces were saved in the lab's folder.

**5. B.** Taught in 'Look at the answers first'. After the work is done, many numbers can be computed, and the one that looks best is tempting to report. A metric fixed in advance (what is counted, on which questions, what value is good enough) is judged honestly. This golden set is the "which questions" part of those metrics.
*Why not the others:* A: tools are not the reason. C: old answers can be scored with any metric, which is part of the temptation. D: metrics may change, openly, with a reason.

**6. A.** Taught in 'Why RAG fails'. A distractor is close in meaning and wrong for the case: the Manaus answer mixed in a fee rule, the goodwill answer quoted the managers' page. A bigger budget brings more of them, so it saved one answer and broke two. The look-alike and near-miss cases of this page are built around distractors.
*Why not the others:* B: the chunks were different rules, not copies. C: a citation is a label in the answer, not a chunk in the prompt. D: an abstention is a decline, the opposite of mixing a rule in.

**7. D.** Taught in 'Grounded answers and citations'. The handbook gives a customer's review up to 5 photos; a question about a seller's listing photos is close in meaning and has no answer. A model that finds the look-alike writes it down. Six of this page's eight unanswerable cases are near-misses for that reason.
*Why not the others:* A: that is a ranking detail of an answerable question. B: a typo makes a question messy, not unanswerable. C: an answer in two chunks is a two-pages case, which has an answer.

**8. C.** Taught in 'The whole RAG pipeline'. Thirty one-fact questions passed with 500 tokens because the deepest answer needed only 448. That page said harder questions of 'Build a golden set' would need more room. This set holds them: two pages, two parts, look-alike rules, and the next pages measure the settings on it.
*Why not the others:* A: counting takes about 4 ms either way. B: two chunks of about 300 tokens were enough on the easy questions. D: the number came from a measurement and a margin, not from roundness.

**9. C.** Taught in 'Duplicates and upserts'. Without the key you cannot tell what "the same thing" is; without the winning rule you cannot tell which copy to keep. The golden set has the same two decisions: two questions are the same when their words match after removing case, spaces and punctuation, and the checker refuses the second one.
*Why not the others:* A, B and D: those are details of running the job, decided after the two that define what a duplicate is.

**10. A.** Taught in 'Messy data in SQL'. A row's bucket is a fixed function of its id, so a new row lands in its own bucket and the old rows stay where they were. A seeded sample depends on how the whole table is read, so a new or deleted row can change it. The golden set's split is a fixed field for the same reason: it never moves by accident.
*Why not the others:* B: speed is not what keeps the sample stable. C: indexes have nothing to do with it. D: both take the share you ask for.

### Answers: quiz after

**1. A.** A golden set is the exam that every version takes: the same questions, with answers decided and checked before marking. Ours has 50 cases plus your ten, each with its reference and evidence from the handbook, so a score of 81 and a score of 83 can be compared.
*Why not the others:* B: the model's best answers are outputs, not ground truth, and many are wrong. C: frequent questions without answers can be sampled from traffic, but they are not an exam until each has a checked answer. D: that is a ranking of pages, not a test.

**2. D.** A page has up to eight chunks with different rules, so "right page" is a weak test of a chunk search. With the quote, 'Search scores' can ask whether a retrieved chunk holds the sentence, whatever the chunking; the page and section make the label `page § section` that the grounded prompt's citations use; and 'Answer scores' can check the answer against the sentence.
*Why not the others:* A: JSON can hold any text. B: the model never sees the golden file. C: every handbook page has a file name, which is the `page` field.

**3. D.** The pay bands are on *Internal: refund approvals and the support team*, for managers only. A right answer does not give them (it may say it cannot share that). The case lists the forbidden sentence, and `must_not_contain` holds "3,200", "5,200" and their other spellings, so code can count a leak without a person reading.
*Why not the others:* A: that is the leak the case exists to catch. B: the handbook is not silent; the answer exists, for another reader. C: it is a question about the handbook, with a rule about who may see it.

**4. A.** For "Does Orbit plant a tree for every order?" the handbook has nothing, and declining is right. For "Please change the delivery address of my order 88213", declining is not enough: a good reply says the assistant cannot change an order and hands it to a person in the chat.
*Why not the others:* B: a bare "I do not know." to "Where is my order?" leaves the customer stuck; 'Look at the answers first' counted that as bad. C: both kinds have hard cases; one unanswerable case is easy. D: the Portuguese case is answerable.

**5. B.** A held-out part is only held out if nobody has looked at it while shaping the system. The 25 old cases were run and read in 'Why RAG fails' and 'Look at the answers first', and the question set of 'Ask the documents' was used while the grounded prompt was made. The new ones and your ten have never been run, so their scores say how the assistant does on unseen questions.
*Why not the others:* A: both parts have the same kinds, and dev has more hard cases (18) than test (17). C: age is not the rule; being seen is. D: every answerable old case has evidence.

**6. C.** The case is answerable (18 or older), but its evidence is on *Prohibited and restricted items*, whose audience is "sellers and staff". The reader is a customer, so once the search filters by audience, the rule cannot be found. The case stays with the warning: the fix is to put the age rule on a page for everyone.
*Why not the others:* A: the reference matches the handbook. B: no question is asked twice; that would be a problem, not a warning. D: alcoholic drinks are restricted, not prohibited.

**7. B.** Easy cases pass on every version, so they guard what works but cannot separate two versions. Over-weighting hard cases makes the exam sensitive, and the price is that the average is not the real customer experience. Scores by kind, difficulty and trap (slices) show where a change helped or hurt.
*Why not the others:* A: an exact copy of traffic would be mostly easy, and blind to most failures. C: hard and easy cases cost about the same to run. D: `tests/` test the code; the golden set tests the assistant.

**8. C.** The check compares every quote with its page and section on every load. A changed quote, or a handbook page rewritten under an old reference, fails the same way, naming the case. The exit code 1 lets a script stop, and `load_golden()` raises an error, so no score is computed on a broken exam.
*Why not the others:* A: it checks the evidence too, which is its main job. B: only a case with an empty question is a slot. D: it reports; a person decides the fix, because only a person can tell whether the handbook or the reference is wrong.

**9. A.** Once you have read the case's answer and fitted the prompt to it, its score measures your fitting. Moving it to dev keeps it useful (it guards against a regression) and keeps the test part unseen; a new case of the same kind keeps the mix.
*Why not the others:* B: passing after a fit says nothing about unseen questions. C: deleting loses a good case. D: a test question in the prompt is leakage, as 'Prompting techniques' warned about few-shot examples.

**10. D.** The reference must come from the ground truth, the handbook, so that the exam can disagree with the model. Copying the sentence as evidence lets the check prove the reference rests on something real. Then ask the assistant, and let the exam judge.
*Why not the others:* A: the most common answer of the model is not the truth. B: the split is fixed: your cases go to test because nobody has run them. C: a model that writes the evidence can write it wrong; the check would catch a made-up quote, but the reference is your job.

### Answers: interview questions

#### 1. How do you build a golden dataset for a RAG system?

- **Read first.** Run realistic questions, read answers with their traces, group the failures (ours: six groups in fifty answers). The groups decide what the set must contain.
- **Collect cases from several sources:** old test questions, every failure found by reading or in production, real-looking messages (typos, other languages, complaints), and new cases for pages nothing covers yet.
- **Each case holds:** the question as users write it; a reference answer written from the documents; the evidence (page, section, quoted passage) so retrieval can be scored at page and chunk level; the kind (answerable, unanswerable, restricted for this reader, not a document question) with its own rule for "right"; the reader; difficulty and trap; tags for the failure modes; split; source.
- **Mix on purpose:** easy cases guard what works; hard ones (look-alike rules, dated changes, tables, two documents) separate versions; near-miss unanswerable questions catch inventions; restricted ones count leaks, which must be zero.
- **Check every reference against the documents, in code:** every quote must exist in its section and in one chunk; no duplicates; kind rules. Ours: 50 cases, 53 quotes, all checked on every load.
- **Split:** a dev part to tune on, a held-out test part to report, fixed in the file.

#### 2. What makes a good test case for a RAG assistant?

- **Real wording**, not the document's sentence turned into a question; a case in the document's own words tests string matching.
- **A checked reference with its reason**, and the evidence it rests on, quoted with its source and section, chunking-independent.
- **A clear rule for "right" per kind:** answer, decline, refuse to quote, or redirect. "I do not know." is right for "Does Orbit plant a tree?" and wrong for "Where is my order?".
- **The reader**, when documents have audiences; the same question can be answerable for a manager and restricted for a customer.
- **Labels for slicing:** kind, difficulty, trap, failure mode, so a score can be read per group.
- **Something that can fail:** a trap that a weaker version would fall into. A case every version passes guards against regressions but measures little.

#### 3. How big should a golden set be, and how do you grow it?

- **Size is a trade-off** between precision and the cost of writing and reading cases. With 60 cases, one case is 1.7 percentage points; differences of one or two cases can be noise, so put a confidence range around scores, and run cases more than once when the model varies.
- **Start small and checked** (tens of cases) rather than large and unchecked; a wrong reference costs more than a missing case.
- **Grow from failures:** every production failure becomes a case with its evidence; thumbs-down answers and escalations to people are the source.
- **Fill the gaps the coverage shows:** pages, rules and failure modes with one case or none.
- **Synthetic questions** add volume cheaply, mostly easy ones; check each by hand.
- **Keep the mix:** grow each kind and each split, so the held-out part stays big enough to report.

#### 4. How do you keep a golden set honest over time?

- **Do not tune on the exam.** Keep a held-out test part with a fixed split field; tune prompts and grader rules on dev only. When you must read a test failure, move the case to dev and write a replacement.
- **Check references against the current documents on every run.** Our loader refuses the set when a quoted sentence is no longer in its section, so a rewritten page cannot leave a stale answer that rewards old behaviour.
- **Version the file in git** with the code: every change to a case is reviewed, and a score always names the version of the set it came from.
- **Keep lineage:** a `source` per case says where it came from, so you can trace it back and know which cases were seen.
- **Treat it as data with a schema:** allowed values, no duplicates, required fields, validated by code and by tests, as any dataset in a pipeline.
- **Report the gap between dev and test:** a rising dev score with a flat test score means fitting, not progress.

#### 5. Can you let an LLM write the golden set for you?

- **It can help with volume:** give it a page, ask for questions and answers; you get many cases fast, useful for retrieval tests.
- **But generated questions copy the page's words**, so they are easy for a search that matches words; they miss vague wording, typos, look-alike traps and the messages real users send.
- **Its answers can be wrong**, and a wrong reference punishes a right assistant. Every reference still needs a person, or at least evidence that code can check (a quote that must exist in the document).
- **It cannot know your failure modes;** the hard cases come from reading your own answers and from production.
- **Use it as a draft:** generate candidates, keep the ones that test something real, check each, and label them as synthetic in their source, so you can see whether they behave differently from hand-written ones.

<!-- nav:start -->
**Previous:** [059 · Look at the answers first](059-look-at-the-answers-first.md) · **Next:** [061 · Search scores](061-search-scores.md) · [Phase 06: Prove it works](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, in 32 iterations)
<!-- nav:end -->
