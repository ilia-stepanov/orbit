# 108 · Text-to-SQL, version one

`AI` · `Build` · [Phase 10: Ask the data](README.md) · 30 minutes

**Goal:** connect the parts. A question in plain English goes in; the model reads the names of the shop's tables and columns and writes one SQL query; the safe tool of 'A safe SQL tool' checks it and runs it; you see the table. When the check or the database says no, the model sees its own query and the error, and tries again. Then measure this first version on twenty questions of your own, and sort its mistakes by kind. This is a milestone of the course: you ask a question in plain English and get back a table.

**You will learn:** what text-to-SQL is and the steps of a text-to-SQL system; what the model is shown in version one (the schema, read from the database itself) and what is left for later; what a SQL dialect is, why the prompt names PostgreSQL, and what the model wrote when a prompt named the wrong dialect; why a shop whose data end in 2018 needs an agreed "today"; two ways to get the SQL out of a reply (a code block, or structured output) and which one held up better; what an execution error is; self-correction and the repair loop, how often each try worked, and where the loop stops helping; why a query that runs but is wrong is never repaired; why this page does not look at the question library; and how to answer "Design an assistant that answers analytics questions by writing SQL" in an interview.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **uv:** the tool that installs Python and the libraries the project needs; `uv run python ...` runs a Python file with them ('Setup and first LLM call').
- **SQL, query, PostgreSQL:** SQL is the language of databases; a **query** is a question to the database, such as `SELECT count(*) FROM orders`; PostgreSQL is the database that holds the shop's data ('Meet the data: load the shop into Postgres').
- **The model server:** our program that runs the language model Qwen3-8B on a graphics card and answers requests in the format of OpenAI's API ('Serve the model as an API').
- **Prompt, system prompt:** the text sent to the model; the **system prompt** holds the developer's standing rules, the **user message** holds the question ('Messages, roles and the context window').
- **Structured output:** asking the model for an answer in an exact shape (a JSON object with fixed fields) that the server enforces while it writes ('Structured output').
- **The safe tool:** `run_sql()` in `orbit.text_to_sql.safe_sql`: it checks a query with the SQL parser sqlglot, runs it as the read-only account `orbit_reader` in a read-only transaction, with a time limit and a row limit, and returns errors as values ('A safe SQL tool').
- **The question library:** the 87 questions about the shop with verified SQL that the pages of 'Questions in SQL' saved; it becomes the exam of the next page.

> **From Maya, head of data:** Every week my team gets twenty small questions from the rest of Orbit: how many orders last month, which categories sell most, how long deliveries take. Each one takes a person ten minutes, and most are the same SQL with a different filter. I would love people to type the question and get the table themselves. Before I tell anyone about it, show me the first version working end to end, and tell me honestly how often its table is right and what kind of mistakes it makes.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Look at what the model sees, ask questions, watch a repair, measure on twenty questions | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you saw, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about the parts this page connects: the safe tool ('A safe SQL tool'), questions that need the database ('Documents or database?'), structured output, a server that keeps nothing between requests, and the reply cache of the eval harness. Two come from further back: how sure 20 or 60 questions can make you ('Is the difference real?'), and the shop's customers ('Meet the data: load the shop into Postgres'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 108` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **query** is a question to the database written in SQL; a **model** here is a language model, a program that writes text; the **check** is the first layer of the safe tool, code that reads a query with a SQL parser before it runs.

**1.** *(review: 'A safe SQL tool')* A query reads `information_schema.columns` (the standard table in which PostgreSQL describes the columns of every table). What does the safe tool's check say, and why?

- A. It refuses the query: only the eleven tables of the allow-list (the shop's tables and two made-up ones) may be read, and PostgreSQL's own tables are not on it
- B. It lets the query through, because reading never changes data
- C. It refuses the query because `information_schema` is spelled with an underscore
- D. It lets the query through, but the reader account then refuses it with "permission denied"

**Your answer:**

**2.** *(review: 'A safe SQL tool')* The tool returns `stopped_by = "database error"` and the message `column "order_purchase_date" does not exist`. What does that layer name mean?

- A. An honest mistake in the query (here a wrong column name; the real one is `order_purchase_timestamp`): the kind of error worth showing to the model so it can write the query again
- B. The query tried to change data, and the reader account refused it
- C. The query ran longer than the time limit
- D. The database is down and nothing can run

**Your answer:**

**3.** *(review: 'Documents or database?')* Two report tables were turned into pages of text and put into the handbook's search index, and 23 questions about numbers were asked. Which questions did the RAG pipeline answer right?

- A. All 23, because the pages held every number
- B. Only single lookups (5 of 23): none of the 18 totals, counts, largest values or averages, because search finds similar text and cannot add
- C. Only the totals, because the model is good at adding
- D. None, because the model refused to read tables

**Your answer:**

**4.** *(review: 'Documents or database?')* What is a **router** in an assistant that has two tools, the handbook and the database?

- A. The part of the network that connects the server to the internet
- B. A list of all the questions the assistant has answered
- C. A second model that checks the answer after it is written
- D. The part that reads a question, decides its intent (where its answer lives: documents, database, both or neither), and sends it to the right tool

**Your answer:**

**5.** *(review: 'Structured output')* The server enforces a JSON schema while the model writes (constrained decoding). What does that guarantee?

- A. That every value in the answer is true
- B. That the answer can never be cut off at `max_tokens`
- C. The shape: valid JSON with the right fields and types; not that the values are right, and not that the answer is complete if it hits the token limit
- D. Nothing; the server only suggests the schema

**Your answer:**

**6.** *(review: 'Structured output')* Before reading an answer as JSON, `find_json()` takes the part inside a code fence (```` ```json ... ``` ````) and cuts away words before the first `{`. Why?

- A. Because JSON may not contain line breaks
- B. Because the server adds the fence to every answer
- C. Because Pydantic cannot read numbers
- D. Because chat models were trained to show code inside fences: 13 of 16 answers to the short prompt began with ```` ```json ````, and a program reading that as JSON fails at the first character

**Your answer:**

**7.** *(review: 'Messages, roles and the context window')* The model server is **stateless**. What does that mean for a program that wants to continue a conversation with the model?

- A. The server keeps the last ten messages, so the program sends only the new one
- B. The program must restart the server for every new question
- C. The model remembers the conversation in its weights
- D. The server keeps nothing between requests, so every request must carry the whole conversation: the system prompt, the earlier messages and the new one

**Your answer:**

**8.** *(review: 'The eval harness and the gate')* The harness keeps every model reply in a cache and reuses it when the same request comes again. Which is a limit of that cache?

- A. It cannot store replies longer than 100 tokens
- B. It makes the model's answers worse
- C. It assumes that the same request gives the same reply, so it hides the variation between runs, and it trusts the model's name: after changing the model behind the same name, run with `--fresh`
- D. It must be deleted after every run

**Your answer:**

**9.** *(review: 'Is the difference real?')* With 60 questions in an exam, which differences between two versions can a paired comparison see reliably?

- A. Any difference, even one question
- B. Only big ones: about 10 to 15 points (6 to 9 questions); a move from 81% to 83% is well inside the luck
- C. Only differences of exactly 50 points
- D. None at all; 60 questions say nothing

**Your answer:**

**10.** *(review: 'Meet the data: load the shop into Postgres')* Maya asks: "How many different people have ordered from the shop?" Which query gives that number?

- A. `SELECT count(*) FROM customers` (99,441)
- B. `SELECT count(DISTINCT customer_id) FROM orders`
- C. `SELECT count(DISTINCT customer_unique_id) FROM customers` (96,096): Olist gives a new `customer_id` to every order, and the person keeps the same `customer_unique_id`
- D. `SELECT count(*) FROM sellers`

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What text-to-SQL is, what the model sees, dialects and the shop's "today", getting the SQL out of a reply, the repair loop and its limits, how version one did on twenty questions, and the design of a whole analytics assistant. The code is [`src/orbit/text_to_sql/generate.py`](../../src/orbit/text_to_sql/generate.py); the measurements are in [`labs/108-text-to-sql-version-one/`](../../labs/108-text-to-sql-version-one/). Every number was measured on our server with Qwen3-8B on one Tesla V100 graphics card at temperature 0 (the model always takes its most likely next token). Every new word is explained the first time it appears.

### 1. What text-to-SQL is

'Documents or database?' showed that the handbook's search cannot answer "how many orders last month?": search finds text that looks like the question, and a model that reads rows of numbers adds badly. The database can count 99,441 orders in a few milliseconds without a mistake. What is missing is someone who speaks both languages: the question in English and the query in SQL.

**Text-to-SQL** is turning a question in plain English into a SQL query, running it, and showing the result. Think of a translator at a counter: a visitor says what they need, the translator writes it on a form in the language of the office, the office does the work, and the visitor gets the answer. The language model is the translator. It never computes the number itself; the database does.

Version one has five steps:

```
question ──> prompt (rules + schema + question) ──> model ──> SQL ──> safe tool ──> table
                 ^                                                        │
                 └────────── the query and the error, on a failure ───────┘
```

1. **Show the model the database**: the names of the tables and their columns (part 2).
2. **Write the prompt**: the dialect, the shop's "today", how to answer (parts 3 and 4).
3. **Ask the model** and cut the SQL out of its reply (part 5).
4. **Run the SQL with the safe tool**: the check, the read-only account, the read-only transaction, the time limit, the row limit ('A safe SQL tool').
5. **On an error, repair**: send the query and the error back to the model and let it try again, a fixed number of times (part 6).

One command does all of it:

```bash
uv run python -m orbit.text_to_sql.generate "How many orders were placed last month?"
```

and prints the SQL, the table and every try. The same is a Python function, `ask(question, client)`, which returns a small result object that the later pages of the phase reuse (part 9).

### 2. What the model sees: the schema, and nothing more

A **schema** is the description of a database: its tables and their columns. A model has never seen our shop. Ask it "how many orders were delivered?" without the schema, and it must guess that the table is called `orders`, that the column is `order_status`, and that its value is `delivered`. So the first thing in the prompt is the schema.

**Version one shows names, and types.** For each of the eleven tables the safe tool allows, one line with its columns:

```
orders(order_id text, customer_id text, order_status text, order_purchase_timestamp timestamp, ...)
order_items(order_id text, order_item_id integer, product_id text, seller_id text, ..., price numeric, freight_value numeric)
```

Where does this come from? Not from a text someone typed: `read_schema()` asks the database itself. **information_schema** is the standard set of tables in which a database describes its own tables; `information_schema.columns` has one row per column, with the table's name, the column's name and its type. Reading the schema from the database means it can never mention a column that does not exist, and it follows the database when a column is added. One detail: the safe tool's check refuses `information_schema` (it is not on the allow-list), and it should: the model must not read it. `read_schema()` is our own fixed query with a parameter, not the model's, so it goes to the database directly, as the reader account.

**Why the types?** A type says what kind of value a column holds: `text`, `integer`, `numeric` (an exact decimal number, like a price), `timestamp` (a date and a time of day). The type tells the model that `order_purchase_timestamp` is a moment, so `date_trunc('month', ...)` works on it, and that `customer_zip_code_prefix` is text, so `'01310'` keeps its leading zero. The cost is small: the whole prompt was 517 tokens with types and 441 without (a **token** is a small piece of text, about three quarters of a word). On our twenty questions the version without types got exactly as many answers right (15 of 20), so we cannot show that types help; we keep them because they cost little and say something true about every column. The exam of the next pages can measure such choices properly.

**What version one does not show**, on purpose: what a column **means** (that `customer_unique_id` is the person and `customer_id` is new for every order), example rows (that a state is written `SP`, not `Sao Paulo`), and solved example queries. Those are the subjects of 'The schema as context' and 'Examples that fit the question'. Version one sets the baseline they will be measured against, and its mistakes (part 8) show why they are needed.

### 3. SQL dialects

The core of SQL is the same everywhere: `SELECT`, `FROM`, `WHERE`, `GROUP BY`, `JOIN`. But every database added its own words, above all for dates, text and limits. Each database's own way of writing SQL is called its **dialect**, like British and American English: the same language, with different words for some things. The same question, written by sqlglot (the SQL parser from 'A safe SQL tool', which can also translate between dialects) from one of our model's PostgreSQL queries:

| Dialect | The month as text | The first 3 rows | A week ago |
|---|---|---|---|
| PostgreSQL | `TO_CHAR(t, 'YYYY-MM')` | `... LIMIT 3` | `CURRENT_DATE - INTERVAL '7 DAYS'` |
| SQL Server (T-SQL) | `FORMAT(t, 'yyyy-MM')` | `SELECT TOP 3 ...` | `GETDATE() - ...` |
| MySQL | `DATE_FORMAT(t, '%Y-%m')` | `... LIMIT 3` | `CURRENT_DATE - INTERVAL '7' DAY` |
| SQLite | `STRFTIME('%Y-%m', t)` | `... LIMIT 3` | `DATE(CURRENT_DATE, '-7 DAYS')` |

(Made with `sqlglot.transpile(query, read="postgres", write="tsql")` and the like, sqlglot 30.41.) A query in the wrong dialect usually fails: PostgreSQL answers `function date_format(timestamp without time zone, unknown) does not exist`. Worse, a few functions exist in several dialects with **different meanings**, so a query runs and gives a wrong number (part 7 has one).

**Why the prompt names PostgreSQL.** A model learned SQL from millions of examples in many dialects. Unless told, it writes whichever it finds most likely. Qwen3-8B happened to write PostgreSQL even without being told: with no dialect line at all, all 30 of its queries (our twenty questions and the ten of the dialect probe, below) ran. That is luck we should not build on, and the next model may lean another way. To see what the line is worth, we ran the same questions with a prompt that named the **wrong** dialect, "The database is MySQL", as happens when a prompt is copied from another project. On the ten questions of the **dialect probe** (questions chosen to tempt other dialects: date differences, the month as text, joining texts), three queries failed on the first try, and here is what the model wrote:

```sql
SELECT DATE_FORMAT(order_purchase_timestamp, '%Y-%m') AS month, COUNT(*) ...            -- MySQL
SELECT EXTRACT(EPOCH FROM AVG(JULIANDAY(order_approved_at) - JULIANDAY(...))) / 3600 ... -- SQLite
SELECT seller_state, GROUP_CONCAT(DISTINCT seller_city ORDER BY seller_city SEPARATOR ', ') ... -- MySQL
```

`DATE_FORMAT` and `GROUP_CONCAT ... SEPARATOR` are MySQL; `JULIANDAY` is SQLite's, a dialect nobody asked for. None was repaired (part 6 explains why). So the system prompt names the dialect in its second line, and adds a few words of PostgreSQL that other dialects write differently, so that "PostgreSQL" means something concrete: "for example date_trunc(), EXTRACT(), interval '7 days', LIMIT; never DATEADD, DATEDIFF, TOP, IFNULL or backticks."

### 4. The shop's "today"

The Olist data run from September 2016 to October 2018, and the last full day of orders is 29 August 2018. Our server's calendar says December 2026. A question such as "How many orders were placed last month?" needs a "today". With `CURRENT_DATE` (PostgreSQL's real date of today), "last month" is November 2026, and the honest answer is 0. A 0 that looks like an answer is worse than an error, because nobody repairs it.

So the prompt fixes the shop's today: **"Today is 2018-09-01: use this date for words such as today, last week or last month, never CURRENT_DATE or now(), because the shop's data end in 2018."** We chose 1 September 2018 because it makes "last month" August 2018, the last full month of data (6,512 orders), and the 25 stray orders from 30 August to October do not change it. It is a constant in the code, `SHOP_TODAY`, so every page of the phase uses the same day.

Did it work? "How many orders were placed last month?" got `order_purchase_timestamp >= '2018-08-01' AND order_purchase_timestamp < '2018-09-01'`: 6,512, right. Without the line, the same question got `CURRENT_DATE - INTERVAL '1 MONTH'`: 0. But "How many orders were placed in the last 7 days?" got `CURRENT_TIMESTAMP - INTERVAL '7 DAYS'` **with** the line: 0 again. The prompt said "never CURRENT_DATE or now()", and the model wrote a third name for the same thing. A prompt is a request, not a guarantee. Code could catch this one (a check that refuses `CURRENT_DATE`, `CURRENT_TIMESTAMP` and `now()`, or replaces them with the shop's date); version one does not, and part 8 counts it as a mistake.

### 5. From the reply to the SQL: a code block or structured output

The model answers with text. Something must cut the SQL out of it. Two ways:

- **A code fence.** The prompt says "Answer with the query in one ```sql code block, and nothing else." A **code fence** is three backticks before and after a piece of code, the way chat models were trained to show code. `extract_sql()` finds the first fence with a regular expression (a small language for text patterns); a reply with no fence that starts with `SELECT` or `WITH` is taken as it is; anything else is "no SQL" and goes to the repair loop.
- **Structured output.** The request asks the server to enforce a JSON object with one field, `{"sql": "..."}` (the same `response_format` and constrained decoding as in 'Structured output'). The reply is always JSON of that shape; the code reads the field with the checks of `parse()`.

Which one is more reliable? We ran the twenty questions both ways, everything else the same:

| Way | Replies with usable SQL | Right answers | Reply tokens (median) | Model seconds per try (median) |
|---|---|---|---|---|
| code fence (version one) | 20 of 20 | 15 of 20 | 46.5 | 2.7 |
| JSON, enforced | 20 of 20 | 13 of 20 | 32.5 | 1.9 |

Both delivered usable SQL every time, so on reliability of the **format** there is nothing between them. JSON replies were shorter and faster, because inside a JSON string the model writes the query on one line, while in a fence it often spreads it over several lines with spaces. The fence got two more answers right, which twenty questions cannot call a real difference ('Is the difference real?'). We keep the fence: the SQL stays readable in logs (no escaped quotes and `\n` inside a JSON string), a person can paste it into `psql` as it is, and it needs nothing from the server, so it works on any model server. The JSON way stays in the code (`--format json`), and the exam of the next page can settle the question with more cases.

### 6. Execution errors, self-correction and the repair loop

An **execution error** is an error that comes back when a query runs, not when it is written: `column "x" does not exist`, `function date_format(...) does not exist`, `cannot cast type numeric to interval`. The safe tool returns it as a value, with the layer that stopped it, exactly so that a program can read it. **Self-correction** is a model fixing its own output after it is told what was wrong. The **repair loop** puts the two together:

1. Run the query. If it ran, stop.
2. If it failed, send the model its own reply and a message with the query and the error, word for word, and ask for a corrected query.
3. Stop after `MAX_TRIES` tries in all (3: the first query and up to two repairs).

The model server is **stateless** (it keeps nothing between requests), so the second request carries the whole conversation: the system prompt, the question, the model's first reply as an `assistant` message, and our message as a new `user` message:

```
The query failed.
Query: SELECT EXTRACT(EPOCH FROM (AVG(CAST(EXTRACT(EPOCH FROM order_approved_at - order_purchase_timestamp) AS INTERVAL)))) / 3600 ...
Error (database error): cannot cast type numeric to interval
Write the corrected query. Answer with the query in one ```sql code block, and nothing else.
```

The answer was `SELECT EXTRACT(EPOCH FROM (AVG(order_approved_at - order_purchase_timestamp))) / 3600 ...`, which ran: 10.42 hours on average between purchase and approval. Feedback works because it is **specific**: the error names what is wrong. At temperature 0, "wrong, try again" would get the same query back, because the model would read nearly the same text.

**Which failures go back to the model.** A reply without SQL (or one cut off at the token limit); a refusal by the check (its reason names the table or function that is not allowed); a database error; a timeout (the message says the query was too slow). **Not** a connection error (wrong password, database down): no new query can fix that, so the loop stops at once. A result cut at the row limit is not an error: the query worked.

**How often each try worked.** With the product's prompt, on the twenty questions and the ten of the dialect probe: the first try ran for **28 of 30** questions; both failures (the cast above, and a date written as `'2018-05-14' - INTERVAL '6 DAYS'`, which PostgreSQL reads as an interval and refuses) ran at the second try (**2 of 2**). The third try was never needed. With the prompt that named MySQL, the second try worked for **0 of 3**, and the third for **0 of 3**: the model sent the same `DATE_FORMAT` query three times.

**Why the repair failed there.** Every request still began with the system prompt "The database is MySQL. Write MySQL SQL only." The error said `function date_format(...) does not exist`; from the model's point of view, MySQL has that function, so the error made no sense, and it wrote what the prompt asked for. And the `GROUP_CONCAT ... SEPARATOR` query was refused by the check with `the query could not be parsed: Expecting ). Line 3, Col: 68.`, which tells the model where sqlglot got stuck, not what to change. A repair can only use what the error says and what the prompt believes. When the prompt itself is wrong, or the error is vague, more tries repeat the same mistake. That is why three tries are enough: in our runs every repair that worked, worked at the second try.

### 7. What the loop cannot repair

The loop reacts to errors. A query that **runs** produces no error, so it is never repaired, however wrong it is. Three cases from our runs:

- "What are the five product categories, by their English names, with the most items sold?" The model counted `COUNT(DISTINCT oi.order_id)`: orders, not items. The table looked perfect: five categories with big numbers (bed_bath_table 9,417). The right count of items is 11,115, and the order of the last two categories is different.
- "How many days pass on average between purchase and delivery?" One version wrote `EXTRACT(DAY FROM AVG(...))`. In PostgreSQL, subtracting two timestamps gives an **interval** (a length of time in days, hours, minutes and seconds), and `EXTRACT(DAY FROM interval)` takes only its days part: 12, not 12.5. A dialect detail that runs.
- In the dialect probe, "on a Saturday or a Sunday" became `EXTRACT(DOW ...) IN (0, 1)`. In PostgreSQL `DOW` (day of week) counts Sunday as 0 and Monday as 1, so the query counted Sundays and Mondays: 28,156 orders instead of 22,847.

Even a repair can change the meaning while fixing the error: the query for "orders in the week of 2018-05-14, day by day" was repaired into one that ran, but counted the seven days that **end** on 14 May instead of the week that starts then. And a zero is not an error: "the last 7 days" with `CURRENT_TIMESTAMP` gave 0, and nothing complained.

Researchers have tried to go further. *Teaching Large Language Models to Self-Debug* (Xinyun Chen and others, 2023) lets the model explain its own code and look at the results of running it, even without an error message; on Spider (the benchmark of this phase's paper, part 8), where there are no tests to say whether a query is right, that improved the base model by 2 to 3 points. The honest lesson for us: a repair loop fixes queries that do not run. Queries that run but answer another question are found by an exam that compares results (the next page), by better context ('The schema as context'), and by showing the person the query and the row count so they can judge ('Numbers you can trust: tables and charts').

### 8. How version one did, on twenty questions of our own

**Why not the question library?** The 87 verified questions of the SQL phases become the exam in 'An exam made of your own queries'. If we tried version one on them now, we would see which questions fail and, without meaning to, write the prompt to fix exactly those. The exam would then measure how well we remember it, not how well the system works on new questions. This is the same rule as keeping a test set apart from training in machine learning. So this page uses a small set of its own: [`questions.json`](../../labs/108-text-to-sql-version-one/questions.json), twenty questions, each with a query we wrote and checked by hand. **This set is not the exam**, and twenty questions are too few to rank two prompts: 'Is the difference real?' showed that even 60 questions only see gaps of about 10 to 15 points.

**How a table is called right.** The script compares the final table with the table of our query: the same number of rows, and every column of our answer appears with the same values among the model's columns. Column names, the order of rows and columns, and extra columns are ignored; numbers are rounded to 2 decimals. Where a question allows two readings, a second query is accepted too (the average delivery time in exact days or in whole calendar days: 12.56 or 12.50). We read every table the code did not accept, and wrote down whether it was right in another shape (the month as `11` instead of `2017-11-01`) or which kind of mistake it was, in [`readings.json`](../../labs/108-text-to-sql-version-one/readings.json).

**Version one: 15 of 20 right**, all 15 on the first try. All 20 queries ran; none needed a repair. The five mistakes:

| Question | Kind of mistake | What the query did |
|---|---|---|
| How many different people have ever placed an order? | misunderstood word | counted visitors in the made-up `events` table, with an invented event type: 0 |
| The five categories with the most items sold | misunderstood word | counted orders, not items |
| Orders in the last 7 days | date: ignored the shop's today | `CURRENT_TIMESTAMP - INTERVAL '7 DAYS'`: 0 |
| Average days from purchase to delivery | misread the question | one row per order, no average |
| Orders that arrived after the estimated delivery date | the meaning of the data | compared times: an order delivered at 15:00 on the promised day counted as late (7,827 instead of 6,535) |

The last one deserves a word. `order_estimated_delivery_date` holds a day at midnight. "Late" means delivered on a **later day**, which is how 'The first prediction' labeled late orders; a comparison of timestamps calls 1,292 orders delivered on the promised day late. Nothing in a list of column names can tell the model that. Look at what is **not** in the table: no wrong column names, no wrong dialect, no syntax errors. The model writes valid PostgreSQL easily; what it gets wrong is the **meaning** of words and columns. That is the job of the next pages.

**The variants**, each changing one thing (one run each; a second run of version one without the cache gave the same SQL for 20 of 20):

| Variant | Right of 20 | Mistakes, by kind |
|---|---|---|
| version one | 15 | misunderstood word 2, ignored today 1, misread question 1, data meaning 1 |
| no column types | 15 | the same five kinds; one query needed a repair (a column in the wrong table) and was still wrong after it |
| the SQL as enforced JSON | 13 | as version one, plus a wrong join (the city from `geolocation`, which also took 21.2 s in the database), a filter nobody asked for, the `EXTRACT(DAY ...)` detail |
| no dialect line, no today | 14 | today was missing twice (`CURRENT_DATE`), the `EXTRACT(DAY ...)` detail |
| the prompt says MySQL | 16 | all twenty of its queries happened to run on PostgreSQL; the dialect probe (part 3) is where it broke |

Read it with care: 13 to 16 of 20 is a spread that luck alone can produce. What the variants do show is the **kinds**: the same two words ("people", "items") were misunderstood by every variant, and the data trap of late deliveries caught every variant.

**Speed.** A question took 2.78 s from question to table in the median (longest 8.66 s, a long query with two steps), almost all of it the model writing about 47 tokens at 17 tokens per second; the database needed 0.019 s in the median. Asked again, the twenty questions took 2.8 s in all, because every reply came from the cache (part 9).

**The paper of the phase** counts in the same spirit, at a larger scale. *Spider* (Tao Yu and others, EMNLP 2018) has 10,181 questions and 5,693 unique complex SQL queries on 200 databases with several tables, from 138 domains, and tests on databases the model never saw in training. Its best model then reached 12.4% exact matching (the predicted query's parts equal the correct query's parts). Measuring by comparing results instead of query text came later, and is the subject of the next page.

### 9. The result object, the command, and the cache

`ask()` returns an **Answer** (a Python dataclass, a class that only holds named values):

| Field | Meaning |
|---|---|
| `question` | the question in plain English |
| `sql` | the query that ran last, as the safe tool ran it |
| `result` | the safe tool's `SqlResult`: columns, rows, row count, cut or not, error, layer |
| `attempts` | every try: the model's reply, the SQL cut out of it, the error and who raised it (`reply`, `check`, `database error`, ...), the model's seconds, the database's seconds, whether it came from the cache |
| `ok`, `repaired` | a query ran; it ran only after a repair |
| `model_seconds`, `db_seconds` | the time in the model and in the database, all tries together |

The exam of the next page calls `ask()` for every exam question and compares `answer.result` with the verified result; later pages change the prompt and keep the rest.

**The cache.** Every reply goes into `data/text_to_sql/model-cache.jsonl` (a file of JSON lines that git does not keep), through the caching client of 'The eval harness and the gate'. The key of a request is a SHA-256 fingerprint (a short code computed from a text, different for every different text) of the model's name, the path and the **whole** request body: the system prompt with the schema, the question, earlier tries, the temperature, the token limit, and the `response_format`. So a changed prompt, a new column in the database, or a different question is a new key and is really asked; the same request needs no model time. Our cached rerun of the twenty questions took 2.8 s instead of about a minute. A reply from the cache keeps the time it took the first time, so timings stay honest; `--fresh` asks again.

### 10. Design: an assistant that answers analytics questions with SQL

This is the bank question of this page, and the plan of the rest of the phase. The parts, in the order a question meets them:

1. **Route.** Decide whether the question needs the database, the handbook, both or neither ('Documents or database?' measured a model router at 42 of 48).
2. **Understand the question.** Resolve relative dates against an agreed today; if the question is unclear ("best sellers": by revenue or by count?), ask back instead of guessing ('Numbers you can trust: tables and charts').
3. **Give the model context.** The schema (version one: names and types), then what each column means and example rows ('The schema as context'), then solved examples similar to the question ('Examples that fit the question'). With hundreds of tables, first pick the tables that matter for the question (**schema linking**), so the prompt stays small.
4. **Generate** one query in the named dialect, in a format code can extract.
5. **Validate and run safely**: parse, allow-list, read-only account, read-only transaction, timeout, row limit ('A safe SQL tool'); ideally on a replica (a copy of the database), so the shop's main database never feels it.
6. **Repair** execution errors with the error text, a small fixed number of times.
7. **Answer with provenance**: the table, the query, the row count and how fresh the data are; numbers come from the result, never from the model's own text ('Numbers you can trust: tables and charts').
8. **Measure** with an exam that compares results, not query text ('An exam made of your own queries'), sort the failures by kind ('Where the SQL goes wrong'), and gate every change on it.
9. **Operate**: cache replies, log every question, query, error and time; watch cost and latency; limit what each user may see (rights per user, the phase 'AI security').

### Key terms

| Term | Meaning |
|---|---|
| **Text-to-SQL** | Turning a question in plain English into a SQL query, running it, and showing the result |
| **Schema** | The description of a database: its tables and their columns (and their types) |
| **information_schema** | The standard set of tables in which a database describes its own tables and columns |
| **Column type** | What kind of value a column holds: text, integer, numeric, timestamp, ... |
| **SQL dialect** | One database's own way of writing SQL: the core is shared, dates, text functions, quoting and limits differ |
| **Transpile** | Translate code from one dialect or language into another; sqlglot transpiles SQL between dialects |
| **The shop's today** | The agreed current date of the data (2018-09-01), used for "last month" and "last week" instead of CURRENT_DATE |
| **Code fence** | Three backticks before and after a block of code, as chat models show code: ```` ```sql ... ``` ```` |
| **Execution error** | An error that comes back when a query runs, such as `column "x" does not exist` |
| **Self-correction** | A model fixing its own output after it is told what was wrong |
| **Repair loop** | Sending the model its query and the error, and letting it try again, a fixed number of times |
| **Interval** | In PostgreSQL, a length of time (days, hours, minutes, seconds), such as the difference of two timestamps |
| **Dialect probe** | Questions chosen to tempt a model into another dialect, to see whether the prompt keeps it on the right one |
| **Schema linking** | Choosing which tables and columns of a big database matter for a question, before writing the query |
| **Baseline** | The first measured version, which every later change is compared with |

### Common mistakes

- Letting the model guess the schema. It invents plausible tables and columns; give it the real ones, read from the database.
- Not naming the dialect. Qwen3-8B happened to write PostgreSQL anyway; with "MySQL" in the prompt it wrote `DATE_FORMAT`, `GROUP_CONCAT` and SQLite's `JULIANDAY`.
- Letting `CURRENT_DATE` stand for "today" on old data: "last month" becomes 0, and a 0 raises no error.
- Trusting the prompt to forbid it: "never CURRENT_DATE or now()" still got `CURRENT_TIMESTAMP`.
- "Wrong, try again" as feedback. At temperature 0 it returns the same query; send the query and the error.
- Repairing without a limit. When the second try fails, the third usually fails the same way.
- Repairing connection errors: no query fixes a wrong password.
- Thinking a query that runs is a right query. 5 of our 20 ran and were wrong, and no error said so.
- Tuning the prompt on the exam's questions. Measure on a set of your own until the exam is fixed.
- Ranking two prompts on twenty questions. 15 against 13 of 20 is inside the luck.
- Comparing tables by their column names or row order when the question did not ask for an order.

### Read more

- The paper of the phase: Tao Yu and others, [*Spider: A Large-Scale Human-Labeled Dataset for Complex and Cross-Domain Semantic Parsing and Text-to-SQL Task*](https://arxiv.org/abs/1809.08887) (EMNLP 2018).
- Xinyun Chen, Maxwell Lin, Nathanael Schärli, Denny Zhou, [*Teaching Large Language Models to Self-Debug*](https://arxiv.org/abs/2304.05128) (2023): the repair loop as a research idea, with Spider among its tests.
- PostgreSQL docs, [*Date/Time Functions and Operators*](https://www.postgresql.org/docs/current/functions-datetime.html): `date_trunc`, `EXTRACT` (with `DOW`, where Sunday is 0), intervals.
- PostgreSQL docs, [*The Information Schema*](https://www.postgresql.org/docs/current/information-schema.html): the `columns` view that `read_schema()` reads.
- [sqlglot](https://github.com/tobymao/sqlglot): the parser of the safe tool, and its `transpile()` between dialects.

## Practice

You look at what the model sees, ask a few questions, watch a repair happen, measure version one on the twenty questions, and run the tests. The code is [`src/orbit/text_to_sql/generate.py`](../../src/orbit/text_to_sql/generate.py), a Python module; its top explains its steps and words. You need the database running (`docker compose -f infra/docker-compose.yml up -d`), the reader account `orbit_reader` from 'A safe SQL tool' (with its password in `.env`), and the tables `events` and `customer_contacts` (step 1 of that page).

### 1. Start the server, and look at what the model sees (2 min)

Start the model server on GPU 0 in a second terminal (it loads Qwen3-8B, about 17 GB, onto the graphics card; wait for "Application startup complete."):

```bash
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
```

(`CUDA_VISIBLE_DEVICES=0` lets the program see only graphics card 0. Our measured runs used another card of the same server, with the same model.) Meanwhile, print the schema exactly as the model will see it:

```bash
uv run python -m orbit.text_to_sql.generate --schema
```

Ours, the first lines:

```
category_translation(product_category_name text, product_category_name_english text)
customer_contacts(contact_id integer, person text, email text, phone text, interests text, friends int4[], profile jsonb)
customers(customer_id text, customer_unique_id text, customer_zip_code_prefix text, customer_city text, customer_state text)
events(event_id bigint, visitor_id text, event_time timestamptz, event_type text, device text, channel text, state text, product_id text, order_id text)
```

Eleven lines, one per table of the safe tool's allow-list, read from `information_schema` as `orbit_reader`. `int4[]` is a list of whole numbers; `timestamptz` is a timestamp with a time zone. Notice what is missing: nothing says that `customer_unique_id` is the person.

### 2. Ask your first questions (3 min)

Ask a question that needs the shop's today, and print the whole system prompt once with `--show-prompt`:

```bash
uv run python -m orbit.text_to_sql.generate --show-prompt "How many orders were placed last month?"
```

Ours, after the prompt:

```
Question: How many orders were placed last month?

Try 1 (model 4.2 s, database 0.012 s): ran
    SELECT COUNT(*) FROM orders WHERE order_purchase_timestamp >= '2018-08-01' AND order_purchase_timestamp < '2018-09-01'

SQL:
SELECT COUNT(*) FROM orders WHERE order_purchase_timestamp >= '2018-08-01' AND order_purchase_timestamp < '2018-09-01'

count
6512
(1 rows, 0.012 s)

Tries: 1, model 4.2 s, database 0.012 s
```

The model used the shop's today: August 2018, 6,512 orders. The SQL is printed as the safe tool ran it (sqlglot writes it back from the tree it checked, so `count(*)` became `COUNT(*)`). Now a question that version one gets wrong:

```bash
uv run python -m orbit.text_to_sql.generate "What are the five product categories, by their English names, with the most items sold?"
```

Ours: five categories from `bed_bath_table | 9417` to `furniture_decor | 6449`, one try, no error. Read the SQL: `COUNT(DISTINCT oi.order_id)` counts orders. The right numbers start with 11,115 items. Nothing in the output warns you; this is the kind of mistake the repair loop cannot see. Try your own questions too. Run the same command twice: the second time the tries say `cached`, and the model time is the time of the first run.

### 3. Watch a repair (2 min)

```bash
uv run python -m orbit.text_to_sql.generate "On average, how many hours pass between the purchase and the approval of an order?"
```

Ours:

```
Try 1 (model 3.7 s, database 0.002 s): database error: cannot cast type numeric to interval
    SELECT EXTRACT(EPOCH FROM (AVG(CAST(EXTRACT(EPOCH FROM order_approved_at - order_purchase_timestamp) AS INTERVAL)))) / 3600 AS average_hours FROM orders WHERE ...
Try 2 (model 3.4 s, database 0.025 s): ran
    SELECT EXTRACT(EPOCH FROM (AVG(order_approved_at - order_purchase_timestamp))) / 3600 AS average_hours FROM orders WHERE ...

average_hours
10.4190943016666667
(1 rows, 0.025 s)

Tries: 2, model 7.1 s, database 0.027 s
```

The first query turned seconds into a number and then tried to turn the number into an interval, which PostgreSQL refuses. The error went back to the model with the query; the second query averages the intervals directly and runs: 10.42 hours. Your first query may differ slightly; at temperature 0 on the same server it should be the same.

### 4. Measure on the twenty questions (2 min)

The lab script [`measure.py`](../../labs/108-text-to-sql-version-one/measure.py) asks every question of [`questions.json`](../../labs/108-text-to-sql-version-one/questions.json) (twenty questions with queries checked by hand; **not** the exam), compares each table with the right one, and saves everything in `runs/`. First see the right answers, then run version one (about a minute) and print the report:

```bash
uv run python labs/108-text-to-sql-version-one/measure.py reference
uv run python labs/108-text-to-sql-version-one/measure.py run --variant v1
uv run python labs/108-text-to-sql-version-one/measure.py report
```

Ours, the report's lines for version one:

```
v1: 15 of 20 right (15 on the first try, 0 after a repair); 5 ran but wrong; 0 no answer
  tries: try 1: 20 of 20 ran
  failed tries stopped by: none
  mistakes: {'misunderstood word': 2, 'date: no shop today': 1, 'misread the question': 1, 'data meaning': 1}
  model seconds per try: median 2.8, 20 tries
```

The kinds of mistakes come from our readings in `readings.json`, which belong to exact queries. If your model writes a different query for a question, the report says `not read yet` for it: read it with `measure.py show v1 q19` and decide yourself. The other variants of theory part 8 run with `--variant json`, `names-only`, `plain` and `mysql-prompt`, and the dialect probe with `probe --variant mysql-prompt`; [`results.md`](../../labs/108-text-to-sql-version-one/results.md) has all our numbers. When you are done, stop the model server with Ctrl+C.

### 5. The tests (1 min)

[`tests/test_text_to_sql_generate.py`](../../tests/test_text_to_sql_generate.py) needs no graphics card and no model: a fake model answers from a list of prepared replies, and a fake safe tool returns an error for chosen queries. The tests check the schema text and the prompt, cutting SQL out of fences and JSON, a repair after a database error and after a refusal by the check, a reply without SQL, giving up after three tries, no repair for a connection error, and the cache. Two tests use the real database and are skipped (`s`) when it or the reader account is missing:

```bash
uv run pytest -q tests/test_text_to_sql_generate.py
```

Ours: `24 passed in 0.50s` (with the database and the reader account).

### What you built

- **Text-to-SQL, version one**, [`src/orbit/text_to_sql/generate.py`](../../src/orbit/text_to_sql/generate.py): `read_schema()` (tables and columns from `information_schema`), `system_prompt()` (dialect, the shop's today 2018-09-01, the reply format, the schema), `extract_sql()` (a ```sql fence or a JSON object), `ask()` with the repair loop (3 tries, errors sent back word for word, no repair for connection errors), the result objects `Answer` and `Attempt`, a reply cache, and the command `python -m orbit.text_to_sql.generate`.
- The lab [`labs/108-text-to-sql-version-one/`](../../labs/108-text-to-sql-version-one/): twenty questions of your own with checked queries, a dialect probe of ten questions, five variants of the prompt, readings of every answer the code did not accept.
- 24 tests in [`tests/test_text_to_sql_generate.py`](../../tests/test_text_to_sql_generate.py).
- Measured: 15 of 20 right with version one, all at the first try; the first try ran for 28 of 30 questions and both repairs worked at the second try; with a prompt that named MySQL, 3 of 10 probe queries failed and 0 of 3 were repaired; 2.78 s per question in the median, 0.019 s of it in the database.
- What comes next: 'An exam made of your own queries' splits the question library into an exam and solved examples, and measures `ask()` on the exam by comparing results.

## Quiz after

All 10 questions are about what you did and saw. A few words used below: **text-to-SQL** turns a question in plain English into a SQL query and runs it; the **schema** is the list of a database's tables and columns; a **SQL dialect** is one database's own way of writing SQL; the **repair loop** sends the model its query and the error and lets it try again; the **shop's today** is the agreed date of the data, 2018-09-01. Answer all 10 first, then check them in [Answers: quiz after](#answers-quiz-after).

**1.** What does version one show the model about the database?

- A. Every row of every table, so the model can find the answer itself
- B. The question library's 87 solved queries
- C. The names of the allowed tables and of their columns, with the columns' types, read from `information_schema`; no descriptions, no example rows, no example queries
- D. Nothing; the model knows the Olist database from its training

**Your answer:**

**2.** Why does the prompt fix "today" at 2018-09-01?

- A. Because PostgreSQL cannot read dates after 2020
- B. Because the shop's data end in 2018: with `CURRENT_DATE`, "last month" is a month of 2026 and the answer is 0, which looks like an answer and raises no error
- C. Because the model was trained in 2018
- D. Because 1 September is the first day of the Olist data

**Your answer:**

**3.** With a prompt that said "The database is MySQL", the model wrote `DATE_FORMAT(order_purchase_timestamp, '%Y-%m')`. PostgreSQL answered `function date_format(...) does not exist`. What happened in the repair loop, and why?

- A. The second try wrote `TO_CHAR` and ran, because the error was clear
- B. The safe tool translated the query into PostgreSQL by itself
- C. The loop stopped at once, because a missing function is a connection error
- D. All three tries sent the same query: every request still began with "MySQL only", so from the model's point of view the function exists and the error made no sense

**Your answer:**

**4.** Which failures does `ask()` send back to the model for another try?

- A. Only replies without SQL
- B. Every failure, including a wrong password for the database
- C. None: the first query is always final
- D. A reply without SQL or cut off at the token limit, a refusal by the check, a database error and a timeout; not a connection error, which no new query can fix

**Your answer:**

**5.** For "the five categories with the most items sold", the model counted `COUNT(DISTINCT order_id)`: orders, not items. What did the repair loop do about it?

- A. Nothing: the query ran without an error, and the loop only reacts to errors; a query that runs but answers another question is never repaired
- B. It sent the query back, because the numbers were too small
- C. It asked the model to explain its query, and the model found the mistake
- D. It refused the query, because `DISTINCT` is on the deny-list

**Your answer:**

**6.** The twenty questions were asked with the SQL in a code fence and with the SQL in an enforced JSON object. What came out?

- A. JSON failed on half of the questions, because SQL cannot be written inside JSON
- B. The fence failed on half of the questions, because the model forgot the backticks
- C. Both gave usable SQL for 20 of 20; the fence 15 right answers and JSON 13, a difference twenty questions cannot call real; JSON replies were shorter and faster; the fence was kept because the SQL stays readable and needs nothing from the server
- D. JSON was right 20 times of 20

**Your answer:**

**7.** Why does this page measure on twenty questions of its own and not on the question library?

- A. The library becomes the exam of the next page; looking at its failures now would lead us to tune the prompt to the exam, and the exam would then measure our memory of it, not the system on new questions
- B. Because the library's queries do not pass the safe tool
- C. Because the library has no questions about orders
- D. Because twenty questions give a more precise score than 87

**Your answer:**

**8.** The second run of the twenty questions took 2.8 s instead of about a minute. Why, and when would the model be asked again?

- A. Every reply came from the cache, whose key is a fingerprint of the model's name and the whole request; a changed prompt, a new column in the schema or a different question makes a new key and is asked again (and `--fresh` asks everything again)
- B. The model got faster after warming up
- C. The database kept the results in memory
- D. The cache stores answers by question id, so nothing is ever asked again until the file is deleted

**Your answer:**

**9.** A query for the average delivery time was `SELECT EXTRACT(DAY FROM AVG(delivered - purchased)) ...` and returned 12, while the right answer is about 12.5. Why?

- A. Because the average was taken over the wrong orders
- B. The difference of two timestamps is an interval, and `EXTRACT(DAY FROM interval)` keeps only its days part, dropping the hours: a dialect detail that runs without an error, so no repair happens
- C. Because PostgreSQL rounds every average to a whole number
- D. Because the row limit cut the answer

**Your answer:**

**10.** On the twenty questions, version one got 15 right, the version without a dialect line 14, and the JSON version 13. What can you conclude?

- A. Version one is clearly the best prompt, by two points
- B. Not which prompt is better: gaps of one or two questions in twenty are inside the luck; what the runs show is the kinds of mistakes (the same misunderstood words and the late-delivery trap in every variant)
- C. That the dialect line makes the model worse
- D. That twenty questions are enough for the exam

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Text-to-SQL:** a model turns a question in plain English into a SQL query, which code runs on a database.
- **Schema:** the tables and columns of a database. **SQL dialect:** one database's own way of writing SQL.
- **Repair loop (self-correction):** the model gets its query and the error back and writes the query again.

**1. Design an assistant that answers analytics questions by writing SQL.**

*Think of the path of one question: route, context, generate, validate and run safely, repair, answer with the query, measure, operate.*

**2. What is a SQL dialect, and why does it matter for text-to-SQL?**

*Think of dates and limits written differently, a function that exists in two dialects with two meanings, and what a model writes when nobody names the database.*

**3. How does a repair loop work, and what are its limits?**

*Think of a stateless server, the error word for word, a fixed number of tries, which errors not to repair, and the query that runs but is wrong.*

**4. How do you get reliable code out of a model's reply: a code block or structured output?**

*Think of what you measured: how often each gave usable SQL, how fast, how readable, and what each needs from the server.*

**5. Your text-to-SQL system returns a number that looks fine but is wrong. How would you find out, and what would you do?**

*Think of an exam that compares results, the kinds of mistakes, and showing the person the query and the row count.*

**6. How do you handle questions with relative dates, such as "last month"?**

*Think of whose "today", where it is written, and what to do when the model ignores it.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the question below. Ask it yourself. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 385 | Design a text-to-SQL analytics assistant: an assistant that answers questions about the company's data by writing SQL | [Interview question 1](#answers-interview-questions), [Theory, parts 1, 6, 7 and 10](#1-what-text-to-sql-is) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 108 | [Text-to-SQL, version one](phase-10-text-to-sql/108-text-to-sql-version-one.md) | Build | 7/10 | 9/10 | 2027-04-03 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 4 of the practice (put the next free number in the first column):

```
| N | 108 · Text-to-SQL, version one | Qwen3-8B writes SQL from table and column names (with types), PostgreSQL named, today 2018-09-01, code fence, safe tool, repair loop of 3 tries; 20 own questions with hand-checked SQL (not the exam), 1 run, temperature 0 | 15 of 20 right, all at the first try; first try ran for 28 of 30 questions (20 + 10 dialect probe), both repairs worked at try 2; 2.78 s per question (database 0.019 s) | JSON format 13/20, no types 15/20, no dialect line and no today 14/20; prompt naming MySQL: 3 of 10 probe queries failed (DATE_FORMAT, JULIANDAY, GROUP_CONCAT), 0 of 3 repaired | uv run python labs/108-text-to-sql-version-one/measure.py run --variant v1; ... report; ... probe --variant mysql-prompt |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git add -A
git commit -m "Iteration 108: Text-to-SQL, version one"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'A safe SQL tool', theory part 5: tables are on an allow-list of eleven (the nine shop tables, `events`, `customer_contacts`), only in the schema `public`, and PostgreSQL's own tables (`pg_catalog`, `information_schema`) are not on it, because any account may read them. On this page `read_schema()` reads `information_schema.columns` with its own fixed query, outside the check, precisely because the check refuses it for the model.
*Why not the others:* B: reading can still leak what should not be seen (the list of accounts, all settings); that is why the allow-list exists. C: names with underscores are fine; `order_items` has one. D: the check refuses it first, and the reader account could in fact read most of the catalog, as that page's demo showed.

**2. A.** Taught in 'A safe SQL tool', theory part 9: `database error` is the layer for an honest mistake in the query, such as a wrong column, as opposed to `account`, `read-only transaction` or `timeout`. The message, with PostgreSQL's hint when there is one, is written for a model to act on; this page's repair loop sends it back to the model.
*Why not the others:* B: a refused write is `account` (SQLSTATE 42501). C: a query stopped by the time limit is `timeout` (57014). D: a database that cannot be reached is `connection`.

**3. B.** Taught in 'Documents or database?', theory part 4: RAG got 5 of 23 right, all of them single lookups, and none of the 18 totals, counts, largest values or averages. Search returns similar chunks, not all the rows, and a model adds badly even when it sees every row. The database computes such answers exactly; this page lets the model write the query instead of the answer.
*Why not the others:* A: the pages held the numbers, but search reached only a part of the rows (a median coverage of 33%). C: the totals are exactly where it failed. D: the model read the chunks and answered; it answered wrong.

**4. D.** Taught in 'Documents or database?', theory part 8: the intent of a question is where its answer lives, and a router reads the question, decides the intent and sends it to the right tool, like the sorting desk of a post office. In the design of theory part 10, routing is the first step before text-to-SQL.
*Why not the others:* A: that is a network router, another meaning of the word. B: a list of answered questions is a log. C: a model that checks answers is a grader ('A model as the grader').

**5. C.** Taught in 'Structured output', theory part 5: constrained decoding guarantees the shape, not the truth, and an answer cut off at `max_tokens` ends in the middle of the JSON. This page's JSON variant got usable SQL 20 times of 20, and still 7 of the 20 queries answered the wrong question.
*Why not the others:* A: a value can be the wrong one of the allowed ones. B: the cut-off is the one thing it cannot prevent; check `finish_reason`. D: the server really enforces it, token by token.

**6. D.** Taught in 'Structured output', theory part 1 and part 6: chat models show code in fences, 13 of 16 answers began with ```` ```json ````, and `find_json()` cuts the JSON out before reading it. This page does the same for SQL: `extract_sql()` takes the query out of a ```` ```sql ```` fence.
*Why not the others:* A: JSON may contain line breaks between its parts. B: the server adds nothing; the model writes the fence. C: Pydantic reads numbers fine.

**7. D.** Taught in 'Messages, roles and the context window', theory part 1: a stateless server keeps nothing between requests, so the conversation lives in the app and every request carries all of it. The repair loop of this page relies on it: the second request carries the question, the model's own first reply and the error.
*Why not the others:* A: the server keeps nothing at all. B: the server stays running; only the requests carry the memory. C: the weights do not change while the model answers.

**8. C.** Taught in 'The eval harness and the gate', theory part on the cache: same request in, same reply out, which hides the variation between runs (so `--fresh` asks again and 'Is the difference real?' repeats runs on purpose), and the key trusts the model's name. This page uses the same caching client, with its own file.
*Why not the others:* A: replies of any length are stored. B: a cached reply is the same reply the model gave. D: deleting the file only costs time; keeping it is the point.

**9. B.** Taught in 'Is the difference real?': with 60 paired questions, a gap of about 10 points (6 questions) is seen reliably when 8% of cases flip, about 15 points when 18% flip; a 2-point gap needs about 1,562 cases. This page has twenty questions, so its 15 against 13 says nothing about which prompt is better.
*Why not the others:* A: one question in 60 is well inside the luck. C: no rule needs exactly 50 points. D: 60 questions do show big differences.

**10. C.** Taught in 'Meet the data: load the shop into Postgres', theory: Olist gives a new `customer_id` to every order, so `customers` has as many rows as `orders`; the person is `customer_unique_id`, 96,096 people. On this page the model misunderstood exactly this word: "different people" became visitors of the made-up `events` table, or `customer_id`.
*Why not the others:* A: 99,441 counts orders, one customer id each. B: the same, through the orders. D: sellers sell; they are not the people who ordered.

### Answers: quiz after

**1. C.** `read_schema()` reads the tables of the safe tool's allow-list and their columns with types from `information_schema.columns`, and `schema_text()` writes one line per table. Descriptions and example rows come in 'The schema as context', solved examples in 'Examples that fit the question'.
*Why not the others:* A: the rows are what the database is for; a million rows of `geolocation` would not even fit in a prompt. B: the library is the exam; this page does not look at it. D: the model has never seen our database; without the schema it would guess names.

**2. B.** The Olist orders end in 2018 (the last full day is 29 August); our server's calendar says 2026. "Last month" with `CURRENT_DATE` found 0 orders, an answer that looks real. With 2018-09-01 as the shop's today, "last month" is August 2018: 6,512 orders.
*Why not the others:* A: PostgreSQL handles any date. C: the model's training date has nothing to do with the data's last day. D: the data begin in September 2016; 1 September 2018 is chosen because the data end shortly before it.

**3. D.** The system prompt is part of every request, so it still said "MySQL only" at every repair. The model had good reason, from its point of view, to believe `DATE_FORMAT` exists, and sent the same query three times: 0 of 3 repairs worked at the second try, 0 of 3 at the third. A repair can only use what the error says and what the prompt believes.
*Why not the others:* A: that would have been the hoped-for repair; it did not happen. B: the safe tool checks and runs; it never rewrites a query into another dialect (it writes back the same query from the checked tree). C: it was a `database error`, which the loop does repair; a connection error is a failed login or a database that is down.

**4. D.** `ask()` repairs what a new query can fix: no SQL in the reply (or a reply cut off at `MAX_TOKENS`), a refusal by the check (its reason names what is not allowed), a database error and a timeout. A connection error stops the loop at once. A result cut at the row limit is not an error.
*Why not the others:* A: database errors are the main thing it repairs. B: a wrong password stays wrong whatever the model writes. C: the loop gives up to three tries.

**5. A.** The query ran, returned five plausible rows, and raised no error, so there was nothing to send back. Five of version one's twenty answers were like this. Such mistakes are found by comparing results with a verified answer (the exam), prevented by better context, and made visible by showing the query to the person.
*Why not the others:* B: the loop does not judge numbers; it has no idea what they should be. C: that is the Self-Debugging idea from research; version one does not do it. D: `DISTINCT` is ordinary SQL; the deny-list holds dangerous functions.

**6. C.** Both formats gave usable SQL every time; the fence 15 right and JSON 13, which twenty questions cannot separate. JSON replies had 32.5 tokens in the median against 46.5 and took 1.9 s against 2.7 s, because the query is written on one line inside a JSON string. The fence keeps the SQL readable and needs no constrained decoding from the server.
*Why not the others:* A: SQL fits in a JSON string; all 20 JSON replies were usable. B: all 20 fenced replies were usable. D: 13 of 20.

**7. A.** The library is the exam of 'An exam made of your own queries'. Looking at its failures now would steer the prompt towards those questions, and the exam would no longer measure work on new questions, as a test set looked at during training stops measuring anything.
*Why not the others:* B: all 87 pass the safe tool ('A safe SQL tool'). C: the library has many questions about orders. D: fewer questions give a less precise score; twenty only show the kinds of mistakes.

**8. A.** The caching client keeps every reply under a SHA-256 fingerprint of the model's name, the path and the whole request body (the system prompt with the schema, the conversation, the temperature, the token limit, the format). The same request needs no model time; anything that changes what the model reads is a new key.
*Why not the others:* B: a model does not get faster per request after warming up by anything like 20 times. C: the database took 0.019 s per question anyway; the minute was the model's. D: the key is the whole request, not an id; a changed prompt is asked again.

**9. B.** In PostgreSQL `timestamp - timestamp` is an interval such as `12 days 13:23:00`, and `EXTRACT(DAY FROM ...)` returns its days field, 12. To get days with fractions, take `EXTRACT(EPOCH FROM interval) / 86400` (seconds divided by the seconds of a day). The query is valid, so the loop sees nothing to repair.
*Why not the others:* A: it used the delivered orders, as asked. C: PostgreSQL's averages keep their fractions (12.5582... with `EXTRACT(EPOCH ...)`). D: the answer was one row.

**10. B.** With twenty questions, one or two answers are luck ('Is the difference real?': even 60 questions see only gaps of about 10 to 15 points). The kinds of mistakes are the lesson: "people" and "items" were misunderstood and the late-delivery trap caught every variant, which points at the next page's work on meanings, not at the dialect line.
*Why not the others:* A: two questions of twenty is inside the luck. C: 14 against 15 says nothing either way, and the dialect probe showed what a wrong dialect line costs. D: the exam is built from the library on the next page.

### Answers: interview questions

#### 1. Design an assistant that answers analytics questions by writing SQL.

I would follow one question through the system. **Route** first: does the answer live in the database, the documents, both or neither? A model with structured output did that at 42 of 48 in our lab. **Understand** the question: resolve relative dates against an agreed "today" of the data, and ask back when the question has two readings ("best sellers" by revenue or by count). **Context:** the schema read from the database (names and types), then a data dictionary with what each column means, a few example rows, and a handful of solved examples similar to the question; for a big warehouse, first pick the relevant tables (schema linking) so the prompt stays small. **Generate** one query in the named dialect, in a format code can extract (we used a ```sql fence; enforced JSON worked as well). **Validate and run safely:** parse it, allow-list tables, deny dangerous functions, run it as a read-only role in a read-only transaction with a timeout and a row limit, on a replica. **Repair** execution errors by sending the query and the error back, at most two or three times; in our runs every successful repair worked at the second try.

Then the parts that make it trustworthy: **answer with provenance** (the table, the SQL, the row count, the data's freshness; numbers come from the result, never from the model's prose), and **measure** with an exam of verified questions that compares results, not SQL text, with failures sorted by kind and a gate on every prompt change. Our version one got 15 of 20 own questions right; all 20 queries ran, and the 5 wrong ones were meaning mistakes (people vs visitors, items vs orders, a date ignored, a missing average, "late" as a later day), which is why context, not syntax, is where the work goes. Finally **operate**: cache replies, log question, query, error and timing, watch cost and latency (ours: 2.8 s per question, almost all model time), and enforce per-user permissions in the database, not in the prompt.

#### 2. What is a SQL dialect, and why does it matter for text-to-SQL?

A dialect is one database's own way of writing SQL. The core (`SELECT`, `JOIN`, `GROUP BY`) is shared; dates, text functions, quoting and limits differ: PostgreSQL writes `TO_CHAR(t, 'YYYY-MM')` and `LIMIT 3`, SQL Server `FORMAT(t, 'yyyy-MM')` and `TOP 3`, MySQL `DATE_FORMAT(t, '%Y-%m')`, SQLite `STRFTIME`. A model learned from all of them and writes the most likely one unless told. We measured it: Qwen3-8B wrote PostgreSQL even with no dialect line, but with a prompt that said MySQL it wrote `DATE_FORMAT`, `GROUP_CONCAT ... SEPARATOR` and even SQLite's `JULIANDAY`, and 3 of 10 probe queries failed. So the prompt names the database and gives a few concrete words of it.

Two subtler traps: functions that exist in several dialects with different meanings run and return wrong numbers (day-of-week numbering: in PostgreSQL `DOW` 0 is Sunday; our model's "Saturday or Sunday" counted Sundays and Mondays, 28,156 instead of 22,847), and details such as `EXTRACT(DAY FROM interval)` dropping the hours. Tools help: a parser for the target dialect refuses what it cannot read, and sqlglot can transpile between dialects, but the meaning traps need an exam that compares results.

#### 3. How does a repair loop work, and what are its limits?

Run the query; if the check refuses it or the database returns an error, send the model its own reply and a message with the query and the error word for word, and ask for a corrected query; stop after a fixed number of tries (we use 3). The model server is stateless, so each repair request carries the whole conversation. Repair what a new query can fix (no SQL in the reply, a check refusal, a database error, a timeout), not connection errors. Feedback must be specific: "try again" at temperature 0 returns the same query.

Limits, all seen in our runs. It only reacts to errors: a query that runs but answers another question (orders instead of items) is never repaired; 5 of our 20 answers were like that. A repair can change the meaning while fixing the error (a "week of 14 May" became the week ending on the 14th). It cannot overcome a wrong belief in the prompt: with "MySQL" in the system prompt, 0 of 3 failed queries were repaired at the second or third try. Vague errors (a parser's "Expecting )") give the model little to work with. And it costs a model call per try. In practice: the first try ran for 28 of 30 questions, both repairs worked at try 2, and a third try never helped.

#### 4. How do you get reliable code out of a model's reply: a code block or structured output?

Two options: ask for the code in a fenced block and extract it with a regular expression (with a fallback for a bare `SELECT`), or have the server enforce a JSON object like `{"sql": "..."}` with constrained decoding. We measured both on the same 20 questions: both gave usable SQL 20 of 20 times; the fence got 15 right answers and JSON 13 (not a real difference on 20); JSON replies were shorter (32.5 vs 46.5 tokens) and faster (1.9 vs 2.7 s), because the query sits on one line inside a JSON string.

I kept the fence: the SQL stays readable in logs and can be pasted into a SQL client, there is no escaping of quotes and newlines, and it needs no support from the model server. Structured output wins when the reply carries several fields (the SQL plus a clarifying question plus an explanation), or with a model that rambles. Either way the extracted code is validated before it runs, a reply without code goes back to the model, and a reply cut off at the token limit is treated as no code.

#### 5. Your text-to-SQL system returns a number that looks fine but is wrong. How would you find out, and what would you do?

You cannot find it from errors: it ran. You find it by comparing results with verified answers: an exam of real questions with checked SQL, where a generated query passes when its result equals the verified result. Then read the failures and sort them by kind; ours were misunderstood words (people vs visitors, items vs orders), a date rule ignored, a missing aggregation and a data meaning ("late" means a later day, not a later timestamp). Each kind has its own fix: column descriptions and example rows for words and meanings, solved examples for patterns, code checks for rules (refuse `CURRENT_DATE` on historical data), and a clarifying question for real ambiguity.

In the product, make wrong numbers visible: show the query, the row count and the definitions used with every answer, so a person can see "COUNT(DISTINCT order_id)" under a question about items; add sanity checks (a 0, or a total far from last month's, gets a warning). And measure every prompt change on the exam before shipping it, with enough questions to tell a real gain from luck.

#### 6. How do you handle questions with relative dates, such as "last month"?

First decide whose "today" it is. For live data it is the real date in the user's time zone; for a historical dataset, like our shop whose data end in 2018, it is an agreed date of the data: we fixed 2018-09-01, so "last month" is August 2018. Put it in one place in code and in the prompt, with the rule "use this date for today, last week, last month; never CURRENT_DATE or now()". Prefer half-open ranges (`>= '2018-08-01' AND < '2018-09-01'`) for whole periods.

Then do not trust the prompt alone: in our run the model still wrote `CURRENT_TIMESTAMP` for "the last 7 days" and got 0. Enforce it in code: refuse or rewrite `CURRENT_DATE`, `CURRENT_TIMESTAMP` and `now()` before the query runs, or pass the date as a value. Define the ambiguous phrases once ("last week": the last seven days, or the last calendar week?) and show the resolved dates with the answer, so the person sees which period was counted.

<!-- nav:start -->
**Previous:** [107 · A safe SQL tool](107-a-safe-sql-tool.md) · **Next:** [109 · An exam made of your own queries](109-an-exam-made-of-your-own-queries.md) · [Phase 10: Ask the data](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Orbit has a console, with three tabs to click.* (The Orbit console, in 13 iterations)
<!-- nav:end -->
