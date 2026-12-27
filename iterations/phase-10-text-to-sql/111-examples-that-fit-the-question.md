# 111 · Examples that fit the question

`AI` · `Build` · [Phase 10: Ask the data](README.md) · 30 minutes

**Goal:** show the model a few solved questions before each new one, and choose them well. Take the solved examples only from the examples half of the library, choose k of them for each question in four ways (always the same ones, at random, by shared words, by meaning), put them into the prompt with a fixed template, and measure on the exam which way of choosing helps, how many examples are worth their tokens, and whether the gain is general skill or the luck of having a close sibling in the pool.

**You will learn:** what a few-shot example is and what a solved SQL example teaches that a data dictionary cannot; what dynamic example selection is and the four ways of choosing we compare; how similarity search over questions works, with the cosine read out loud, and why we search the questions and not the SQL; what a prompt template is and where the examples go in it; the leave-one-out rule that keeps a development question from seeing its own answer; what k examples cost in tokens and seconds; what the exam said; what "a sibling in the pool" does to the score; and how to answer "How do you choose which few-shot examples to show the model?" in an interview.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **uv:** the tool that installs Python and the libraries the project needs; `uv run python ...` runs a Python file with them ('Setup and first LLM call').
- **SQL, query, PostgreSQL:** SQL is the language of databases; a **query** is a question to the database, such as `SELECT count(*) FROM orders`; PostgreSQL is the database that holds the shop's data ('Meet the data: load the shop into Postgres').
- **Prompt, system prompt, token:** the prompt is the text sent to the model; the **system prompt** holds the standing rules; a **token** is a small piece of text, about three quarters of an English word ('Tokens and generation', 'Messages, roles and the context window').
- **Few-shot:** a prompt that shows a few solved examples before the real task ('Prompting techniques').
- **Embedding, cosine:** an embedding is a list of numbers that stands for the meaning of a text; the cosine says how close two embeddings point, from -1 to 1 ('Embeddings: meaning as numbers', 'Search by meaning in NumPy').
- **The exam and the examples half:** the question library (87 questions with verified SQL from 'Questions in SQL') was split once into 44 exam questions and 43 solved examples; the exam compares the result of the generated query with the result of the verified one ('An exam made of your own queries').
- **The product's context:** the data dictionary in the prompt, all layers but the sample rows (`ctx-no-samples`): **4 of 44** on the exam ('The schema as context').

> **From Maya, head of data:** When a new analyst asks me how to count a funnel, I do not explain it from scratch: I open the query we wrote last time and say "do it like this, with your filter". The assistant now knows our words, but it still builds every funnel and every retention table as if nobody had ever built one. We have 43 solved questions sitting next to the exam. Give it the two or three that look most like each new question, and tell me whether it learned something or only copied.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | See which examples each way chooses, count their tokens, take the exam with them, compare | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you saw, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what this page builds on: the product's context ('The schema as context'), the exam and its split ('An exam made of your own queries') and the repair loop ('Text-to-SQL, version one'). Four come from further back, from the pages whose tools this page reuses: few-shot prompts ('Prompting techniques'), embeddings ('Embeddings: meaning as numbers'), search by meaning ('Search by meaning in NumPy') and the keyword search ('What RAG is, and the simplest one'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 111` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **query** is a question to the database written in SQL; a **model** here is a language model, a program that writes text; the **exam** is the 44 library questions it is scored on; a **layer** is one part of the description of the database in the prompt.

**1.** *(review: 'The schema as context')* Which layers of the schema description did the product keep as `DEFAULT_LAYERS`?

- A. All five layers, because more context can only help
- B. All but the sample rows (names, descriptions, value lists, business definitions): 4 of 44 on the exam, about half the tokens of the full description, and no real row of data in the prompt
- C. Only the names and types, as in version one
- D. Only the sample rows, because they show the form of the values

**Your answer:**

**2.** *(review: 'The schema as context')* A column description said that `payment_value` is "NOT the shop's revenue", yet the variant with descriptions still summed it in 9 of 11 revenue questions. What made the model use the item prices in 11 of 11?

- A. The sample rows of `order_items`
- B. The business definition of revenue: a rule for a word of the question, not a fact about one column
- C. Removing `payment_value` from the schema
- D. The value lists

**Your answer:**

**3.** *(review: 'The schema as context')* On the 43 development questions the full description scored 2, and 0 after four general rules were added. Why did the page keep the rules?

- A. A change of two questions on 43 is within luck (sign test p = 0.5), and each rule fixed a real mistake seen in the failures; on so few questions a development score moves by two from noise alone
- B. Because the exam said they helped
- C. Because 0 of 43 proved the rules were right
- D. Because rules cost no tokens

**Your answer:**

**4.** *(review: 'An exam made of your own queries')* The library was split into the exam and the examples **folder by folder** (a folder is one page of 'Questions in SQL', one pattern of SQL). What does that guarantee?

- A. That the exam questions are the easy ones
- B. That every exam question's verified SQL is also in the examples half
- C. That the split changes at every run, so nobody can tune on it
- D. That every pattern with at least two entries is in both halves, and the halves differ by at most one question; a random draw over all 87 could put a whole folder into one half

**Your answer:**

**5.** *(review: 'An exam made of your own queries')* Somebody edits the SQL of one library entry after the split was made. What does `halves()` do at the next run?

- A. It shuffles the library again with a new seed
- B. It drops the changed entry and goes on
- C. It uses the new SQL without a word
- D. It refuses to run and lists the problem, because the hash of that entry's SQL no longer matches the split file: the exam would no longer be the same exam

**Your answer:**

**6.** *(review: 'Prompting techniques')* How did the `few_shot` prompt of that page show its three solved refund cases to the chat model?

- A. As one list at the end of the customer's ticket
- B. In a file the model was told to open
- C. As earlier turns of the conversation: a `user` message with an example ticket, then an `assistant` message with the right answer, as if the model had already answered it; then the real ticket
- D. As a JSON schema that the server enforced

**Your answer:**

**7.** *(review: 'Search by meaning in NumPy')* On the thirty handbook questions, how did search by meaning compare with the keyword search?

- A. Meaning put the right page first for all 30
- B. Keywords won every question that had a rare word
- C. Both put the right page first for 25 of 30, but not the same 25: paraphrases ("pay a bit each month" for instalments) favored meaning, exact names ("Orbit Credit") favored keywords
- D. Meaning put the right page first for only 10

**Your answer:**

**8.** *(review: 'Embeddings: meaning as numbers')* How does Qwen3-Embedding-0.6B want a question and a passage embedded for search?

- A. The question with an instruction in front ("Instruct: Given a web search query, retrieve relevant passages that answer the query", then "Query:"), the passage without one: the model was trained that way
- B. Both with the instruction
- C. Neither: instructions confuse the model
- D. The passage with the instruction, the question without

**Your answer:**

**9.** *(review: 'What RAG is, and the simplest one')* Which weakness of the keyword search does "money back" against a page about "refunds" show?

- A. Stop words remove "money"
- B. It sees only exact words: "money back" does not match "refund"; the fixes are better word forms, synonyms, search by meaning, or both searches together (hybrid)
- C. It is too slow on long pages
- D. It counts rare words more than common ones

**Your answer:**

**10.** *(review: 'Text-to-SQL, version one')* What does the repair loop send to the model after a failed query, and why?

- A. "Wrong, try again", because the model knows what it did wrong
- B. Only the error code, to save tokens
- C. Its own reply and a message with the query and the error word for word, because at temperature 0 "wrong, try again" would bring back the same query
- D. The question to a second, larger model

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a solved example teaches, the pool and its rules, the template, four ways of choosing, the search over questions, the cost, what the exam said, and what a sibling in the pool does to the score. The code is [`src/orbit/text_to_sql/examples.py`](../../src/orbit/text_to_sql/examples.py); the reports are in [`evals/reports/`](../../evals/reports/); the scripts that print this page's tables are in [`labs/111-examples-that-fit-the-question/`](../../labs/111-examples-that-fit-the-question/). Every number was measured on our server with Qwen3-8B on one Tesla V100 graphics card at temperature 0 (the model always takes its most likely next token). Every new word is explained the first time it appears.

### 1. What the dictionary cannot teach

'The schema as context' gave the model the meaning of the shop's words: revenue is item prices, a person is `customer_unique_id`, a day is a day in São Paulo. With it, every revenue query used the right column, and the score went from 1 to **4 of 44**. The other 40 failures are mostly about building the query: a funnel counted step by step in order, a retention table with day 1, day 7 and day 30, sessions cut after 30 quiet minutes, a ranking that keeps ties. The dictionary says what a funnel **is**; it does not show how this shop's analysts **write** one.

That is what a solved example does. Think of a new analyst on their second day. They know the words now. Asked for "the funnel per device", the fastest way is not a definition: it is last month's funnel query, with one more `GROUP BY`. The query shows the shape at once: which table, which steps in which order, the unit (visitor-days), how conversions are divided, how the shop's clock is applied.

### 2. Few-shot examples for SQL, and where they may come from

A **few-shot example** is a solved task shown in the prompt before the real one ('Prompting techniques'; "shot" means example, and **zero-shot** means none). For text-to-SQL, one example is a pair: a question about the shop and its verified query. What a pair can teach that a rule cannot:

- **A pattern of SQL**: a window function with `PARTITION BY`, a date spine with `generate_series`, a `FILTER (WHERE ...)` per step of a funnel.
- **The shop's habits inside a query**: dates written `'2018-04-01'`, `AT TIME ZONE 'America/Sao_Paulo'` on `events` and never on `orders`, `DENSE_RANK` when ties share a place.
- **The form of the answer**: one ```sql block and nothing else, as the assistant's earlier "answers".

**Where the examples come from.** From the **examples half** of the library only: the 43 questions that 'An exam made of your own queries' kept out of the exam for exactly this page. In the code they are `ctx.examples`, and `pool_from()` turns them into the **pool**, the set of examples one may choose from. An exam query never enters the pool: then the exam would be passed by copying its own answer, and it would measure memory instead of skill. A test checks it on the real split: no exam name, no exam SQL and no exam question is in the pool.

**Leave-one-out.** The examples half is also our **development set** (dev set): the questions we may look at while we build ('The schema as context'). But when we ask a development question, its own verified query is in the pool, and a search for "the most similar example" would find it with a cosine of about 1. So the rule, in `select()`: **before choosing, remove every example whose question is the question being asked** (the same words, case and spaces ignored). **Leave-one-out** means asking each question with every other example and never with itself. On the exam the rule removes nothing (no exam question is in the pool); on the examples half it removes exactly one. A test asks every question of a small pool with every strategy and checks that its own answer never appears, and another checks the same through the exam's variants.

### 3. The prompt template: where the examples go

A **prompt template** is the fixed text of a prompt with slots for the parts that change: here the schema, the examples and the question. Ours has three parts, in this order:

1. The **system prompt** of 'The schema as context': the rules, the shop's today, the product's description of the database (3,074 tokens). Unchanged.
2. The **examples**, as earlier turns of the chat: for each chosen pair, a `user` message with the example's question and an `assistant` message with its query in a ```sql block, exactly as the model is asked to answer.
3. The real **question**, as the last `user` message.

```
system:    You write SQL queries ... Tables, with their columns: ... (the product's context)
user:      What was the conversion from page view to payment for every device and channel ...?
assistant: ```sql  ...  ```
user:      How many visitors reached each step of the funnel at least once in the four months ...?
assistant: ```sql
           SELECT count(DISTINCT visitor_id) AS page_view,
                  count(DISTINCT visitor_id) FILTER (WHERE event_type = 'add_to_cart') AS add_to_cart, ...
           ```
user:      How many visitor-days reached each step of the funnel (page view, basket, checkout, payment) ...?
assistant: ```sql
           WITH units AS (
               SELECT visitor_id, (event_time AT TIME ZONE 'America/Sao_Paulo')::date AS shop_day, ...
           ```
user:      For each device, how many visitor-days reached each step of the funnel in order, ...?
```

(The three examples chosen by meaning for the last question, the closest one last; the SQL is shortened here, the prompt has all of it.)

Three decisions:

- **Turns, not a list inside the system prompt.** This is how 'Prompting techniques' showed its refund cases. The examples look like the model's own past answers, in the exact form wanted. The other form, all examples as one section at the end of the system prompt (`examples_block()`), was measured on the development set (part 8).
- **The most similar example last**, right before the question. `select()` returns the best first, and `pairs()` turns the order around. 'The schema as context' quoted *Lost in the Middle*: models use what stands at the end of a long prompt best, and the closest example is the one we most want read.
- **The examples' SQL as verified**, comments included (6 of the 43 have comments that explain a step), not rewritten.

**What `ask()` needed.** One optional argument, `examples=`: a list of (question, SQL) pairs. `example_turns()` in `generate.py` writes them as turns, in the reply format of the request (a ```sql block, or the JSON object of the JSON format). Without it, or with an empty list, the messages are exactly those of the earlier pages, and their cached replies still answer (a test compares them). The repair loop is unchanged: a repair request carries the whole conversation, so the examples come back with every repair.

### 4. Dynamic example selection: four ways of choosing

**Dynamic example selection** means choosing the examples for each question, instead of writing the same ones into the prompt for every question. `select(question, pool, strategy, k)` has four strategies; k is how many examples go in:

| Strategy | How it chooses | Example: "For each device, how many visitor-days reached each step of the funnel in order ...?" |
|---|---|---|
| `fixed` | the same k for every question: the shortest query of each folder, folders in order | ranking, running totals, comparing rows in time: nothing about funnels |
| `random` | k drawn at random, by a generator started from the seed 111 and the question, so the same question always gets the same draw | anything |
| `words` | the k whose questions share the most search words with the new one (the word cutter of the keyword search) | `funnel_per_visitor_day` (7 words), `funnel_per_visitor_four_months` (5), `daily_active_users` (3) |
| `meaning` | the k whose questions are closest in meaning: the cosine of their embeddings | `funnel_per_visitor_day` (0.887), `funnel_per_visitor_four_months` (0.707), `conversion_device_channel_cube` (0.646) |

`fixed` and `random` are the two **baselines**: the measures of "examples, but not chosen for the question". `fixed` is what a static few-shot prompt does; `random` tells whether any example helps, chosen or not. One per folder for `fixed` is a deliberate choice: k different patterns, cheap in tokens.

**Shared words** reuse `words()` of the handbook's keyword search ('What RAG is, and the simplest one'): lower case, stop words (very common words such as "the", "how", "each") removed, a final "s" cut. The score is the number of different words both questions contain. Equal scores go to the shorter example question, then by name. Its weaknesses are those of the keyword search: only exact words match ("canceled" and "cancellation" do not), every word counts the same, and "many" is not a stop word, so every "How many ...?" question shares a word with every other. For "How many orders were canceled each month?", words chose `visitors_and_buyers`, `funnel_per_visitor_four_months` and `payments_per_month_by_device_pivot` (2 shared words each: "many" and "order" or "month"); meaning chose `cancellation_rate_per_day_without_banned_sellers` first. 'Keyword search from scratch: BM25' weighs rare words more.

### 5. Similarity search over questions

**Similarity search** finds the stored items closest to a new one by a score of likeness. Our items are the 43 example questions. Each is turned into an embedding (1,024 numbers, Qwen3-Embedding-0.6B), and so is the new question. The score is the **cosine** of the two vectors. Because our vectors have length 1, the cosine is their **dot product**: multiply the numbers in the same places and add everything up. Read it out loud: "the cosine of q and e equals the sum, over every position i, of q-i times e-i":

cos(q, e) = q₁e₁ + q₂e₂ + … + q₁₀₂₄e₁₀₂₄

A worked example with three numbers instead of 1,024: q = (0.6, 0.8, 0) and e = (0.8, 0.6, 0) give 0.6 × 0.8 + 0.8 × 0.6 + 0 × 0 = 0.48 + 0.48 = **0.96**: nearly the same direction. Our real scores: the funnel question and `funnel_per_visitor_day` 0.887; the median best cosine over the exam was 0.658. `QuestionIndex.search()` puts the pool's vectors into the `VectorIndex` of 'Search by meaning in NumPy' (one dot product per example) and returns the k highest. The vectors are kept in a cache file, `data/text_to_sql/question-vectors.npz`, through `cached_embed()` of the embeddings module, so a repeated exam loads no embedding model at all.

**Questions, not SQL.** Why compare the new question with the example **questions**, when what we want to reuse is their SQL? Because the new question has no SQL yet: that is what the model is about to write. Comparing a question with a query means comparing English with code, two different kinds of text; an embedding model trained on questions and passages is less sure what "close" means across them. We measured it before using it, without the language model, with [`embedding_forms.py`](../../labs/111-examples-that-fit-the-question/embedding_forms.py): for each question of the examples half (leave-one-out), how often does the closest example come from the same **folder** (the same page of 'Questions in SQL', so the same pattern)? That is a stand-in for "a useful example", cheap to count:

| Search form | Same folder, best example | Same folder, best 3 |
|---|---|---|
| new question (with the instruction) → example questions (without) | 0.698 | 0.550 |
| new question → example questions, both with the instruction | 0.721 | 0.519 |
| new question → example questions, neither with the instruction | 0.721 | 0.550 |
| new question → the examples' **SQL** | 0.628 | 0.481 |
| new question → example question and SQL together | 0.721 | 0.566 |
| shared words (the `words` strategy) | 0.674 | 0.395 |
| chance (a random example) | 0.099 | 0.099 |

The SQL alone was the worst form of the five. The three question-to-question forms are within one or two questions of each other on 43 (one question is 0.023), so we kept the form the model card recommends ('Embeddings: meaning as numbers': the instruction on the question only). Question and SQL together tied on the development set and lost on the exam half (0.591 against 0.750 for the best example), so it stayed out. Research systems that do want to compare queries first let a model write a **draft** query and then compare the drafts with the examples' SQL: DAIL-SQL (Dawei Gao and others, 2023, in Read more) ranks examples by question similarity and keeps those whose SQL is similar enough to the draft.

### 6. What the choices look like on the exam

[`examples.py neighbors`](../../src/orbit/text_to_sql/examples.py) chooses for every exam question with every strategy and counts the share of chosen examples from the question's own folder (k = 3, pool of 43):

| Strategy | Exam: same folder, k = 1 | k = 3 | k = 5 | Examples half (leave-one-out), k = 3 |
|---|---|---|---|---|
| `fixed` | 0.091 | 0.098 | 0.118 | 0.101 |
| `random` | 0.273 | 0.182 | 0.136 | 0.155 |
| `words` | 0.523 | 0.417 | 0.332 | 0.395 |
| `meaning` | **0.750** | **0.598** | 0.468 | 0.550 |

Read it as: for three exam questions in four, the closest example by meaning is a sibling. (A **sibling** is an example from the same folder.) The share falls as k grows, because a folder has only four or five examples in the pool: the fifth example must come from somewhere else. Three exam questions with their examples:

- "For each device, how many visitor-days reached each step of the funnel in order, and what were the conversions?" → three funnel examples (0.887, 0.707, 0.646): all siblings, and the first is the same funnel without the devices.
- "For every customer state, on which day of 1 January to 31 July 2018 was the seven-day moving average of orders highest ...?" Its folder ('Review: the SQL round', 048) has one entry, and it is this exam question: it has **no sibling** in the pool. Meaning chose `library_moving_average` (0.636) and `daily_orders_including_days_without` (0.572): the two ingredients of the answer, from two other folders.
- "Of the contacts who named interests, how many named at least one category they really bought?" The lowest best cosine of the exam (**0.385**): `contacts_per_mail_provider`, then two seller rankings. Nothing in the pool resembles it, and the search returns its three best anyway: similarity search always returns k results, close or not.

### 7. The cost: tokens and seconds

Every example is read at every question and again at every repair. `examples.py budget` counts them with the tokenizer of Qwen3-8B:

```
pool of 43: question + SQL tokens per example, median 188, smallest 57, largest 483
k=1 fixed    tokens added per request: median 78
k=1 meaning  tokens added per request: median 210
k=3 fixed    tokens added per request: median 381
k=3 meaning  tokens added per request: median 619
k=5 fixed    tokens added per request: median 589
k=5 meaning  tokens added per request: median 1048
```

`fixed` is cheaper because it takes the shortest query of each folder. With three examples chosen by meaning, the request grows by about 619 tokens on a system prompt of 3,074: **about a fifth more**. Read the formula of 'The schema as context' again: **cost = tokens per question × questions × price per token**. Worked example, with a made-up price of 1 dollar per million input tokens and 10,000 questions a month: 619 × 10,000 × 0.000001 = about **6 dollars a month** for three examples, against about 31 dollars for the 3,074-token system prompt itself. Examples are cheap next to the schema; a wrong example is still a waste. The time is the reading (prefill) and, more, the writing: a model that copies a long example writes a long query. Part 8 gives the measured seconds.

### 8. What the exam said

**How it was done, in two halves**, as in 'The schema as context':

1. **Development on the examples half**, with leave-one-out (`run --half examples`; reports `sql-exam-dev-*`). The product without examples scored 1 of 43; with three examples chosen by meaning, **4 of 43** (3 better, 0 worse, sign test p = 0.25); with the same three examples as a section of the system prompt, also 4 of 43, but slower (1,205 s for the run against 1,000 s). The two forms tied, so the product keeps the turns of 'Prompting techniques'. The code was not tuned further on these runs: they checked that leave-one-out works and that examples are worth an exam run.
2. **The exam, once per variant**, every variant on top of the product's context (`ctx-no-samples`), one run each, at temperature 0.

The scores, printed by [`shots_table.py`](../../labs/111-examples-that-fit-the-question/shots_table.py) `table` from the reports:

| Variant | Examples | Strict | Lenient | Ran | Prompt tokens per call | Model s per question (median) | Against no examples: better / worse, sign test |
|---|---|---|---|---|---|---|---|
| `ctx-no-samples` | none (the product of 'The schema as context') | **4/44** | 4/44 | 29/44 | 3,506 | 14.8 | - |
| `shots-fixed-3` | the same 3 for every question | 5/44 | 6/44 | 30/44 | 3,906 | 17.7 | 2 / 1, p = 1.000 |
| `shots-random-3` | 3 at random | 4/44 | 5/44 | 31/44 | 4,046 | 18.0 | 2 / 2, p = 1.000 |
| `shots-words-3` | 3 by shared words | 8/44 | 10/44 | 33/44 | 4,029 | 17.3 | 6 / 2, p = 0.289 |
| `shots-embed-1` | 1 by meaning | 4/44 | 4/44 | 32/44 | 3,640 | 18.9 | 2 / 2, p = 1.000 |
| `shots-embed-3` | 3 by meaning | **10/44** | 11/44 | 31/44 | 4,129 | 18.0 | **7 / 1, p = 0.070** |
| `shots-embed-5` | 5 by meaning | 7/44 | 9/44 | 27/44 | 4,575 | 22.4 | 5 / 2, p = 0.453 |
| `shots-embed-3-no-siblings` | 3 by meaning, none from the question's own folder | 3/44 | 5/44 | 25/44 | 4,165 | 16.0 | 0 / 1, p = 1.000 |

("Prompt tokens per call" are counted by the model server: system prompt, examples, question and repair turns. "Model s" is the median time per question in the model, all tries together.)

Reading it:

- **Chosen examples helped; examples as such did not.** Three examples that do not look at the question scored like no examples: fixed 5, random 4. The same number of examples chosen by meaning scored **10 of 44**, the best score of the phase so far. Seven questions got better and one worse; the sign test (part 9 of 'The schema as context' reads it out loud) gives p = 2 × (C(8, 0) + C(8, 1)) / 2⁸ = 2 × 9 / 256 = **0.070**. That is close to, but not under, the usual line of 0.05: a gain this one-sided would come from luck about one time in fourteen. Against random examples it is the same 7 to 1 (p = 0.070), against fixed ones 6 to 1 (p = 0.125).
- **Meaning beat shared words**, 10 against 8 (3 better, 1 worse, p = 0.625: not a proven difference). Words chose a sibling as the best example for 23 questions, meaning for 33.
- **Three was the best k.** One example scored like none (4 of 44), and three beat one by 6 questions to 0 (p = 0.031). Five lost three of the questions that three had won (0 better, 3 worse), fewer of its queries ran (27), and it was the slowest (22.4 s per question, 4,575 tokens per call). The same lesson as the layers of 'The schema as context': more context is not better context.
- **The repair loop started to work.** Without examples, 3 questions were repaired and none of them came out right; with three examples by meaning, 8 were repaired and 3 of them passed. The examples stay in the conversation at every repair, so the second try has a pattern to fall back on.
- **The cost**: 623 more prompt tokens per call (3,506 to 4,129; the budget of part 7 said about 619), and about 3 seconds more model time per question (14.8 to 18.0), mostly because more questions needed three tries. The replies got shorter (273 to 226 tokens written per call): the model copies a compact pattern instead of inventing a long one.
- **Exact match** (the same SQL text as the verified query, after sqlglot) went from 0 to 2 of 44: the model wrote the verified query of `top3_sellers_by_revenue_per_city` letter for letter. Part 9 says how.

### 9. A sibling in the pool: skill or copying?

The split of 'An exam made of your own queries' was made **folder by folder**, so that every pattern is in both halves. That was right for an exam of version one. For this page it has a side effect: **43 of the 44 exam questions have siblings in the pool**, the same page of 'Questions in SQL' solved for a slightly different question. Only the one question of 'Review: the SQL round' (048) has none. Where did the 10 passes come from? [`shots_table.py siblings shots-embed-3`](../../labs/111-examples-that-fit-the-question/shots_table.py):

```
best example is a sibling      10 of 33 passed
best example is not a sibling  0 of 11 passed
```

Every pass had a sibling as its closest example. Two of them show what "using a sibling" means:

- **Adapting a near twin.** "Who are the three sellers with the highest revenue in each city? Sellers with the same revenue share a place." Its sibling in the pool is "Who are the three sellers with the most orders in each city? ...", whose query ranks `count(DISTINCT i.order_id)` with `rank() OVER (PARTITION BY seller_state, seller_city ...)`. The model replaced the count with `sum(i.price)` (the shop's revenue) and the name `orders` with `revenue`, and wrote the verified query exactly. That is a real skill, the one Maya's analysts use, but a small one.
- **Copying too faithfully.** "For each device, how many visitor-days reached each step of the funnel **in order** ...?" Its sibling (cosine 0.887) counts every step reached on a day, in any order. The model copied it, added `device`, and kept the example's rule instead of the question's: every count came out a little too high (27,355 baskets on desktop instead of 27,330), and the question failed. An example is a strong suggestion; the model followed it past the point where the question differed.

**The experiment without siblings.** `shots-embed-3-no-siblings` chooses three examples by meaning as before, but first removes the examples of the question's own folder (`exclude_folder`; the variant looks up only the folder of the asked question, never its SQL). The result: **3 of 44**, one fewer than no examples at all, and the fewest queries that ran (25). Against the same strategy with siblings, 7 better and 0 worse, p = 2 × 1 / 2⁷ = **0.016**: the one difference on this page that the sign test calls real. Without a sibling, the examples from other folders added nothing that the dictionary had not already given.

**What that means for the score.** On this exam, "10 of 44" measures how well the model adapts a solved question of the same pattern: the case of a question that resembles something the team has already answered. For a question of a new kind, the honest estimate is the no-siblings run: no better than no examples. A real assistant sees both kinds: many questions repeat the patterns of the past ("the funnel, but per channel"), some are new. That is also why a pool should grow: a question answered and checked today is tomorrow's sibling.

**A question with no close example.** Similarity search always returns k results, however far. For "Of the contacts who named interests, how many named at least one category they really bought?" the best cosine was 0.385, and the three examples were about mail providers and seller rankings; it failed with and without them. Over the exam, the questions whose best cosine was at or above the median (0.658) passed 7 of 22, those below it 3 of 22. Ways to handle it: a **threshold** (show an example only if its cosine passes, say, 0.6; measure the threshold on the dev set), a fallback to the plain product prompt or to general examples, and telling the person that this is a new kind of question, whose answer deserves a second look ('Numbers you can trust: tables and charts' builds that kind of warning).

### 10. How to choose few-shot examples, in one paragraph

This is the bank question of the page. Keep a **pool** of solved, verified examples that is separate from the test (ours: the examples half; a test proves no exam question is in it). For each new question, choose **by similarity**: embed the questions and take the k examples whose questions are closest to the new one (the new question has no SQL yet, and question against SQL was the worst search form we measured); word overlap is a cheaper second best. Put them into a fixed **template**, as earlier chat turns in the exact form of the answer, the closest one last, before the question. Choose k by measuring: on our exam one example did nothing, three gave the best score (10 of 44 against 4, p = 0.070), five lost questions and took longer; each example costs about 200 tokens at every question and every repair. Develop on a dev set with **leave-one-out**, so no question sees its own answer, and compare with two baselines, the same examples for every question and random ones (ours: 5 and 4 of 44): if they help as much, the choice is not what helps. Finally check **what** the examples help with: on our split every pass had a sibling of the same pattern in the pool, and without siblings the gain vanished (3 of 44). So retrieved examples are an excellent way to reuse solved patterns, and no substitute for skill on new ones; handle far questions with a similarity threshold, and grow the pool with every checked answer.

### Key terms

| Term | Meaning |
|---|---|
| **Few-shot example** | A solved task shown in the prompt before the real one; for text-to-SQL a question with its verified query |
| **Zero-shot** | A prompt with instructions and no solved examples |
| **Pool** | The examples one may choose from; here the 43 questions of the examples half, never an exam question |
| **Dynamic example selection** | Choosing the examples for each question, instead of showing the same ones every time |
| **Static few-shot** | The same examples in every prompt (our `fixed` strategy) |
| **Similarity search** | Finding the stored items closest to a new one by a score of likeness, such as the cosine of embeddings |
| **Word overlap** | A score of likeness that counts the search words two texts share |
| **Prompt template** | The fixed text of a prompt with slots for the parts that change: schema, examples, question |
| **Leave-one-out** | Asking each question with every other example and never with itself, so a development question cannot see its own answer |
| **Sibling** | An example from the same folder as the question: the same page of 'Questions in SQL', the same pattern of SQL |
| **Leakage** | When the answers of the test get into what the system sees or learns from, so the score measures memory |
| **k** | How many examples go into the prompt |

### Common mistakes

- Taking examples from the test questions. The exam then measures copying. Keep the pool apart, and test that no exam question is in it.
- Developing on the examples half without leave-one-out. A search by meaning finds the question itself, with a cosine near 1, and the development score means nothing.
- Searching the examples' SQL with the new question. The new question has no SQL yet; English against code was the worst of our five search forms.
- Showing the same examples for every question and calling it few-shot done. On our exam, fixed examples came from the question's own pattern one time in ten; by meaning, six in ten.
- Believing similarity search returns "close" examples. It always returns the k best, however far: our lowest best cosine was 0.385, and those three examples were about e-mail providers and seller rankings.
- Adding examples without counting them. Three chosen examples add about 619 tokens to every request and come back at every repair; five add about 1,048.
- Reading a gain on a split balanced by pattern as general skill. Almost every exam question has a sibling in the pool; measure without the siblings too.
- Choosing k, the form or the strategy on the exam. Develop on the examples half, run the exam once per variant, and say how many runs a number comes from.

### Read more

- Jiachang Liu and others, [*What Makes Good In-Context Examples for GPT-3?*](https://arxiv.org/abs/2101.06804) (2021): retrieve examples "semantically-similar to a test sample" instead of random ones; large gains on table-to-text and question answering.
- Ohad Rubin, Jonathan Herzig and Jonathan Berant, [*Learning To Retrieve Prompts for In-Context Learning*](https://arxiv.org/abs/2112.08633) (NAACL 2022): instead of a ready embedding model, train a retriever on which examples actually made a language model produce the right output.
- Dawei Gao and others, [*Text-to-SQL Empowered by Large Language Models: A Benchmark Evaluation*](https://arxiv.org/abs/2308.15363) (2023): compares ways of selecting and organizing text-to-SQL examples; its DAIL-SQL masks the domain-specific words in the questions, ranks examples by question similarity, keeps those whose SQL resembles a draft query, and shows only question and SQL (86.6% execution accuracy on the Spider leaderboard).
- Yao Lu and others, [*Fantastically Ordered Prompts and Where to Find Them*](https://arxiv.org/abs/2104.08786) (2022): the order of the examples alone can move a model's score a lot ('Prompting techniques').
- The model card of [Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B): the instruction for queries, used here for the new question.

## Practice

You look at the examples each strategy chooses, count what they cost, take the exam with them, compare with the product without examples, and run the tests. The code is [`src/orbit/text_to_sql/examples.py`](../../src/orbit/text_to_sql/examples.py), a Python module; its top explains its steps and words. You need the database running (`docker compose -f infra/docker-compose.yml up -d`), the reader account `orbit_reader` from 'A safe SQL tool' with its password in `.env`, and the made-up tables `events` and `customer_contacts` (step 1 of that page).

### 1. See which examples each way chooses (3 min)

The strategy "meaning" needs the embedding model Qwen3-Embedding-0.6B (about 1.5 GB) the first time it meets a question; `CUDA_VISIBLE_DEVICES=0` lets the program see only graphics card 0. Ask for one exam question with two strategies:

```bash
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.text_to_sql.examples show "For each device, how many visitor-days reached each step of the funnel in order, and what were the conversions?"
uv run python -m orbit.text_to_sql.examples show --strategy words "How many orders were canceled each month?"
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.text_to_sql.examples show "How many orders were canceled each month?"
```

Each line is a score (the cosine for meaning, the shared words for words), the folder and the name of an example, with its question below (`--sql` prints the queries too). Ours, the first command:

```
 0.887  043  funnel_per_visitor_day
 0.707  043  funnel_per_visitor_four_months
 0.646  043  conversion_device_channel_cube
```

For the canceled orders, words chose three questions that share "many" with it; meaning put the cancellation rate first (0.651). Then the whole exam at once, with the share of siblings (examples from the question's own folder) for each strategy:

```bash
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.text_to_sql.examples neighbors
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.text_to_sql.examples neighbors --half examples --verbose | head -20
```

Ours: fixed 0.098, random 0.182, words 0.417, meaning 0.598 at k = 3, and the questions with the lowest best cosine, `share_of_contacts_who_bought_an_interest` (0.385) first. The second command asks the examples half, each question leaving itself out; the line `assert` in `cmd_neighbors` would stop the command if a question ever got its own answer.

### 2. Count what the examples cost (1 min)

```bash
uv run python -m orbit.text_to_sql.examples budget
```

It counts with the tokenizer of Qwen3-8B (only its tokenizer file, no graphics card). Ours: an example is 188 tokens in the median; three chosen by meaning add 619 tokens to a request, three fixed ones 381, five by meaning 1,048.

### 3. Take the exam with examples (3 min to start and read; each fresh run takes about 20 minutes)

Start the model server on GPU 0 in a second terminal (it loads Qwen3-8B, about 17 GB, onto the graphics card; wait for "Application startup complete."):

```bash
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
```

(Our measured runs used another card of the same server, with the same model.) The variants of this page are registered in the exam ([`sql_exam.py`](../../src/orbit/evals/sql_exam.py), section 5):

```bash
uv run python -m orbit.evals.sql_exam variants | grep shots
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.evals.sql_exam run --name shots-embed-3 --variant shots-embed-3
```

The exam command needs `CUDA_VISIBLE_DEVICES` too, because the strategy "meaning" may load the embedding model (only for questions whose vectors are not in the cache yet). Ours took 1,170 s with 79 model calls, and scored 10 of 44. Our reports are in `evals/reports/` already (`sql-exam-shots-*.md`); yours replace them, and the reply cache answers any request it has seen. The other variants run the same way: `shots-fixed-3`, `shots-random-3`, `shots-words-3`, `shots-embed-1`, `shots-embed-5`, `shots-embed-3-no-siblings` (about 19 to 24 minutes each on our card). To develop without looking at the exam, ask the examples half: `run --name dev-shots-embed-3 --variant shots-embed-3 --half examples` (every question leaves itself out). Then print the table of theory part 8 from the reports:

```bash
uv run python labs/111-examples-that-fit-the-question/shots_table.py table
```

### 4. Compare, and read a question that flipped (2 min)

```bash
uv run python -m orbit.evals.sql_exam compare ctx-no-samples shots-embed-3
uv run python -m orbit.evals.sql_exam show top3_sellers_by_revenue_per_city --report shots-embed-3
uv run python -m orbit.evals.sql_exam show funnel_by_device --report shots-embed-3
```

Ours, the first command shortened:

```
score                 A            B
strict          4/44        10/44
lenient         4/44        11/44
exact           0/44         2/44
ran            29/44        31/44

strict: better in B 7, worse in B 1, sign test p = 0.070
  better: average_revenue_per_weekday library_running_total page_views_paid_within_10_minutes peak_concurrent_sessions sellers_with_top3_order_counts_per_city share_of_people_who_ordered_again top3_sellers_by_revenue_per_city
  worse:  newsletter_subscribers_per_device
```

Seven better, one worse, p = 0.070: the best score of the phase, close to but not under the usual line of 0.05 (theory part 8). The one loss grouped the contacts by the newsletter's value as well as by device (6 rows instead of 3), a slip unrelated to the examples. In the second command, compare the generated SQL with the verified SQL: they are the same query, written on one line (sqlglot writes back the checked tree). Then run `uv run python -m orbit.text_to_sql.examples show --sql "Who are the three sellers with the highest revenue in each city? Sellers with the same revenue share a place."` and read the sibling it was adapted from. In the third command, find what the generated funnel does not check: the order of the steps.

Then see whether the passes had a sibling:

```bash
uv run python labs/111-examples-that-fit-the-question/shots_table.py siblings shots-embed-3
```

Ours, the last lines:

```
best example is a sibling      10 of 33 passed
best example is not a sibling  0 of 11 passed
best cosine >= median 0.658: 7 of 22 passed; below it: 3 of 22
```

Every pass had a sibling as its closest example. Run the same command for `shots-embed-3-no-siblings` (3 of 44) and read theory part 9.

### 5. The tests (1 min)

```bash
uv run pytest -q tests/test_text_to_sql_examples.py
```

[`tests/test_text_to_sql_examples.py`](../../tests/test_text_to_sql_examples.py) needs no graphics card, no model and no database: a fake embedder counts a few words to make its vectors, and a fake client plays the model server. The tests check the pool, leave-one-out for every strategy and through the exam's variants, each strategy's choice, the cache of the vectors, the order of the examples, `ask()` without examples (exactly the earlier prompt) and with them, the block form, and, on the real split, that the pool holds no exam question. Ours: `23 passed`.

### What you built

- **Examples that fit the question**, [`src/orbit/text_to_sql/examples.py`](../../src/orbit/text_to_sql/examples.py): `pool_from()` (the examples half only), `leave_one_out()`, four strategies in `select()` (`fixed`, `random`, `words`, `meaning`, and `exclude_folder` for the no-siblings experiment), `QuestionIndex` (question embeddings with a cache file, searched with the `VectorIndex` of 'Search by meaning in NumPy'), `pairs()` (the closest example last) and `examples_block()`, and the commands `show`, `neighbors`, `budget`.
- Two small changes to earlier code: `ask()` of 'Text-to-SQL, version one' takes an optional `examples=` (written as chat turns by `example_turns()`); the exam has eight `shots-*` variants on top of the product's context, an optional `index` in its `Context`, and `run --half examples` now keeps the examples half as the pool, with leave-one-out.
- Measured on the exam (one run per variant, temperature 0, on top of the product's context, 4 of 44): fixed 3 examples 5; random 3 examples 4; 3 by shared words 8; by meaning 1 example 4, **3 examples 10** (7 better, 1 worse, p = 0.070), 5 examples 7; 3 by meaning without siblings 3 (7 worse than with siblings, p = 0.016). Three examples cost about 620 tokens and 3 seconds per question.
- Two scripts in [`labs/111-examples-that-fit-the-question/`](../../labs/111-examples-that-fit-the-question/): `embedding_forms.py` (questions against SQL, with its results in `embedding_forms.txt`) and `shots_table.py` (the exam table and the sibling counts).
- 23 tests in [`tests/test_text_to_sql_examples.py`](../../tests/test_text_to_sql_examples.py).
- What comes next: 'Where the SQL goes wrong' sorts the failures that are left by kind, and fixes the largest group.

## Quiz after

All 10 questions are about what you did and saw. A few words used below: a **few-shot example** is a solved question with its verified query, shown in the prompt; the **pool** is the set of examples one may choose from; a **sibling** is an example from the same folder (the same page of 'Questions in SQL') as the question; the **exam** is the 44 library questions scored by comparing results. Answer all 10 first, then check them in [Answers: quiz after](#answers-quiz-after).

**1.** Where may the solved examples of this page come from?

- A. From any library entry, exam included, as long as the question itself is left out
- B. From the exam's failures, once they are fixed by hand
- C. From examples the model writes for itself before each question
- D. Only from the examples half of the library (`ctx.examples`); no exam question, query or name ever enters the pool, and a test checks it on the real split

**Your answer:**

**2.** What is the leave-one-out rule of `select()`, and when does it matter?

- A. It leaves out the worst example of the k chosen
- B. It leaves out one folder at random, to make the exam harder
- C. Before choosing, it removes every example whose question is the question being asked; on the exam it removes nothing, but when the examples half is asked as the development set, it stops a question from being shown its own verified answer
- D. It leaves out the examples with comments in their SQL

**Your answer:**

**3.** Why does the strategy "meaning" compare the new question with the example **questions**, and not with the examples' SQL?

- A. The new question has no SQL yet, and comparing English with code was the worst of the five search forms on the development set (the right folder for the best example 0.628 of the time, against 0.698 for question to question)
- B. Because embeddings cannot be made of SQL
- C. Because the SQL of the examples is secret
- D. Because the questions are shorter, so the search is faster

**Your answer:**

**4.** Two embeddings of length 1 are q = (0.6, 0.8, 0) and e = (0.8, 0.6, 0). What is their cosine?

- A. 0.48
- B. 0.96
- C. 1.00
- D. 1.40

**Your answer:**

**5.** What did the exam say about three examples chosen by meaning, against the product without examples?

- A. 10 of 44 against 4: 7 questions better and 1 worse, sign test p = 0.070; the best score of the phase so far, close to but not under the usual line of 0.05
- B. 44 of 44: the examples hold every answer
- C. 4 of 44, no change
- D. 10 of 44, and the sign test proves it at p = 0.001

**Your answer:**

**6.** Three fixed examples scored 5 of 44 and three random ones 4 of 44 (no examples: 4). What does that show?

- A. That examples always hurt a text-to-SQL model
- B. That the fixed examples were too long
- C. That the model ignores examples
- D. That having examples is not what helps: the same number of examples, chosen without looking at the question, scored like none; the gain came from choosing examples that fit the question

**Your answer:**

**7.** Every one of the 10 passes had a sibling as its closest example, and without siblings the same strategy scored 3 of 44. What does that mean for the score?

- A. That the exam is broken and must be split again
- B. That on this split (balanced by folder, so 43 of 44 exam questions have siblings in the pool) the score measures how well the model adapts a solved question of the same pattern; for a question of a new kind the honest estimate is the no-siblings run, no better than no examples
- C. That siblings are exam queries and must be removed from the pool
- D. That similarity search does not work

**Your answer:**

**8.** In `funnel_by_device`, the model received the sibling `funnel_per_visitor_day` (cosine 0.887), copied it, added `device`, and still failed. Why?

- A. The exam question asks for the steps **in order** (each step after the step before), and the example counts every step reached on the day in any order; the model kept the example's rule instead of the question's, and every count came out a little too high
- B. The model wrote MySQL
- C. The example was from another folder
- D. The query was cut at the row limit

**Your answer:**

**9.** Why does the template put the most similar example **last**, right before the question?

- A. Because the server reads the messages backwards
- B. Because the least similar example is the most important one
- C. Because the order of examples never matters
- D. Because models use what stands at the end of a long prompt best ('Lost in the Middle'), and the closest example is the one we most want read; `select()` returns the best first and `pairs()` turns the order around

**Your answer:**

**10.** One, three and five examples chosen by meaning scored 4, 10 and 7 of 44. What is the lesson about k?

- A. Always show as many examples as fit into the window
- B. One example is enough, more only cost tokens
- C. Choose k by measuring: one example scored like none, three was the best, five lost three of three's passes, fewer of its queries ran (27 of 44) and it was the slowest (22.4 s per question, 4,575 prompt tokens per call)
- D. k does not matter, only the strategy does

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Few-shot example:** a solved task (here a question with its verified SQL) shown in the prompt before the real one.
- **Embedding, cosine:** a list of numbers that stands for a text's meaning, and the score of how close two of them point (1 = the same direction).
- **Pool:** the solved examples one may choose from, kept apart from the test questions.

**1. How do you choose which few-shot examples to show the model?**

*Think of the pool and where it comes from, the baselines (fixed, random), similarity search over questions, k and the token cost, the order, leave-one-out, and how you check on an exam that the choice helps.*

**2. Why search the example questions and not the example SQL?**

*Think of what you have at the moment of the search, English against code, what you measured, and the draft-query trick.*

**3. How do you make sure few-shot examples do not leak the test into the prompt?**

*Think of a pool separate from the exam, a test that proves it, leave-one-out on the development set, and a split by pattern.*

**4. Your text-to-SQL scores better with retrieved examples. Is it skill, or copying?**

*Think of siblings in the pool, an experiment without them, questions with no close example, and what a real user's question looks like.*

**5. What does a few-shot example cost, and how many do you show?**

*Think of tokens per example, the repair turns, the reading time and the writing time, the price per token, and a measured curve for k.*

**6. What do you do for a question that has no close example?**

*Think of the cosine of the best example, a threshold, falling back to no examples or to general ones, and growing the pool from real questions.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the question below. Ask it yourself. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 100 | Dynamic few-shot selection: how do you choose which examples to show the model? | [Interview question 1](#answers-interview-questions), [Theory, parts 4, 5, 9 and 10](#4-dynamic-example-selection-four-ways-of-choosing) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 111 | [Examples that fit the question](phase-10-text-to-sql/111-examples-that-fit-the-question.md) | Build | 7/10 | 9/10 | 2027-04-06 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column):

```
| N | 111 · Examples that fit the question | Text-to-SQL with solved examples from the examples half (43) as chat turns, chosen per question, on top of the product's context (ctx-no-samples); Qwen3-8B, fence, 3 tries, temperature 0; the 44 exam questions, 1 run per variant; developed on the examples half with leave-one-out | 3 examples by meaning (Qwen3-Embedding-0.6B, question to question): strict 10/44 vs 4/44 without examples (7 better, 1 worse, sign test p = 0.070), 31/44 ran (29), 4,129 prompt tokens per call (3,506), 18.0 s per question (14.8) | fixed 3: 5/44; random 3: 4/44; shared words 3: 8/44; by meaning k=1: 4/44, k=5: 7/44 (27 ran, 22.4 s); by meaning without siblings: 3/44 (7 worse than with siblings, p = 0.016); every pass had a same-folder example first; dev 1/43 to 4/43 | uv run python -m orbit.evals.sql_exam run --name shots-embed-3 --variant shots-embed-3 (and the other shots-* variants); uv run python labs/111-examples-that-fit-the-question/shots_table.py table |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git add -A
git commit -m "Iteration 111: Examples that fit the question"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'The schema as context', theory part 8: the full description (5,980 tokens of system prompt) scored 3 of 44; without the sample rows it scored 4 of 44 with 3,074 tokens, and no real row of data goes into the prompt. This page builds on exactly that context: every variant here is `ctx-no-samples` plus examples.
*Why not the others:* A: the full description did not beat it, and its queries ran less often. C: version one scored 1 of 44. D: the sample rows cost 2,905 tokens and helped nothing.

**2. B.** Taught in 'The schema as context', theory part 8: a column description reads as a fact about one column, while a definition is a rule for a word of the question ("revenue is the sum of order_items.price ..."). With definitions, 11 of 11 revenue queries used the item prices. Solved examples, this page's tool, show such rules at work inside whole queries.
*Why not the others:* A: sample rows show the form of values, not which column means revenue. C: the column stays; it is a real column with a real meaning. D: value lists stop invented values, not wrong columns.

**3. A.** Taught in 'The schema as context', theory part 8: two flips is a sign test of p = 0.5, a coin toss; the rules came from real mistakes and fix them for any question. The lesson this page uses: a development set of 43 questions cannot tell small differences apart, so it is for finding mistakes and checking that code works, not for crowning a winner.
*Why not the others:* B: the exam was run after the rules were fixed, never to choose them. C: a lower score proves nothing either way. D: every rule costs tokens at every question.

**4. D.** Taught in 'An exam made of your own queries', theory part 2: the split shuffles each folder with one seeded generator and gives half of it to each side. So the exam has ranking questions, funnel questions, session questions..., and so does the pool of examples. This page shows what that means: almost every exam question has a sibling in the pool (folder 048 has one entry, which went to the exam).
*Why not the others:* A: the shuffle does not look at difficulty. B: an exam query is never in the examples half; that is the point of the split. C: the split is made once and never changes.

**5. D.** Taught in 'An exam made of your own queries', theory part 2: the split file keeps a hash (fingerprint) of each entry's question and SQL, and `halves()` compares them at every run; a changed entry stops the exam with a message. This page reads its pool through `halves()` too, so a changed library cannot slip a different example into the pool either.
*Why not the others:* A: a new shuffle would be a new exam, and no old score would compare with it. B and C: both would change the exam without anyone noticing.

**6. C.** Taught in 'Prompting techniques', theory part 3: in a chat model the usual way to show examples is as earlier turns, so the model sees its own "past answers" in exactly the form wanted. This page writes solved SQL examples the same way: the example's question as a `user` message, its query in a ```sql block as the `assistant` message.
*Why not the others:* A: inside the ticket the examples would mix with the customer's text. B: the model reads only what is in the request. D: a JSON schema fixes the form of the answer, not examples.

**7. C.** Taught in 'Search by meaning in NumPy', theory part 7: 25 of 30 each, with different wins. This page sees the same pattern on questions: by meaning, the best example came from the question's own folder for 75% of the exam questions, by shared words for 52%.
*Why not the others:* A and D: it was 25 of 30. B: keywords won where one exact word mattered, not on every question with a rare word.

**8. A.** Taught in 'Embeddings: meaning as numbers', theory part 8: search is lopsided (a short question against longer texts), and the model was trained to read questions with the instruction. This page embeds the new question with the instruction and the pool's questions without it, and measured that this form finds examples of the same pattern at least as well as the others.
*Why not the others:* B, C and D: all differ from the model card; the page measured two of them here (the instruction on both sides, and on neither), and they were not better.

**9. B.** Taught in 'What RAG is, and the simplest one', theory part 4: the keyword search compares exact words after a crude stemming. This page reuses its word cutter to choose examples by shared words, and sees the same weakness: "canceled" does not match "cancellation", and the word "many" of every "How many ...?" question counts as a match.
*Why not the others:* A: "money" is not a stop word. C: it is fast. D: it counts every word the same; that is another weakness.

**10. C.** Taught in 'Text-to-SQL, version one', theory part 6: feedback works when it is specific; the model server is stateless, so the repair request carries the whole conversation, the failed reply and the error. On this page the examples are part of that conversation too, so they come back with every repair, and cost their tokens again.
*Why not the others:* A: at temperature 0 the model would read nearly the same text and write the same query. B: the error message, with PostgreSQL's hint, is what the model can act on. D: there is one model.

### Answers: quiz after

**1. D.** The pool is `pool_from(ctx.examples)`: the 43 entries of the examples half, which 'An exam made of your own queries' kept out of the exam for this page. An exam query in the pool would let the exam be passed by copying its own answer; the test `test_the_real_pool_holds_no_exam_question` compares names, SQL and questions on the real split.
*Why not the others:* A: an exam entry, even with its own question left out, is still an exam answer. B: fixing exam failures by hand and showing them is the same leak. C: examples the model writes for itself are not verified, and the exam measures what it already knows.

**2. C.** `leave_one_out()` runs first in `select()`, for every strategy. On the exam nothing matches (the pool has no exam question). On the examples half, the development set, the asked question is in the pool, and a search by meaning would find it with a cosine near 1; leave-one-out removes it, and two tests check it, directly and through the exam's variants.
*Why not the others:* A: the k chosen are all shown. B: leaving out a folder is the separate no-siblings experiment, and it is not random. D: comments stay; 6 of the 43 queries have them.

**3. A.** At the moment of the search the new question has only words; its SQL is what the model is about to write. Measured with `embedding_forms.py` on the examples half (leave-one-out): question to SQL found the question's own folder for the best example 0.628 of the time, question to question 0.698 to 0.721, chance 0.099. Systems that want SQL similarity write a draft query first (DAIL-SQL).
*Why not the others:* B: SQL can be embedded; it was embedded for the measurement. C: the examples' SQL goes into the prompt anyway. D: speed was not the reason; the search takes milliseconds either way.

**4. B.** cos(q, e) = 0.6 × 0.8 + 0.8 × 0.6 + 0 × 0 = 0.48 + 0.48 = 0.96. For vectors of length 1 the cosine is the dot product: multiply the numbers in the same places and add. 0.96 means nearly the same direction; our real best example for the device funnel had 0.887.
*Why not the others:* A: 0.48 is only one of the two products. C: 1.00 would need the same direction. D: a cosine is never above 1.

**5. A.** `compare ctx-no-samples shots-embed-3`: strict 4 to 10 of 44, 7 better, 1 worse. The sign test gives p = 2 × (1 + 8) / 256 = 0.070: one chance in about fourteen that a gain this one-sided comes from luck. It is the best score of the phase so far, and it is honest to say it is not proven at the usual 0.05 line.
*Why not the others:* B: 10 of 44. C: that was one example (`shots-embed-1`), not three. D: p is 0.070.

**6. D.** Fixed and random examples are the baselines: examples, but not chosen for the question. They scored 5 and 4 against 4 with none, while three examples chosen by meaning scored 10. If the baselines had done as well, the choice would not matter; they did not, so the choice is what helps.
*Why not the others:* A: examples chosen by meaning helped. B: the fixed examples are the shortest of each folder (381 tokens for three). C: the model clearly used chosen examples, sometimes too faithfully.

**7. B.** The split was balanced by folder, so 43 of 44 exam questions have siblings in the pool. `shots_table.py siblings` showed every pass had a sibling first; without siblings, 3 of 44 (7 worse than with them, p = 0.016, the one difference on the page that the sign test calls real). So the score measures adapting a solved pattern: valuable for questions that repeat the past, and not general skill.
*Why not the others:* A: the exam is fine; this page reads what it measures. C: siblings are examples-half entries, allowed in the pool; they are not exam queries. D: the search found same-folder examples for 75% of the questions; that is why the score rose.

**8. A.** The example `funnel_per_visitor_day` counts a step whenever it happened on the day; the exam question counts a step only after the step before it. The model kept the example's `max(CASE ...)` flags and added `device`: 27,355 baskets on desktop instead of 27,330. An example is a strong suggestion, and the model followed it past the point where the question differed.
*Why not the others:* B: the query was PostgreSQL and ran. C: it was a sibling, from the funnel folder. D: the answer has three rows.

**9. D.** 'The schema as context' quoted *Lost in the Middle*: what stands at the end of a long prompt is used best. The closest example is the most useful, so it stands right before the question. `pairs()` reverses the best-first list of `select()`; a test checks that the best example is last.
*Why not the others:* A: the server reads the messages in order. B: the least similar is the least useful. C: 'Prompting techniques' measured that the order of examples changes answers.

**10. C.** k is a setting to measure, like a layer of the context. One example scored 4 of 44 (like none), three 10, five 7, with fewer queries that ran (27) and the most time (22.4 s per question, 4,575 prompt tokens per call). Three beat one by 6 questions to 0 (p = 0.031).
*Why not the others:* A: five already lost questions. B: one example scored like none. D: k = 1 and k = 3 used the same strategy and scored 4 and 10.

### Answers: interview questions

#### 1. How do you choose which few-shot examples to show the model?

I keep a pool of solved, verified examples that is separate from the test set, and I choose for each question. The default is similarity search over the **questions**: embed the pool's questions once (cached), embed the new question, take the k examples with the highest cosine. Word overlap is a cheaper second best; a trained retriever (Rubin and others) is the step up. The new question has no SQL yet, so I do not search the SQL; if I want SQL similarity, I let the model write a draft first and compare drafts (DAIL-SQL). The examples go into a fixed template as earlier chat turns, in exactly the answer format, the closest last.

Then I measure, because each example costs tokens at every question and every repair. On our text-to-SQL exam of 44 questions, with the same data dictionary in every prompt: no examples 4, three fixed examples 5, three random 4, three by shared words 8, three by meaning 10 (7 better, 1 worse, p = 0.070), one by meaning 4, five by meaning 7 and slower. The baselines matter: they showed that having examples was not what helped, choosing them was. I develop on a dev set with leave-one-out so no question sees its own answer, and I check what the examples help with: on our split every pass had an example of the same pattern, and without those the gain disappeared. So I add a similarity threshold for far questions and grow the pool with every answer we check.

#### 2. Why search the example questions and not the example SQL?

Because at search time I have only the question: its SQL is what the model is about to write. Comparing an English question with code is comparing two kinds of text, and an embedding model trained on questions and passages is less sure what "close" means across them. We measured it: on our development set, the best example came from the question's own folder 0.628 of the time when searching the SQL, 0.698 to 0.721 when searching the questions, against 0.099 by chance; question and SQL together tied on the dev set and lost on the exam half. If SQL similarity matters (two questions with different words but the same query shape), the known trick is two steps: let the model write a draft query, then keep examples whose SQL resembles the draft, as DAIL-SQL does; it costs a second model call.

#### 3. How do you make sure few-shot examples do not leak the test into the prompt?

By construction and by test. The pool is a separate half of the data, split once with a fixed seed and hashes of every entry, so it cannot drift; a unit test checks on the real split that no test name, SQL or question is in the pool. The development set needs one more rule: when it is also the pool, each question is asked with every example except itself (leave-one-out), enforced inside the selection function for every strategy, with a test that runs every question through every strategy. And I look at what the split itself does: ours was balanced by pattern, so most test questions have a close relative in the pool. That is not leakage (the relative's answer is a different query), but it changes what the score means, so I measured it separately.

#### 4. Your text-to-SQL scores better with retrieved examples. Is it skill, or copying?

Measure it. First, baselines: fixed and random examples scored like no examples (5 and 4 of 44 against 4), so the gain came from relevance. Then where the passes came from: all 10 passes with examples by meaning had a sibling (an example of the same pattern) as the closest example, and none of the 11 questions without one passed. Then the decisive run: the same strategy with the siblings removed scored 3 of 44, worse than no examples, 7 to 0 against with siblings (p = 0.016). Reading the SQL shows both faces: the model turned "three sellers with the most orders per city" into "three sellers with the highest revenue per city" exactly right, and it also copied a funnel example so faithfully that it ignored "in order" in the new question. So: it is adaptation of solved patterns, valuable when users repeat the past, and not a gain on new kinds of questions. A real evaluation should include questions with no relative in the pool.

#### 5. What does a few-shot example cost, and how many do you show?

Each example is a question and a query, about 188 tokens in the median on our pool (57 to 483), read at every question and again at every repair, because the server is stateless and each repair resends the conversation. Three examples chosen by meaning added about 620 prompt tokens per call to a 3,506-token prompt, and about 3 seconds of model time per question (more three-try questions); the replies got shorter. With a paid model the formula is tokens × questions × price: 619 × 10,000 questions × 1 dollar per million tokens is about 6 dollars a month, small next to the schema. How many: measured, not guessed. On our exam one example did nothing, three was best, five lost questions, ran fewer queries and was the slowest. Choose k on a dev set and confirm once on the exam.

#### 6. What do you do for a question that has no close example?

First, notice it: similarity search always returns k results, so I look at the best score. Our lowest best cosine was 0.385, and its three "similar" examples were about mail providers and seller rankings; questions with a best cosine above the median passed 7 of 22, below it 3 of 22. Then decide by measurement: a threshold below which no example is shown (or general examples are), chosen on the dev set; a fallback to the plain prompt with the data dictionary, which carries the definitions any question needs; and a signal to the person that this is a new kind of question, worth a second look. Long term, grow the pool: when an analyst checks and corrects an answer, that question and query become a verified example, and the next similar question has a sibling.

<!-- nav:start -->
**Previous:** [110 · The schema as context](110-the-schema-as-context.md) · **Next:** [112 · Where the SQL goes wrong](112-where-the-sql-goes-wrong.md) · [Phase 10: Ask the data](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Orbit has a console, with three tabs to click.* (The Orbit console, in 10 iterations)
<!-- nav:end -->
