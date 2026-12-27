# 106 · Documents or database?

`AI` · `Lab` · [Phase 10: Ask the data](README.md) · 30 minutes

**Goal:** find out, with measurements, what happens when the assistant is asked for a number that lives in a table. Turn two real tables of the shop into pages of text, put them into the assistant's knowledge base next to the handbook, and ask 23 questions that need one value, a total, a count, a largest value or an average. Compare every answer with the right number that SQL gives, and find out why the wrong ones are wrong. Then build a small router that reads a question and decides where its answer lives: in the documents, in the database, in both, or in neither.

**You will learn:** what structured, unstructured and tabular data are; what a lookup and an aggregation are; how many rows of a table reach the model through search (coverage), and why a model that sees every row still adds badly; why RAG is the wrong tool for numbers that live in a database, and what to use instead; what to do with spreadsheets that people want to "put into the RAG"; what an intent and a router are; how a keyword rule and a model with structured output compare as routers, read from a confusion matrix; which questions need both sources; and how to answer "A user asks for a number that lives in a database. Why is RAG the wrong tool?" in an interview.

**Words you need first:**

- **RAG** (retrieval-augmented generation): find the text that holds the answer first, then let the model write the answer from it ('What RAG is, and the simplest one').
- **Chunk:** one piece of a page, cut at its headings, at most 256 tokens long ('Chunking'). A **token** is a small piece of text, a word, part of a word or one digit, that a model reads as one unit.
- **The pipeline and its setting `10/1000`:** for every question, the retriever finds the 10 chunks closest in meaning, and the context budget keeps the best of them that fit into 1,000 tokens; then the model (Qwen3-8B) writes the answer ('The whole RAG pipeline').
- **The grounded prompt:** the product's prompt since 'Grounded answers and citations': answer only from the chunks, put a label after each sentence, and write "I do not know." when the chunks do not hold the answer.
- **Aggregate function:** a SQL function that turns many rows into one value, such as `sum()`, `count()`, `max()` and `avg()`, usually with `GROUP BY` ('SELECT and the order of execution').
- **Structured output:** asking the model to fill in a form whose shape (a JSON schema) the server enforces while it writes ('Structured output').

> **From Sam, finance:** Someone put our monthly revenue report into the assistant's handbook folder, and now people ask the assistant for totals. I asked it for our revenue in 2017 and got an answer that sounded sure of itself. Before anyone quotes the assistant in a meeting about money, tell me how often its numbers are wrong and why, and which questions it should not answer from documents at all.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Turn tables into pages, ask for totals, compare with SQL, route questions | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught: chunks and the context budget, the grounded prompt, embeddings, structured output, aggregates in SQL, the two piles of RAG failures, a message the handbook cannot answer, row and column stores, and comparing two versions fairly. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 106` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **chunk** is one piece of a handbook page; a **token** is a small piece of text that a model reads as one unit; an **embedding** is a list of numbers that stands for the meaning of a text.

**1.** *(review: 'Chunking')* The product searches every chunk together with its **heading path** in front (for example "Returns and refunds > Change-of-mind returns > What a return costs"). Why?

- A. So that the chunk takes fewer tokens in the prompt
- B. Because the embedding model cannot read text without a heading
- C. So that the model can copy the heading into its answer
- D. So that a short chunk such as "It costs R$ 19.90" still carries the words that say what it is about, and the search can find it

**Your answer:**

**2.** *(review: 'The whole RAG pipeline')* The context budget walks down the found chunks, best first. One chunk does not fit into the tokens that are left. What does `fit_budget()` do?

- A. It stops and keeps the chunks it has
- B. It cuts the chunk in half so that the first half fits
- C. It skips that chunk and goes on, because a smaller chunk further down may still fit
- D. It raises the budget for this question

**Your answer:**

**3.** *(review: 'Grounded answers and citations')* What does the grounded prompt tell the model to write when the chunks do not hold the answer?

- A. Exactly "I do not know."
- B. Its best guess, with a warning
- C. The label of the closest chunk
- D. A question back to the customer

**Your answer:**

**4.** *(review: 'Embeddings: meaning as numbers')* What did that page find about numbers inside sentences?

- A. Embeddings separate 30 and 90 better than any two words
- B. Every number gets its own direction in the vector
- C. Embeddings ignore sentences that hold numbers
- D. Numbers are nearly invisible: the 30-day rule and the same sentence with 90 days had a cosine of 0.987, closer than "refund" and "money back"

**Your answer:**

**5.** *(review: 'Structured output')* A request to our server sets `response_format` to a JSON schema. What does the server do while the model writes?

- A. It lets the model write only tokens that keep the answer valid for the schema (constrained decoding)
- B. It checks the answer after it is finished and sends an error if it is wrong
- C. It translates the model's text into JSON afterwards
- D. It sends the schema to the model and hopes it follows it

**Your answer:**

**6.** *(review: 'SELECT and the order of execution')* What is the difference between WHERE and HAVING?

- A. WHERE works on text columns, HAVING on numbers
- B. WHERE keeps or drops rows before they are grouped; HAVING keeps or drops whole groups after the aggregate functions are computed
- C. HAVING is an older spelling of WHERE
- D. WHERE runs after ORDER BY, HAVING before it

**Your answer:**

**7.** *(review: 'Why RAG fails')* By the rule of that lab, when is a wrong answer a **retrieval failure**?

- A. When the model's answer has no citation
- B. When the answer is longer than three sentences
- C. When the retriever took more than a second
- D. When a piece of the evidence the answer needs was missing from the prompt

**Your answer:**

**8.** *(review: 'Look at the answers first')* "Where is my order?" fit neither pile of 'Why RAG fails' and went into the group "not a handbook question". Why could no search of the handbook fix it?

- A. Because the question was in Portuguese
- B. Because its answer is the customer's own order, which lives in the shop's data, not in the handbook
- C. Because the handbook page about orders was for managers only
- D. Because the budget cut the right chunk

**Your answer:**

**9.** *(review: 'Row store or column store?')* A monthly report needs the total of one column over millions of rows. Which kind of store reads far fewer bytes for it, and why?

- A. A row store, because it keeps whole rows together
- B. A key-value store, because it finds one key fast
- C. A column store, because it reads only the columns the question names, and those are compressed
- D. Both read the same, because the total needs every row

**Your answer:**

**10.** *(review: 'Is the difference real?')* Two versions of the assistant answer the same 50 questions. Why compare them case by case (paired), instead of comparing two separate ranges?

- A. Because separate ranges cannot be computed for pass or fail
- B. Both versions answered the same questions, so the luck of which questions are in the exam is shared; only the cases that flip tell the versions apart
- C. Because pairing makes every difference real
- D. Because the gate only reads paired results

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Two kinds of data and two kinds of questions; the experiment, in which tables become documents; what came out and why; the right tool for numbers; spreadsheets in a knowledge base; intent and a router; questions that need both sources; and the interview answer. Every new word is explained the first time it appears. Every number comes from [`labs/106-documents-or-database/`](../../labs/106-documents-or-database/), run on our server with Qwen3-8B and Qwen3-Embedding-0.6B on one Tesla V100 graphics card, at temperature 0 (the model always takes its most likely next token).

### 1. Two kinds of data

Orbit keeps what it knows in two very different shapes.

**Unstructured data** is data without a fixed shape: text written for people, such as a page of the handbook, an email or a chat. The facts are inside the sentences: "Since 1 March 2026, a change-of-mind return costs R$ 19.90." To find a fact you read, or you search for text with a similar meaning. The handbook is about 9,000 words in 19 pages.

**Structured data** is data in a fixed shape that a program can rely on: every record has the same fields, each value sits in its own place and has a type (a number, a date, a short text). **Tabular data** is the most common kind of structured data: a table, with one row per thing and one column per property. The shop's table `order_items` has 112,650 rows, one per item sold, and the price of each item is always in the column `price`.

An everyday picture: a cookbook and a bank statement. The cookbook is written for reading; you find "how long to bake bread" by looking for the right page. The bank statement is a table; "how much did I spend in March?" is answered by adding up one column over the rows of March, and nobody would find that total by searching the statement for a page that "sounds like" the question.

Between the two sits **semi-structured data**: records with named fields whose shape may vary, such as JSON (the text format of `{"name": value}` records). A support ticket with fields for the order number and a free-text complaint is semi-structured.

The two shapes live in two places in Orbit: text goes into the knowledge base, which the assistant searches by meaning (RAG, phase 03); tables live in PostgreSQL, which answers questions written in SQL (phases 01 and 04).

### 2. Two kinds of questions: a lookup and an aggregation

A **lookup** asks for one value from one place: "What was the revenue from the state SP in March 2018?" One row of a table holds the answer: R$ 385,708.78.

An **aggregation** combines many rows into one number: a **total** (`sum`), a **count** (`count`), a **largest or smallest value** (`max`, `min`, or "which month had the most?"), an **average** (`avg`). In SQL it is an aggregate function, usually with `GROUP BY` (make one group per month, per state, ...). "What was the shop's total revenue in 2017?" needs every row of 2017.

The average is the aggregation that hides most work, so read its formula:

- average = (sum of the values) ÷ (number of values)

Read it as "add all the values, then divide by how many there are". Worked with the lab's question A12, the average monthly revenue of the state SP in 2017: the twelve monthly revenues of SP add up to R$ 2,212,487.00, and 2,212,487.00 ÷ 12 = **R$ 184,373.92**. Every one of the twelve rows is needed: the lab's plain prompt saw only three of them and answered R$ 168,996.53, 8% too low.

The number of rows a question needs is the thing to watch. In the lab: a lookup needs **1** row; the total of March 2018 needs **27** (one per state); the total of 2017 needs **318**; "which month had the highest revenue?" needs all **533** rows of the table.

### 3. The experiment: tables dropped into the knowledge base

Sam's story is common: a team exports a report as a spreadsheet, someone puts it into the folder the assistant reads, and people start asking for numbers. The lab copies that. Its command `build` reads two tables of the shop (in a read-only transaction: it can change nothing) and writes them as Markdown pages:

| Page | What one row is | Rows | Tokens | Chunks |
|---|---|---|---|---|
| Revenue by state and month | one customer state in one month, January 2017 to August 2018: orders and revenue | 533 | 14,818 | 74 |
| Orders by product category | one product category: orders, items sold, revenue, average review | 74 | 2,619 | 12 |

Revenue means the sum of item prices, as in 'Window functions: running totals'. The revenue page has one section per month ("## March 2018"), so each chunk's heading path names its month; that is the kindest layout for a search. A few rows of it:

```
## March 2018

| month | state | orders | revenue (R$) |
|---|---|---|---|
| 2018-03 | AC | 2 | 97.80 |
| 2018-03 | AL | 30 | 6,996.10 |
...
| 2018-03 | SP | 3,024 | 385,708.78 |
```

The lab indexes the two pages **together with the 19 handbook pages**, with the product's own code (`build_index` of 'The whole RAG pipeline': sections, a cap of 256 tokens, the same embedding model), into its own index file under `data/`: 194 chunks. The product's handbook index is not touched.

Then it asks **23 questions**, written with the SQL that answers each one from the raw tables ([`questions.json`](../../labs/106-documents-or-database/questions.json)): 5 lookups, 5 totals, 4 counts, 5 "which one is largest or smallest", 4 averages. Each question is asked in three ways:

| Mode | What the model gets |
|---|---|
| **rag** | the product: the 10 closest chunks within 1,000 tokens, the grounded prompt |
| **plain** | the same search, with the first prompt of 'The whole RAG pipeline', which lets the model answer as best it can |
| **whole** | no search at all: the **whole** right page in the prompt, every row the question needs (the best case for documents) |

And a fourth way, the answer key: **SQL** on the database. Before anything else, the command `sql` checks that the pages hold exactly the database's numbers: for all 23 questions the answer computed from the page's rows equals the SQL answer. So any wrong answer later is the assistant's, not the page's.

**How an answer is scored.** The lab reads the numbers in each answer **generously**: any number in it may be the result, and the one closest to the right answer is taken. A total or an average may be 0.5% off (rounding); a count must be exact. A "which" question is right when the answer names the right month, state or category. An answer is **no answer** when it declines ("I do not know.") or gives no number or name. A number that is exactly the value of one row of the table does not count as a total, since it is that row. After reading every answer, 7 of the 69 different answers needed a person's verdict instead of the automatic one (for example "only the state of BA placed more than 200 orders", a count of 1 written in words); those verdicts are in [`readings.json`](../../labs/106-documents-or-database/readings.json), written by the course author, an AI, so read them and change any you disagree with.

Every question was asked **three times** in each mode (3 × 3 × 23 = 207 answers). At temperature 0 the three runs gave the same answers word for word, so one run's counts are the counts of all three.

### 4. What came out

| Mode | Right (of 23) | Lookups | Totals | Counts | Largest | Averages | Wrong | No answer | Prompt tokens | Seconds |
|---|---|---|---|---|---|---|---|---|---|---|
| rag (the product) | **5** | 5/5 | 0/5 | 0/4 | 0/5 | 0/4 | 8 | 10 | 1,111 | 2.44 |
| plain | **5** | 5/5 | 0/5 | 0/4 | 0/5 | 0/4 | 16 | 2 | 1,017 | 2.09 |
| whole page | **6** | 5/5 | 0/5 | 0/4 | 1/5 | 0/4 | 17 | 0 | 14,916 | 6.82 |
| SQL | **23** | 5/5 | 5/5 | 4/4 | 5/5 | 4/4 | 0 | 0 | none | 0.041 |

(The token and time columns are medians per question; the SQL time is the median over the questions of five runs of each query, 41 ms.)

Read the table row by row:

- **Every lookup was right, in every mode.** "Revenue of SP in March 2018" found the chunk of March 2018 with the row of SP, and the model copied the number. For one value in one row, documents work.
- **Every aggregation was missed by the product: 0 of 18.** The grounded prompt gave no answer 10 times (6 times "I do not know.", 4 times a list of rows with no result), which is honest, and still gave 8 wrong answers. One example: "How much revenue did SP bring from January to August 2018?" got "R$ 772,018.00", the sum of two of the three months it saw; the right answer is R$ 2,975,612.23, **74% off**.
- **The prompt that lets the model try was worse:** 16 wrong answers, written as confidently as the right ones. "The total revenue of all product categories together is R$ 3,247,542.55": the right total is R$ 13,591,643.70, 76% off.
- **Even the whole page, every row in front of the model, got 1 of 18 aggregations.** Its wrong numbers were a median **43% off**. This is the most important line of the table, because no better search can fix it.
- **The answers that were wrong were wrong by a lot.** Of the wrong answers that gave a number, the median was 77% off for the product, 74% for the plain prompt and 43% for the whole page. Only two were within 2%: the whole page's sum of four furniture rows (1% off) and an average that landed close by luck (part 5). These are not rounding errors.

### 5. Why: three reasons, each measured

**Reason 1: the prompt holds only a few rows.** The lab knows which rows of the table reached the prompt for every answer, so it can measure **coverage**:

- coverage = (rows the question needs that were in the prompt) ÷ (rows the question needs)

Read it as "what share of the rows the answer needs did the model see". Worked with the total of 2017 (question A5): it needs 318 rows; the seven chunks that reached the prompt held 21 of them; 21 ÷ 318 = **7%**. The median coverage of the aggregation questions was **33%** for the product. The budget sets the ceiling: a chunk of the revenue page holds about 9 rows in about 240 tokens, so 1,000 tokens carry about 4 chunks, about 36 rows of 533. A total over 318 rows cannot be right from 36 of them, however well the model adds. "Which category brought the most revenue?" got watches_gifts: the best of the 25 categories that were in the prompt. The real winner, health_beauty, was in a chunk that the search did not bring.

**Reason 2: a language model does not add; it writes likely text.** A language model writes the next token by what is likely, one token after another; it has no calculator inside, and a long sum is many tokens of exact work with no room for one slip. With the whole page in the prompt (coverage 100%), the lab's verdicts on its 17 wrong answers were **16 "added badly"** and 1 "copied one row":

- "furniture items": it listed the four right rows and wrote **109 + 8,334 + 503 + 38 = 8,884**. Those four numbers add up to **8,984**. Four numbers, all in front of it, and the sum is off by 100.
- "average price of an item in housewares": it wrote "R$ 632,248.66 ÷ 6,964 items = R$ 112.33". Both numbers are right; the division gives **R$ 90.79**.
- "total revenue in March 2018": it answered R$ 385,708.78, the revenue of **one** state, SP, as the total of all 27.
- "total revenue in 2017", 318 rows, about 14,920 tokens of prompt: R$ 2,274,444.55 instead of R$ 6,155,806.98.

Bigger models slip less often, but a slip of one digit in a total is not acceptable for a number that a person quotes to the board, and the work grows with every row.

**Reason 3: rows look alike, and search barely sees numbers.** A table is hundreds of nearly identical lines: "| 2018-03 | SP | 3,024 | 385,708.78 |" and "| 2018-02 | SP | 2,687 | 312,318.98 |" differ only in digits, and 'Embeddings: meaning as numbers' measured that one changed number barely moves an embedding (0.987 for the 30-day and the 90-day rule). So a search for "total revenue in 2017" brings chunks of some months of 2017, and nothing in its scores says that the other months are missing. Columns get lost too: the header row of the categories table is only in the **first** of its 11 table chunks. For "average price of one item in housewares" the product saw the row "| housewares | 5,884 | 6,964 | 632,248.66 | 4.14 |" without the column names, and answered **R$ 4.14**, the average review score ("read the wrong column").

The lab gives each wrong answer the first reason that fits. For the product (rag): "rows were missing" 4 (the answer fits the rows it saw), "rows missing and added badly" 3, "read the wrong column" 1. For the plain prompt the same two biggest reasons, 6 each. For the whole page, "added badly" 16 of 17.

**A number close to the right one can still be wrong.** For "the average revenue per product category" the plain prompt answered R$ 184,496.54, within 0.5% of the right R$ 183,670.86, and a check that looks for "a number close enough" passes it. Its own words say "there are 15 categories" (there are 74) and "the total revenue is R$ 2,767,448.05" (it is R$ 13,591,643.70): the facts and the method are wrong, and the result landed near the truth by luck. The reading marks it wrong. In the same way, for "the average monthly revenue of SP in 2017" the product listed four months and gave no average, and one of the listed months (R$ 184,714.55) is within 0.2% of the right average; that is why the lab never counts a number that is exactly one row's value as a total or an average.

### 6. The right tool for numbers: let the database compute

SQL got all 23 right in a median of 41 ms, because the database does the aggregation itself, over **all** the rows, with exact arithmetic. That is its job: `sum(i.price)` over 318 groups of rows is not a reading task. Asking the RAG assistant for the same total costs more (14,916 tokens and 6.8 s with the whole page) and is wrong.

So the work is split the other way round:

- **The model translates the question into SQL**, and the **database computes** the answer. This is called **text-to-SQL**, and it is the subject of this phase: first a fence ('A safe SQL tool': an account that can only read, a check of every query, a time limit, a row limit), then the model writing queries ('Text-to-SQL, version one'), then an exam built from your own verified queries.
- **Code, never the model, does the arithmetic** on what the database returns, and the answer shows the query and the table it came from, so a person can check it ('Numbers you can trust: tables and charts').
- **Documents stay for what is written in sentences:** rules, prices, deadlines, definitions.

A phone-book picture: to find one number you look up one name (a lookup, fine by searching); to know how many people in the book live on Main Street you need the whole book counted, and nobody does that by reading a few pages that "sound like Main Street".

### 7. Spreadsheets in the knowledge base

People will keep asking to "put this spreadsheet into the assistant". What to do, from what the lab measured:

1. **Load it into a database table,** not into the index: PostgreSQL, or DuckDB (a database that runs inside a program and reads CSV and Parquet files directly, from 'pandas, Polars and DuckDB'). Then totals, counts and averages are SQL, exact, over every row.
2. **Describe the table for the model** (what each column means, a few example rows), so that a text-to-SQL step can use it; 'The schema as context' does that for the shop's tables.
3. **If a table must stay in the knowledge base,** use it only for lookups, and repeat the column names in every chunk (our categories table lost them in 10 of its 11 chunks), or write each row as a sentence ("In March 2018 customers in SP placed 3,024 orders worth R$ 385,708.78").
4. **Small tables that are part of a text are fine:** the handbook's table of delivery times per region has a handful of rows and is read, not added up.
5. **Text inside a table** (a product description, a review's comment) can be indexed for search by meaning, with the row's id kept as metadata, so that a found text leads back to its row.

### 8. Intent and a router

Once the assistant has two tools, documents and the database, each question must go to the right one. The **intent** of a question is what the person wants, here: where its answer lives. A **router** is the part that reads a question, decides its intent, and sends it to the right tool, like the sorting desk of a post office that sends each letter to the right town.

The lab uses four intents:

| Intent | Meaning | Example |
|---|---|---|
| **documents** | the answer is a rule or a fact written in the handbook | "How many days do I have to report a broken blender?" |
| **database** | the answer is computed from the tables | "How many orders were canceled in August 2018?" |
| **both** | the answer needs a rule from the handbook **and** numbers from the tables | "How many orders in 2018 arrived late enough to earn a discount code under our rules?" |
| **neither** | not about Orbit's rules or data | "What is the capital of Brazil?" |

The labeled questions, in [`router_questions.json`](../../labs/106-documents-or-database/router_questions.json), are 48: 14 handbook questions from `evals/handbook_questions.json` (two of them without an answer in the handbook, which still belong to the documents), 12 data questions from the question library of phase 04 and 6 written for this lab, 8 that need both, 8 that need neither. The labels were written before any router ran.

**Two routers.**

- **A keyword rule:** two lists of words, written before the run and not tuned afterwards. Words that sound like numbers ("how many", "total", "average", "revenue", "orders", "in 2018", ...) and words that sound like rules ("rule", "refund", "fee", "can I", "warranty", ...). Both lists hit: both; only the first: database; only the second: documents; none: neither.
- **The model choosing the intent:** Qwen3-8B fills in a small form with `ask_structured()` of 'Structured output': first `reason` (one sentence: what the answer needs), then `intent`, one of the four words. The server enforces the form (constrained decoding), so the answer is always one of the four. The system message describes the two sources in four lines.

A **confusion matrix** shows a router's mistakes at a glance: one row per true label, one column per chosen label, and each cell counts the questions. The diagonal (true = chosen) holds the right choices; everything else is a mistake, and its row and column say which kind. **Accuracy** is the share of right choices:

- accuracy = (right choices) ÷ (all questions)

Worked with the model router: 42 right choices of 48 questions, 42 ÷ 48 = **0.875**. What came out (the keyword rule once, since it always gives the same answer; the model three times at temperature 0, the same choices in all three runs):

| | Keyword rule | Model with a form (Qwen3-8B) |
|---|---|---|
| Right | **32 of 48** (0.67) | **42 of 48** (0.875) |
| documents / database / both / neither | 6/14, 16/18, 3/8, 7/8 | 13/14, 14/18, 7/8, 8/8 |
| Time per question (median) | 0.2 ms | 1.82 s |

The keyword rule's confusion matrix (rows: the true label; columns: what it chose):

| true \ chosen | documents | database | both | neither |
|---|---|---|---|---|
| documents | **6** | 2 | 3 | 3 |
| database | 0 | **16** | 0 | 2 |
| both | 0 | 5 | **3** | 0 |
| neither | 0 | 1 | 0 | **7** |

The model's:

| true \ chosen | documents | database | both | neither |
|---|---|---|---|---|
| documents | **13** | 0 | 1 | 0 |
| database | 0 | **14** | 4 | 0 |
| both | 0 | 1 | **7** | 0 |
| neither | 0 | 0 | 0 | **8** |

**The keyword rule's 16 mistakes** come from words, not meaning:

- Handbook questions that sound like counts: "My blender arrived broken. How many days do I have to report it?" (both), "How many times does the courier try to deliver a parcel?" (database), "How many wrong passwords in a row lock an Orbit account?" (both). "How many" is a rule here, not a count.
- Words it does not know: "Refunds above which amount are checked by a team lead?" (neither: the list has "refund", and "Refunds" with an s is another word to a rule that matches whole words), "What does Orbit give me?", "Does Orbit offer a discount for students?".
- Data questions without number words: "Do more people pay by boleto or by credit card?" and "Is delivery to Amazonas slower than to Paraná in practice?" (neither).
- Five of the eight "both" questions went to the database only: "...under our late-delivery rules" (again the plural), "...above the value that gets free delivery there".
- "How many days does February 2028 have?" went to the database.

Adding words fixes one mistake and makes another: "how many" belongs to rules and to counts.

**The model's 6 mistakes** are of another kind. Four data questions from the library went to "both", because they define their own terms ("a banned seller is a seller with at least 3 canceled orders...", "the funnel", "categories without an English name"), and the model's reason says it expected those definitions in the handbook. "How much does it cost to send back an item?" went to "both" ("the fee from the handbook and the average return cost from the database"). And "How many customers counted as active in July 2018, by the definition our reports use?" went to the database only, though the definition of an active customer is in the handbook.

**Is the model really better?** Both routers saw the same 48 questions, so compare them pair by pair, as in 'Is the difference real?': the model was right where the rule was wrong on 16 questions, the rule right where the model was wrong on 6. The sign test asks how often 22 coin tosses split at least that unevenly: **p = 0.052**. Probably better, but 48 questions are not enough to show it at the usual 5% level; more labeled questions would settle it. Two more things decide: what a mistake costs (most of the model's mistakes sent a data question to "both", which still queries the database; the rule sent rule questions to the database, where they cannot be answered), and what a choice costs (1.82 s and one model call per question, against 0.2 ms).

### 9. Questions that need both, and questions that need neither

"Did we keep our usual delivery time to the Northeast in 2018?" needs two things in an order: the promise, from the handbook (the page `shipping-regions.md` gives the usual delivery time for the Northeast), and then the real delivery times of 2018, from the tables, compared with that promise. The rule feeds the query. Neither source alone answers it: RAG finds the promise and has no deliveries; SQL has the deliveries and does not know the promise.

Handling it takes more than one step: look up the rule, put its number into the query, run the query, write an answer that names both sources. That is a small plan, and a fixed router that picks one tool cannot carry it out. The assistant learns it in 'The data agent, version one', where the model itself chooses which tools to call, one after another; the router of this lab is the simpler idea underneath.

A question of the kind "neither" ("Translate 'thank you' into Portuguese", "hi!") must not go into a search of the handbook or into SQL: the product decides what to do with it (a polite answer, or "I can help with Orbit's orders and rules"). A router that sends "How many days does February 2028 have?" to the database spends a query on a question that no table of the shop holds.

### 10. The interview answer, in short

"A user asks for a number that lives in a database. Why is RAG the wrong tool?" Because search returns a few pieces of text that look like the question, and a number such as a total needs **every** row and **exact** arithmetic. Measured on Orbit: lookups 5/5 from documents, aggregations 0/18 for the product and 1/18 even with the whole table in the prompt; the right rows reached the prompt at a median coverage of 33%; with all rows present the model still added badly. Use the tool built for it: the database. The model writes SQL (text-to-SQL), a safe, read-only tool runs it, code computes, and the answer shows the query and the table. Put a router in front, so that rules go to the documents, numbers to the database, and questions that need both get both.

### Key terms

| Term | Meaning |
|---|---|
| **Unstructured data** | Data without a fixed shape, such as the text of a handbook page or a chat: the facts are inside sentences |
| **Structured data** | Data in a fixed shape a program can rely on: every record has the same fields, each value in its own place with a type |
| **Tabular data** | Structured data in a table: one row per thing, one column per property, such as `order_items` |
| **Semi-structured data** | Records with named fields whose shape may vary, such as JSON |
| **Lookup** | A question whose answer is one value from one place, such as one row of a table |
| **Aggregation** | Combining many rows into one value: a total, a count, a largest or smallest value, an average |
| **Coverage** | The share of the rows a question needs that reached the model's prompt |
| **Intent** | What the person asking wants; for a router, where the answer lives (documents, database, both, neither) |
| **Router** | The part of an assistant that reads a question, decides its intent and sends it to the right tool |
| **Confusion matrix** | A table that counts, for each true label, how often each label was chosen; the diagonal holds the right choices |
| **Text-to-SQL** | Turning a question in plain language into a SQL query, so that the database computes the answer |

### Common mistakes

- Putting a spreadsheet into the knowledge base and asking for totals. The product got 0 of 18 aggregations; lookups were fine.
- Believing that a bigger prompt fixes it. With the whole table in the prompt (14,916 tokens), 1 of 18; "109 + 8,334 + 503 + 38 = 8,884" is the model's own sum.
- Trusting a number because it sounds sure. The plain prompt gave 16 wrong answers in the same calm tone as the 5 right ones.
- Taking "I do not know." as success. The grounded prompt gave no answer to 10 questions and was still wrong on 8.
- Splitting a table into chunks without its column names. "R$ 4.14" for a price was the review column of the right row.
- Scoring numbers loosely. A listed monthly value happened to be within 0.2% of the right average, and an average computed from 15 invented categories landed within 0.5%: both would have passed a check that looks for "a number close enough".
- Letting the model do arithmetic on SQL results. The database computes; code formats; the model writes words.
- Routing on keywords alone. "How many days do I have to report it?" sounds like a count and is a rule.
- Forgetting the questions that need both sources, or neither. A router with only "documents" and "database" sends them somewhere wrong.

### Read more

- The paper of this phase: Tao Yu and others, [*Spider: A Large-Scale Human-Labeled Dataset for Complex and Cross-Domain Semantic Parsing and Text-to-SQL Task*](https://arxiv.org/abs/1809.08887) (EMNLP 2018): 10,181 questions with 5,693 SQL queries over 200 databases in 138 domains, the exam that text-to-SQL systems are measured on. Read its introduction now; the rest with 'An exam made of your own queries'.
- [Unstructured data](https://en.wikipedia.org/wiki/Unstructured_data) and [Aggregate function](https://en.wikipedia.org/wiki/Aggregate_function) (Wikipedia): the two ideas of parts 1 and 2.
- PostgreSQL documentation, [Aggregate Functions](https://www.postgresql.org/docs/current/functions-aggregate.html): every aggregate the database computes for you.
- LlamaIndex documentation, [Routers](https://developers.llamaindex.ai/python/framework/module_guides/querying/router/): how one popular library lets a model choose between tools ("selectors" that pick with a prompt or with a structured form, as our model router does).
- [Confusion matrix](https://en.wikipedia.org/wiki/Confusion_matrix) (Wikipedia): reading the table of part 8.

## Practice

You need **two terminals** (text windows where you type commands): one for the model server, which keeps running, and one for the lab. In both, go to the project folder: `cd ~/orbit`. The database container must be running (`docker ps` lists `orbit-postgres`). The lab only reads the database, in read-only transactions.

### 1. Start the server, turn two tables into pages (2 min)

In the first terminal, start the model server on GPU 0 (the first graphics card) and wait for `Application startup complete.`:

```bash
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
```

(**uvicorn** is the program that runs the server at door number 8000, the port.) In the second terminal, build the two report pages and the lab's index. The file [`documents_or_database.py`](../../labs/106-documents-or-database/documents_or_database.py) reads the two tables in a read-only transaction, writes them as Markdown pages into `data/labs/106-documents-or-database/reports/`, and indexes them together with the handbook, with the product's own `build_index` and the embedding model on the graphics card:

```bash
CUDA_VISIBLE_DEVICES=0 uv run python labs/106-documents-or-database/documents_or_database.py build
```

Ours (another card of the same server):

```
revenue-by-state-and-month.md: 533 rows, 14,818 tokens
orders-by-category.md: 74 rows, 2,619 tokens
  revenue-by-state-and-month.md: 74 chunks, median 239.0 tokens
  orders-by-category.md: 12 chunks, median 228.5 tokens
21 pages -> 194 chunks in /home/ztadmin/orbit/data/labs/106-documents-or-database/index.npz
```

Open the revenue page in your editor and look at a month: 27 rows of nearly identical lines. While the next steps run, read the top of the script: its five numbered steps and its words.

### 2. The right answers, from SQL (1 min)

```bash
uv run python labs/106-documents-or-database/documents_or_database.py sql
```

It runs the SQL of every question five times, keeps the answer and the median time in `truths.json`, and checks that the page holds the same numbers. A few of our lines:

```
A1   lookup         385,708.78     31.6 ms  rows needed   1  page agrees: True
A4   sum            983,213.44     19.8 ms  rows needed  27  page agrees: True
A5   sum          6,155,806.98     33.0 ms  rows needed 318  page agrees: True
A9   max               2017-11    126.9 ms  rows needed 533  page agrees: True
B4   sum              8,984.00     18.2 ms  rows needed   4  page agrees: True
```

Every line must say `page agrees: True`: then a wrong answer later is the assistant's.

### 3. Ask the assistant, and score (4 min)

Ask the 23 questions once in the three modes: `rag` (the product's search of the 10 closest chunks within 1,000 tokens, with the grounded prompt), `plain` (the same search, with a prompt that lets the model try) and `whole` (the whole right page in the prompt, no search). It takes about 5 minutes; our numbers come from three runs, `--runs 3`:

```bash
CUDA_VISIBLE_DEVICES=0 uv run python labs/106-documents-or-database/documents_or_database.py ask --runs 1
uv run python labs/106-documents-or-database/documents_or_database.py score
```

`ask` writes `answers.json` (each answer with the chunks it read and the rows of the table that were in its prompt); `git diff labs/106-documents-or-database/answers.json` shows whether your answers differ from ours. `score` reads the numbers in each answer, compares them with the SQL answers (right, wrong, or no answer: declined or no number given), says why each wrong one is wrong, and prints, ours:

```
automatic check and reading agree on 62 of 69 different answers; reading wins on: plain A8, plain B9, rag A10, rag A12, rag A8, rag B4, rag B6
23 questions x 3 modes x 3 runs

mode          right   wrong no answer   right by kind (all runs)
rag       5/5/5 of 23   24       30   lookup 15/15  sum 0/15  count 0/12  max 0/15  average 0/12
plain     5/5/5 of 23   48        6   lookup 15/15  sum 0/15  count 0/12  max 0/15  average 0/12
whole     6/6/6 of 23   51        0   lookup 15/15  sum 0/15  count 0/12  max 3/15  average 0/12

rag    wrong answers with a number: 9, median 77.3% off, 9 more than 10% off; why: {'rows missing and added badly': 9, 'rows were missing': 12, 'read the wrong column': 3}
       median coverage of the aggregations 33%; 23/23 questions answered the same in every run; median prompt 1111 tokens, 2.44 s
...
whole  wrong answers with a number: 39, median 42.9% off, 36 more than 10% off; why: {'copied one row': 3, 'added badly': 48}
       median coverage of the aggregations 100%; 23/23 questions answered the same in every run; median prompt 14916 tokens, 6.82 s

SQL: 23/23 right by construction, median 41.0 ms per question
```

It also writes [`results.md`](../../labs/106-documents-or-database/results.md) with one line per question.

### 4. Look at one wrong total (1 min)

```bash
uv run python labs/106-documents-or-database/documents_or_database.py show A6
```

Ours:

```
=== A6 (sum) How much revenue did customers in the state SP bring from January to August 2018?
RIGHT (SQL, 46.9 ms): 2975612.23
rows needed: 8 of the page's 533

[rag] In January 2018, customers in SP brought in 375,404.50 revenue [revenue-by-state-and-month § January 2018]. In August 2018, customers in SP brought in 396,613.49 revenue [revenue-by-state-and-month § August 2018]. The total revenue from SP from January to August 2018 is 772,018.00.
  -> wrong, 74.1% off, why: rows missing and added badly
  rows needed in the prompt: 38%; from those rows alone: 1,084,336.97
  prompt 1006 tokens; chunks: revenue-by-state-and-month.md#73, revenue-by-state-and-month.md#45, revenue-by-state-and-month.md#49
...
[whole] Customers in the state SP brought a total revenue of R$ 1,127,564.96 from January to August 2018.
  -> wrong, 62.1% off, why: added badly
  rows needed in the prompt: 100%; from those rows alone: 2,975,612.23
  prompt 14921 tokens; chunks: revenue-by-state-and-month.md (whole page)
```

Find the three numbers: the right answer, what the model said, and "from those rows alone", the total of the rows it saw. Then look at `show B4` (the sum of four numbers) and `show B10` (the wrong column).

### 5. Route the questions (2 min)

```bash
uv run python labs/106-documents-or-database/documents_or_database.py route --runs 1
```

It sends the 48 labeled questions through the keyword rule (two lists of words) and through the model, which fills in a form with a reason and one of the four intents (documents, database, both, neither), about a minute and a half. It prints a **confusion matrix** for each router (rows: the true label, columns: the router's choice; the diagonal holds the right choices) and its mistakes. Ours, from three runs of the model (`--runs 3`):

```
keyword router, run 1 (32/48 right): rows = true label, columns = chosen
           documents  database      both   neither
 documents         6         2         3         3
  database         0        16         0         2
      both         0         5         3         0
   neither         0         1         0         7
  d01 documents -> both: My blender arrived broken. How many days do I have to report it?
  ...
  n05   neither -> database: How many days does February 2028 have?
  right per run [32]; by label {'documents': '6/14', 'database': '16/18', 'both': '3/8', 'neither': '7/8'}; same choice in every run 48/48; median 0.2 ms per question

model router, run 1 (42/48 right): rows = true label, columns = chosen
           documents  database      both   neither
 documents        13         0         1         0
  database         0        14         4         0
      both         0         1         7         0
   neither         0         0         0         8
  d02 documents -> both: How much does it cost to send back an item I no longer want?
  ...
  b04      both -> database: How many customers counted as active in July 2018, by the definition our reports use?
  right per run [42, 42, 42]; by label {'documents': '13/14', 'database': '14/18', 'both': '7/8', 'neither': '8/8'}; same choice in every run 48/48; median 1821.0 ms per question

paired: model right and keyword wrong 16, the other way 6; sign test p = 0.052
```

Read the mistakes of the keyword rule: which words fooled it? Stop the server in the first terminal with Ctrl+C.

### What you built

- **Two report pages made from the shop's tables,** indexed with the handbook in the lab's own index: 533 and 74 rows, 86 chunks, the product's search and prompt.
- **A comparison with the answer key:** 23 questions with their SQL in [`questions.json`](../../labs/106-documents-or-database/questions.json), the right answers in `truths.json`, 207 answers in `answers.json`, the reader's verdicts in [`readings.json`](../../labs/106-documents-or-database/readings.json), the scores in [`results.md`](../../labs/106-documents-or-database/results.md).
- **A router experiment:** 48 labeled questions in [`router_questions.json`](../../labs/106-documents-or-database/router_questions.json), a keyword rule and a model with structured output, their choices in `router_answers.json`.
- **The answer for Sam:** from documents the assistant reads single values right (5 of 5) and gets totals, counts, maximums and averages wrong or not at all (0 of 18 in the product; 1 of 18 even with the whole table in the prompt), often by more than half. The rows it needs mostly never reach it (median coverage 33%), and with every row present it still adds badly. Questions about numbers go to the database, through SQL; a router in front of the two tools sends each question to the right one: on 48 labeled questions a keyword rule chose right 32 times, and the model filling in a small form 42 times.

## Quiz after

Ten questions about what you did and saw. A few words used in them: a **chunk** is one piece of a page that the search returns; a **lookup** reads one value from one row; an **aggregation** combines many rows into one number (a total, a count, a largest value, an average); **SQL** is the language in which the database is asked. Answer all 10, then check them in [Answers: quiz after](#answers-quiz-after).

**1.** Which of these is **structured** data?

- A. A page of the handbook about returns
- B. A customer's complaint in the chat
- C. The text of a product review
- D. The table `order_items`, with one row per item sold and the price always in the column `price`

**Your answer:**

**2.** "What was the shop's total revenue in 2017?" needs how many rows of the revenue page, and why does that matter for RAG?

- A. One row, so a search finds it easily
- B. 27 rows, one per state, which fit in one chunk
- C. 318 rows, one per state and month of 2017, far more than the about 36 rows that 1,000 tokens of chunks can carry
- D. None: the model knows the shop's revenue

**Your answer:**

**3.** The product's coverage for "the total of 2017" was 21 of the 318 rows it needs. What is the coverage, and what does it mean?

- A. About 7%: the model saw about one row in fifteen of those the total needs, so no arithmetic on them can give the right total
- B. About 93%: almost every row was there
- C. 21: the number of chunks in the prompt
- D. 318: the number of rows in the prompt

**Your answer:**

**4.** With the **whole** page in the prompt, every needed row was there. How many of the 18 aggregation questions were right?

- A. 18 of 18: with every row present the model adds correctly
- B. 9 of 18
- C. 0 of 18, because the page did not fit into the context window
- D. 1 of 18; for example it wrote 109 + 8,334 + 503 + 38 = 8,884, and those four numbers add up to 8,984

**Your answer:**

**5.** For "average price of one item sold in housewares", the product answered R$ 4.14 (the right answer is R$ 90.79). What happened?

- A. The search did not find the housewares row
- B. The chunk held the housewares row without the column names, which were only in the first chunk of the table, and the model took the average review score
- C. The model divided the revenue by the items and made a slip
- D. The SQL answer was wrong

**Your answer:**

**6.** What did the lookups (one value from one row) show?

- A. All 5 were right in every mode: for one value in one row that the search finds, documents work
- B. They failed as often as the totals
- C. Only the whole page got them right
- D. They were right only with the plain prompt

**Your answer:**

**7.** The grounded prompt (answer only from the chunks, or say "I do not know.") gave no answer to 10 questions and 8 wrong answers; the plain prompt gave 16 wrong answers. What follows?

- A. The plain prompt is better, because it answers more questions
- B. The grounded prompt is safer, but neither prompt makes documents the right tool: the product got 0 of 18 aggregations
- C. The grounded prompt solved the problem
- D. Both prompts are equally good

**Your answer:**

**8.** Why does SQL get all 23 right in a median of 41 ms?

- A. Because the database keeps the answers to every question ready
- B. The database computes the aggregate itself, over all the rows, with exact arithmetic
- C. Because SQL reads the report pages faster than the model
- D. Because the questions were written for SQL

**Your answer:**

**9.** The keyword rule chose right for 32 of 48 questions, the model for 42. Where they disagreed, the model was right 16 times and the rule 6 times; the sign test gives p = 0.052. What do you conclude?

- A. The keyword rule is better, because it is thousands of times faster
- B. The two routers are equally good
- C. The model is probably better, but 48 questions cannot show it at the usual 5% level; more labeled questions would settle it, and its cost (1.82 s and a model call per question) must be weighed too
- D. The model is proven better, because 42 is more than 32

**Your answer:**

**10.** "Did we keep our usual delivery time to the Northeast in 2018?" Why is it a question for **both** sources?

- A. Because it is too long for one source
- B. Because the router could not decide
- C. Because the handbook holds the delivery times of every order
- D. It needs the promise from the handbook and the real delivery times from the tables, and the rule's number goes into the query

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **RAG** (retrieval-augmented generation): find pieces of text that look like the question, then let the model answer from them.
- **Structured data:** data in tables, with rows and columns; **aggregation:** combining many rows into one number (a total, a count, an average).
- **Text-to-SQL:** the model writes a database query for the question, and the database computes the answer.

### AI engineering

**1. A user asks for a number that lives in a database. Why is RAG the wrong tool, and what do you use?**

*Think of how many rows a total needs, how many reach the prompt, whether a model can add, and what the database does instead.*

**2. A team wants to put its spreadsheets into the RAG assistant. What do you advise?**

*Think of lookups against aggregations, loading the sheet into a table, column names in chunks, and text inside cells.*

**3. How would you route questions between document search and a SQL tool?**

*Think of intents, a keyword rule against a model with structured output, a confusion matrix, questions that need both, and a fallback.*

**4. Your assistant answered a revenue question with a confident, wrong number. How do you find out why?**

*Think of comparing with SQL, coverage of the rows, the total of what it saw, and the look-alike rows.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 34 | Structured data: when do you use text-to-SQL instead of RAG? | [Interview question 1](#answers-interview-questions), [Theory, parts 4 to 6](#4-what-came-out) |
| AI 55 | How do you do RAG over spreadsheets and other tabular files? | [Interview question 2](#answers-interview-questions), [Theory, part 7](#7-spreadsheets-in-the-knowledge-base) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 106 | [Documents or database?](phase-10-text-to-sql/106-documents-or-database.md) | Lab | 7/10 | 9/10 | 2027-03-01 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from steps 3 and 5 of the practice (put the next free number in the first column):

```
| N | 106 · Documents or database? | Two shop tables (revenue by state and month, 533 rows; orders by category, 74 rows) as pages in the knowledge base, 23 questions with SQL answers, Qwen3-8B, 3 runs; router on 48 labeled questions | product RAG (10/1000, grounded): 5/23 right (lookups 5/5, aggregations 0/18; 10 without an answer); whole page in the prompt: 6/23 (aggregations 1/18); SQL 23/23 in 41 ms | median coverage of needed rows 33%; wrong numbers a median 77% off (whole page 43%); router: keyword rule 32/48, model with a form 42/48 (p = 0.052, 1.82 s per question) | `uv run python labs/106-documents-or-database/documents_or_database.py ask` (model server running), then `score` and `route` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 106: documents or database?"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'Chunking'. A short section such as "It costs R$ 19.90" says nothing about what costs that much; with "Returns and refunds > Change-of-mind returns > What a return costs" in front, the search can match it to a question about returns. This page's revenue report has one section per month for the same reason: each chunk's heading path names its month.
*Why not the others:* A: the heading path adds tokens. B: the model embeds any text. C: the labels in the answer come from the grounded prompt, not from the search text.

**2. C.** Taught in 'The whole RAG pipeline'. The budget is never exceeded and better chunks come first; a chunk that does not fit is skipped, and the walk goes on because a smaller one further down may fit. With 1,000 tokens and table chunks of about 240 tokens, that leaves room for about four chunks of a table on this page.
*Why not the others:* A: it does not stop at the first chunk that fails. B: chunks are never cut at answer time. D: the budget is a fixed setting.

**3. A.** Taught in 'Grounded answers and citations'. Rule 3 of the grounded prompt: if the pieces do not contain the answer, write only "I do not know.". On this page the product wrote it for 6 of the 18 aggregation questions: honest, but no answer.
*Why not the others:* B: rule 1 forbids guessing. C: a label is written after a sentence that comes from a chunk. D: asking back is taught in 'Numbers you can trust: tables and charts'.

**4. D.** Taught in 'Embeddings: meaning as numbers'. One changed number in a sentence of twenty tokens barely moves the vector. A table is hundreds of rows that differ only in digits, which is why a search by meaning cannot tell the rows of March from those of April by their numbers.
*Why not the others:* A: it is the opposite. B: a number is one or a few tokens among many and gets no direction of its own. C: sentences with numbers are embedded like any other.

**5. A.** Taught in 'Structured output'. With a JSON schema, the server lets the model choose only among the tokens that keep the answer valid: constrained decoding. The model router of this page relies on it: its answer is always one of the four intents.
*Why not the others:* B: checking afterwards is what `ask_structured()` adds on top, for the meaning. C: nothing is translated; the model writes the JSON. D: that is the "prompt" mode, which enforces nothing.

**6. B.** Taught in 'SELECT and the order of execution'. WHERE filters rows before GROUP BY; HAVING filters groups after the aggregates are computed, for example `HAVING count(*) > 5000`. Question A8 of this page, "how many states placed more than 200 orders in March 2018?", is a HAVING query: `GROUP BY state HAVING count(DISTINCT order_id) > 200`.
*Why not the others:* A: both work on any type. C: they do different jobs. D: both run before ORDER BY.

**7. D.** Taught in 'Why RAG fails'. If the evidence was not in the prompt, the model never saw it: a retrieval failure. On this page "the rows were missing" is the same idea for tables, and for a total it is the normal case, since a total needs more rows than any prompt holds.
*Why not the others:* A: citations are a separate check. B and C: length and time are not the rule.

**8. B.** Taught in 'Look at the answers first'. The customer's order is a row in the shop's tables, so no search of the handbook can bring it. It was the first sign of what this page measures: some questions belong to the database, and a router must send them there.
*Why not the others:* A: the Portuguese message was another one. C: no handbook page holds orders. D: the budget had nothing to cut; the answer was never in the handbook.

**9. C.** Taught in 'Row store or column store?'. A column store reads only the columns the question names, compressed: 32.3 MB instead of 1,061 MB for the month of rides. Totals over many rows are the work that databases are built for, which is why the numbers of this page belong in a database, not in a search index.
*Why not the others:* A: a row store reads every row at its full width. B: a key-value store finds single keys and does not add up columns. D: both see every row, but a column store reads only the named columns.

**10. B.** Taught in 'Is the difference real?'. On the same questions, the luck of which questions are in the exam is shared, and only the flipped cases tell the versions apart. Our two routers answered the same 48 questions, so the fair comparison counts the questions where they disagree.
*Why not the others:* A: ranges can be computed for pass or fail. C: pairing makes the comparison sharper, not every difference real. D: the gate uses thresholds.

### Answers: quiz after

**1. D.** Structured data has a fixed shape: every row of `order_items` has the same columns, and the price is always in `price`. That is also tabular data, the table being the shape.
*Why not the others:* A, B and C: text written for people, with the facts inside sentences: unstructured data.

**2. C.** The year 2017 has 12 months and up to 27 states each: 318 rows of the page. A chunk of the page holds about 9 rows, and 1,000 tokens carry about four chunks, about 36 rows. The product's prompt held 21 of the 318.
*Why not the others:* A: that is a lookup. B: that is the total of one month (27 rows), which needed four chunks. D: the grounded prompt forbids using what the model knows, and the model does not know Orbit's revenue.

**3. A.** Coverage = (needed rows in the prompt) ÷ (needed rows) = 21 ÷ 318 ≈ 7%. The total of the 21 rows the model saw is R$ 400,298.19; the right total is R$ 6,155,806.98. Perfect adding of what it saw would still be 93% too low.
*Why not the others:* B: that would be 296 of 318. C: 21 is rows, and it is the top of the fraction, not the coverage. D: 318 is the bottom of the fraction.

**4. D.** 1 of 18 (only "which category brought the most revenue?"). The page fit easily (14,920 of 40,960 tokens), every row was there, and 16 of its 17 wrong answers were "added badly": a language model writes likely tokens, it does not calculate.
*Why not the others:* A: the lab measured the opposite. B: no such count. C: the page fitted; the window of Qwen3-8B is 40,960 tokens.

**5. B.** The column names "category | orders | items sold | revenue (R$) | average review" were only in the first of the 11 table chunks. The chunk with housewares held "| housewares | 5,884 | 6,964 | 632,248.66 | 4.14 |" and the model took the last number. Repeating the header in every chunk would remove this mistake, not the others.
*Why not the others:* A: the row was in the prompt (coverage 100%). C: that was the whole-page answer (R$ 112.33), another mistake. D: SQL and the page agreed: R$ 90.79.

**6. A.** "Revenue of SP in March 2018" brought the chunk of March 2018 with the row of SP, and copying one number is easy. Documents are fine for single values a search can find; the trouble starts when many rows must be combined.
*Why not the others:* B: totals were 0 of 5 in the product, lookups 5 of 5. C and D: all three modes got all five.

**7. B.** No answer is better than a wrong number, and the grounded prompt gave none 10 times (6 of them "I do not know."). Still, 8 answers were wrong, and none of the 18 aggregations was right. No prompt adds rows that were never retrieved.
*Why not the others:* A: 16 wrong numbers is worse, not better. C: it reached 0 of 18 aggregations. D: they fail differently; the grounded one is safer.

**8. B.** `sum(i.price)` over the rows of 2017 is done by the database, over every row, with exact arithmetic. The model's job becomes writing that query: text-to-SQL, the rest of this phase.
*Why not the others:* A: it computes each answer when asked. C: SQL reads the tables, not the pages. D: the questions were written in plain English; SQL is the right tool for them.

**9. C.** The sign test asks how often 22 fair coin tosses split 16 to 6 or more unevenly: about 5.2% of the time, a little above the usual 5% line. The data lean clearly toward the model, without proving it; more labeled questions would settle it. Speed and the cost of each kind of mistake decide too: 0.2 ms against 1.82 s, and the rule's mistakes sent rule questions to the database.
*Why not the others:* A: speed is one side; the rule chose wrong for a third of the questions. B: 16 against 6 is not an even split. D: on 48 questions a gap of 10 could still partly be luck; that is what the test measures.**

**10. D.** The promise ("usual delivery time to the Northeast") is in the handbook; the real delivery times of 2018 are in the tables; and the promise's number must go into the query as the limit. Neither source alone answers it. 'The data agent, version one' lets the model call both tools in order.
*Why not the others:* A: length is not the reason. B: it is labeled "both" on purpose. C: the handbook holds rules, not orders.

### Answers: interview questions

#### 1. A user asks for a number that lives in a database. Why is RAG the wrong tool, and what do you use?

- **Search returns a few pieces that look like the question; a total needs every row.** On Orbit, 1,000 tokens of chunks carry about 36 of the 533 rows of a monthly revenue table; the total of 2017 needs 318. The rows that reached the prompt had a median coverage of 33%.
- **The model does not add.** With the whole table in the prompt (14,916 tokens) it still got 1 of 18 aggregations right; it wrote 109 + 8,334 + 503 + 38 = 8,884 (it is 8,984) and divided 632,248.66 by 6,964 as 112.33 (it is 90.79).
- **Rows look alike and lose their columns.** Embeddings barely see numbers; a chunk without the header row led to an average review score given as a price.
- **The answers sound sure.** The plain prompt gave 16 wrong numbers, a median 74% off, in the same tone as its right ones.
- **What to use: text-to-SQL.** The model writes a query, a read-only tool with a time limit and a row limit runs it, the database aggregates exactly (23/23 here, 41 ms), code formats the result, and the answer shows the query and the table so a person can check it.
- **Keep RAG for text:** rules, policies, definitions, and single lookups. A router decides which tool a question needs.

#### 2. A team wants to put its spreadsheets into the RAG assistant. What do you advise?

- **Ask what people will ask.** Lookups of single values work from documents (5/5 in our lab); totals, counts, maximums and averages do not (0/18).
- **Load the sheet into a table** (PostgreSQL, or DuckDB on the file), describe its columns and give a few example rows, and answer number questions with SQL through a safe tool.
- **If it must be searchable,** keep the column names in every chunk, or write each row as a sentence; never answer an aggregation from retrieved rows.
- **Text cells** (comments, descriptions) can be embedded with the row's id as metadata, so a found text leads back to its row and its numbers.
- **Measure it:** a few questions with SQL answers as the key, scored against the assistant, as in this lab.

#### 3. How would you route questions between document search and a SQL tool?

- **Define the intents:** documents, database, both, neither (a router with only two outputs sends the other two somewhere wrong).
- **Label a set of real questions** before building anything, from every intent, including traps: handbook questions that start with "how many", data questions without any number word.
- **Start with a baseline,** a keyword rule; then the model filling in a form with a reason and an intent, enforced by structured output. On 48 labeled Orbit questions the keyword rule chose right 32 times, the model 42 times (the same in three runs, 1.82 s per question); the rule failed on handbook questions that start with "how many" and on plurals ("Refunds", "rules"), the model on data questions that define their own terms, which it sent to "both".
- **Read the confusion matrix,** not only the accuracy: which mistake costs most? A rule question sent to SQL fails visibly; a number question sent to documents comes back as a confident wrong number.
- **Plan for "both":** the rule must feed the query, which needs several steps; an agent that calls tools in order handles it ('The data agent, version one').
- **Fallback:** when the router is unsure or a tool fails, ask back or say what it can do; log every choice and add the mistakes to the labeled set.

#### 4. Your assistant answered a revenue question with a confident, wrong number. How do you find out why?

- **Get the right number** with SQL from the raw tables, and check that the source the assistant read agrees with the database.
- **Look at the trace:** which chunks reached the prompt, and which rows of the table they held. Compute the coverage: rows needed in the prompt ÷ rows needed.
- **Compute the answer from what it saw.** If the model's number equals the total of the rows it saw, the search is the cause (rows were missing); if every row was there, the arithmetic is the cause; if the number is the value of another row or another column, it copied a look-alike or lost the column names.
- **On Orbit,** "SP from January to August 2018" was R$ 772,018.00: the sum of the two months it used out of the three it saw, 74% below the right R$ 2,975,612.23.
- **Fix the cause, not the case:** number questions go to SQL; the RAG prompt stays for rules.

<!-- nav:start -->
**Previous:** [105 · Review: measuring models](../phase-09-measuring-models/105-review-measuring-models.md) · **Next:** [107 · A safe SQL tool](107-a-safe-sql-tool.md) · [Phase 10: Ask the data](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *You ask a question in plain English and get back a table.* (Text-to-SQL, version one, in 2 iterations)
<!-- nav:end -->
