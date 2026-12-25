# 028 · What RAG is, and the simplest one

`AI` · `Build` · [Phase 03: Ask the documents](README.md) · 30 minutes

**Goal:** ask our language model about Orbit's own rules and watch it invent the answers; then paste the right page of Orbit's handbook into the prompt and watch it answer correctly; then let a plain keyword search pick the page by itself. Measure all of it on thirty questions, and compare it with the fourth way: putting the whole handbook into the prompt.

**You will learn:** why a model cannot know a company's rules (its knowledge cutoff, and data it never saw); what grounding and context are; what retrieval-augmented generation (RAG) is, from start to finish, and when to use it; how the simplest retriever, a keyword search, works and where it fails; what putting everything into a long context costs instead; and how to choose between prompting, RAG and fine-tuning.

**Words you need first:**

- **Language model:** the program that writes text one token at a time; ours is **Qwen3-8B**, running on our own graphics card ('Setup and first LLM call'). A **token** is a small piece of text, a word or a part of one.
- **Prompt:** everything the model reads before it writes: the **system message** (standing instructions from the people who build the app) and the **user message** ('Messages, roles and the context window').
- **Context window:** the most tokens the model can handle at once, prompt and answer together: 40,960 for Qwen3-8B.
- **Model server:** our program that keeps the model loaded and answers requests over HTTP (the language of the web) at a numbered door, the **port** ('Serve the model as an API'). `ModelClient` is the client that calls it, waits a limited time and tries again when it fails ('A client that survives errors').
- **Hallucination:** a confident answer that is false, written because it sounds likely ('How a language model works').

> **From Leo, head of customer support:** Yesterday a customer asked our assistant how long she had to report a blender that arrived broken. It told her 7 days. Our rule is 90 days, and she nearly gave up a refund she had every right to. The model has never seen our handbook, so it guesses, and it guesses in the same calm voice as when it is right. Make it answer from our handbook, and show me on real questions that it does.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Read the handbook, ask without and with a page, let the search pick it, measure | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught: the model server and its client from phase 00 (this iteration calls them hundreds of times), the prompt and the context window (this iteration fills it with handbook pages), two ideas from the shop's database that come back in a new form when we search text, and the price of tokens. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 028` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **token** is a small piece of text that a language model reads and writes as one unit; a **request** is one question that a client sends to a server; a **status code** is the three-digit number at the start of a server's answer, such as 200 (fine) or 400 (your request is wrong).

**1.** *(review: 'Messages, roles and the context window')* Our model server has the address `/tokenize`. What does it give back for a list of messages?

- A. The model's answer to the messages, cut into tokens
- B. A shorter summary of the conversation, to save tokens
- C. The messages translated into English, the language the model knows best
- D. The exact text the model would read, with its special markers, and how many tokens it is, without running the model

**Your answer:**

**2.** *(review: 'How a language model works')* What does **pretraining** (the first and by far the most expensive stage of training) teach a language model, and from what?

- A. To follow instructions, from conversations written by people
- B. The facts of one company, from that company's documents
- C. To predict the next token, from trillions of tokens of text from the web, books and code
- D. To search the internet while it answers

**Your answer:**

**3.** *(review: 'Prompting techniques')* What is a **few-shot** prompt?

- A. A prompt that shows a few solved examples before the real question
- B. A prompt that is sent a few times, keeping the most common answer
- C. A prompt shorter than a few sentences
- D. A prompt that asks the model to reason step by step before answering

**Your answer:**

**4.** *(review: 'A client that survives errors')* A prompt is longer than the model's context window (the most tokens it can handle at once), so our server answers with the status code 400 and the code `context_length_exceeded`. What does `ModelClient` (the client that tries again when a request fails) do?

- A. It waits and tries again, up to 4 times, because the server may only be busy
- B. It stops at once and raises `RequestRefused`, because the same request would be refused again
- C. It cuts the prompt in half and sends it again
- D. It sends the request to the fallback server, which has a larger context window

**Your answer:**

**5.** *(review: 'Serve the model as an API')* Our model server writes one answer at a time. Anna sends a question with a very long prompt, and one second later Ben sends a short question. What happens to Ben's request?

- A. It is answered first, because it is shorter
- B. It waits until Anna's answer is finished, and only then is his answer written
- C. It is refused with an error, because the server is busy
- D. Both answers are written at the same time, each at half the speed

**Your answer:**

**6.** *(review: 'Messages, roles and the context window')* A prompt grows from 1,000 to 12,000 tokens. Besides the time it takes to read it, what grows in the graphics card's memory?

- A. The model's weights (the numbers it learned), which get bigger for longer prompts
- B. Nothing: the memory used is fixed when the model is loaded
- C. The KV cache (key-value cache: the notes the model keeps about every token it has read), which grows with every token
- D. The tokenizer's dictionary of tokens

**Your answer:**

**7.** *(review: 'Structured output')* A request to our server carries `response_format` with a **JSON schema** (a description of the fields and types an answer must have). What does the server do with it?

- A. While the model writes, it allows only the tokens that keep the answer valid for the schema
- B. It lets the model write freely, then deletes the fields that do not fit
- C. It adds the schema to the system message and hopes the model follows it
- D. It refuses every answer that is not valid, and asks the model again until one is

**Your answer:**

**8.** *(review: 'Indexes and query plans')* Imagine the handbook stored in a database table, one row per page, with a **B-tree index** (a sorted list of the values that points to the rows) on the column `text`. A query looks for the pages that contain "refund" anywhere: `WHERE text LIKE '%refund%'`. Does the index help?

- A. Yes: a B-tree helps with every filter on its column
- B. Yes, but only for short pages
- C. Only when the table has more than a million rows
- D. No: the index is sorted by the first letters of the text, and a search for text in the middle cannot use that order, so every row is read

**Your answer:**

**9.** *(review: 'Keys and normal forms')* Suppose the return fee of R$ 19.90 (19.90 Brazilian reais) were written on three handbook pages. The fee changes, and someone updates two of them. Now the pages disagree. What did 'Keys and normal forms' call this kind of trouble in a table?

- A. A deadlock
- B. An insertion anomaly
- C. An update anomaly: one fact is stored many times, and a change that misses one copy makes the data contradict itself
- D. A foreign key violation

**Your answer:**

**10.** *(review: 'Tokens and generation')* A model service charges $0.50 per million **input tokens** (the tokens of the prompt). Orbit sends a prompt of 2,000 tokens one million times. What do the input tokens cost?

- A. $1,000
- B. $10,000
- C. $100,000
- D. $1,000,000

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Why a model cannot know Orbit's rules, the simple fix (give it the right page), how RAG makes that fix automatic, the simplest way to find the page, and the two alternatives an interviewer will ask about: a long context and fine-tuning. Every new word is explained the first time it appears.

### 1. What the model cannot know

A language model learns everything it knows in training, from text. After training its **weights** (the billions of numbers it learned) are frozen, and it reads nothing new unless we put it into the prompt. Two kinds of facts are therefore missing:

- **Facts newer than its training.** The **knowledge cutoff** is the date after which the model's training text has nothing. Qwen3 was released on 29 April 2025, so its training text ends before that; a rule Orbit changed in 2026 cannot be in it.
- **Facts that were never public.** A company's handbook, its prices, its customers' orders: no training text held them, at any date. A newer model does not help here; no model has seen them.

Orbit's handbook is of the second kind. It was written for this course ([docs/handbook/](../../docs/handbook/README.md), nineteen pages and an index), so we know for certain that no model has read it. It is full of facts that cannot be guessed: a broken item can be reported for **90 days**, a change-of-mind return costs **R$ 19.90** since 1 March 2026, 100 Orbit Stars (the loyalty points) are worth **R$ 5**.

What does the model do when asked about such a fact? 'How a language model works' showed it: it is trained to write **likely** text, not true text, and it has no inner list of facts to check. So it writes what a support agent of some shop would likely say. We asked Qwen3-8B thirty questions about the handbook without giving it the handbook. Examples of what came back:

| Question | The model, without the handbook | The handbook |
|---|---|---|
| My blender arrived broken. How many days do I have to report it? | "You have 7 days from the delivery date." | 90 days |
| How much are 100 Orbit Stars worth? | "100 Orbit Stars are worth $10." | R$ 5 |
| When do Orbit Stars expire? | "Orbit Stars do not expire as long as your account remains active." | 12 months (24 for stars earned before March 2026) |
| On which days of the month are sellers paid out? | "Typically on the 15th and 30th of each month." | The 1st and the 16th |

Not one of the thirty answers said "I do not know". Six passed our automatic check, and reading them shows why: they are common guesses that happen to match ("up to three delivery attempts", "valid for 2 years", "5 business days"), and one passed only because "1 to 3 business days" contains a 3. A model that is right by luck is not a model you can put in front of customers.

### 2. Grounding: put the facts into the prompt

The fix was named in 'How a language model works': **grounding**, which means giving the model the true facts in its prompt, so that it answers from them instead of from memory. The text we add to the prompt for this is called the **context** (in the wide sense, everything the model reads before answering; here, the handbook pages we paste in).

It works like an **open-book exam**. A student who never studied the topic can still answer if the right page is open on the desk: finding the sentence and repeating it is much easier than knowing it. For the model, a sentence in its prompt is very likely text, so copying it is the most likely continuation.

We measured it. The same thirty questions, each with the one page that holds its answer pasted into the user message, inside `<page name="...">` and `</page>` tags (the **delimiters** of 'Prompting techniques', which show where the page starts and ends):

| How the prompt was built | Right answers | Median prompt tokens | Median time per answer |
|---|---|---|---|
| The question alone | 6 of 30 | 66 | 2.49 s |
| The question and the right page | **30 of 30** | 904 | 1.53 s |

(A **median** is the middle value when the values are sorted. One very slow answer moves an average a lot and a median hardly at all.)

Thirty of thirty. And the answers with the page were **faster**, although their prompts were fourteen times longer. Reading a prompt happens in one pass over all its tokens at once ('Tokens and generation' called it the **prefill**), and 900 tokens take a small part of a second. Writing happens one token at a time, and that is the slow part. The invented answers were long ("Please contact our customer support team as soon as possible to initiate the return ..."), the grounded ones short ("You have 90 days from the delivery day to report a broken blender."), so the grounded ones finished first.

There is a catch. To paste "the right page" we had to know which page was right. We knew it because we wrote the questions. A real customer only types the question.

### 3. RAG, from start to finish

**Retrieval-augmented generation (RAG)** makes the open-book exam automatic: for every question, a program first finds the text that holds the answer, and then the model writes the answer from it. The name says the three steps:

1. **Retrieval:** find the pieces of text that are most likely to answer the question. The part of the program that does it is the **retriever**, a kind of search engine. "Retrieve" means "fetch back".
2. **Augmentation:** add (augment) those pieces to the prompt, next to the question, as context.
3. **Generation:** the model writes (generates) the answer, reading the pieces.

A whole RAG system has two halves:

```
Before any question (once, and again when a document changes):
  documents --> clean them --> cut them into pieces --> make them searchable (an index)

For every question (while the customer waits):
  question --> retriever finds the best pieces --> prompt = instructions + pieces + question
           --> model writes the answer --> the answer, with the pages it came from
```

This iteration builds the smallest version that still has every step: the pieces are whole pages, the search is a keyword search, and the "index" is the list of pages in memory. The rest of this phase makes each step better: 'Embeddings: meaning as numbers' and 'Search by meaning in NumPy' replace keyword search by search by meaning, 'Chunking' cuts pages into smaller pieces, 'The whole RAG pipeline' joins the steps into one program, 'Grounded answers and citations' makes the model show its sources and say "I do not know", 'Keep the vectors in a database' moves the index into PostgreSQL, and 'Why RAG fails' sorts the mistakes.

The name comes from a 2020 paper by Patrick Lewis and others at Facebook AI Research, *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks*, the paper of this phase. Their retriever searched a copy of Wikipedia, and their model wrote answers from the passages it found. The idea is older than the name: search engines and question-answering systems found passages long before; the paper joined a trained retriever and a text-writing model into one system.

**When to use RAG.** When the answer is in **text** that the model did not learn: a company's documents, policies, manuals, tickets, contracts. RAG fits best when that text **changes** (edit the page, and the next answer uses the new rule: no training), when you must **show the source** (a customer, an auditor or a lawyer can check the page), and when different people may see **different documents** (the search can leave out what a person may not read). **When not to use it:** when the answer is a number that must be computed from a database ("how many orders were late last month?"; that is the phase *Ask the data*, where the model writes SQL); when all the text is small enough to send every time (part 5); and when the task needs a skill or a style, not facts (part 6).

### 4. The simplest retriever: keyword search

The retriever of this iteration is the oldest idea in search: the page that shares the most words with the question is probably the right one. Our version, in [`src/orbit/retrieval/keyword_search.py`](../../src/orbit/retrieval/keyword_search.py), has four steps:

1. **Cut the text into words:** lower case, letters and digits only. "Refunds?" becomes "refunds".
2. **Stemming:** cut words down to a common root, so that different forms of one word match. Ours is the crudest kind: remove one final "s" from words longer than three letters. "refunds" becomes "refund", "days" becomes "day".
3. **Drop the stop words:** very common words such as "the", "how", "my" and "do", which appear in almost every question and every page and so say nothing about which page is meant.
4. **Score every page:** count how many of the question's words appear in the page. A word that also appears in the page's **title** counts twice, because a title says what the whole page is about. The pages with the highest scores come first; the best k of them are the **top-k** results (k = 3 gives the best three).

Written as a formula, the score of a page for a question is

> score = |Q ∩ P| + |Q ∩ T|

Read it as: "the number of question words found in the page, plus the number of question words found in the title". Q is the set of the question's words (a **set** is a collection in which each word appears once), P the set of the page's words, T the set of the title's words, the sign ∩ ("intersection", read "and also in") keeps the words that are in both sets, and the bars |...| mean "how many".

**A worked example with our handbook.** The question "My blender arrived broken. How many days do I have to report it?" becomes Q = {blender, arrived, broken, many, day, report}. The page *Damaged, faulty or wrong items* contains arrived, broken, day and report: 4. Its title contains none of the six words, so the score is 4 + 0 = **4**. The page *Returns and refunds* contains arrived, broken, day and many (it says "an item that arrived broken" in its first paragraph): also 4 + 0 = **4**. A tie. Our code orders equal scores by the file name, so `damaged-...` beats `returns-...` because "d" comes before "r". The right page won, by the alphabet.

How good is it? On the thirty questions, the right page came **first 25 times**, and was **among the top three all 30 times**. Three of the 25 wins were ties settled by the alphabet, like the one above. The five misses teach the weaknesses of keyword search:

- **Every word counts the same.** "Pix" (a payment method that appears on few pages) should count more than "order" (on almost every page), but here both count 1. For "How long is a Pix QR code valid at Orbit?" the page *Discount codes* scored as high as *Payments and instalments*: both contain "pix", "code" and "valid". 'Keyword search from scratch: BM25' weighs rare words more.
- **Only the exact word matches.** "Money back" does not match "refund"; "cost" does not match "fee". Search by meaning, in the next two iterations, fixes this.
- **Long pages win more often**, because a long page contains more different words. *Returns and refunds*, the longest page, was in the top three for 16 of the 30 questions.
- **It does not know who may read what.** For "Refunds above which amount are checked by a team lead?" the first result was *Internal: refund approvals and the support team*, a page marked "managers only". 'Search that respects permissions' fixes this.

Plugged into the model (search, then paste the first page, then answer), keyword search gave **27 right answers of 30**, against 30 with the right page. Two of the five misses were saved because the wrong page also held the fact (the managers' page repeats the R$ 1,500 rule, and *Cancelling an order* repeats the 3 days to pay a boleto). In the other three, the model said that the handbook does not give the answer ("The handbook does not specify ..."): it was given the wrong page, and it did not invent. A **retrieval failure** (the right text never reached the model) needs a better search, not a better prompt; 'Why RAG fails' makes that split its main tool.

### 5. Or put everything into the prompt: long context

Why search at all? Our handbook is about 9,000 words, **12,108 tokens** in the prompt, and Qwen3-8B reads up to 40,960. We could send the whole handbook with every question. This is the **long context** approach: instead of retrieving a few pieces, put all the documents into a very large prompt. Models with windows of a million tokens exist, and for a small, fixed set of documents it is a good choice. We measured it:

| How the prompt was built | Right answers | Median prompt tokens | Median time per answer |
|---|---|---|---|
| Keyword search, first page | 27 of 30 | 810 | 1.54 s |
| The right page | 30 of 30 | 904 | 1.53 s |
| The whole handbook | 29 of 30 | 12,108 | 5.17 s |

The whole handbook got 29 of 30: better than our weak search, and with no search to build. Its one miss is worth reading: asked about cancelling a ride 4 minutes after booking, it answered "there is no fee" although the rides page, inside its prompt, says "Cancelling later [than 2 minutes] costs a cancellation fee of $5". With the rides page alone, it answered right. A model reads a long prompt less carefully than a short one ('Messages, roles and the context window' called one form of this **lost in the middle**).

The price of long context, for every single question:

- **Tokens and money.** 12,108 tokens instead of about 810: **15 times more**. A model service charges per token, so the cost of the prompt is
  > cost of one question = prompt tokens × price per input token

  With an example price of $0.50 per million input tokens (a number chosen for the sum, not a real offer): 12,108 × 0.50 ÷ 1,000,000 ≈ $0.0061 per question with the whole handbook, 810 × 0.50 ÷ 1,000,000 ≈ $0.0004 with search. For a million questions a month: about $6,050 against $400.
- **Time.** 5.17 s against 1.54 s per answer on our server, over three times slower, and the time to read a prompt grows faster than its length ('Messages, roles and the context window' measured 81 times longer for a prompt 32 times longer).
- **Memory.** The KV cache (the model's notes about every token it read) of Qwen3-8B takes 147,456 bytes per token, so 12,108 tokens need about 147,456 × 12,108 ≈ 1.8 GB of the card's memory for one request, against about 0.12 GB for 810 tokens.
- **It stops at the window.** Our handbook could grow about three times before it no longer fits into 40,960 tokens. A real company has thousands of documents, millions of tokens: no window holds them.
- **Everyone reads everything.** The whole handbook includes the managers-only page, with the support team's pay. A customer's question would carry it into the prompt.

The rule of thumb: when all the documents fit comfortably into the window, are read by everyone, and the volume of questions is small, sending them all is simple and works well (Anthropic's guide to retrieval says the same for documents under about 200,000 tokens). When the documents are large, growing, private in parts, or the questions are many, retrieve. Many systems combine the two: retrieve generously (twenty pieces instead of one), and let the long window hold them.

### 6. Prompting, RAG or fine-tuning?

**Fine-tuning** ('How a language model works') is more training of a model that is already trained, on a smaller set of chosen examples, which changes its weights. It is the third way to make a model do what you need, and interviewers ask how to choose. The three ways change different things:

| | Prompting | RAG | Fine-tuning |
|---|---|---|---|
| What changes | The instructions the model reads | The facts the model reads, chosen per question | The model's weights |
| Good for | Format, tone, simple rules, a few facts that never change | Many facts in documents, facts that change, answers that must show their source | A skill, a style or a narrow task, done many times; a shorter prompt |
| A new fact means | Edit the prompt | Edit the document | Train again |
| Can show where an answer came from | No | Yes, the page | No |
| Cost to start | Minutes | Days | Days to weeks, with training data and a graphics card |

**The order to try them in:** first prompting (cheap, and often enough), then RAG when the model lacks facts, then fine-tuning when the model has the facts but still behaves wrongly: the wrong format, the wrong tone, too slow because the prompt needs pages of instructions. They combine: a fine-tuned model can still read retrieved pages.

**Why not teach the handbook by fine-tuning?** Leo's question is a fact question. Fine-tuning learns new facts poorly and can even make a model invent more confidently, because it learns to answer in the style of the facts without having learned the facts themselves. Each change of a rule (the return fee changed on 1 March 2026) would need a new training run. And a fine-tuned model cannot point to the page it used, so nobody can check it.

**Full fine-tuning or PEFT?** **Full fine-tuning** changes all of the model's weights: the best fit for a task, but it needs memory for all the weights and their training state (several times the 16 GB of Qwen3-8B), and a new full copy of the model for every task. **PEFT** (parameter-efficient fine-tuning) freezes the model and trains a small number of extra weights. The most used kind, **LoRA** (low-rank adaptation), adds two small tables of numbers next to some layers, often well under 1% of the model's size; the result is a small file that can be swapped for another task. It costs much less memory and gives most of the quality of full fine-tuning for many tasks. 'LoRA by hand' and 'Four ways to adapt a model' build and measure them. For Orbit's handbook the answer stays the same: facts go in through RAG.

### Key terms

| Term | Meaning |
|---|---|
| **Retrieval-augmented generation (RAG)** | First find (retrieve) the text that holds the answer, add it to the prompt (augment), then let the model write the answer from it (generate) |
| **Knowledge cutoff** | The date after which the model's training text has nothing, so it knows nothing newer |
| **Retrieval** | Finding the pieces of text most likely to answer a question, before the model writes |
| **Retriever** | The part of a RAG system that does the retrieval: a search engine for the documents |
| **Context** | The text the model reads before it answers; in RAG, the retrieved pieces added to the prompt |
| **Grounding** | Giving the model the true facts in its prompt, so that it answers from them instead of from memory |
| **Long context** | Putting all the documents into a very large prompt instead of retrieving a few pieces |
| **Fine-tuning** | More training of an already trained model on a smaller set of chosen examples, which changes its weights |
| **Full fine-tuning** | Fine-tuning that changes all the weights of the model |
| **PEFT** | Parameter-efficient fine-tuning: the model stays frozen and a small number of extra weights is trained |
| **LoRA** | Low-rank adaptation, the most used kind of PEFT: small extra tables of numbers added next to some layers |
| **Keyword search** | Search that ranks texts by the words they share with the question |
| **Stop word** | A very common word ("the", "how", "my") that is left out of a keyword search |
| **Stemming** | Cutting words to a common root so that their forms match; ours only removes a final "s" |
| **Top-k** | The k results with the highest scores |
| **Retrieval failure** | A wrong answer because the text that holds the answer never reached the model |

### Common mistakes

- Thinking a newer or bigger model will know a company's rules. No model has seen private documents; the knowledge cutoff is not the problem there.
- Trusting answers that "sound right". Without the handbook, every one of the thirty answers sounded calm and sure, and 24 were wrong; none said "I do not know".
- Judging a RAG system only by its final answers. Look at the search on its own first: our search put the right page first 25 times of 30, and every miss of the answers came from it.
- Trusting a tie. Three of our search's wins were ties settled by the alphabet.
- Fine-tuning a model to teach it facts that change. Put facts into the prompt; fine-tune for behavior.
- Sending the whole document collection with every question because it fits: it costs 15 times the tokens here, is slower, and shows every reader every page, including the managers-only one.
- Checking answers only with an automatic rule. Our rule ("the answer must contain 90") passed "1 to 3 business days" for a 3-day rule. Read the answers too.
- Writing the same fact on several pages of a document set. When it changes, one copy gets forgotten, and the search may find the old one. Our handbook writes the return fee once and links to it.

### Read more

- The paper of this phase: Patrick Lewis and others, [*Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks*](https://arxiv.org/abs/2005.11401) (2020). Read the introduction and look at the first figure: retriever, documents, generator.
- Anthropic, [*Introducing Contextual Retrieval*](https://www.anthropic.com/news/contextual-retrieval) (2024): when to send everything (documents under about 200,000 tokens) and how to retrieve better when you cannot.
- Nelson F. Liu and others, [*Lost in the Middle: How Language Models Use Long Contexts*](https://arxiv.org/abs/2307.03172) (2023): why a long prompt is read unevenly.
- Edward J. Hu and others, [*LoRA: Low-Rank Adaptation of Large Language Models*](https://arxiv.org/abs/2106.09685) (2021): the paper behind the most used kind of PEFT. The introduction is enough for now.
- Orbit's handbook: [docs/handbook/](../../docs/handbook/README.md). Every page of it is invented for the course.

## Practice

You need **two terminals** (text windows where you type commands): one for the model server, which keeps running, and one for everything else. In both, go to the project folder: `cd ~/orbit`. Steps 1 and 3 need no graphics card.

### 1. Read the handbook (2 min)

Open [`docs/handbook/README.md`](../../docs/handbook/README.md), the index of Orbit's handbook. Its first lines say that every rule in it is invented for the course. Then open [`returns-and-refunds.md`](../../docs/handbook/returns-and-refunds.md), the longest page. Notice what makes it realistic, and hard for a search:

- **Headings, tables and links** to other pages ("see [Damaged, faulty or wrong items] ...").
- **Facts no model can know:** 30 days, R$ 19.90, 5% extra as Orbit Credit, up to 1 business day for Pix.
- **A dated change:** "Since 1 March 2026, a change-of-mind return costs R$ 19.90 ... Before 1 March 2026 change-of-mind returns were free."
- **Look-alike rules on other pages:** 30 days to return an item for a change of mind here, 30 days to write a review on *Reviews and ratings*, 30 days to report a missing item on *Damaged, faulty or wrong items*; 90 days for a broken item, 90 days of legal warranty for a blender on *Warranty*, 90 days to keep a recording of a phone call on *Privacy and data requests*.

Then open the code that reads it, [`src/orbit/retrieval/handbook.py`](../../src/orbit/retrieval/handbook.py): `load_handbook()` reads every page into a `Page` (its file name, its title, its text and the line of facts under the title: who may read it, who owns it, when it last changed), and `whole_handbook()` glues all pages into one text for part 5 of the theory. The questions with their right answers are in [`evals/handbook_questions.json`](../../evals/handbook_questions.json): thirty that the handbook answers, and six it does not, for 'Grounded answers and citations'. Later iterations add to this file.

### 2. Ask without the page, and with it (3 min)

In the first terminal, start the model server:

```bash
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
```

(`CUDA_VISIBLE_DEVICES=0`: use only GPU 0, the first graphics card. **uvicorn** is the program that runs the server at door number 8000, the **port**.) Wait for `Application startup complete.`, about 20 seconds. Then, in the second terminal, ask Leo's question in every way:

```bash
uv run python -m orbit.retrieval.simple_rag ask "My blender arrived broken. How many days do I have to report it?" --page damaged-and-wrong-items.md
```

`python -m orbit.retrieval.simple_rag` runs the file [`src/orbit/retrieval/simple_rag.py`](../../src/orbit/retrieval/simple_rag.py) as a program; `ask` asks one question in each mode, and `--page` names the right page, which only we know. What we got on our server:

```
--- none (no page): 66 prompt tokens, 3.7 s
You have 7 days from the delivery date to report a damaged product. Please contact our customer support team as soon as possible to initiate the return or replacement process.

--- search (damaged-and-wrong-items.md): 812 prompt tokens, 1.2 s
You have 90 days from the delivery day to report a broken blender.

--- page (damaged-and-wrong-items.md): 812 prompt tokens, 1.1 s
You have 90 days from the delivery day to report a broken blender.

--- all (all pages): 12108 prompt tokens, 6.1 s
If your blender arrived broken, you have 90 days from the delivery day to report it. This is covered under the rules for damaged, faulty, or wrong items.
```

The first answer is Leo's ticket, word for word: 7 days, invented. (Its 3.7 seconds include the first request after the server started, which is always slower.) Open `simple_rag.py` and read `build_messages()`: the same system message in every mode, and with pages, the user message holds them first, each inside `<page name="...">` tags, then "Answer from the handbook pages above." and the question. The system message does **not** forbid guessing, on purpose: this page wants to see what the model does on its own. All requests use `temperature: 0` (**greedy decoding**: always the most likely next token), so the same question gives the same answer and the modes can be compared.

### 3. Let the search pick the page (2 min)

The keyword search needs no model. Try it:

```bash
uv run python -m orbit.retrieval.simple_rag search "My blender arrived broken. How many days do I have to report it?"
```

```
1. damaged-and-wrong-items.md         score  4   words: arrived, broken, day, report
2. returns-and-refunds.md             score  4   words: arrived, broken, day, many
3. rides.md                           score  3   words: arrived, day, report
```

The tie of theory part 4, settled by the alphabet. Now run the search on all thirty questions:

```bash
uv run python -m orbit.retrieval.simple_rag check-search
```

The end of what we got:

```
15 MISS right: payments-and-instalments.md        found: discount-codes.md (5), payments-and-instalments.md (5), returns-and-refunds.md (5)
16 MISS right: payments-and-instalments.md        found: cancellations.md (6), payments-and-instalments.md (6), returns-and-refunds.md (6)
...
Right page first: 25 of 30. Right page in the top 3: 30 of 30.
```

Every miss is a tie, or (question 6) the managers-only page. Open [`keyword_search.py`](../../src/orbit/retrieval/keyword_search.py) and read `words()` (the cutting, the stemming, the stop words) and `score_page()` (the formula of theory part 4 in two lines with Python sets: `&` is the intersection).

### 4. Measure the four ways (3 min)

The full measurement asks the 30 questions in 4 modes: 120 requests. On our server it took 5 minutes 53 seconds, so start it now and read on while it runs. For a quick look, run two modes only, 2 minutes 10 seconds:

```bash
uv run python -m orbit.retrieval.simple_rag eval --modes none,search
uv run python -m orbit.retrieval.simple_rag eval          # all four modes, about 6 minutes
```

`eval` prints one line per question and mode (RIGHT or wrong by the automatic check, prompt tokens, seconds, the start of the answer) and the right answer under each question. It ends with the table. Ours (the times are the medians over the 30 questions):

```
mode         right    median prompt tokens    median seconds
none          6/30                      66              2.49
search       27/30                     810              1.54
page         30/30                     904              1.53
all          29/30                   12108              5.17
```

Read the lines, not only the table:

- **none:** every answer confident, none "I do not know". Question 22: "100 Orbit Stars are worth $10." (R$ 5.) Question 14: "Orbit does not set a specific limit." (It does: 10.)
- **search:** the three wrong ones are questions 10, 12 and 15, the search misses; the model answered "The handbook does not specify ...". Question 6 is right although the search picked the managers-only page.
- **all:** question 17, "there is no fee" for cancelling a ride after 4 minutes, with the page that says $5 inside its 12,108-token prompt.

A second full run gave the same answers, because the decoding is greedy, and medians within a few hundredths of a second of these.

### 5. The tests (no model needed)

```bash
uv run pytest tests/test_retrieval_simple_rag.py
```

The 16 tests check the handbook itself (every page has a title and the line of facts, links between pages point to real pages, and every number a question checks for is written on the page the question names), the search on small made-up pages, the check of answers, and the prompt. A fake client stands in for the server. Stop the server in the first terminal with Ctrl+C when you are done.

### What you built

- **Orbit's handbook**, nineteen invented pages and an index in `docs/handbook/`, which the whole phase uses.
- **A handbook question set**, `evals/handbook_questions.json`: 30 answerable questions with their right answers and pages, 6 unanswerable ones.
- **The first retrieval code** in `src/orbit/retrieval/`: the handbook loader, a keyword search, and the simplest RAG with its measurement, `simple_rag.py`.
- **The numbers for Leo:** without the handbook 6 of 30 right, and none of the wrong ones admitted it; with the right page 30 of 30; with a keyword search picking the page 27 of 30, about 810 prompt tokens and 1.5 seconds per answer; with the whole handbook 29 of 30, at 15 times the tokens and over 3 times the time.

## Quiz after

Ten questions about what you just did and saw. A few words used in them: the **handbook** is Orbit's invented book of rules, in `docs/handbook/`; a **prompt** is everything the model reads before it answers; a **token** is a small piece of text that the model reads as one unit; **RAG** (retrieval-augmented generation) means finding the text that answers a question first and giving it to the model with the question. Answer all 10, then check them in [Answers: quiz after](#answers-quiz-after).

**1.** Without the handbook, Qwen3-8B told Leo's customer she had 7 days to report a broken blender. The handbook says 90. Why did the model say 7?

- A. Orbit's rules were never in any text it learned from, so it wrote a likely-sounding number; it has no store of facts to check and no built-in "I do not know"
- B. The temperature was too high, so it picked an unlikely number
- C. Its knowledge cutoff is too early; a model released in 2026 would know the rule
- D. It read the question wrongly as a question about a different shop

**Your answer:**

**2.** Without the handbook, 6 of the 30 answers passed the automatic check. What did reading those 6 answers show?

- A. The model knows about a fifth of Orbit's rules from its training
- B. The automatic check is broken, and all 6 answers are wrong
- C. They were common guesses that happen to match Orbit's rules, and one passed only because "1 to 3 business days" contains a 3
- D. Those 6 questions are about Brazilian law, which the model learned

**Your answer:**

**3.** The prompts with the right page had a median of 904 tokens, the bare questions 66. Yet the answers with the page came faster: 1.53 s against 2.49 s. Why?

- A. The server keeps the handbook pages in a cache, so they cost nothing
- B. A longer prompt makes the model write each token faster
- C. The questions with pages were asked second, when the server was warm
- D. Reading the prompt happens in one pass and takes little time; writing goes one token at a time, and the grounded answers were much shorter than the invented ones

**Your answer:**

**4.** The keyword search put the right page first for 25 of the 30 questions, but search mode gave 27 right answers. How can there be more right answers than right pages?

- A. The model guessed the two missing answers from its training
- B. In two cases the page that was found also held the fact: the managers-only page repeats the R$ 1,500 rule, and *Cancelling an order* repeats the 3 days to pay a boleto
- C. The automatic check counts half points
- D. The search sent three pages, not one

**Your answer:**

**5.** For "How long is a Pix QR code valid at Orbit?", the search picked *Discount codes*, and the model answered "The handbook does not provide information about the validity period". What kind of failure is this, and what fixes it?

- A. A generation failure: the model ignored the page; a stricter prompt fixes it
- B. A hallucination: the model invented an answer; a lower temperature fixes it
- C. No failure: the handbook really does not say it
- D. A retrieval failure: the page with the answer never reached the model, which did not invent; a better search fixes it, not a better prompt

**Your answer:**

**6.** The whole handbook in the prompt got 29 of 30 right with 12,108 prompt tokens and 5.17 s per answer; keyword search got 27 with about 810 tokens and 1.54 s. Which conclusion fits?

- A. Search is always better than a long context
- B. For a handbook this small a long context works and is even a little more accurate, but it costs about 15 times the tokens and over 3 times the time per answer, and it stops working when the documents outgrow the window
- C. A long context is free on our own server, so it is the better choice for every company
- D. The two are the same, because both reached the right answer most of the time

**Your answer:**

**7.** For "Refunds above which amount are checked by a team lead?", the search put the page *Internal: refund approvals and the support team* (marked "managers only") first. What is the problem?

- A. None: the answer was right, so the page does not matter
- B. The search does not know who may read what; a customer must never be shown text from a managers-only page, and sending the whole handbook has the same problem for every question
- C. The page is too long for the context window
- D. The page was written before 2026, so its rules are old

**Your answer:**

**8.** For "My blender arrived broken. How many days do I have to report it?", *Damaged, faulty or wrong items* matched the words arrived, broken, day and report, and *Returns and refunds* matched arrived, broken, day and many. Neither title contains a question word. What happened?

- A. *Returns and refunds* won, because it is the longer page
- B. *Damaged, faulty or wrong items* won by 5 to 4, because its title counts twice
- C. Both scored 4, and *Damaged, faulty or wrong items* came first only because equal scores are ordered by file name, and "d" comes before "r"
- D. The search found no page, because "blender" appears nowhere in the handbook

**Your answer:**

**9.** Leo asks: "Why not train the model on our handbook once (fine-tuning), instead of searching it for every question?" Which answer is right?

- A. Fine-tuning is the better way: once trained, the model never needs the handbook again
- B. Fine-tuning is impossible on our graphics cards
- C. Fine-tuning learns new facts poorly, every change of a rule would need a new training run (the return fee changed on 1 March 2026), and the model could not show the page it used; with RAG a change is an edit of the page
- D. Fine-tuning and RAG are the same thing with different names

**Your answer:**

**10.** In "retrieval-augmented generation", which part does what?

- A. Retrieval finds the text that answers the question; augmentation adds it to the prompt; generation is the model writing the answer from it
- B. Retrieval trains the model; augmentation makes it bigger; generation writes the answer
- C. Retrieval asks the user for more details; augmentation translates the question; generation searches the documents
- D. Retrieval loads the model; augmentation raises the temperature; generation checks the answer

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **RAG** (retrieval-augmented generation): find the text that holds the answer first, put it into the prompt, then let the model write the answer from it.
- **Context window:** the most tokens (small pieces of text) a model can read at once, prompt and answer together.
- **Fine-tuning:** training an already trained model further on chosen examples, which changes its weights (the numbers it learned).

### AI engineering

**1. Explain RAG from start to finish. When would you use it?**

*Think of the two halves (preparing the documents once, and what happens for every question), the three words of the name, and the cases where RAG is the wrong tool.*

**2. Why use RAG instead of putting all the documents into a long context window?**

*Think of what we measured: tokens, time, right answers. Then of what happens when the documents grow, and of who may read which page.*

**3. When do you prompt, when do you use RAG, and when do you fine-tune? And full fine-tuning or PEFT?**

*Think of what each one changes: the instructions, the facts the model reads, or the weights. PEFT (parameter-efficient fine-tuning) trains only a few extra weights.*

**4. What is a knowledge cutoff, and how do you give a model facts that are newer or private?**

*Think of the two kinds of missing facts, and which fix works for each.*

### Python

**5. Write the simplest retriever you can, without any machine learning. What are its weaknesses?**

*Think of words, stop words, sets and a score. Then of rare words, synonyms, long pages and ties.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 1 | Explain RAG from start to finish, and when to use it | [Interview question 1](#answers-interview-questions), [Theory, part 3](#3-rag-from-start-to-finish) |
| DE 476 · ML 266 | Describe a RAG pipeline end to end | [Interview question 1](#answers-interview-questions), [Theory, parts 3 and 4](#3-rag-from-start-to-finish) |
| AI 3 · ML 279 | Why RAG instead of stuffing a long context window? Long context versus RAG | [Interview question 2](#answers-interview-questions), [Theory, part 5](#5-or-put-everything-into-the-prompt-long-context) and [Practice, step 4](#4-measure-the-four-ways-3-min) |
| AI 266 | When to fine-tune, when to prompt, when to use RAG | [Interview question 3](#answers-interview-questions), [Theory, part 6](#6-prompting-rag-or-fine-tuning) |
| ML 251 | Full fine-tuning, PEFT, prompting or RAG: how do you choose? | [Interview question 3](#answers-interview-questions), [Theory, part 6](#6-prompting-rag-or-fine-tuning) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 028 | [What RAG is, and the simplest one](phase-03-rag-basics/028-what-rag-is-and-the-simplest-one.md) | Build | 6/10 | 9/10 | 2027-01-20 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 4 of the practice (put the next free number in the first column):

```
| N | 028 · What RAG is, and the simplest one | Qwen3-8B on 30 handbook questions, temperature 0: keyword search picks one page | 27/30 right, 810 prompt tokens, 1.54 s per answer (medians) | no handbook: 6/30; the right page: 30/30; the whole handbook: 29/30, 12,108 tokens, 5.17 s | `uv run python -m orbit.retrieval.simple_rag eval`, with the model server running |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 028: what RAG is, and the simplest one"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'Messages, roles and the context window'. `/tokenize` runs the chat template (the recipe that writes the messages as one text with markers such as `<|im_start|>`) and the tokenizer, and gives back the exact prompt and its token count, without the model writing anything. It is a cheap way to ask "how long is this prompt, and does it still fit?"; in this iteration the whole handbook came to 12,108 tokens.
*Why not the others:* A: no answer is written; that is `/v1/chat/completions`. B: nothing is shortened; the chat drops old turns itself, after counting. C: nothing is translated.

**2. C.** Taught in 'How a language model works'. Pretraining is next-token prediction over a huge amount of text, about 36 trillion tokens for Qwen3. It gives the model its language and its general knowledge, which is why it knows about refunds in general and nothing about Orbit's.
*Why not the others:* A: following instructions comes later, from instruction tuning (a kind of fine-tuning). B: no company's private documents are in pretraining text. D: the model does not search anything; it only reads its prompt.

**3. A.** Taught in 'Prompting techniques'. A few-shot prompt shows a few solved examples ("shots") before the real question, usually as earlier user and assistant turns. Our `few_shot` prompt showed three refund decisions.
*Why not the others:* B: that is asking several times and voting, another technique. C: the length is not what "shot" means. D: that is chain of thought.

**4. B.** Taught in 'A client that survives errors'. 400 means the request itself is wrong, so the same request will get the same answer: `ModelClient` raises `RequestRefused` at once, with the server's explanation. Only failures that may pass (408, 429, 500, 502, 503, 504, broken connections) are retried.
*Why not the others:* A: retrying a wrong request wastes time and gets the same no. C: the client never changes the request; deciding what to drop is the caller's job (as the chat does with old turns). D: the fallback is asked only after the attempts for a failure that may pass are used up, not for a refused request.

**5. B.** Taught in 'Serve the model as an API'. Our server writes one answer at a time; a second request waits in line until the first is finished. Ten users at once saw their first word after 0.1 up to 17.3 seconds. A long-context request in front of you makes you wait for all of it, which is one more cost of sending whole handbooks.
*Why not the others:* A: our server does not reorder by length. C: it does not refuse; the request waits. D: answering many at once (batching) is what an inference engine such as vLLM does, later in the course.

**6. C.** Taught in 'Messages, roles and the context window'. The KV cache keeps the model's notes (keys and values) for every token it has read, so it grows with the prompt: 147,456 bytes per token for Qwen3-8B, about 1.8 GB for a 12,108-token prompt.
*Why not the others:* A: the weights are fixed, 16 GB whatever the prompt. B: the cache is extra memory that grows per request. D: the tokenizer's dictionary never changes.

**7. A.** Taught in 'Structured output'. This is constrained decoding: before each token, the server sets the score of every token that would break the schema to minus infinity, so the model can only write a valid answer.
*Why not the others:* B: nothing is deleted afterwards. C: showing the schema in the prompt helps the model choose good values, but on its own it is only a request. D: repairing by asking again is `ask_structured()` in the client, a different layer.

**8. D.** Taught in 'Indexes and query plans'. A B-tree is sorted by the beginning of the values, like a dictionary sorted by first letters. A search for text in the middle (`'%refund%'`) cannot use that order, so the database reads every row. Searching words inside texts needs a different kind of structure, which search engines build.
*Why not the others:* A: a B-tree helps with `=`, ranges, sorting, not with a wildcard at the start. B and C: the size of the pages or of the table does not change what the order can do.

**9. C.** Taught in 'Keys and normal forms'. Storing one fact many times invites an update anomaly: a change that misses one copy leaves the data contradicting itself. The same happens in documents, with a worse effect in RAG: the search may find the old copy. Our handbook writes the return fee on one page, and the other pages link to it.
*Why not the others:* A: a deadlock is two transactions waiting for each other. B: an insertion anomaly is a fact that cannot be written until another fact exists. D: a foreign key violation is a link to a row that does not exist.

**10. A.** Taught in 'Tokens and generation'. 2,000 tokens × 1,000,000 prompts = 2,000,000,000 tokens = 2,000 million tokens; at $0.50 per million that is 2,000 × 0.50 = **$1,000**. The same sum is the cost argument of theory part 5: 15 times more tokens per prompt is 15 times this bill.
*Why not the others:* B, C and D: each is ten, a hundred or a thousand times too much; a common slip is to count "per million" as "per thousand".

### Answers: quiz after

**1. A.** The handbook is invented and private, so no text the model learned from contains it. The model writes a likely answer for "some shop", and it has no separate store of facts to check, so it cannot notice it does not know. That is why the answer was as calm as a right one.
*Why not the others:* B: all requests used temperature 0 (always the most likely token); 7 days was the model's most likely answer. C: no model of any date has seen a private handbook; the knowledge cutoff matters for public facts that are newer than training. D: the answer was about the right question, only with a made-up rule.

**2. C.** The six matches are guesses that are common in the world: up to three delivery attempts, a gift card valid for 2 years, 10 business days before a parcel counts as lost, 5 business days to ship furniture, reporting a lost item within 24 hours. One more, "1 to 3 business days", passed the rule "must contain 3" for a rule of 3 days. Being right by luck is not knowing, and not one of the 30 answers said "I do not know".
*Why not the others:* A: the model cannot know an invented handbook; the matches are coincidences. B: the check works as written; it is rough, which is why we read the answers. D: none of the six is about law; they are Orbit's own made-up numbers.

**3. D.** Reading a prompt (the prefill) processes all its tokens in one pass, so 900 tokens take a small part of a second. Writing is one token per step, about 18 tokens per second on our server, so the length of the answer decides most of the time. The invented answers ran to two or three sentences; the grounded ones were one short sentence.
*Why not the others:* A: our server keeps nothing between requests. B: a longer prompt makes each written token slightly slower, not faster. C: every mode was measured after a warm-up request, so none of them had the slow first request.

**4. B.** Retrieval missed five times, but two of the wrong pages also held the fact. That is a lucky side of facts written on more than one page, and the risky side of the same thing is the update anomaly: when such a fact changes, one copy may be forgotten. In the three other misses the model said the handbook does not say.
*Why not the others:* A: the model without the handbook got neither of those right. C: the check is right or wrong, no half points. D: search mode sends only the first page.

**5. D.** The right page (*Payments and instalments*) was second, tied with the first, so it never reached the model. The model saw a page without the answer and said so, which is good behavior. No prompt can make the model answer from a page it was not given: the fix is in the search (weigh the rare word "pix" more, or search by meaning, or send the top three).
*Why not the others:* A: a generation failure is a wrong answer although the right page was in the prompt; here it was not. B: the model invented nothing. C: the handbook does say it: 30 minutes, on *Payments and instalments*.

**6. B.** For 12,108 tokens in a 40,960-token window, sending everything works, and it even beat our weak search by 2 answers. But each question then costs about 15 times the tokens (12,108 against 810) and over 3 times the time (5.17 s against 1.54 s), every reader gets every page, and a collection bigger than the window cannot be sent at all.
*Why not the others:* A: here a long context was more accurate; "always" is wrong both ways. C: on our server we pay for the card's time, and 3 times the time per answer is 3 times fewer answers per hour. D: the costs differ by a factor of 15 in tokens.

**7. B.** Our search sees words, not permissions. In a real product, a page marked "managers only" must never be sent to a customer's prompt, even when the answer happens to be right: the next question may pull out the pay bands. Sending the whole handbook puts that page into every prompt. 'Search that respects permissions' builds the filter.
*Why not the others:* A: a right answer does not make the leak harmless. C: the page is short. D: the page's date is 2026-05-04; its rules are current, it is just not for customers.

**8. C.** Q = {blender, arrived, broken, many, day, report}. Each page matched four words and no title word: 4 + 0 = 4 for both. Equal scores are ordered by file name, so `damaged-and-wrong-items.md` came before `returns-and-refunds.md`. The right page won by the alphabet, which is luck: rename the file and the answer changes.
*Why not the others:* A: length does not break ties in our code (it does make long pages win more often overall). B: neither title contains a question word, so there is no title bonus. D: the other words matched; "blender" simply matched nothing.

**9. C.** Facts go into the prompt; fine-tuning changes behavior. Fine-tuning is a poor way to store facts, a changed rule would need new training data and a new run, and a fine-tuned answer comes with no page to check. RAG answers from the current page and can say which page it used.
*Why not the others:* A: a fine-tuned model would still be wrong after the next change, and still unable to show a source. B: fine-tuning, even of Qwen3-8B, is done in this course on these cards ('LoRA by hand', 'QLoRA on the large model'). D: fine-tuning changes the weights; RAG changes only what the model reads.

**10. A.** Retrieval is the search that finds the text, augmentation adds the found text to the prompt next to the question, and generation is the model writing the answer while reading it. In our code: `keyword_search()`, `build_messages()` and `ask()`.
*Why not the others:* B: nothing is trained in RAG. C and D: none of these steps is part of RAG.

### Answers: interview questions

#### 1. Explain RAG from start to finish. When would you use it?

**What it is.** Retrieval-augmented generation: for every question, first **retrieve** the passages most likely to contain the answer, **augment** the prompt with them, and let the model **generate** the answer from them, ideally citing which passage each claim came from. It turns a closed-book exam into an open-book one. Named by Lewis and others (2020), who joined a trained retriever over Wikipedia with a text generator.

**Offline (ingestion and indexing), once and on every document change:**

1. **Load** the documents (Markdown, HTML, PDF, tickets), with their metadata (title, owner, date, who may read it).
2. **Clean** them (strip menus and boilerplate, keep headings and tables).
3. **Chunk** them into pieces small enough to search and to fit several into a prompt, usually along the structure (sections), with some overlap.
4. **Index** the pieces: a keyword index (BM25, a keyword score that weighs rare words more), and **embeddings** (lists of numbers that capture meaning) in a vector store such as pgvector (PostgreSQL with an extension for such lists), keeping the metadata next to them.

**Online, for every question:**

1. Optionally **rewrite** the question (fix a follow-up such as "and for boleto?" into a full question).
2. **Retrieve** the top-k pieces: hybrid search (keyword and meaning together), filtered by the user's permissions; often **rerank** them (order them again with a slower, more accurate model).
3. **Build the prompt:** instructions (answer only from the sources, cite them, say "I do not know" otherwise), the pieces with their ids, the question, within a **context budget** of tokens.
4. **Generate**, then check: citations point to real pieces, the answer is grounded.
5. **Log** everything (question, pieces, answer) and **evaluate**: a golden set of questions with known answers and pages; measure retrieval (was the right piece found?) and generation (was the answer right and grounded?) separately.

**When to use it:** answers that live in text the model did not learn (private, or newer than its cutoff); text that changes; answers that must show their source; documents with different readers. Our measurement: 6 of 30 right without the handbook, 30 of 30 with the right page, 27 of 30 with even a crude keyword search.

**When not:** numbers computed from data (use SQL or a tool), a small fixed text that fits into every prompt (send it whole), a behavior or style problem (prompting or fine-tuning).

#### 2. Why use RAG instead of putting all the documents into a long context window?

- **It depends on size.** If everything fits comfortably, is read by everyone and questions are few, send it all: simple, nothing to build, and often accurate. Our handbook (12,108 tokens) got 29 of 30 that way, against 27 for a crude keyword search. Anthropic's guidance draws the line around 200,000 tokens.
- **Cost:** you pay for every prompt token on every question. Ours: about 15 times the tokens (12,108 against 810). At an example price of $0.50 per million input tokens, a million questions cost about $6,050 against $400. (Prompt caching, which reuses the work for a repeated start of a prompt, lowers this, but not to zero.)
- **Latency:** reading grows faster than the length. Ours: 5.17 s against 1.54 s per answer; the KV cache needs about 1.8 GB per request instead of 0.12 GB, which also limits how many users one card serves.
- **Quality:** long prompts are read unevenly (lost in the middle). Our one long-context miss had the right page in the prompt and still said "no fee" instead of $5.
- **Scale:** a company's documents are millions of tokens; no window holds them, and they grow.
- **Permissions and freshness:** retrieval can filter by who may read what and by date; the whole collection in the prompt shows everything to everyone.
- **Traceability:** retrieval tells you which pieces were used, so you can cite and debug.
- **In practice they combine:** retrieve generously (20 to 50 pieces), let a long window hold them, and let the model pick.

#### 3. When do you prompt, when do you use RAG, and when do you fine-tune? And full fine-tuning or PEFT?

- **Prompting** changes the instructions. Start here: format, tone, rules, a few stable facts. Minutes to change, nothing to train.
- **RAG** changes the facts the model reads, per question. Use it when the model lacks knowledge: private or fresh documents, facts that change, answers that must cite a source, per-user permissions. A change is an edit of a document.
- **Fine-tuning** changes the weights. Use it for **behavior**: a strict output format the model keeps breaking, a house style, a narrow task done millions of times (classifying tickets), or to move long instructions out of the prompt (cheaper, faster). Not for facts: it learns them poorly, may increase confident invention, needs retraining for each change, and gives no source.
- **They combine:** fine-tune for format and tone, retrieve for facts.
- **Full fine-tuning** updates all weights: best fit, but needs memory for the weights, their gradients (how much each weight should change) and the optimizer's state (the running averages the training method keeps per weight): several times the 16 GB that the weights of an 8-billion-parameter model take in fp16, 2 bytes per number, and a full copy per task; risk of **catastrophic forgetting** (losing general skills).
- **PEFT** freezes the model and trains a few extra weights. **LoRA** (low-rank adaptation) adds two small tables of numbers (low-rank matrices) next to some layers (often well under 1% of the parameters); **QLoRA** does the same on a model whose weights are stored in 4 bits (half a byte) each, to fit large models on one card. Much cheaper, small files per task that can be swapped at serving time, less forgetting, usually close to full fine-tuning in quality for narrow tasks. Choose full fine-tuning when you have a lot of data, a big shift in domain, and the hardware.
- **How to choose, in one line:** missing knowledge → RAG; wrong behavior → prompt first, then fine-tune (PEFT first); both → both. Decide with an eval set, not by feeling.

#### 4. What is a knowledge cutoff, and how do you give a model facts that are newer or private?

- The **knowledge cutoff** is the date after which the training text has nothing. Qwen3 was released on 29 April 2025, so nothing after that is in it. The model also does not know **that** it does not know: asked about something newer, it often answers from older patterns, confidently.
- Two kinds of missing facts: **newer public facts** (a newer model or a web search helps), and **private facts** (a company's handbook, a customer's order: no model has them, at any date).
- The fixes all put the facts into the prompt (**grounding**): **RAG** for documents, **tools** for live systems (look up the order in the database, call an API), and plain **prompting** for a few stable facts. Measured here: 6 of 30 right without the handbook, 30 of 30 with the right page.
- Tell the model the **current date** in the system prompt, and the date of each document (our pages carry "Last updated" and dated notes such as "Since 1 March 2026"), so it can apply the right version of a rule.
- Allow and test "I do not know" for questions the sources do not answer.
- Fine-tuning is not the way to add facts.

#### 5. Write the simplest retriever you can, without any machine learning. What are its weaknesses?

```python
import re

STOP_WORDS = {"the", "a", "an", "how", "do", "i", "my", "is", "to", "of", "for", "what"}


def words(text: str) -> set[str]:
    """Lower-case words, stop words removed, a final 's' cut off (crude stemming)."""
    found = set()
    for word in re.findall(r"[^\W_]+", text.lower()):
        if word in STOP_WORDS:
            continue
        if len(word) > 3 and word.endswith("s"):
            word = word[:-1]
        found.add(word)
    return found


def search(question: str, pages: dict[str, str], k: int = 3) -> list[tuple[int, str]]:
    """The k pages (name -> text) that share the most words with the question."""
    q = words(question)
    scored = [(len(q & words(text)), name) for name, text in pages.items()]
    scored = [(score, name) for score, name in scored if score > 0]
    scored.sort(key=lambda pair: (-pair[0], pair[1]))  # best first, ties by name
    return scored[:k]
```

For many pages, precompute `words(text)` once per page (or build an **inverted index**: a dictionary from each word to the pages that contain it, so only pages sharing a word are scored).

**Weaknesses**, each seen on our handbook:

- **All words weigh the same:** "pix" counts like "order". Fix: weigh rare words more (TF-IDF or BM25, scores in which a word found in few documents counts more).
- **Exact words only:** "money back" misses "refund". Fix: better stemming or lemmatization (turning each word into its dictionary form: "went" into "go"), synonyms, or embeddings (search by meaning); best, **hybrid** search, which combines keyword search and search by meaning.
- **Long documents win** because they contain more words. Fix: length normalization (BM25 does it), and chunking.
- **Ties** decided by an arbitrary order: 3 of our 25 wins.
- **No permissions:** it returned a managers-only page. Fix: filter by the user's role before ranking.
- **No meaning of the question:** "not refundable" matches "refundable". Fix: rerank with a model.

Measured: right page first 25 of 30, in the top three 30 of 30; as the retriever of a RAG, 27 of 30 right answers.

<!-- nav:start -->
**Previous:** [027 · Review: the whole loop, small](../phase-02-first-model/027-review-the-whole-loop-small.md) · **Next:** [029 · Embeddings: meaning as numbers](029-embeddings-meaning-as-numbers.md) · [Phase 03: Ask the documents](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant answers from the handbook and shows where it found the answer.* (The whole RAG pipeline, in 4 iterations)
<!-- nav:end -->
