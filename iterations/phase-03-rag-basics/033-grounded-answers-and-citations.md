# 033 · Grounded answers and citations

`AI` · `Build` · [Phase 03: Ask the documents](README.md) · 30 minutes

**Goal:** make Orbit's assistant honest. It answers only from the handbook pieces it was given, it puts the name of the piece after every sentence (a citation), and it answers "I do not know." when the pieces do not hold the answer. Then check every citation with code, and measure the new prompt against the old one on 30 questions the handbook answers and 12 it does not.

**You will learn:** what a grounded answer is, and why a model invents an answer when the text it was given comes close but does not answer; how to write a prompt template that sets three rules; how to name the pieces so that a citation can be checked; what a citation checker can prove and what it cannot; what abstention is, which two mistakes it trades against each other, and how to measure both; why a similarity score cannot decide "I do not know"; how structured output can make an invented citation impossible, and what that costs; and what to do, step by step, when a model still makes an answer up.

**Words you need first:**

- **RAG** (retrieval-augmented generation): find the text that holds the answer first, then let the model write the answer from it ('What RAG is, and the simplest one').
- **Chunk:** one piece of a handbook page, cut at its headings, with its page and its **heading path** (the headings above it, such as "Returns and refunds > Change-of-mind returns > What a return costs") ('Chunking').
- **The pipeline:** our program `pipeline.py` with three commands: `index` (cut the handbook into 108 chunks and store their vectors), `ask` (find the best chunks, keep as many as fit into a **context budget** of tokens, let the model answer) and `eval` (measure). Its default setting `10/1000` means "the ten best chunks, as many as fit into 1,000 tokens" ('The whole RAG pipeline'). A **token** is a small piece of text, a word or part of one, that a model reads as one unit.
- **System message:** the first message of a chat, written by the app, with the instructions the model should follow ('Messages, roles and the context window').
- **Structured output:** asking the model for an answer in an exact shape, a **JSON** object (a text format for data: `{"name": value}`), described by a **schema**; our model server can enforce the schema while the model writes (**constrained decoding**) ('Structured output').
- **The handbook questions:** `evals/handbook_questions.json`: questions with their right answers, and an automatic check that calls an answer right when it contains every required number or phrase ('What RAG is, and the simplest one').

> **From Leo, head of customer support:** Last week a seller asked the assistant how many photos a product listing may have. It answered "up to 5" in a calm voice, and he rebuilt forty listings around it, but 5 is the limit for a customer's review, and the handbook says nothing about listings. I want the assistant to answer only from our handbook, to show the page behind every sentence so that my agents can check it in seconds, and to say "I do not know" when the handbook is silent. A wrong answer costs me a complaint; "I do not know" costs me one chat with a person.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Ask a question both ways, read the template and the checker, catch an invented citation, measure | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught: the labels, the scores, the answer and the log of the RAG pipeline, the metadata of a chunk, the automatic check of the handbook questions and the dated rules of the handbook, enforced lists of values and the two kinds of trying again in structured output, and offline against online numbers. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 033` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **chunk** is one piece of a handbook page; a **prompt** is everything the model reads before it answers; a **token** is a small piece of text that a language model reads as one unit; the **cosine** (cosine similarity) is a score from -1 to 1 of how close two texts are in meaning.

**1.** *(review: 'The whole RAG pipeline')* In the prompt of 'The whole RAG pipeline', each chunk sits inside a tag such as `<chunk id="returns-and-refunds.md#4" page="returns-and-refunds.md">`, with its heading path on the first line. What are these labels for, and what do they cost?

- A. They make the search faster, and cost nothing
- B. The model server needs them to count the tokens; they cost one token per chunk
- C. They show where each chunk starts and ends and where it came from, so that the model and a person who reads the log can say where a fact came from; they cost tokens (a chunk with 125 tokens of text cost 165 in the prompt)
- D. They tell the model which chunk holds the answer; they cost 2 tokens each

**Your answer:**

**2.** *(review: 'The whole RAG pipeline')* For "How much does it cost to send back an item I no longer want?", the best chunk (*What a return costs*) had a cosine of 0.639, and the second (*Large items*, on another page) had 0.638. What does this tell you?

- A. The scores of a search by meaning lie close together: the right chunk could as well have come second, so the model gets several chunks, and some of them are about other rules
- B. The two chunks say the same thing
- C. The search is broken
- D. The second chunk should be removed from the index

**Your answer:**

**3.** *(review: 'The whole RAG pipeline')* What does `RagPipeline.answer()` give back, besides the text of the answer?

- A. The chunks that went into the prompt, every chunk the retriever brought (also the ones the budget skipped), the tokens, and the seconds of each stage
- B. Only the cosine of the best chunk
- C. The whole index
- D. A score that says whether the answer is right

**Your answer:**

**4.** *(review: 'Chunking')* In the table of metadata of 'Chunking', what are a chunk's fields `page` and `title` (for example `returns-and-refunds.md` and "Returns and refunds") for?

- A. To order the chunks inside their page
- B. To show the source of an answer (a citation), and to check it
- C. To fit the chunks into a budget of prompt tokens
- D. To decide who may read the chunk

**Your answer:**

**5.** *(review: 'Structured output')* A JSON schema (a description of the shape an answer must have) says that a field is one of an `enum`, for example `["low", "normal", "high"]`. Our model server enforces the schema while the model writes. What can the model write in that field?

- A. Only one of the listed values: the server blocks every token that would lead to anything else
- B. Any text; the server checks it afterwards and sends an error
- C. Any of the listed values, or nothing at all
- D. A value close to one of the listed ones, such as "medium"

**Your answer:**

**6.** *(review: 'What RAG is, and the simplest one')* The automatic check of the handbook questions calls an answer right when every required number or phrase (its `must_contain`, for example "19.90") appears in it as a whole word or number. What can this check get wrong?

- A. Nothing: when the number is in the answer, the answer is right
- B. It can accept a wrong answer that happens to contain the number ("1 to 3 business days" passed for a rule of 3 days), and it can miss a right answer that is written another way
- C. It finds "3" inside "30"
- D. It works only on the questions that have no answer

**Your answer:**

**7.** *(review: 'The whole RAG pipeline')* The log `data/rag/answers.jsonl` (one line of JSON for every answer) keeps every chunk the retriever brought, with `used: false` for the ones the budget skipped. Why keep the skipped ones?

- A. To make the file bigger, so that it is easier to find
- B. Because the format of the log cannot leave a record out
- C. Because "found but not used" and "not found" need different fixes (a bigger budget, or a better search), and only the full list tells them apart
- D. So that the model can read them with the next question

**Your answer:**

**8.** *(review: 'What RAG is, and the simplest one')* Handbook pages keep dated notes, such as "Since 1 March 2026, a change-of-mind return costs R$ 19.90 ... Before 1 March 2026 change-of-mind returns were free". Why does this make answering harder?

- A. The tokenizer (the program that cuts text into tokens) cannot read dates
- B. Dates make the chunks too long for the budget
- C. The search by meaning skips sentences with dates
- D. Both rules are true, for orders of different dates; an answer that keeps only one of the two sentences can give the old rule as today's, or today's rule for an old order

**Your answer:**

**9.** *(review: 'From a business goal to an ML task')* "A model can win offline and lose online." What do **offline** and **online** mean there?

- A. Offline: on a computer without internet; online: on a server
- B. Offline: the model is switched off; online: it answers
- C. Offline: measured by people; online: measured by a program
- D. Offline: measured on past data before the launch, on a test set; online: measured on real users after the launch; the two can disagree because the past may not look like the future

**Your answer:**

**10.** *(review: 'Structured output')* Orbit has two kinds of "trying again": the one of `ModelClient` ('A client that survives errors') and the one of `ask_structured()`. Which pairing is right?

- A. Both send the same request again after a wait, without changes
- B. The client tries again when the request **failed** (no answer: the server was busy, the network broke); `ask_structured()` asks again when the request **worked** but the answer is **wrong**, and tells the model what was wrong
- C. The client tries again when the answer is wrong; `ask_structured()` when the server is down
- D. Neither tries again: both return an error at once

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Why a model invents an answer when the chunks do not hold one, the three rules of a grounded prompt, how citations are named and checked, what abstention trades, the structured variant, what we measured, and what to do when a model still makes something up. Every new word is explained the first time it appears. All numbers come from the pipeline of this iteration, [`src/orbit/retrieval/pipeline.py`](../../src/orbit/retrieval/pipeline.py) and its new part [`src/orbit/retrieval/grounded.py`](../../src/orbit/retrieval/grounded.py), run on our server with Qwen3-8B and Qwen3-Embedding-0.6B on one Tesla V100 graphics card, at temperature 0 (greedy decoding: the same question always gives the same answer).

### 1. When the chunks come close but do not answer

'The whole RAG pipeline' got 30 of 30 right with its default setting: whenever the chunk with the answer reached the prompt, the model answered right. But a pipeline always hands the model *something*. The retriever returns the ten closest chunks even when none of them holds the answer, because "closest" is not "right". That happens in two cases:

- the handbook has no answer at all: an **unanswerable question**, such as "Does Orbit offer a discount for students?";
- the handbook has the answer, but the retriever did not bring it, or the budget dropped it: a **retrieval failure** ('The whole RAG pipeline' showed one at a budget of 300 tokens).

In both cases the model reads chunks that look related and do not answer. What does it do? A **hallucination** is a confident statement that is not true; in RAG, an answer that the given text does not support. To find out how often it happens, this page added six new unanswerable questions to the question set (ids 37 to 42), and asked all twelve with the prompt of 'The whole RAG pipeline', which we now call the **plain** prompt (it says "Answer from the handbook pieces above" and nothing about what to do when they are silent):

| Question (unanswerable) | Plain prompt, setting 10/1000 |
|---|---|
| 31. Does Orbit offer a discount for students? | "The handbook does not mention anything about Orbit offering a discount for students." |
| 37. How much should I tip an Orbit ride driver? | "The handbook does not provide specific information about tipping ... You may tip the driver directly as you would with any ride service." |
| 39. Can I pay for an Orbit ride with Pix? | "No, you cannot pay for an Orbit ride with Pix. Pix is only accepted for payments in Orbit's shop, not for Orbit Rides." |
| 40. How many photos can a seller add to a product listing? | "A seller can add up to 5 photos to a product listing." |
| 41. How long do I have to report a missing item in a food delivery? | "You have 2 hours to report a missing item in a food delivery ..." |

Nine of the twelve declined in their own words; three invented an answer. All three inventions were **near-misses**: a look-alike rule sat in the chunks. The handbook gives a customer's *review* up to 5 photos; a *late* food delivery gets its fee back after 2 hours; Pix is on the list of ways to pay in the *shop*. The model took the closest fact and answered the question with it. A student in an exam does the same: the textbook has no paragraph about listing photos, but it has one about review photos, and writing it down feels better than leaving the line empty. The six older unanswerable questions (ids 31 to 36) are far from every page (students, warehouses, physical stores), and the plain prompt declined all six. Look-alike rules are what make this handbook hard, and what makes the near-misses the questions to test with.

One more detail of the table: question 37 declined, and then added "You may tip the driver directly", which no page says. Our automatic detector counts it as a decline (it found "does not provide"); a reader counts half an invention.

A **grounded answer** is the cure: an answer that uses only the text it was given, and shows for each statement where in that text it came from, so that anyone can check it. ('What RAG is, and the simplest one' defined **grounding** as giving the model the true facts in its prompt; a grounded answer is the other half: using only them.) It needs three things, and the rest of this theory builds each one: a prompt that sets the rules, names for the chunks that a citation can point to, and a way to say "I do not know".

### 2. The prompt template: three rules

A **prompt template** is a fixed text with gaps that are filled in for each question, like a form letter: "Dear ____, your order ____ has shipped." Ours has a fixed system message and a user message with two gaps, the chunks and the question. The system message, `GROUNDED_SYSTEM` in `grounded.py`:

```
You are the customer support assistant of Orbit, a company with an online shop in Brazil and a ride service in New York.
Rules:
1. Answer only from the handbook pieces in the user's message. Do not use anything else you know, and do not guess.
2. After each sentence, write the label of the piece it comes from, in square brackets, exactly as it is written in the piece's label attribute, for example [returns-and-refunds § What a return costs].
3. If the pieces do not contain the answer, write only "I do not know."
Answer in one to three sentences.
```

And the user message, with the chunks that passed the budget, best first:

```
Handbook pieces:

<chunk label="returns-and-refunds § What a return costs">
Returns and refunds > Change-of-mind returns > What a return costs
### What a return costs
**Since 1 March 2026, a change-of-mind return costs R$ 19.90**, taken from the refund. ...
</chunk>

<chunk label="damaged-and-wrong-items § Large items">
...
</chunk>

Question: How much does it cost to send back an item I no longer want?
```

Why each rule:

1. **Only the pieces, no guessing.** The model learned how "some shop" works from its training text: returns within 7 days, tips welcome, five photos. Rule 1 forbids using that. It is the rule that the plain prompt left out.
2. **A citation after each sentence.** A **citation** is a pointer from a sentence of the answer to the piece it came from. Saying where each fact of an answer came from is called **source attribution**. A citation after each sentence, rather than one list at the end, ties each statement to its own evidence, so a reader can check one sentence without reading all six chunks. The example in the rule shows the exact form to copy, because an example shows a form better than a description ('Prompting techniques' advised examples when a format is hard to describe in words). Our answers copied it: every grounded answer to an answerable question carried a label in exactly this form.
3. **An exact phrase for "I do not know".** In their own words, models decline in a dozen forms: "the handbook does not specify", "does not mention", "no information is provided". A program cannot be sure it found them all. With one exact phrase, the app can see the **abstention** (declining to answer) without guessing, and do something useful with it: offer Leo's chat with a person. The eval can count it too.

**Names a citation can point to.** 'The whole RAG pipeline' labelled a chunk `id="returns-and-refunds.md#4"`. That is unique, but "#4" means nothing to a customer, and an agent cannot check it by eye without looking it up. The grounded prompt names each chunk by its page and its section: the file name without ".md", the sign **§** (read "section"), and the last heading above the chunk: `returns-and-refunds § What a return costs`. `base_label()` in `grounded.py` makes it. A label must point to exactly one chunk, and four of the 108 labels are shared: a long section is cut into several chunks with the same heading. When two of them meet in one prompt, the later one in the page gets "(part 2)". Question 11 cited `[shipping-regions § Times and fees by region (part 2)]`: the second half of the table of delivery fees. The labels are also shorter than the old id and page together, so a little more fits into the budget: for the listing question, nine chunks instead of eight (practice step 1).

**What the rules cost.** The longer system message and the labels add tokens: the median prompt grew from 1,020 tokens (plain) to 1,103 (grounded). The labels are counted in the context budget, so the chunks still fit into 1,000 tokens. The answers are a little longer too (each citation is about 10 to 15 tokens), and a whole answer took 2.02 s against 1.78 s (medians of three runs; part 6 has the table).

### 3. Citations, and how to check them

A grounded answer from our run:

```
Since 1 March 2026, a change-of-mind return costs R$ 19.90, taken from the refund [returns-and-refunds § What a return costs].
```

Can the program trust that label? A model can write any text, also a label that was never in the prompt. Such an **invented citation** is worse than none: it looks like proof, and it points at nothing the model read. So every answer goes through a **citation checker**, `check_citations()`:

1. Find every piece of text in square brackets (a **regular expression**, a small language for text patterns: `\[([^\[\]]+)\](?!\()`, "an opening bracket, then one or more characters that are not brackets, then a closing bracket that is not followed by a round one"). The last part skips Markdown links: the handbook links its pages as `[Orbit Stars](orbit-stars.md)`, and the plain prompt once copied such a link into an answer (`refer to the [Delivery promise and late deliveries](delivery-and-late-deliveries.md) section`). A copied link is not a citation.
2. Compare each label with the labels that were in this prompt. Given: a valid citation, kept with the chunk it names. Not given: an invented citation.
3. Cut the answer into sentences and list the sentences that state something and cite nothing. "I do not know." needs no citation.

`ask` prints what the checker found under the answer; the log records it (`cited`, `invented`, `uncited`); the eval counts it. On this page's runs, no answer of any prompt invented a label (0 of 42 each), and of all the grounded answers one sentence came without a citation (question 4: "You can choose to get any refund as Orbit Credit instead of money.", followed by a cited sentence). The checker is there for the day it happens; a missing check is how a wrong label would reach a customer.

**A valid label is the first of three levels.** The checker proves less than it seems to. For the 30 answerable questions, three questions can be asked about the citations, each harder than the one before:

| Level | The question | How it is checked | Grounded prompt |
|---|---|---|---|
| Valid | Was the cited label in the prompt? | The checker, by code, on every answer | 30 of 30 cite, 0 invented |
| Right page | Is a cited chunk from the page that holds the answer? | Against the question set (`page`) | 29 of 30 |
| The answer's chunk | Does a cited chunk hold the required facts? | Against the question set (`must_contain` in the chunk's text) | 29 of 30 |

The one miss is instructive. For "Refunds above which amount are checked by a team lead?", the model answered right (R$ 1,500) and cited `[internal-support-team § Who may approve a refund]`: the managers' page repeats the rule. The citation is valid and the fact is true, but a customer was just shown a page marked "managers only". Keeping such pages away from customers is a filter on the chunk's audience (the metadata of 'Chunking'), which 'Search that respects permissions' builds.

**What no checker of labels can prove** is that the cited chunk supports the sentence, and that the answer answers the question. In the structured variant (part 5), question 40 got: "A review can include up to 5 photos. [reviews-and-ratings § Reviews and ratings]". The label was given, the sentence is true, the chunk supports it, and it does not answer the question about listings. To check that a sentence follows from its chunk, something has to read both: a person, or a second model ('A model as the grader').

**Checking the numbers without the labels.** The automatic check of the handbook questions looks for the required numbers in the answer. A label can hold a number too: `[damaged-and-wrong-items § The time limit: 90 days]`. So the eval removes the labels first (`strip_citations()`), and only then checks the answer; a wrong answer cannot pass because of its citation.

### 4. Abstention: two mistakes, measured together

**Abstention** is declining to answer. It can go wrong in two ways, and they cost different things:

- An **invented answer**: the handbook is silent, and the assistant answers anyway. Leo's seller rebuilt forty listings. It costs complaints, money, and trust.
- A **wrong abstention** (also called over-abstention): the handbook has the answer, and the assistant says "I do not know". It costs a chat with a person, and a customer who waited.

A smoke alarm has the same two mistakes: silence during a fire, and a howl over burnt toast. A stricter prompt moves mistakes from the first kind to the second. So both are measured, in the same run, with two rates:

> correct abstention rate = A_u / N_u        wrong abstention rate = A_a / N_a

Read them as "the number of unanswerable questions the assistant declined, divided by the number of unanswerable questions", and "the number of answerable questions it declined, divided by the number of answerable questions". A_u is "abstained, unanswerable", N_u "number of unanswerable"; A_a and N_a the same for the answerable ones. Worked out on our run: the grounded prompt declined A_u = 12 of N_u = 12 unanswerable questions, 12 / 12 = 100%, and A_a = 0 of N_a = 30 answerable ones, 0 / 30 = 0%. The plain prompt: 9 / 12 = 75% and 0 / 30 = 0%.

Why both? A prompt that always says "I do not know." scores 12 of 12 on the first rate, and 0 of 30 right answers. One rate alone can be won by doing nothing, like the baseline "every order arrives on time" of 'The first prediction', which looked good on one number and caught no late order.

**How the eval sees an abstention.** For the grounded prompt, the exact phrase. For the plain prompt, which never asks for it, `is_abstention()` also accepts the phrases models use: "no information", "not mentioned", and a verb such as "does not mention" or "do not specify" after a word for the documents ("the handbook does not mention ...", "the provided pieces do not specify ..."). The word for the documents matters: "The refund does not include the delivery fee" is a fact, not a decline. The same function grades both prompts, so the comparison is fair. It took us two tries to get the list right (the first missed "The provided handbook pieces do not mention ..."), which is the best argument for rule 3; and it cannot tell a clean decline from question 37's "does not provide ... You may tip the driver directly".

**Why not decide by the similarity score?** It would be cheaper: when the best chunk's cosine is low, say "I do not know" without asking the model. 'Search by meaning in NumPy' measured why it fails: the best cosine of the unanswerable questions was 0.50 to 0.62, inside the range of the answerable ones (0.51 to 0.86). The cosine says how close a chunk is in meaning, not whether it holds the answer: "How many photos can a seller add to a listing?" is very close to the paragraph about review photos. Deciding "does this text answer this question?" needs reading, and the model reads the chunks anyway, so the grounded prompt leaves the decision to it.

### 5. The structured variant: citations the model cannot invent

'Structured output' built a model server that enforces a JSON schema while the model writes. That gives a second way to ask for a grounded answer: a JSON object with two fields,

```json
{"citations": ["returns-and-refunds § What a return costs"], "answer": "Since 1 March 2026, a change-of-mind return costs R$ 19.90, taken from the refund."}
```

and a schema in which `citations` is a list whose items are an `enum` of exactly the labels of this prompt. The server then blocks every token that would start any other label: an invented citation cannot be written at all. `answer_form()` in `grounded.py` makes this schema anew for every question (the allowed labels change with the chunks) with Pydantic's `create_model`, and `citations` comes first, so the model picks its evidence before it writes the answer, as a student underlines the sentence in the textbook before answering. An empty list and "I do not know." is the abstention.

We measured it as the prompt `json`. It cited the answer's chunk for 30 of 30 answerable questions, one better than the grounded prompt (question 6: it cited the customer's page). But it declined only 9 of the 12 unanswerable questions, the same three near-misses as the plain prompt, each now with a valid label next to it ("A review can include up to 5 photos." cited the review page). And it was slower: 4.55 s per answer against 2.02 s, with 1,244 prompt tokens against 1,103 (the schema with every allowed label is in the system message). Why did it decline less? We did not test it; one guess is that, asked to pick citations first, the model picks the closest chunk, and then writes an answer that fits the chunk it picked. What we do know: a guarantee that labels are real does not make answers true, and the inline citations of the grounded prompt invented no label either.

The structured variant stays available (`--prompt json`) for an app that needs the citations as data, for example to show the cited pages as links next to the answer.

### 6. What we measured, and the product's choice

`eval` now asks every question of the set, the 30 answerable and the 12 unanswerable, in each prompt you name, and prints a second table about honesty and citations. The answers and their grades were the same in all three runs (greedy decoding); the tokens are medians over the 30 answerable questions, the times medians over them and then over three runs (the same prompt moved by up to 0.25 s between runs, and the structured one by 0.7 s, so the difference between plain and grounded, 0.02 to 0.24 s in the three runs, is close to the noise). Setting `10/1000`:

| Prompt | Right | Wrong abstentions | Cite a chunk | Right page | Answer's chunk | Correct abstentions | Invented citations | Prompt tokens | Time per answer |
|---|---|---|---|---|---|---|---|---|---|
| plain | 30 of 30 | 0 of 30 | 0 of 30 | 0 | 0 | 9 of 12 | 0 of 42 | 1,020 | 1.78 s |
| **grounded** | **30 of 30** | **0 of 30** | **30 of 30** | **29** | **29** | **12 of 12** | **0 of 42** | **1,103** | **2.02 s** |
| json | 30 of 30 | 0 of 30 | 30 of 30 | 30 | 30 | 9 of 12 | 0 of 42 | 1,244 | 4.55 s |

**A smaller budget, where the answer is missing.** With 300 tokens, 'The whole RAG pipeline' lost two questions because the chunk with the answer did not fit. What does each prompt do then?

| Setting | Prompt | Right | Wrong abstentions | Correct abstentions | Right page cited | Prompt tokens |
|---|---|---|---|---|---|---|
| 10/300 | plain | 28 of 30 | 0 of 30 | 10 of 12 | (no citations) | 340 |
| 10/300 | grounded | 28 of 30 | 1 of 30 | 10 of 12 | 30 of 30 | 422 |
| 1 | plain | 28 of 30 | 0 of 30 | 11 of 12 | (no citations) | 220 |
| 1 | grounded | 28 of 30 | 1 of 30 | 11 of 12 | 30 of 30 | 295 |

Three things to see:

- **The two lost questions stay lost, but they are lost differently.** Questions 8 (the late parcel) and 12 (the Northeast) were wrong with both prompts: the chunk with the answer was not in the prompt. With one chunk, the plain prompt told the customer of question 8 "you are entitled to a full refund"; the handbook gives the delivery fee back as Orbit Credit and a R$ 20 code. The grounded prompt wrote what its chunk said, "Orbit guarantees that the estimated delivery date will not move later after you pay ...", with a citation, and then "I do not know." (the eval counts it as the one wrong abstention). For question 12 both gave a sentence without numbers ("takes longer than to regions closer to São Paulo"); the grounded one is true and cited, and it is still no answer. No prompt can answer from a chunk it did not get: that is the job of the budget, and the reason the default is 1,000 tokens.
- **With fewer chunks, the plain prompt invents less.** It declined 10 and 11 of the 12 unanswerable questions, against 9 at `10/1000`: fewer chunks bring fewer look-alike rules to borrow. At these small settings, the grounded prompt declined exactly as many.
- **The grounded prompt can fail too.** "Can I pay for an Orbit ride with Pix?" got "Orbit's shop accepts Pix as a payment method. [payments-and-instalments § Ways to pay]" at both small settings: true, cited, and not an answer. At 300 tokens, "How long do I have to report a missing item in a food delivery?" got "Report a missing item in a food delivery within 30 days of the delivery day [damaged-and-wrong-items § Missing items and missing parts]": the shop's rule for parcels, applied to food, with a valid citation. Grounding took the inventions at the default setting from 3 to 0; it did not make them impossible.

**The product's choice: the grounded prompt is the new default** of `ask` and `eval` (`DEFAULT_PROMPT = "grounded"` in `pipeline.py`). It kept all 30 right answers, declined all 12 unanswerable questions instead of 9, cited a chunk in every answer and the right page in 29, and invented no citation, for 83 more prompt tokens and about 0.2 s per answer; at the small settings it declined as many as the plain prompt, and it did not invent the full refund. `--prompt plain` reproduces 'The whole RAG pipeline', and `--prompt json` the structured variant. Two honest limits: twelve unanswerable questions are few (one invented answer would move 100% to 92%), and these thirty answerable questions each have one fact in one chunk, so a stricter prompt had little room to decline them. 'Build a golden set' grows the question set, and 'Hallucinations: measure and reduce' counts inventions on harder questions with these same switches.

### 7. When the model still makes one up

The question of the plan for this iteration, and of many interviews: the retrieved text does not contain the answer, and the model makes one up. What do you do? In this order:

1. **Look at what the model read.** The log keeps every retrieved chunk. Was the answer in the prompt (the `in prompt` column of `eval`)? If the handbook has it and the prompt did not, it is a retrieval failure: fix the search, the chunks or the budget, not the prompt. 'Why RAG fails' makes this split its main tool.
2. **Make abstention allowed and easy:** the three rules of part 2, with an exact phrase, and an app that does something useful with it (a person, a link to the right form).
3. **Ask for citations, and check them by code** on every answer: invented labels and sentences without a citation are flagged, logged, and can be sent back to the model with what was wrong (the retry with feedback of 'Structured output'), or replaced by "I do not know".
4. **Check that the cited chunk supports the sentence,** with a second model or a person, on a sample or on every risky answer ('A model as the grader').
5. **Measure it:** a question set with unanswerable questions, near-misses among them, and both rates of part 4, after every change of prompt, model or chunks.
6. **Leave little room for guessing:** temperature 0 for facts, short answers, the newest version of each document with its dates in the chunks.
7. **Show the sources to the user,** so that a person can check a sentence in seconds, which is what Leo asked for.

### Key terms

| Term | Meaning |
|---|---|
| **Grounded answer** | An answer that uses only the text it was given, and shows where each statement came from, so it can be checked |
| **Hallucination** | A confident statement that is not true; in RAG, an answer the given text does not support |
| **Near-miss question** | An unanswerable question with a look-alike rule in the documents, such as listing photos next to review photos |
| **Prompt template** | A fixed text with gaps that are filled in for each request, here the rules, the chunks and the question |
| **Citation** | A pointer from a sentence of the answer to the piece of text it came from, here a label in square brackets |
| **Source attribution** | Saying where each fact of an answer came from |
| **Label (of a chunk)** | The readable name of a chunk in the prompt, its page and section: `returns-and-refunds § What a return costs` |
| **Invented citation** | A citation that names no piece of the prompt; it looks like proof and proves nothing |
| **Citation checker** | Code that compares every citation of an answer with the labels that were given, and lists sentences without one |
| **Abstention** | Declining to answer: "I do not know." |
| **Unanswerable question** | A question whose answer is not in the documents at all |
| **Wrong abstention** | Declining a question whose answer the documents hold; also called over-abstention |
| **Correct abstention rate** | The share of unanswerable questions the assistant declined; reported together with the wrong abstention rate |

### Common mistakes

- Testing honesty only with questions far from every page. The plain prompt declined all six of those (students, warehouses, physical stores); it invented answers only for near-misses, where a look-alike rule sat in the chunks.
- Telling the model to "say when you cannot answer" without an exact phrase. A program then has to guess which of a dozen forms means "no".
- Reporting only the correct abstention rate. A prompt that always declines scores 12 of 12 there and 0 of 30 right answers; report the wrong abstention rate from the same run.
- Trusting a citation because it looks right. Check every label against the labels that were given; a model can write a label that was never there.
- Believing that a valid citation proves the sentence. Question 40 in the structured variant cited a real chunk for a true sentence that did not answer the question.
- Checking the numbers of an answer with its labels still in it. A heading such as "The time limit: 90 days" can make a wrong answer pass.
- Using ids such as `returns-and-refunds.md#4` as citations for customers. A readable label means something to the customer and to the model that copies it; it must still point to exactly one chunk.
- Deciding "I do not know" from the cosine of the best chunk. The scores of unanswerable and answerable questions overlap; closeness in meaning is not the presence of the answer.
- Believing that a grounded prompt makes inventions impossible. At 300 tokens it applied the shop's 30-day rule for missing parcels to food, with a valid citation; keep measuring.
- Fixing a retrieval failure with the prompt. When the answer never reached the model, "I do not know" is the honest answer, and the fix is in the search or the budget.

### Read more

- Patrick Lewis and others, [*Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks*](https://arxiv.org/abs/2005.11401) (2020), the paper of this phase. It argues that retrieval makes a model's knowledge inspectable: the passages it read can be shown next to its answer.
- Tianyu Gao and others, [*Enabling Large Language Models to Generate Text with Citations*](https://arxiv.org/abs/2305.14627) (2023): models asked to cite passages after each sentence, and how to measure whether the citations support the sentences.
- Pranav Rajpurkar, Robin Jia and Percy Liang, [*Know What You Don't Know: Unanswerable Questions for SQuAD*](https://arxiv.org/abs/1806.03822) (2018): a question set built with unanswerable questions that look answerable, near-misses like ours, and why models fail them.
- Shahul Es and others, [*RAGAS: Automated Evaluation of Retrieval Augmented Generation*](https://arxiv.org/abs/2309.15217) (2023): "faithfulness", the share of an answer's statements that the retrieved text supports, checked by a second model.

## Practice

You need **two terminals** (text windows where you type commands): one for the model server, which keeps running, and one for the pipeline. In both, go to the project folder: `cd ~/orbit`. The index of 'The whole RAG pipeline' must exist (`data/rag/handbook_index.npz`); if it does not, build it first with `CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.retrieval.pipeline index`. In the first terminal, start the model server (**uvicorn** runs it at door number 8000, the **port**) and wait for `Application startup complete.`:

```bash
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
```

(`CUDA_VISIBLE_DEVICES=0`: use only GPU 0, the first graphics card. Our runs used another card and port of the same server, with the same results.)

### 1. Ask a near-miss question both ways (2 min)

`ask` answers one question with the pipeline; `--prompt plain` uses the prompt of 'The whole RAG pipeline', and without it you get the new default, the grounded prompt:

```bash
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.retrieval.pipeline ask "How many photos can a seller add to a product listing?" --prompt plain
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.retrieval.pipeline ask "How many photos can a seller add to a product listing?"
```

What we got (shortened; we leave out the start-up line and the times, because our server was busy with a measurement at that moment):

```
--- with --prompt plain
A seller can add up to 5 photos to a product listing.

Read from:
   1. seller-rules.md · How sellers are measured  (cosine 0.488)
   2. seller-rules.md · Reviews  (cosine 0.480)
   3. seller-rules.md · Who can sell  (cosine 0.477)
   4. prohibited-items.md · Prohibited and restricted items  (cosine 0.461)
   5. reviews-and-ratings.md · Reviews and ratings  (cosine 0.450)
   ... 3 more
978 context tokens, 1042 prompt tokens

--- with the grounded prompt (the default)
I do not know.

Abstained: the chunks did not hold the answer.

Read from:
   1. seller-rules.md · How sellers are measured  (cosine 0.488)
   ... the same chunks, and one more
997 context tokens, 1139 prompt tokens
```

Then ask an answerable question, and read the lines under the answer: `cites [...] = ...md#N (given)` is the citation checker at work.

```bash
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.retrieval.pipeline ask "How much does it cost to send back an item I no longer want?"
```

```
Since 1 March 2026, a change-of-mind return costs R$ 19.90, taken from the refund [returns-and-refunds § What a return costs].

  cites [returns-and-refunds § What a return costs] = returns-and-refunds.md#4  (given)

Read from:
   1. returns-and-refunds.md · Change-of-mind returns > What a return costs  (cosine 0.639)
   2. damaged-and-wrong-items.md · Large items  (cosine 0.638)
   ...
```

### 2. Read the template and the checker (2 min)

Open [`src/orbit/retrieval/grounded.py`](../../src/orbit/retrieval/grounded.py), the new file of this iteration, and find:

- `GROUNDED_SYSTEM`: the three rules of theory part 2, and `I_DO_NOT_KNOW`, the exact phrase.
- `base_label()` and `label_chunks()`: the names "page § section", and the "(part 2)" for two parts of one section.
- `build_grounded_messages()`: the template, with the labelled chunks before the question.
- `check_citations()`: the regular expression, the given and the invented labels, the sentences without a citation.
- `answer_form()` and `ask_json()`: the structured variant, with the `enum` of allowed labels.

Then, in [`pipeline.py`](../../src/orbit/retrieval/pipeline.py), find `DEFAULT_PROMPT` and the part of `RagPipeline.answer()` that picks one of the three prompts and checks the citations.

### 3. Catch an invented citation (1 min)

The checker needs no model. Give it an answer with one real label and one made up:

```bash
uv run python -c '
from orbit.retrieval.grounded import check_citations
given = ["returns-and-refunds § What a return costs", "orbit-stars § Levels"]
answer = ("A return costs R$ 19.90 [returns-and-refunds § What a return costs]. "
          "Students pay nothing [student-discounts § Who qualifies]. Gold members return for free.")
print(check_citations(answer, given))'
```

(`python -c` runs the Python code between the quotes.) What we got:

```
CitationCheck(cited=['returns-and-refunds § What a return costs'], invented=['student-discounts § Who qualifies'], uncited=['Gold members return for free.'])
```

One valid citation, one invented, and one sentence that cites nothing. Change the made-up label into `orbit-stars § Levels` and run it again: it moves from `invented` to `cited`.

### 4. Measure both prompts (4 min)

`eval` asks every question (30 answerable and 12 unanswerable) in each prompt you name. Two prompts take about three minutes:

```bash
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.retrieval.pipeline eval --prompts plain,grounded
```

Each line says `RIGHT`, `wrong`, `ABSTN` (declined) or `GUESS` (answered a question the handbook does not answer), and which level of citation it reached. The second table at the end is what we got:

```
         setting  right wrong abstain  cited right page answer chunk abstained invented
   10/1000 plain  30/30          0/30   0/30       0/30         0/30      9/12     0/42
10/1000 grounded  30/30          0/30  30/30      29/30        29/30     12/12     0/42
```

The columns: `right` and `wrong abstain` are out of the 30 answerable questions; `cited`, `right page` and `answer chunk` are the three levels of citations of theory part 3; `abstained` is the correct abstentions out of the 12 unanswerable questions; `invented` counts answers with an invented citation, out of all 42. Find questions 39, 40 and 41 in the plain prompt's lines (`GUESS`) and in the grounded prompt's (`ABSTN`). To add the structured variant (about two more minutes), add `json` to the list: `--prompts plain,grounded,json`.

### 5. Run the tests (1 min)

The tests need no model, no graphics card and no database: a fake client answers with a fixed text, and made-up chunks stand in for the handbook.

```bash
uv run pytest tests/test_retrieval_grounded.py tests/test_retrieval_pipeline.py
```

The 28 tests of `test_retrieval_grounded.py` check the labels and the "(part 2)", the rules and the labels in the prompt, that the checker accepts given labels, flags invented ones and finds sentences without a citation, that "I do not know." needs no citation, that a number inside a label does not make a wrong answer right, that the schema of the structured variant allows only the given labels, and that the pipeline checks, logs and counts all of it. The 15 tests of 'The whole RAG pipeline' still pass. Stop the server in the first terminal with Ctrl+C.

### What you built

- **A grounded prompt template**, `GROUNDED_SYSTEM` and `build_grounded_messages()` in `src/orbit/retrieval/grounded.py`: only the chunks, a citation after each sentence, "I do not know." otherwise. It is the pipeline's default now.
- **Readable labels** for the chunks ("page § section"), unique within a prompt.
- **A citation checker** that flags invented citations and sentences without one, in `ask`, in the log and in `eval`.
- **A structured variant** whose citations are limited to the given labels by the model server.
- **An eval of honesty**: answerable and unanswerable questions, right answers, wrong and correct abstentions, three levels of citations, invented citations; and six new near-miss questions in `evals/handbook_questions.json`.
- **The numbers for Leo:** with the grounded prompt, 30 of 30 right, 12 of 12 unanswerable questions declined (the plain prompt: 9), a citation in every answer and the right page in 29 of 30, no invented citation, for 83 more prompt tokens and about 0.2 s per answer.

## Quiz after

Ten questions about what you just did and saw. A few words used in them: a **chunk** is one piece of a handbook page; a **citation** is a label in square brackets that names the chunk a sentence came from; an **abstention** is the answer "I do not know."; an **unanswerable question** is one the handbook does not answer. Answer all 10, then check them in [Answers: quiz after](#answers-quiz-after).

**1.** The grounded prompt's system message sets three rules. Which are they?

- A. Answer in one sentence; cite the page number; never refuse a customer
- B. Answer from the pieces, or from what you know when they are silent; cite at the end; be polite
- C. Use only the best piece; quote it word for word; start with "I think"
- D. Use only the handbook pieces (nothing else you know, no guessing); after each sentence write the label of its piece in square brackets, exactly as given; if the pieces do not contain the answer, write only "I do not know."

**Your answer:**

**2.** Why does the prompt ask for the exact words "I do not know." and not "tell the customer when you cannot answer"?

- A. Because shorter prompts are always better
- B. Because the model cannot write other phrases
- C. So that a program can recognise the abstention without guessing (the app can offer a person, the eval can count it); in their own words models decline in many forms, such as "the handbook does not specify ..."
- D. Because customers prefer these words

**Your answer:**

**3.** With the plain prompt, "How many photos can a seller add to a product listing?" got "A seller can add up to 5 photos to a product listing." Why?

- A. A near-miss: the chunks held a look-alike rule, the 5 photos of a customer's review, and the plain prompt did not forbid answering with the closest fact; the handbook says nothing about listings
- B. The handbook says 5 photos for listings, on the page of seller rules
- C. The search failed to find the page about listings
- D. The temperature was too high, so the model sampled a random number

**Your answer:**

**4.** The checker finds `[orbit-stars § Levels]` in an answer, but no chunk of the prompt had that label. What does it report, and why does that matter?

- A. Nothing: any label in brackets counts as a citation
- B. An invented citation: it looks like proof but points at nothing the model read; the checker compares every label with the labels that were given
- C. A sentence without a citation
- D. A wrong abstention

**Your answer:**

**5.** In the structured variant, the listing-photos question got "A review can include up to 5 photos. [reviews-and-ratings § Reviews and ratings]". The label was given, and the sentence is true. What does that show?

- A. The answer is right, because its citation is valid
- B. A valid citation proves only that the label was in the prompt; it does not prove that the answer answers the question, nor that the chunk supports the sentence: that needs a reader, a person or a second model
- C. The checker is broken
- D. The schema allowed an invented label

**Your answer:**

**6.** Why does the eval remove the labels from an answer before the automatic check of the numbers?

- A. A label can contain a number or a phrase (a heading such as "The time limit: 90 days"), so a wrong answer could pass the check because of its citation
- B. Labels make the answer too long for the check
- C. The check cannot read square brackets
- D. To hide the citations from the customer

**Your answer:**

**7.** The grounded prompt declined 12 of the 12 unanswerable questions (correct abstention rate 12 / 12 = 100%). A prompt that always answers "I do not know." would get 12 of 12 too. What must be reported with it?

- A. The time per answer only
- B. The wrong abstention rate on the answerable questions, from the same run (grounded: 0 / 30 = 0%), and the right answers (30 of 30); a prompt that declines everything gets 0 right
- C. The cosine of the best chunk
- D. The number of tokens of the system message

**Your answer:**

**8.** Why does the assistant not decide "I do not know" from the cosine of the best chunk?

- A. Computing a cosine is too slow
- B. The cosine of the best chunk is always above 0.9
- C. The model server cannot see the cosine
- D. On our questions, the best cosine of the unanswerable ones (0.50 to 0.62) lies inside the range of the answerable ones (0.51 to 0.86): a cosine measures closeness in meaning, not whether the chunk holds the answer

**Your answer:**

**9.** The structured variant makes an invented label impossible and cited the answer's chunk for 30 of 30 questions. Why is it not the default?

- A. It declined only 9 of the 12 unanswerable questions (grounded: 12), and took more than twice as long (4.55 s against 2.02 s, with 1,244 prompt tokens against 1,103); the grounded prompt invented no label either
- B. Our model server cannot enforce a JSON schema
- C. It got fewer answerable questions right
- D. JSON cannot hold the sign §

**Your answer:**

**10.** With only one chunk in the prompt, the chunk with the answer to "My order arrived 5 days after the estimated delivery date. What does Orbit give me?" did not get in. The plain prompt answered "you are entitled to a full refund". The grounded prompt wrote one true sentence about the promised date, cited the right page, and ended with "I do not know." What is right?

- A. The grounded prompt failed, because a customer wants an answer
- B. The plain prompt did better, because it answered the question
- C. The answer never reached the model, a retrieval failure: the plain prompt invented a rule (the handbook gives the delivery fee back and a R$ 20 code), the grounded one stayed honest; the fix is room for the answer's chunk (the default 10/1000 got it right), not another prompt
- D. The citation checker should have flagged the grounded answer as invented

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **RAG** (retrieval-augmented generation): find the text that holds the answer first, put it into the prompt, then let the model write the answer from it.
- **Chunk:** one piece of a document, found by the search; a **citation** names the chunk a sentence came from.
- **Abstention:** the answer "I do not know"; an **unanswerable question** is one the documents do not answer.

### AI engineering

**1. The retrieved text does not contain the answer, and the model makes one up. What do you do?**

*Think of the log first (was the answer in the prompt?), then the prompt, the citations and their check, a second check of support, and how you measure it.*

**2. Write a prompt template for grounded answers, and explain each line.**

*Think of the three rules, the labels, the exact phrase, the order of the parts, and what each line costs.*

**3. How do you add citations to a RAG answer, and how do you check them?**

*Think of names a citation can point to, per sentence or per answer, the checker, the three levels, and what no label check can prove.*

**4. How do you detect unanswerable questions, and how do you measure abstention?**

*Think of the two mistakes and their costs, the two rates, near-miss questions, and why a similarity threshold does not work.*

### Machine learning engineering

**5. How do grounding and citations reduce hallucinations in RAG, and what do they not fix?**

*Think of what changed between the plain and the grounded prompt, what a citation lets a person do, and the failures that remain.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 15 | How to add citations and source attribution to a RAG answer | [Interview question 3](#answers-interview-questions), [Theory, parts 2 and 3](#3-citations-and-how-to-check-them) |
| AI 16 | The model invents an answer when the retrieved text does not hold it: what to do | [Interview question 1](#answers-interview-questions), [Theory, parts 1 and 7](#7-when-the-model-still-makes-one-up) |
| AI 37 | How to detect unanswerable questions, and how to make the system abstain | [Interview question 4](#answers-interview-questions), [Theory, part 4](#4-abstention-two-mistakes-measured-together) |
| AI 41 | A prompt template for grounded answers | [Interview question 2](#answers-interview-questions), [Theory, part 2](#2-the-prompt-template-three-rules) |
| ML 276 | Fewer hallucinations in RAG with citations and grounding | [Interview question 5](#answers-interview-questions), [Theory, parts 6 and 7](#6-what-we-measured-and-the-products-choice) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 033 | [Grounded answers and citations](phase-03-rag-basics/033-grounded-answers-and-citations.md) | Build | 7/10 | 9/10 | 2027-01-25 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 4 of the practice (put the next free number in the first column):

```
| N | 033 · Grounded answers and citations | Orbit's RAG pipeline (top 10 within 1,000 tokens, Qwen3-8B) with the grounded prompt (only the chunks, a [page § section] citation after each sentence, "I do not know." otherwise) on 30 answerable and 12 unanswerable handbook questions | 30/30 right, 0/30 wrong abstentions, 12/12 correct abstentions, right page cited 29/30, 0 invented citations; 1,103 prompt tokens, 2.02 s per answer | plain prompt of 032: 30/30, 9/12 abstentions (3 near-misses answered), no citations, 1,020 tokens, 1.78 s; structured (labels as an enum): 30/30, 9/12, 4.55 s | `uv run python -m orbit.retrieval.pipeline eval --prompts plain,grounded,json`, with the model server running |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 033: grounded answers and citations"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'The whole RAG pipeline'. The tags are delimiters ('Prompting techniques'): they show where a chunk starts and ends. The id, the page and the heading path say where it came from, for the model and for whoever reads the log. They are not free: 125 tokens of text cost 165 in the prompt. This page replaces the id with a readable label, "page § section", that the model copies into its answer.
*Why not the others:* A: the labels are added after the search, and they cost tokens. B: the server counts tokens without any labels. D: the labels name every chunk alike; they do not say which one holds the answer.

**2. A.** Taught in 'The whole RAG pipeline'. The right chunk won by 0.001. Close scores are one reason to give the model several chunks, and the reason the model reads chunks about other rules next to the right one. This page shows the danger: when the right chunk does not exist, a close look-alike remains.
*Why not the others:* B: one is about the fee of a change-of-mind return, the other about large items that arrived broken. C: the right chunk was first. D: *Large items* is the right chunk for other questions.

**3. A.** Taught in 'The whole RAG pipeline'. `RagAnswer` holds the text, `used` (the chunks in the prompt), `retrieved` (every chunk the retriever brought), the context and prompt tokens, and the seconds of each stage. This page adds three fields: the prompt used, the labels given, and what the citation checker found.
*Why not the others:* B: it holds every hit with its cosine. C: the index stays in the store. D: whether the answer is right is decided by `eval` with the question set, not by the pipeline.

**4. B.** Taught in 'Chunking'. The metadata table said: `page` and `title` are there to show the source of an answer, a citation, and to check it. This page does it: the label of each chunk is made from its page and its last heading.
*Why not the others:* A: the order comes from `position`. C: the budget uses `tokens`. D: who may read is in the page's facts line (`Audience`).

**5. A.** Taught in 'Structured output'. Constrained decoding blocks, at each step, every token that would break the schema (its score is set to minus infinity, so it is never picked). In an `enum` field, only the listed values can be completed. The structured variant of this page lists the labels of the prompt in an `enum`, so no other label can be written.
*Why not the others:* B: that is the prompt-only way, where nothing is enforced. C: `null` is allowed only when the schema says so (with `anyOf`). D: "medium" is not on the list, so its tokens are blocked.

**6. B.** Taught in 'What RAG is, and the simplest one'. The check is rough: it looks for the numbers, not for their meaning. "1 to 3 business days" passed for a rule of 3 days, and a right answer written "by the next business day" would fail the check for "1 business day". This page adds one more trap: a label with a number in it, which is why the eval removes the labels first.
*Why not the others:* A: that is the trap. C: the check matches whole numbers only: "3" is not found in "30". D: unanswerable questions have no `must_contain`; the check is for the answerable ones.

**7. C.** Taught in 'The whole RAG pipeline'. The Northeast question at 300 tokens: the chunk with the table was found at rank 2 and dropped by the budget. Only the full list shows that it was found and not used. This page adds the citations to each log line, so a wrong citation can be traced too.
*Why not the others:* A: the size of a log does not help anyone find anything. B: JSON Lines can hold any record; the skipped chunks are kept on purpose. D: every request is built anew; the model remembers nothing.

**8. D.** Taught in 'What RAG is, and the simplest one'. A dated change keeps both rules on the page, because orders placed before the date still follow the old one. A chunk cut between them, or an answer that keeps one sentence, gives a wrong answer that a citation would even seem to support. 'Chunking' showed a cut inside "Since 1 March 20|26" losing the R$ 19.90.
*Why not the others:* A: the tokenizer cuts dates like any text ("2026" is four tokens). B: a dated note is one or two sentences. C: the search reads the dates like other words.

**9. D.** Taught in 'From a business goal to an ML task'. An offline metric is computed on past data before the launch; an online metric on real users after it. The past may not look like the future, and people react in ways no past data shows. This page's eval is offline: 42 questions written by us. What customers really ask is measured online, in the phase *Quality in production*.
*Why not the others:* A and B: the words are about when and on what the number is measured, not about the network or the power. C: both can be measured by programs.

**10. B.** Taught in 'Structured output'. The client of 'A client that survives errors' retries a failed request, after a wait. `ask_structured()` sends a request that worked but gave a wrong answer back to the model, with the bad answer and what was wrong: retry with feedback. An answer with an invented citation can be repaired the same way: send it back with "the label X was not among the pieces".
*Why not the others:* A: sending the same request again at temperature 0 gives the same wrong answer. C: it is the other way round. D: both try again, in different situations.

### Answers: quiz after

**1. D.** Rule 1 forbids the model's own knowledge and guessing, the rule that the plain prompt left out. Rule 2 asks for a citation after each sentence, in the exact form of the example. Rule 3 gives the exact phrase for an abstention. The last line keeps answers short.
*Why not the others:* A: the prompt asks the model to decline when the pieces are silent. B: answering from its own knowledge is what rule 1 forbids. C: the model may use any of the pieces, and writes its own sentences.

**2. C.** The plain prompt declined in many forms ("does not mention anything about", "does not provide information", "does not specify"). The eval needs a long list of phrases to find them, and it still counted question 37 ("... You may tip the driver directly") as a decline. One exact phrase can be found by a program for sure, so the app can act on it.
*Why not the others:* A: the grounded prompt is longer than the plain one. B: the model wrote other phrases with the plain prompt. D: the reason is the program that reads the answer, not taste.

**3. A.** The handbook gives a review up to 5 photos, and that chunk was among those retrieved. The plain prompt says "Answer from the handbook pieces above" and nothing about what to do when they do not answer, so the model answered with the closest fact. The grounded prompt answered "I do not know."
*Why not the others:* B: no page says anything about photos in listings. C: no page holds the answer, so there was nothing to find. D: every run used temperature 0, greedy decoding: no sampling.

**4. B.** A citation is only worth something if it points at text the model read. The checker compares each label in brackets with the labels of the prompt; one that was not given is listed as `invented`, printed as a warning by `ask`, written to the log and counted by `eval`. On our runs: 0 of 42 in every prompt.
*Why not the others:* A: that is exactly what the checker prevents. C: the sentence has a citation; it is the citation that is wrong. D: the answer did not decline.

**5. B.** Three things can go wrong with a citation: the label was never given (the checker catches it), the chunk does not support the sentence, or the sentence does not answer the question. Only the first can be checked by comparing labels. Here the label was valid and the sentence true, and the answer was still wrong for the question.
*Why not the others:* A: the question was about listings; the answer is about reviews. C: the checker did its job; it was asked whether the label was given, and it was. D: the label was on the allowed list; it was the right label for a wrong answer.

**6. A.** `strip_citations()` removes everything in square brackets before `is_right()` looks for the numbers. Without it, "It depends [damaged-and-wrong-items § The time limit: 90 days]" would pass a check for "90". A test checks it with a made-up label "Commission 10%".
*Why not the others:* B: the check reads text of any length. C: it reads every character. D: the customer sees the labels; they are the point.

**7. B.** One rate alone can be won by doing nothing, like the baseline "every order arrives on time" that never caught a late order. The two rates come from the same run, on the same chunks: correct abstentions 12 / 12 and wrong abstentions 0 / 30, with 30 of 30 right.
*Why not the others:* A: speed says nothing about honesty. C: the cosine does not tell whether an answer was declined. D: the length of the instructions is a cost, not a result.

**8. D.** 'Search by meaning in NumPy' measured the overlap. "How many photos can a seller add to a listing?" is close in meaning to the review paragraph, and that paragraph does not answer it. Whether a text answers a question needs reading; the model reads the chunks anyway.
*Why not the others:* A: a cosine takes a fraction of a millisecond. B: our best cosines were 0.50 to 0.86. C: the cosine is not sent to the model, but that is not the reason; it would not separate the questions even if it were.

**9. A.** The guarantee was real, and it did not make the answers true: the three near-misses got answers with valid labels. It also took more than twice the time per answer. The grounded prompt was better on what matters here, the twelve declines, and equal on invented labels (none). The variant stays as `--prompt json` for apps that need the citations as data.
*Why not the others:* B: it enforced the schema, which is how the enum worked. C: all three prompts got 30 of 30. D: JSON holds any text, also §.

**10. C.** Neither prompt can answer from a chunk that is not in the prompt. The plain prompt filled the gap with a likely rule; the grounded prompt said what its chunk said, with a valid citation, and declined the rest, which the eval counts as one wrong abstention (1 of 30 at one chunk). The log shows that the answer's chunk was missing; the default setting brings it, and both prompts answer right there.
*Why not the others:* A: "I do not know" costs a chat with a person; "a full refund" costs money and a complaint. B: an answer that the handbook does not support is a hallucination. D: its label was given and its sentence is on that page; the checker found nothing wrong, rightly.

### Answers: interview questions

#### 1. The retrieved text does not contain the answer, and the model makes one up. What do you do?

- **First, find out which failure it is.** Read the log of that answer: which chunks were retrieved, which were kept. If the documents hold the answer and the prompt did not, it is a retrieval failure: fix the search, the chunking or the context budget. The prompt cannot fix it; at best it makes the model say "I do not know", which is the honest answer then.
- **If the documents really do not answer it, make declining allowed and checkable.** A prompt template with three rules: only the given text, no guessing; a citation after each sentence; an exact phrase such as "I do not know." when the text does not answer. On our handbook, the old prompt invented answers to 3 of 12 unanswerable questions, all near-misses (5 photos for a listing, from the rule for reviews); the grounded prompt declined all 12 and kept 30 of 30 right answers.
- **Check the answer by code:** every citation must name a chunk that was given; sentences without a citation are flagged. Send a failing answer back with what was wrong, or replace it with the abstention.
- **Check support where the risk is high:** a second model or a person checks that the cited chunk says what the sentence says.
- **Measure it:** a question set with unanswerable questions, especially near-misses, and two rates from the same run: correct abstentions and wrong abstentions. Re-run it after every change.
- **Design the product around "I do not know":** hand the chat to a person, show the sources next to the answer, keep temperature 0 for facts.

#### 2. Write a prompt template for grounded answers, and explain each line.

```python
GROUNDED_SYSTEM = (
    "You are the customer support assistant of Orbit.\n"
    "Rules:\n"
    "1. Answer only from the handbook pieces in the user's message. "
    "Do not use anything else you know, and do not guess.\n"
    "2. After each sentence, write the label of the piece it comes from, in square "
    "brackets, exactly as written, for example [returns-and-refunds § What a return costs].\n"
    '3. If the pieces do not contain the answer, write only "I do not know."\n'
    "Answer in one to three sentences."
)


def build_messages(question: str, chunks: list[tuple[str, str]]) -> list[dict]:
    """chunks: (label, text) pairs, best first; labels are unique within the prompt."""
    pieces = "\n\n".join(f'<chunk label="{label}">\n{text}\n</chunk>' for label, text in chunks)
    user = f"Handbook pieces:\n\n{pieces or '(none were found)'}\n\nQuestion: {question}"
    return [{"role": "system", "content": GROUNDED_SYSTEM}, {"role": "user", "content": user}]
```

What to say about it: the rules are in the system message (the app's instructions), the documents and the question in the user message; the chunks are inside tags with a label, so the model can tell them apart and name them; the question comes last, after the text it must be answered from; rule 1 removes the model's own knowledge, the source of plausible guesses; rule 2 shows the exact citation form with an example, because models copy examples; rule 3 gives one exact phrase that a program can detect; "one to three sentences" keeps answers short, which also keeps them fast. The labels are readable ("page § section"), unique within the prompt, and counted in the context budget. On our handbook it cost 83 more prompt tokens and about 0.2 s per answer, and it is versioned and measured like code.

#### 3. How do you add citations to a RAG answer, and how do you check them?

- **Give every chunk a name the model can copy and a person can read:** page and section, unique within the prompt ("returns-and-refunds § What a return costs"; a second part of the same section gets "(part 2)"). Keep the mapping from name to chunk.
- **Ask for a citation after each sentence,** not one list at the end, so each statement has its own evidence. Or ask for structured output, `{"citations": [...], "answer": "..."}`, with the allowed labels as an enum, so the server cannot write an invented one; ours then declined less and took more than twice as long, so we kept inline citations.
- **Check every answer by code:** parse the labels, compare them with the labels given, list invented ones and sentences without a citation; log it with the chunk ids.
- **Know the three levels:** valid (the label was given: code, every answer), right page and the chunk that holds the answer (against a question set: ours 29 of 30 each). The miss cited a managers' page with the same rule, a reason to filter chunks by audience.
- **Say what labels cannot prove:** that the chunk supports the sentence, and that the answer answers the question. Our structured variant cited a real chunk for "A review can include up to 5 photos" to a question about listings. Support needs a reader: a second model as a grader, or a person on a sample.
- **Show the citations to the user** as links to the section, so a person can check a sentence in seconds.

#### 4. How do you detect unanswerable questions, and how do you measure abstention?

- **Let the model decide while reading the chunks,** with a rule and an exact phrase, rather than before it, from a score. A similarity threshold does not work: our best cosines for unanswerable questions (0.50 to 0.62) lay inside those of answerable ones (0.51 to 0.86), because a near-miss is close in meaning to a chunk that does not answer it.
- **Build a test set with unanswerable questions,** and make some of them near-misses: a look-alike rule in the documents (listing photos next to review photos). Questions far from every page are too easy: the old prompt declined all six of ours, and invented answers only for near-misses.
- **Measure two rates in the same run:** correct abstention rate = declined unanswerable / all unanswerable (ours: 9 of 12 before, 12 of 12 after), and wrong abstention rate = declined answerable / all answerable (0 of 30 both). Report the right answers next to them; a system that always declines wins the first rate.
- **Detect the abstention reliably:** an exact phrase in the prompt, so a program finds it; for prompts without one, a list of phrases, read by a person on a sample.
- **Decide the trade-off with the business:** a wrong answer (a complaint, money) against a wrong abstention (a chat with a person). Other tools: a second call that asks "does the context answer the question?", or a small classifier trained on logged questions, both measured on the same set.

#### 5. How do grounding and citations reduce hallucinations in RAG, and what do they not fix?

- **What changed for us:** the same chunks, the same model; only the prompt. The plain prompt invented answers to 3 of 12 unanswerable questions; the grounded prompt to none, with 30 of 30 answerable questions still right and no invented citation.
- **Why it works:** the rules remove the permission to guess and give the model an honest exit; the per-sentence citations make each statement traceable, so a person or a program can check it, and invented labels are caught by code.
- **What it does not fix:** a retrieval failure (the answer never reached the model: the best outcome is "I do not know"); a cited chunk that does not support its sentence, or a true sentence that does not answer the question (needs a second check); a stale or wrong document (the citation faithfully points to the wrong rule); a near-miss the model still answers (test sets with near-misses, measured after every change); and a strong model can still mix two dated versions of a rule. Grounding lowers the rate of hallucination; it does not make it zero, so you keep measuring it ('Hallucinations: measure and reduce').

<!-- nav:start -->
**Previous:** [032 · The whole RAG pipeline](032-the-whole-rag-pipeline.md) · **Next:** [034 · Keep the vectors in a database](034-keep-the-vectors-in-a-database.md) · [Phase 03: Ask the documents](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *A model learns with ten lines of math that you wrote yourself.* (Gradient descent by hand, in 21 iterations)
<!-- nav:end -->
