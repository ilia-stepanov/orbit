# 110 · The schema as context

`AI` · `Build` · [Phase 10: Ask the data](README.md) · 30 minutes

**Goal:** describe the shop's database to the model properly, and measure what each part of the description is worth. Write a data dictionary (what every table and column means, the values of the short lists, the shop's business definitions), build the schema part of the prompt from it in five layers (names, descriptions, sample rows, value lists, definitions), count the tokens each layer costs, and run the exam after each layer.

**You will learn:** what a schema, a data dictionary and a column description are, and why names alone mislead a model; what sample rows show and what they cost, and why real personal data must never go into a prompt; why a list of the allowed values of a column stops a whole family of silent mistakes; what a business definition is and where ours come from; what context engineering and the context budget are; how an ablation (taking parts away one at a time) shows what each part of a prompt is worth; which layer helped most, which cost most, and whether more context ever hurt; and how to answer "What do you put into the context of a model, and why?" in an interview.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **uv:** the tool that installs Python and the libraries the project needs; `uv run python ...` runs a Python file with them ('Setup and first LLM call').
- **SQL, query, PostgreSQL:** SQL is the language of databases; a **query** is a question to the database, such as `SELECT count(*) FROM orders`; PostgreSQL is the database that holds the shop's data ('Meet the data: load the shop into Postgres').
- **Prompt, system prompt, token:** the prompt is the text sent to the model; the **system prompt** holds the standing rules; a **token** is a small piece of text, about three quarters of an English word ('Tokens and generation', 'Messages, roles and the context window').
- **The safe tool:** `run_sql()` in `orbit.text_to_sql.safe_sql`: it checks a query with the SQL parser sqlglot and runs it as the read-only account `orbit_reader`, with a time limit and a row limit ('A safe SQL tool').
- **Version one, `ask()`:** the model reads the names and types of the shop's columns and writes one query, which the safe tool runs; on an error it tries again, up to three tries ('Text-to-SQL, version one').
- **The exam:** the 44 questions of the question library kept apart, scored by comparing the result of the generated query with the result of the verified one; version one scored **1 of 44** ('An exam made of your own queries').

> **From Ines, product manager of the assistant:** When a new analyst joins Orbit, Maya spends their first morning explaining our words: revenue is item prices without freight, a person is `customer_unique_id`, a day is a day in São Paulo. The assistant never had that morning, and it shows: one right answer in 44. Let's write those explanations down once, give them to the model, and measure which parts really make the SQL better, because every word in the prompt is paid for at every question, and I do not want to pay for parts that help nobody.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Read the dictionary, look at the layers and their cost, take the exam with them, read a flip | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you saw, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what this page builds on: the exam and how version one failed it ('An exam made of your own queries'), version one itself, the safe tool, and the router lab. Three come from further back, from the pages of 'Questions in SQL' where the shop's words got their meaning: revenue ('Window functions: running totals'), the shop's clock ('Time, dates and missing days') and an active visitor ('Product metrics: active users, retention, churn'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 110` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **query** is a question to the database written in SQL; a **model** here is a language model, a program that writes text; **version one** is the first text-to-SQL system, which shows the model only the names and types of the columns; the **exam** is the 44 library questions it is scored on.

**1.** *(review: 'An exam made of your own queries')* 12 exam questions ask about revenue. What did version one sum in them?

- A. The items' prices in all 12, as the shop defines revenue
- B. `payment_value` from `order_payments` in 9, the price plus the freight in 3, and the items' prices alone in none
- C. The number of orders, in all 12
- D. Nothing: none of the 12 queries ran

**Your answer:**

**2.** *(review: 'An exam made of your own queries')* A later page wants to fix the kind of mistake it saw in the exam's failures. What may it do?

- A. Read the failures to understand the kinds of mistakes, fix a kind in a way that also helps questions it did not read, and never copy an exam query, or a rule written for one exam question, into a prompt
- B. Put the verified SQL of the failed exam questions into the prompt as examples
- C. Change the comparison rules until the failed questions pass
- D. Make a new split of the library, so that the failed questions go to the examples half

**Your answer:**

**3.** *(review: 'An exam made of your own queries')* Version one filtered the visits table `events` on `event_type = 'basket'` and `'session_start'`. What happened?

- A. The safe tool refused the queries, because the values are not on its allow-list
- B. The database returned an error, and the repair loop fixed the value at the second try
- C. Nothing complained: a filter on a value that does not exist matches no rows, so the query ran and returned 0 rows (six exam questions came back with 0 rows)
- D. The model asked which event types exist

**Your answer:**

**4.** *(review: 'Text-to-SQL, version one')* For "orders that arrived after the estimated delivery date", version one compared the two timestamps and counted 7,827 instead of 6,535. Why could no list of column names have prevented it?

- A. Because the column `order_estimated_delivery_date` was missing from the schema
- B. Because "late" means delivered on a later **day**, and `order_estimated_delivery_date` holds a day at midnight; that is a fact about the meaning of the data, which names and types do not carry
- C. Because the model wrote MySQL
- D. Because the query was cut at the row limit

**Your answer:**

**5.** *(review: 'Text-to-SQL, version one')* Why does `read_schema()` read the tables and columns from `information_schema` instead of using a list typed by hand?

- A. The schema then never mentions a column that does not exist, and it follows the database when a column is added
- B. Because the safe tool's check allows `information_schema` for the model
- C. Because a typed list would be too long for the prompt
- D. Because `information_schema` also holds a description of every column

**Your answer:**

**6.** *(review: 'A safe SQL tool')* In the demo, `geolocation` came back cut at 1,000 rows. What does the safe tool's result say then?

- A. `ok = False` and `stopped_by = "timeout"`: the query failed
- B. `ok = True`, `truncated = True` and `stopped_by = "row limit"`: the query worked and only the first rows came back; it is not an error to repair
- C. Nothing: the tool silently drops the rows after the limit
- D. `ok = False` and `stopped_by = "check"`, because big tables are refused

**Your answer:**

**7.** *(review: 'Documents or database?')* That lab put two report tables into the prompt as one whole page of 14,916 tokens. What did it teach about putting more into a prompt?

- A. More text always gives better answers
- B. A whole page cannot fit into the context window of Qwen3-8B
- C. Having every needed row in front of the model was not enough: it got 6 of 23 right and made arithmetic slips, while SQL got 23 of 23
- D. The model refused to read tables

**Your answer:**

**8.** *(review: 'Window functions: running totals')* In the pages of 'Questions in SQL', what is the shop's revenue?

- A. The sum of the item prices, `order_items.price`, of the orders placed in the period, without delivery costs, orders of every status counted: 13,591,643.70 reais in all
- B. The sum of `payment_value`, freight included
- C. The sum of the item prices of delivered orders only
- D. The number of orders times the average price

**Your answer:**

**9.** *(review: 'Time, dates and missing days')* `events.event_time` is a moment stored in UTC. What does `event_time::date` give, and why is it the wrong day for the shop's daily numbers?

- A. The day on the visitor's own clock, which is what the shop uses
- B. An error, because a timestamp with a time zone cannot become a date
- C. The day on the shop's clock, which is right
- D. The day on the UTC clock (or the session's clock): an evening in São Paulo after 21:00 falls on the next UTC day; the shop's day is `(event_time AT TIME ZONE 'America/Sao_Paulo')::date`

**Your answer:**

**10.** *(review: 'Product metrics: active users, retention, churn')* Maya said two dashboards showed two different numbers of active customers. What did that page do about it?

- A. It deleted one of the two dashboards
- B. It averaged the two numbers
- C. It counted only the people who paid
- D. It wrote down one tested definition: a visitor is active on a day when they have at least one event on that day of the shop's clock; with that definition every report gives the same number

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What the model did not know, the data dictionary that tells it, sample rows and their risk, value lists, business definitions, context engineering and its budget, and what each layer was worth on the exam. The code is [`src/orbit/text_to_sql/schema_context.py`](../../src/orbit/text_to_sql/schema_context.py); the dictionary is [`src/orbit/text_to_sql/data_dictionary.toml`](../../src/orbit/text_to_sql/data_dictionary.toml); the reports are in [`evals/reports/`](../../evals/reports/). Every number was measured on our server with Qwen3-8B on one Tesla V100 graphics card at temperature 0 (the model always takes its most likely next token). Every new word is explained the first time it appears.

### 1. What the model did not know

'An exam made of your own queries' left version one at **1 of 44**, and read why. Almost none of the failures were about hard SQL. They were about knowledge that no list of names carries:

- **What a word means.** "Revenue" in this shop is the sum of the items' prices; the model summed `payment_value` (what customers paid, freight included) in 9 of 12 revenue questions. "People" is `customer_unique_id`; the model counted `customer_id`, which is new for every order.
- **Which values a column holds.** The visits table `events` has four event types; the model wrote `'basket'` and `'session_start'`, and the queries returned 0 rows without any error.
- **Which clock a day is on.** The shop's day is a day in São Paulo; the times in `events` are moments in UTC (the world's reference clock). None of the 19 generated queries on `events` used the shop's clock.
- **What period the data cover.** The visits exist only from April to July 2018; the orders end in August 2018.

Think of a new colleague who gets, on their first day, only the list of folder names on the shared drive: `orders`, `order_payments`, `customers`. They will open the folders and guess. A good first day comes with a guide: what is in each folder, what the numbers in it mean, the words the company uses, and a few example files. This page writes that guide for the model.

### 2. Schema, data dictionary, column descriptions

The **schema** is the description of a database: its tables and their columns, with their types. Version one shows it as one line per table:

```
orders(order_id text, customer_id text, order_status text, order_purchase_timestamp timestamp, ...)
```

A **data dictionary** is a document that says, in plain words, what every table and column **means**: what one row of a table stands for (its **grain**: one row per order, per item, per payment), what each column holds and in which unit, which values it may take, and the business rules that every report follows. A **column description** is one line of it about one column. Ours, for two columns that version one misread:

```
customer_id text: the customer record of this order: a NEW customer_id for every order; join customers to get the person (customer_unique_id)
payment_value numeric: the amount of this payment in reais: what the customer paid, delivery costs included; NOT the shop's revenue
```

**Our dictionary** is one file in the package, [`data_dictionary.toml`](../../src/orbit/text_to_sql/data_dictionary.toml). **TOML** is a simple file format for settings and data: `key = "text"`, `[section]` headings, `[[list]]` for one item of a list; Python reads it with its own module `tomllib`, so no new library is needed. A person can read the file like a page of documentation and review a change to it like a change to code. It holds:

| Part | What | How much |
|---|---|---|
| `[shop]` | what the shop is, and the period of the data | 2 lines |
| `[tables.*]` | for every table, what one row is; for every column, a description | 11 tables, 68 columns |
| `values = [...]` | every value of the short lists: order statuses, payment types, review scores, states, event types, devices, channels | 7 lists |
| `personal = true` | the columns that hold data about a person (part 3) | 4 columns |
| `[[definitions]]` | the business definitions (part 5), each with the page it comes from | 14 |

**A dictionary that lies is worse than none.** A description written by hand can drift away from the data: someone adds a status, renames a column. So the command `check` compares the dictionary with the database: every table and column it names must exist, every column of an allowed table must be described, and every value list must be **exactly** the values in the data (a value missing from the list would never be written by the model; a listed value that the data lack would send the model to filter on something that returns 0 rows, the very mistake the list exists to prevent):

```
11 tables, 68 columns, 7 value lists, 14 definitions: 0 problems
```

The schema itself still comes from the database (`read_schema()` of version one); the dictionary only adds words to it, so a column that exists but is not described would be caught by `check`, not hidden.

### 3. Sample rows, and the data that must never go into a prompt

**Sample rows** are a few real rows of each table, shown under its columns. They show the **form** of the values, which descriptions only tell: that a state is written `SP`, that a city is written `sao paulo` in small letters without accents, that `event_time` looks like `2018-04-01 03:00:43+00:00` (the `+00:00` says UTC), that an order id is 32 letters and digits, that `profile` is a JSON object. Ours are three rows per table, read with `SELECT * FROM <table> LIMIT 3` **through the safe tool**, so reading them is as fenced as the model's own queries:

```
events: ...
  sample rows:
    event_id | visitor_id | event_time | event_type | device | channel | state | product_id | order_id
    1 | v0057428 | 2018-04-01 03:00:43+00:00 | page_view | mobile | search | SP | a6621d4ee609f3f917d04c11ca8f0161 | NULL
```

Long values are cut to 40 characters, and a missing value is written `NULL`.

**The cost.** Sample rows are the most expensive layer by far: 2,905 tokens for 33 rows, more than the names, the descriptions and the value lists together (2,095). The reason is the ids. An Olist id such as `e481f51cbdc54678b7cc49136f2d6af7` is 32 characters of hexadecimal (digits and the letters a to f), and the tokenizer of Qwen3-8B cuts it into **28 tokens**, because random letters and digits do not form the common pieces a tokenizer learned; the word `delivered` is 2 tokens. One row of `order_items` holds three such ids.

**The risk: personal data.** A sample row is real data, copied into a prompt. A prompt travels: it goes to a model server (maybe a company's API in another country), it is written into logs and caches (our reply cache keeps every prompt in a file), and a model can repeat what it read in its answer to anyone who asks. So **never put real personal data into a prompt**: names, e-mail addresses, phone numbers, addresses, free text that people typed. **Personal data** is any information about a person who can be identified, directly (a name, an e-mail address) or by combining facts.

Our shop's data are safe on two counts, and the code does not rely on either:

- The Olist data are **anonymized**: the dataset's description says "This is real commercial data, it has been anonymised, and references to the companies and partners in the review text have been replaced with the names of Game of Thrones great houses." Customers appear only as long random ids (`customer_unique_id`), with a city, a state and the first five digits of a postal code; there are no names, e-mail addresses or phone numbers.
- The e-mail addresses and phone numbers of `customer_contacts` are **made up** by `orbit.data.contacts` ('Messy data in SQL').

Still, the dictionary marks four columns `personal = true` (the two typed review texts, the e-mail address and the phone number), and the sample rows show them as `<hidden>`:

```
contact_id | person | email | phone | interests | ...
1 | 1aa661ae7348dd45045b133a4cbc4ca4 | <hidden> | <hidden> | luggage_accessories / telephony / pet... | ...
```

The model learns the **form** of an e-mail address from the description ("capitals, spaces around it, +tags, mistyped providers such as gmial.com"), which is all it needs to write a query that cleans them. The habit matters more than this shop: on real customer data, a sample row is the easiest way to leak a customer into a log. Safer still are sample rows made up to look like real ones, or values taken from the value lists only.

### 4. Value lists

A **value list** is every value that a column with few different values holds. The dictionary has seven:

```
event_type text: the step of the visit; the funnel's steps in order are page_view, add_to_cart (the basket), checkout, payment; values: 'page_view', 'add_to_cart', 'checkout', 'payment'
order_status text: where the order is now; values: 'delivered', 'shipped', 'canceled', 'unavailable', 'invoiced', 'processing', 'created', 'approved'
```

Why a whole layer for this? Because a wrong value is the most silent mistake in SQL. A wrong column name fails with an error, and the repair loop fixes it. A wrong **value** (`'basket'`, `'Delivered'` with a capital, `'São Paulo'` for `SP`) matches no row, and the query returns 0 or a smaller number, which looks like an answer. Three sample rows show only some values (all three of our `events` rows are `page_view`); the list shows all. It is cheap: 199 tokens for all seven lists. It only works for columns with few values: a list of 32,951 product ids would be useless and huge. For a column with many values, the description says how they look instead ("the category in Portuguese; the English name is in category_translation").

### 5. Business definitions

A **business definition** says what a word of the business means in the data. Our fourteen, in the order of the file: revenue, order value, people and customers, items and orders, the shop's clock, months and weeks, delivery and late, active visitors (DAU and MAU), new visitors and retention, churn, sessions and dwell time, funnel and conversion, periods and filters, and the days with no events. Two of them:

```
- revenue: Revenue is the sum of order_items.price of the orders placed in the period: without freight_value, with orders of every status, dated by orders.order_purchase_timestamp. It is never order_payments.payment_value (what customers paid, freight included).
- the shop's clock: The shop's day, week and month are on Brasilia time (America/Sao_Paulo). Order times are already on it: the day of an order is order_purchase_timestamp::date. events.event_time is a moment in UTC: its shop day is (event_time AT TIME ZONE 'America/Sao_Paulo')::date. ...
```

**Where they come from.** Not from the exam. Each one is a rule that the pages of 'Questions in SQL' wrote down and every one of their queries follows, and the file names the page (`source = "Window functions: running totals"`): revenue from 'Window functions: running totals', the clock from 'Time, dates and missing days', active visitors, retention and churn from 'Product metrics: active users, retention, churn', sessions from 'Sessions, streaks and overlaps', the funnel from 'Funnels and pivots'. A company has the same thing under the name **metric definitions** or a **semantic layer**: one written meaning per word, so that two dashboards give the same number ('Product metrics: active users, retention, churn' started with exactly that complaint from Maya).

**The honesty rule of the dictionary.** 'An exam made of your own queries' forbade copying an exam query, or a rule written for one exam question, into a prompt. A definition can break that rule quietly: "for the newsletter question read both true and 'yes'" is a rule for one question dressed as a definition. The test we used for every line: **would the shop's data team write this rule for a new analyst, whatever the question?** "Revenue is item prices" passes: every revenue question in both halves uses it. "Count every day from 1 April to 31 July, including empty ones" would fail: it is the content of one question. Where a rule is general but also helps an exam question by name (the profile's `newsletter` is sometimes the text "yes"; the funnel counts visitor-days unless a question names another unit), we kept it as a general fact about the data and say so here. The rules were written and tuned while asking the **examples half** of the library (part 8), never the exam.

### 6. Context engineering: five layers

The **context** of a model is everything it reads before it writes: here the system prompt (the rules, the schema, the shop's today) and the question. **Context engineering** is the work of choosing what goes into it, in which form, in which order, and what stays out. The name is newer than the idea: prompt writing was always partly this. The point of the word is that the hard part is often not the instructions ("write PostgreSQL") but the **knowledge** the model needs and cannot have: our tables, our words, our values.

`schema_context.py` builds the schema part of the prompt in five layers that add up:

| Layer | What it adds | Example |
|---|---|---|
| 1. names | the tables and columns with types: version one, unchanged | `orders(order_id text, order_status text, ...)` |
| 2. descriptions | what one row of each table is, what each column means, units; the shop and its period | `price numeric: the item's price in reais, without delivery costs` |
| 3. samples | three real rows of each table, personal columns hidden | `1 \| v0057428 \| 2018-04-01 03:00:43+00:00 \| page_view \| ...` |
| 4. values | every value of the seven short lists | `values: 'page_view', 'add_to_cart', 'checkout', 'payment'` |
| 5. definitions | the fourteen business definitions, at the end | `- revenue: Revenue is the sum of order_items.price ...` |

Three decisions about **form**:

- **Layer 1 alone is exactly version one.** `build_context(schema, dictionary, ("names",))` returns the same text as version one's `schema_text()`, character for character; a test checks it. So the exam variant `ctx-names` sends the very prompt of version one, the reply cache answers it, and every other layer is compared with the real baseline, not with a near copy.
- **Without descriptions, one line per table; with them, one block per table**, one line per column, because a description needs room. Value lists and sample rows go under their table either way, so that each layer can also be tried **alone**, next to the names.
- **Definitions last.** They speak about several tables at once ("join customers to count people"), so they come after all tables are introduced, right before the question.

**What `ask()` needed.** The prompt of version one has one slot for the schema. `ask()` and `system_prompt()` got one optional argument, `context=`: a ready schema text that fills the slot instead of the names and types. Without it, everything is as before (the tests of version one and of the exam still pass unchanged). With it, the exam's variants pass the layered text:

```python
answer = ask(question, ctx.client, context=schema_layers_text(ctx, layers), **ctx.ask_settings())
```

### 7. The context budget

Every token of context is paid for at **every** question: the model reads the whole system prompt each time, because the server keeps nothing between requests ('Messages, roles and the context window'). The **context budget** is how many tokens the context may use, and the account of what each part costs of it. `schema_context budget` counts each layer with the tokenizer of Qwen3-8B (only its tokenizer file is loaded: no model, no graphics card):

```
layer            added  schema  prompt
names              336     336     488
descriptions      1560    1896    2048
samples           2905    4801    4953
values             199    5000    5152
definitions        828    5828    5980
```
`added` is what the layer adds, `schema` the schema text with all layers up to it, `prompt` the whole system prompt (the rules of version one, 152 tokens, plus the schema). All five layers make the prompt about **12 times** longer than version one's: 5,980 tokens against 488.

Three things a budget has to respect:

1. **The window.** Qwen3-8B reads at most 40,960 tokens of prompt and answer together. 5,980 fits easily. A warehouse with 500 tables would not: with our rate of about 530 tokens per table, 500 tables need about 265,000 tokens. Then you cannot show everything, and you must first choose the tables that matter for the question (**schema linking**, named in 'Text-to-SQL, version one').
2. **Time.** The model must read every token of the prompt before it writes the first token of its answer; this reading is called **prefill**. [`measure_prefill.py`](../../labs/110-the-schema-as-context/measure_prefill.py) sends each prompt with `max_tokens=1` (read everything, write one token), five times on an idle server: version one's prompt (519 tokens with the chat template and a question) took **0.14 s** in the median, all five layers (6,011 tokens) **1.78 s**; the sample rows alone added 0.72 s. A graphics card reads many tokens at once, so reading is far faster per token than writing (about 15 tokens per second), but it is paid again at every question and at every repair.
3. **Money.** With a paid model, the bill is per token. Read the formula out loud: **cost = tokens per question × questions × price per token**. Worked example, with the 5,492 tokens the layers add and a made-up price of 1 dollar per million input tokens: 5,492 × 10,000 questions a month × 0.000001 = about 55 dollars a month, for the description alone. Small for one assistant, large for a company with many; and a part that helps nobody is pure waste, which is Ines's point.

So a layer earns its place only if the exam says it helps, and a cheap layer that helps a lot beats an expensive one that helps a little. Part 8 measures exactly that.

### 8. The ablation: what each layer was worth

An **ablation** measures a system with one part added (or taken away) at a time, everything else equal, to see what each part is worth. The word comes from medicine, where it means removing tissue; in machine learning it means removing a part of a model or a prompt. Ours keeps everything of version one (the rules, the shop's today, the fence, three tries, the 600-token limit for a reply, temperature 0) and changes only the schema text.

**How it was done, in two halves.**

1. **Development on the examples half.** `run --half examples` (the option this page added) asks the 43 questions of the examples half instead of the exam; then no solved example may be shown, because they are the questions. On it, the full description scored 2 of 43 against 0 of 43 for the names, and its failures showed new mistakes worth a general rule: revenue counted from the visits table `events` (which covers only four months), date ranges invented from the period of `events`, `orders.seller_id` (the seller is on `order_items`), and a date compared with `event_time` (which means midnight UTC). Four lines were added: the grain notes of `orders` and `events`, the filter rule in "the shop's clock", and the definition "periods and filters". The next development run scored **0 of 43**: the two questions it lost failed on unrelated slips (a misplaced `GROUP BY`, a column name), while 3 more queries ran. Two flips is luck (sign test p = 0.5), so we kept the rules, which fix real mistakes, and stopped tuning. That is a lesson in itself: on 43 questions, a development score moves by two questions from noise alone.
2. **The exam, once per layer**, with the final dictionary: the five layers added one by one (`ctx-*`), three layers alone next to the names (`only-*`), and, once the results showed that the sample rows did nothing for their cost, all layers but the samples (`ctx-no-samples`). One run each, at temperature 0 (a fresh rerun of version one gave the same SQL for 44 of 44, 'An exam made of your own queries').

**The scores**, measured with [`meaning_checks.py`](../../labs/110-the-schema-as-context/meaning_checks.py) `table` over the reports:

| Variant | Layers | Strict | Lenient | Ran | Model calls | Prompt tokens per call | Tokens written per call | Model s per question (median) |
|---|---|---|---|---|---|---|---|---|
| `ctx-names` (version one) | names | **1/44** | 1/44 | 36/44 | 67 | 779 | 238 | 12.1 |
| `ctx-descriptions` | + descriptions | 3/44 | 4/44 | 35/44 | 68 | 2,430 | 296 | 13.9 |
| `ctx-samples` | + samples | 1/44 | 1/44 | 34/44 | 72 | 5,297 | 259 | 18.4 |
| `ctx-values` | + values | 2/44 | 2/44 | 34/44 | 73 | 5,462 | 251 | 15.7 |
| `ctx-full` | + definitions (all five) | 3/44 | 3/44 | 29/44 | 82 | 6,412 | 287 | 23.4 |
| `only-samples` | names + samples | 1/44 | 1/44 | 33/44 | 71 | 3,679 | 220 | 14.1 |
| `only-values` | names + values | 1/44 | 1/44 | 35/44 | 65 | 1,043 | 262 | 11.4 |
| `only-definitions` | names + definitions | **4/44** | 4/44 | 31/44 | 74 | 1,689 | 268 | 17.5 |
| `ctx-no-samples` | all but samples | **4/44** | 4/44 | 29/44 | 77 | 3,506 | 273 | 14.8 |

(Prompt tokens per call are counted by the model server: the chat template, the question and any repair turns included, so they are a little larger than the budget of part 7. "Model s" is the median time per question in the model, all tries together.)

**Below the score: did each layer fix what it was written for?** On a hard exam a query can use the right definition and still fail on a window function, so the lab also counts, in the generated SQL, the meaning mistakes of version one (`meaning_checks.py checks`):

| Variant | Revenue questions: summed payment_value / added freight / price only | Queries on `events` with the shop's clock | Questions about people: used the person column | Ran with 0 rows | Reply cut at 600 tokens | Invented values |
|---|---|---|---|---|---|---|
| `ctx-names` | 8 / 3 / 0 of 11 | 0 of 19 | 0 of 4 | 6 | 1 | 13 different (`basket`, `session_start`, `Viewed`, ...) |
| `ctx-descriptions` | 9 / 0 / 2 of 11 | 9 of 19 | 2 of 4 | 0 | 3 | none |
| `ctx-samples` | 1 / 0 / 10 of 11 | 12 of 19 | 2 of 4 | 1 | 1 | none |
| `ctx-values` | 2 / 0 / 9 of 11 | 9 of 19 | 1 of 4 | 2 | 2 | none |
| `ctx-full` | 0 / 0 / **11 of 11** | **14 of 19** | 2 of 4 | 1 | 3 | none |
| `only-samples` | 3 / 6 / 2 of 11 | 0 of 19 | 0 of 4 | 2 | 1 | `basket`, `purchase` |
| `only-values` | 6 / 5 / 0 of 11 | 0 of 19 | 0 of 4 | 4 | 2 | none |
| `only-definitions` | 0 / 0 / **11 of 11** | 11 of 19 | 2 of 4 | 3 | 2 | none |
| `ctx-no-samples` | 0 / 0 / **11 of 11** | 10 of 19 | 2 of 4 | 1 | 1 | none |

Reading the two tables together:

- **The definitions helped most.** Alone next to the names they scored 4 of 44, the best score, for about 900 more tokens per request, and they fixed the meaning mistakes they were written for: revenue with the item prices in 11 of 11 revenue questions (version one: 0), the shop's clock in 11 of 19 queries on `events` (version one: 0). A description had already told the model that `payment_value` is "NOT the shop's revenue", and `ctx-descriptions` still summed it in 9 of 11: a column description reads as a fact about one column, while a definition is a rule for a word of the question.
- **The descriptions were the second best**, 3 of 44 (4 lenient), for 1,560 tokens: every empty result disappeared (6 to 0), the person column was used in 2 of 4 questions about people, and no value was invented.
- **The sample rows cost the most and did the least**: 2,905 tokens and 0.72 s more reading per request. Alone they left the score at 1 of 44 and the model still invented `'basket'` (three rows of `events` all show `page_view`, so they cannot show the other types); added on top of the descriptions they went from 3 to 1 of 44. That loss is two questions, which the sign test cannot call real (p = 0.5), but nothing in the runs says they help. (With samples, 10 of 11 revenue queries used the price, against 2 of 11 with descriptions alone; the text checks cannot say why, and one run cannot tell it from luck.)
- **The value lists were the cheapest fix of a silent mistake**: 199 tokens. Alone the score did not move (not one question flipped), yet every invented value was gone, in every variant that had them.
- **Did more context hurt?** Not on the score in a way the sign test can call real: every step flipped one to three questions. But it never paid for itself either, and it brought costs. The full description, a prompt about 12 times longer than version one's, scored 3 of 44 against 4 for the definitions alone; fewer of its queries ran (29 of 44 against 36), 3 replies were cut at the 600-token limit, the model needed 82 calls instead of 67 and twice the time per question (23.4 s against 12.1; a fresh exam took 1,709 s instead of 1,050), and three of its queries applied the rule of `events` to `orders` (`order_purchase_timestamp AT TIME ZONE ...`, which moves every order 3 hours). The model builds longer, more ambitious queries when it knows more, and longer queries break more often. Research on long prompts says something related: models use what stands at the beginning and the end of a long context better than what stands in the middle (Nelson Liu and others, *Lost in the Middle*, 2023).
- **What the product keeps.** All layers but the sample rows (`ctx-no-samples`, now `DEFAULT_LAYERS` in the code): 4 of 44, the best score with all the meaning fixes (revenue 11 of 11, clock 10 of 19, no invented values, 1 empty result), at 3,074 tokens of system prompt, half of the full description, and with no real row of data in the prompt at all. Against version one it is 3 better and 0 worse, sign test p = 0.25: the best result of the page, and still not proven by 44 questions; part 9 says what that means.

Seven different questions passed in at least one variant, and none in all: at this level, which question passes depends as much on small slips as on the layer.

### 9. Is the gain real?

The step that matters for the product is version one against the layers it keeps: `compare ctx-names ctx-no-samples`. Three questions got better and none got worse:

- "How many events fall on a different date when the day is taken on the UTC clock instead of the shop's clock?" (the definition of the shop's clock, used in both directions);
- "How many events of each step did each month have, one column per step?" (the real event types from the value list, months as first days, the shop's clock);
- "On which day did the shop's running total of revenue pass half of all its revenue?" (revenue as item prices).

The **sign test** of 'Is the difference real?' looks only at the questions that flipped. If both prompts were equally good, each flip would be a coin toss, and the p-value is the chance of a split at least this uneven, in either direction. Read the formula out loud: "p equals two times the sum, for i from 0 to the smaller of the two counts, of n choose i, divided by 2 to the power n", where n is the number of flips and "n choose i", written C(n, i), is the number of ways to pick i of them:

p = 2 × C(3, 0) / 2³ = 2 × 1 / 8 = **0.25**

For the full description (3 better, 1 worse, so n = 4): p = 2 × (C(4, 0) + C(4, 1)) / 2⁴ = 2 × (1 + 4) / 16 = **0.625**. Three coin tosses all landing the same way happens one time in four, in either direction. So, honestly: **on the exam's score, the gain from 1 to 4 of 44 cannot yet be told from luck.** With 44 questions, 'An exam made of your own queries' said only one-sided gains of about six questions are clearly real.

One of the three passes is also partly lucky. The half-of-revenue query writes `order_purchase_timestamp AT TIME ZONE 'America/Sao_Paulo'`: the rule for `events` applied to `orders`, whose times are already on the shop's clock. On a timestamp without a time zone, that reads the time as São Paulo's and turns it into a moment, which the database then turns into a date on its own clock (UTC), three hours later. The day it finds is still right, because no order near the halfway point moves across midnight, but the query is not quite the definition: a pass by coincidence, as in 'An exam made of your own queries', part 6.

The meaning checks of part 8 tell a clearer story than the score, because they count something that happens in many questions: revenue with the right column went from 0 of 11 to 11 of 11, the shop's clock from 0 of 19 to 10 to 14 of 19, invented values from 13 different ones to none, empty results from 6 to 1. Changes of that size, in every variant that has the definitions, are not luck. What stands between them and a higher score is the SQL itself: on these questions (window functions, sessions, retention, funnels) a query with every word understood still has to be built right, and that is the work of the next pages: solved examples ('Examples that fit the question') and sorting the failures by kind ('Where the SQL goes wrong').

### 10. What to put into the context of a model, in one paragraph

This is the bank question of the page. Put in what the model **needs for this task and cannot know**: the rules (dialect, today, the answer format), the facts of your world (our schema, read from the database), their **meaning** (a data dictionary: the grain of each table, what each column means and its unit), the **values** a filter may use, the **business definitions** that turn a word into a column (revenue is item prices without freight), and, if they help, a few **examples** of the form of the data and of solved tasks. Order it so related things stand together and the question comes last. Keep out what the model does not need (every extra token costs time and money at every question and can distract it, and the window is finite), and **never** real personal data or secrets, because a prompt travels into servers, logs and caches. Then **measure each part**: add one at a time on an exam you do not tune on, count its tokens, compare question by question with a paired test, and check below the score whether the part fixed what it was written for. On our exam, the definitions and value lists fixed the meaning mistakes, the sample rows cost the most and helped nothing, the layers we kept scored 4 of 44 (version one: 1) at half the tokens of the full description, and a context twelve times longer made the queries longer and more fragile: more context is not automatically better context.

### Key terms

| Term | Meaning |
|---|---|
| **Schema** | The description of a database: its tables and their columns, with their types |
| **Data dictionary** | A document that says in plain words what every table and column means: grain, units, allowed values, business rules |
| **Grain** | What one row of a table stands for: one order, one item of an order, one payment |
| **Column description** | One line of the data dictionary about one column: what it holds, in which unit, how it joins |
| **Sample rows** | A few real rows of each table shown in the prompt, so the model sees the form of the values |
| **Value list** | Every value of a column with few different values, such as the four event types |
| **Business definition** | What a word of the business means in the data, such as "revenue is the sum of item prices" |
| **Semantic layer** | A company's one written meaning per metric, shared by every report and tool |
| **Personal data** | Information about a person who can be identified: a name, an e-mail address, a phone number, typed text |
| **Anonymized data** | Data from which the people cannot be identified any more, such as Olist's random customer ids |
| **Context** | Everything the model reads before it writes: system prompt, schema, examples, question |
| **Context engineering** | Choosing what goes into the context, in which form and order, and what stays out |
| **Context budget** | How many tokens the context may use, and what each part of it costs |
| **Ablation** | Measuring a system with one part taken away or added at a time, to see what each part is worth |
| **Dev set** | The questions you may look at while you tune; here the examples half, while the exam half only reports |

### Common mistakes

- Giving the model only names. `customer_id` sounds like a person and `payment_value` like revenue; a name carries no definition.
- Writing the dictionary by hand and never checking it against the data. A value list with a missing status, or a column that was renamed, sends the model to a query that returns 0 rows.
- Putting real personal data into sample rows. A prompt goes to a model server, into logs and caches, and can come back in an answer. Hide personal columns, or use made-up rows.
- Showing sample rows full of ids without counting them. One Olist id costs 28 tokens; our 33 sample rows cost 2,905 tokens, the most expensive layer.
- Adding everything because "more context can only help". Measure each part: a layer can cost thousands of tokens and change nothing, or even hurt.
- Writing a "definition" for one exam question. A rule that only one question needs is the exam leaking into the prompt; keep definitions to rules the data team would give any new analyst.
- Tuning the dictionary on the exam. Develop on the examples half, then run the exam once for the numbers.
- Reporting a gain of two or three questions as real. With 44 questions, check the flips with the sign test.
- Forgetting the cost per question. Every token of context is read again at every question: it costs time before the first word, and money with a paid model.

### Read more

- Jinyang Li and others, [*Can LLM Already Serve as A Database Interface? A BIg Bench for Large-Scale Database Grounded Text-to-SQLs*](https://arxiv.org/abs/2305.03111) (BIRD, NeurIPS 2023): 12,751 questions on 95 large databases, where "external knowledge between NL questions and database contents" is one of the challenges, the role our business definitions play; the best model of the paper (ChatGPT) reached 40.08% execution accuracy against 92.96% for people.
- Nelson F. Liu and others, [*Lost in the Middle: How Language Models Use Long Contexts*](https://arxiv.org/abs/2307.03172) (TACL 2023): models use information at the beginning or the end of a long context best.
- Anthropic, [*Effective context engineering for AI agents*](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) (2025): context engineering as "curating and maintaining the optimal set of tokens", and context as "a finite resource with diminishing marginal returns".
- The dataset's own description, [*Brazilian E-Commerce Public Dataset by Olist*](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce): how the data were anonymized.
- PostgreSQL docs, [*COMMENT*](https://www.postgresql.org/docs/current/sql-comment.html): a place for column descriptions inside the database itself.
- Python docs, [*tomllib*](https://docs.python.org/3/library/tomllib.html): the reader of TOML files that loads our dictionary.

## Practice

You read the dictionary, check it against the data, look at the layers and what they cost, take the exam with the layers, read one question that flipped, and run the tests. The code is [`src/orbit/text_to_sql/schema_context.py`](../../src/orbit/text_to_sql/schema_context.py), a Python module; its top explains its steps and words. You need the database running (`docker compose -f infra/docker-compose.yml up -d`), the reader account `orbit_reader` from 'A safe SQL tool' with its password in `.env`, and the made-up tables `events` and `customer_contacts` (step 1 of that page).

### 1. Read the dictionary, and check it against the data (2 min)

Open [`src/orbit/text_to_sql/data_dictionary.toml`](../../src/orbit/text_to_sql/data_dictionary.toml) (TOML: `key = "text"`, `[section]` headings, `[[definitions]]` for one item of the list of definitions). Read the table `customers`, the column `payment_value`, and the definitions `revenue` and `the shop's clock`. Then let the code compare it with the database:

```bash
uv run python -m orbit.text_to_sql.schema_context check
```

(`check` reads the tables and columns from `information_schema` as `orbit_reader`, and runs `SELECT DISTINCT <column>` through the safe tool for every value list.) Ours:

```
11 tables, 68 columns, 7 value lists, 14 definitions: 0 problems
```

Try breaking it: add `"basket"` to the values of `event_type`, run `check` again, read the problem it prints, and undo the change.

### 2. Look at the layers and their cost (2 min)

```bash
uv run python -m orbit.text_to_sql.schema_context show --layers names,values | head -8
uv run python -m orbit.text_to_sql.schema_context show | head -40
uv run python -m orbit.text_to_sql.schema_context budget
```

The first prints version one's lines with the value lists under them; the second the full description (the shop, then one block per table with its columns, its sample rows, and at the end the definitions); the third the tokens of each layer, counted with the tokenizer of Qwen3-8B (it loads only the tokenizer file, about a second, no graphics card). Find the `<hidden>` cells in the sample rows of `customer_contacts`, and compare the `samples` line of the budget with the others.

### 3. Take the exam with the layers (3 min to start and read; each fresh run takes about 20 to 30 minutes)

Start the model server on GPU 0 in a second terminal (it loads Qwen3-8B, about 17 GB, onto the graphics card; wait for "Application startup complete."):

```bash
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
```

(`CUDA_VISIBLE_DEVICES=0` lets the program see only graphics card 0. Our measured runs used another card of the same server, with the same model.) The variants of this page are registered in the exam ([`sql_exam.py`](../../src/orbit/evals/sql_exam.py), section 5):

```bash
uv run python -m orbit.evals.sql_exam variants
uv run python -m orbit.evals.sql_exam run --name ctx-names --variant ctx-names
uv run python -m orbit.evals.sql_exam run --name ctx-no-samples --variant ctx-no-samples
```

`ctx-names` sends exactly version one's prompt, so if you took the exam with version one, every reply comes from the cache and it takes a second (ours: 0.7 s, 67 replies reused, 1 of 44). `ctx-no-samples` sends the layers the product keeps (all but the sample rows) and is really asked: ours took 1,368 s. Our reports are in `evals/reports/` already (`sql-exam-ctx-*.md`, `sql-exam-only-*.md`); yours replace them. The other layers run the same way with `--variant ctx-descriptions`, `ctx-samples`, `ctx-values`, `ctx-full`, `only-samples`, `only-values`, `only-definitions` (about 20 to 30 minutes each on our card). Then print the two tables of theory part 8 from the reports:

```bash
uv run python labs/110-the-schema-as-context/meaning_checks.py table ctx-names ctx-descriptions ctx-full only-definitions ctx-no-samples
uv run python labs/110-the-schema-as-context/meaning_checks.py checks ctx-names ctx-full only-values ctx-no-samples
``` To develop a dictionary of your own without looking at the exam, ask the examples half instead: `run --name dev-mine --variant ctx-full --half examples`.

### 4. Compare, and read a question that flipped (2 min)

```bash
uv run python -m orbit.evals.sql_exam compare ctx-names ctx-no-samples
uv run python -m orbit.evals.sql_exam show library_half_of_revenue --report ctx-no-samples
```

Ours, the first command shortened:

```
score                 A            B
strict          1/44         4/44
lenient         1/44         4/44
exact           0/44         0/44
ran            36/44        29/44

strict: better in B 3, worse in B 0, sign test p = 0.250
  better: events_on_another_date_in_utc events_per_month_by_step_pivot library_half_of_revenue
  worse:  -
same generated SQL in A and B: 0 of 44
```

Three better, none worse, p = 0.25: not yet more than luck (theory part 9). Seven fewer queries ran. In the second command, read the generated SQL: `SUM(price)` (the definition of revenue worked), and `order_purchase_timestamp AT TIME ZONE 'America/Sao_Paulo'` (the rule for `events` used where it does not belong; the day still comes out right). Then run `show events_per_month_by_step_pivot --report ctx-no-samples` and find the four real event types and the shop's clock. To see what the layers cost in time, with the server idle, run `uv run python labs/110-the-schema-as-context/measure_prefill.py`: ours, 0.14 s of reading for version one's prompt and 1.78 s for all five layers (median of 5).

### 5. The tests (1 min)

```bash
uv run pytest -q tests/test_text_to_sql_schema_context.py
```

[`tests/test_text_to_sql_schema_context.py`](../../tests/test_text_to_sql_schema_context.py) needs no graphics card and no model: a tiny dictionary and fake runners stand in for the file and the safe tool. The tests check that the names layer is exactly version one, every layer's text, the hiding of personal values, the budget, the two checks, `ask()` with a ready context, and the exam's layer variants. Two use the real database (the real dictionary against the real data, and sample rows of every table) and are skipped (`s`) without it or without the made-up tables. Ours: `22 passed in 1.81s` with the database.

### What you built

- **The data dictionary**, [`src/orbit/text_to_sql/data_dictionary.toml`](../../src/orbit/text_to_sql/data_dictionary.toml): 11 tables, 68 columns, 7 value lists, 4 personal columns, 14 business definitions, each with the page it comes from.
- **The schema as context**, [`src/orbit/text_to_sql/schema_context.py`](../../src/orbit/text_to_sql/schema_context.py): `LAYERS` and `DEFAULT_LAYERS`, `load_dictionary()`, `read_samples()` (through the safe tool, personal columns hidden), `build_context()` for any set of the five layers, `budget()` with the tokenizer of Qwen3-8B, `check_dictionary()` and `check_values()`, and the commands `show`, `budget`, `check`.
- Two small changes to earlier code: `ask()` and `system_prompt()` of 'Text-to-SQL, version one' take an optional ready `context=`; the exam has nine layer variants and `run --half examples` for development.
- Measured on the exam (one run per variant, temperature 0): version one 1 of 44; descriptions 3; all five layers 3 (prompt about 12 times longer, 29 queries ran instead of 36); definitions alone 4; all but the samples 4 (3 better, 0 worse, p = 0.25), kept as `DEFAULT_LAYERS`. Revenue with the right column in 11 of 11 revenue queries (version one 0), no invented values. The lab [`labs/110-the-schema-as-context/`](../../labs/110-the-schema-as-context/) prints the tables and measures the reading time.
- 22 tests in [`tests/test_text_to_sql_schema_context.py`](../../tests/test_text_to_sql_schema_context.py).
- What comes next: 'Examples that fit the question' adds solved examples from the examples half, chosen for each question.

## Quiz after

All 10 questions are about what you did and saw. A few words used below: the **data dictionary** is the file that says what every table and column of the shop means; a **layer** is one part of the schema description (names, descriptions, sample rows, value lists, definitions); a **token** is a small piece of text; the **exam** is the 44 library questions scored by comparing results. Answer all 10 first, then check them in [Answers: quiz after](#answers-quiz-after).

**1.** What does a data dictionary add to the schema that version one showed?

- A. More tables, so the model can answer more questions
- B. The rows of every table, so the model can compute the answer itself
- C. What each table's row stands for and what each column means (with units), the values of the short lists, and the business definitions, in plain words
- D. The verified queries of the library

**Your answer:**

**2.** The e-mail addresses in `customer_contacts` are made up, yet the sample rows show them as `<hidden>`. Why?

- A. Because the safe tool refuses to read the column `email`
- B. Because e-mail addresses cost too many tokens
- C. Because a prompt travels to model servers, logs and caches and can come back in an answer, so real personal data must never go into one; the habit is built where it is cheap, and the description already tells the model how the addresses look
- D. Because the model cannot read the @ sign

**Your answer:**

**3.** Why does the dictionary list every value of `event_type`, when three sample rows of `events` also show event types?

- A. Because the sample rows are hidden
- B. A wrong value (`'basket'`) matches no rows and fails silently, and three rows show only some values (ours were all `page_view`); the list shows all four, for 199 tokens for all seven lists, and `check` keeps it equal to the data
- C. Because PostgreSQL needs the list to run the query
- D. Because the value lists replace the column descriptions

**Your answer:**

**4.** The sample rows cost 2,905 tokens, more than the names, descriptions and value lists together. Why?

- A. Because there are 1,000 sample rows
- B. Because dates are expensive
- C. Because the tokenizer counts every space
- D. Because of the ids: an Olist id is 32 random letters and digits, which the tokenizer of Qwen3-8B cuts into 28 tokens (the word `delivered` is 2), and one row of `order_items` holds three of them

**Your answer:**

**5.** Why must the layer "names" alone give exactly version one's schema text?

- A. So that the variant `ctx-names` sends version one's very prompt: the reply cache answers it, and every other layer is compared with the real baseline (1 of 44), not with a near copy
- B. Because the names layer has no tokens
- C. Because the exam refuses prompts that are not version one's
- D. So that the dictionary is not needed

**Your answer:**

**6.** Which layer did the most for its tokens on the exam?

- A. The sample rows: they cost the most, so they helped the most
- B. The names: version one was already the best
- C. The value lists: they raised the score from 1 to 4 of 44
- D. The business definitions: alone next to the names they scored 4 of 44 (the best of all variants) for about 900 more tokens per request, and every revenue query used the item prices (11 of 11)

**Your answer:**

**7.** Did more context ever hurt?

- A. No: every layer added at least one right answer
- B. Yes: the full description scored 0 of 44
- C. Not on the score in a way the sign test can call real, but the full description (a prompt about 12 times longer) did not beat the definitions alone (3 against 4 of 44), fewer queries ran (29 against 36), more replies were cut at the token limit, the model took twice as long per question, and three queries applied the visits table's clock to orders
- D. Yes: the model refused prompts longer than 5,000 tokens

**Your answer:**

**8.** Which of these lines would break the honesty rule of the dictionary?

- A. "For the question about events from 1 April to 31 July, count every day, including the empty ones": it is the content of one question, not a rule a data team gives every new analyst
- B. "Revenue is the sum of order_items.price, without freight, all statuses"
- C. "A person is customer_unique_id; customer_id is new for every order"
- D. "The shop's day is on São Paulo's clock"

**Your answer:**

**9.** All layers add 5,492 tokens to every request. With a made-up price of 1 dollar per million input tokens and 10,000 questions a month, what do they cost?

- A. About 5 dollars a month
- B. About 55 dollars a month: 5,492 × 10,000 × 0.000001
- C. About 5,492 dollars a month
- D. Nothing, because the system prompt is sent once

**Your answer:**

**10.** With the value lists alone, the score stayed at 1 of 44. Why does the page still count them as useful?

- A. Because they are free
- B. Because the checks below the score show what they fixed: invented values such as `'basket'` disappeared completely and empty results fell from 6 to 4; the remaining failures were about other things (wrong definitions, hard SQL), which a score of whole answers hides
- C. Because the sign test called the change real
- D. Because the dictionary must not be changed

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Context:** everything a model reads before it answers: the system prompt, the data it is given, examples, the question.
- **Data dictionary:** a document that says what every table and column means, with units, allowed values and business rules.
- **Token:** a small piece of text; models read, are limited by and are paid by tokens.

**1. What do you put into the context of a model, and why?**

*Think of what the model cannot know (your data, your words, your values, today's date), in which form and order, what it costs per question, what must never go in, and how you decide by measuring.*

**2. How do you describe a database to a text-to-SQL model?**

*Think of the layers: names and types, descriptions and grain, sample rows, value lists, business definitions; where each comes from, and how you keep it true.*

**3. Is more context always better?**

*Think of what you measured: the cost per layer, a layer that helped nothing, queries that got longer and failed more often, lost in the middle, and the window.*

**4. What are the risks of putting sample rows of a database into a prompt?**

*Think of personal data travelling into model servers, logs and caches, of the token cost of ids, and of what to show instead.*

**5. How do you measure which part of a prompt helps?**

*Think of an ablation: add or remove one part at a time on the same questions, a dev set to tune on and an exam to report on, paired comparison, and checks below the final score.*

**6. Your text-to-SQL model keeps summing the wrong column for "revenue". What do you do?**

*Think of a business definition in the context, a column description that says what the wrong column is, a semantic layer, and how you check it worked.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the question below. Ask it yourself. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 96 | Context engineering: what do you put into the context of a model, and why? | [Interview question 1](#answers-interview-questions), [Theory, parts 6, 7 and 10](#6-context-engineering-five-layers) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 110 | [The schema as context](phase-10-text-to-sql/110-the-schema-as-context.md) | Build | 7/10 | 9/10 | 2027-04-05 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column):

```
| N | 110 · The schema as context | Text-to-SQL with a data dictionary in the prompt, layer by layer (names, descriptions, 3 sample rows per table with personal columns hidden, value lists, 14 business definitions); Qwen3-8B, fence, 3 tries, 600-token replies, temperature 0; the 44 exam questions, 1 run per variant; developed on the examples half | all layers but the samples (kept as DEFAULT_LAYERS): strict 4/44 vs version one 1/44 (3 better, 0 worse, sign test p = 0.25), 29/44 ran (36), system prompt 3,074 tokens (488); revenue with item prices in 11/11 revenue queries (0/11), no invented values (13) | descriptions 3/44; + samples 1/44; + values 2/44; all five 3/44 (5,980-token prompt, 29 ran, 23.4 s per question vs 12.1); definitions alone 4/44; values alone 1/44 but no invented values; samples alone 1/44; budget: samples 2,905 tokens, descriptions 1,560, definitions 828, values 199; reading 0.14 s vs 1.78 s per request | uv run python -m orbit.evals.sql_exam run --name ctx-no-samples --variant ctx-no-samples (and ctx-*, only-*); uv run python labs/110-the-schema-as-context/meaning_checks.py table ...; uv run python -m orbit.text_to_sql.schema_context budget |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git add -A
git commit -m "Iteration 110: The schema as context"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'An exam made of your own queries', theory part 8: in 9 of the 12 revenue questions the model summed `payment_value`, in 3 it added the freight to the price, and in none did it use the items' prices alone, the shop's definition. A query can be perfect SQL and still answer with the wrong number on every row; this page's definition layer is aimed at exactly that.
*Why not the others:* A: none used the shop's definition. C: it summed money, only the wrong money. D: most of them ran; they ran with the wrong definition.

**2. A.** Taught in 'An exam made of your own queries', theory part 2: reading failures is allowed, because kinds of mistakes must be understood; copying an exam query, or a rule written for one exam question, turns the exam into a memory test. This page developed its dictionary on the examples half and wrote only rules that hold for any question.
*Why not the others:* B: the exam half's verified SQL never goes into a prompt. C: the comparison rules are fixed once; bending them hides mistakes. D: a new split is a new exam, and no earlier score compares with it.

**3. C.** Taught in 'An exam made of your own queries', theory part 8: a filter on a value that does not exist matches no rows; no layer of the safe tool and no database error notices it, so the repair loop never runs. Six exam questions came back with 0 rows. The value lists of this page show the model the four real event types.
*Why not the others:* A: the allow-list is for tables and functions, not for values. B: there was no error to repair. D: version one never asks back.

**4. B.** Taught in 'Text-to-SQL, version one', theory part 8: `order_estimated_delivery_date` holds a day at midnight, so comparing timestamps calls an order delivered at 15:00 on the promised day late (1,292 such orders). "Late" is a meaning, which a description or a definition can carry and a name cannot.
*Why not the others:* A: the column was in the schema. C: the query was PostgreSQL. D: the answer was one number.

**5. A.** Taught in 'Text-to-SQL, version one', theory part 2: the schema read from the database cannot describe a column that does not exist, and it follows the database. This page keeps that: the dictionary only adds words to the schema read from `information_schema`, and `check` reports any column the dictionary names that the database lacks.
*Why not the others:* B: the check refuses `information_schema` for the model; `read_schema()` is our own fixed query. C: the typed list would be as long. D: `information_schema` holds names and types, not meanings; that is why a dictionary is needed.

**6. B.** Taught in 'A safe SQL tool', theory part on the row limit: the tool fetches one row more than the limit, and if it comes, the result is cut and marked `truncated = True` with `stopped_by = "row limit"`, while `ok` stays `True`, because the query worked. The sample rows of this page ask for 3 rows with `LIMIT 3`, so nothing is cut.
*Why not the others:* A: no timeout happened. C: the result says that it was cut; that is the point of the extra row. D: the check does not look at table sizes.

**7. C.** Taught in 'Documents or database?', theory parts 4 and 5: with the whole page in the prompt, every needed row was there, and the model still got 6 of 23 right, with slips like 109 + 8,334 + 503 + 38 = 8,884. More context is not automatically better; this page measures each part of the context before keeping it.
*Why not the others:* A: that is exactly what the lab disproved. B: 14,916 tokens fit easily into the window of 40,960. D: the model read the page and answered, wrongly.

**8. A.** Taught in 'Window functions: running totals' (and every page of 'Questions in SQL'): revenue is the sum of `order_items.price` of the orders placed on a day, without delivery costs, all statuses counted, 13,591,643.70 reais over all days. This page writes that rule into the data dictionary as the definition "revenue".
*Why not the others:* B: payments include the freight and are what the customer paid, not the shop's revenue. C: all statuses count, canceled orders included. D: the sum of prices is computed, not estimated.

**9. D.** Taught in 'Time, dates and missing days', theory part 1: a `timestamptz` is a moment; casting it to a date uses the clock of the database session (UTC on our server), so São Paulo's evenings after 21:00 land on the next day. The shop's days use `AT TIME ZONE 'America/Sao_Paulo'`. This page's definition "the shop's clock" says it to the model.
*Why not the others:* A: a visitor's own clock needs their state's time zone, which nothing in `::date` knows. B: the cast works; it uses the session's clock. C: only if the session's clock happens to be São Paulo's.

**10. D.** Taught in 'Product metrics: active users, retention, churn', theory part 2: one written, tested definition ("at least one event that day") makes every report agree; which definition is chosen matters less than that there is one. This page's data dictionary is the same idea for the whole shop, written so a model can read it.
*Why not the others:* A: deleting a dashboard does not say which number is right. B: an average of two definitions is a third definition. C: counting payers is another metric, not the fix.

### Answers: quiz after

**1. C.** The schema says which tables and columns exist and their types; the data dictionary says what they **mean**: the grain of each table (one row per order, per item), what each column holds and in which unit, the values of the short lists, and the business definitions such as "revenue is the sum of item prices". Ours has 11 tables, 68 columns, 7 value lists and 14 definitions, checked against the data with `check`.
*Why not the others:* A: the dictionary describes the same eleven tables. B: rows are the database's job; the model writes the query. D: the exam's verified queries never go into a prompt.

**2. C.** A prompt leaves the database: it goes to the model server, into logs and into the reply cache, and the model can repeat it. Real personal data must never go there. Our addresses are made up and Olist's data are anonymized, but the code hides personal columns anyway, and the description tells the model the form of the addresses ("capitals, spaces around it, +tags, mistyped providers"), which is what a cleaning query needs.
*Why not the others:* A: the safe tool reads the column; the samples are read through it. B: an address costs a few tokens; the ids cost more. D: the model reads any character.

**3. B.** A wrong value matches nothing and raises no error, so the repair loop never sees it; three sample rows show only some values (all three of ours were `page_view`). The seven lists cost 199 tokens, and `check` compares them with `SELECT DISTINCT` on the data. With the lists, no variant invented an event type.
*Why not the others:* A: the event rows are not hidden; only personal columns are. C: PostgreSQL needs no list. D: lists and descriptions do different jobs; with descriptions on, the values join the column's line.

**4. D.** `e481f51cbdc54678b7cc49136f2d6af7` is 28 tokens: random letters and digits do not form the common pieces the tokenizer learned. Three such ids per row of `order_items`, two per row of `customers`, one or two in most tables: 33 rows cost 2,905 tokens.
*Why not the others:* A: there are three rows per table, 33 in all. B: a timestamp is 19 tokens, a lot, but fewer than an id. C: the tokenizer joins a space to the next word; spaces are not the cost.

**5. A.** If `ctx-names` sent a slightly different prompt, every comparison would mix two changes: the layer and the small difference. Because it sends version one's exact prompt, the reply cache answered it in 0.7 s with version one's 67 replies, and the score is version one's 1 of 44. A test checks that `build_context(..., ("names",))` equals `schema_text()`.
*Why not the others:* B: names cost 336 tokens. C: the exam runs any variant. D: the other layers need the dictionary.

**6. D.** `only-definitions` scored 4 of 44 with a prompt of 1,689 tokens per call, against version one's 1 of 44 with 779 and the full description's 3 of 44 with 6,412. It fixed revenue in 11 of 11 questions and the shop's clock in 11 of 19. Even so, 4 better and 1 worse is a sign test of p = 0.375: the best variant, but not yet a proven gain.
*Why not the others:* A: sample rows cost the most and moved nothing (alone 1 of 44). B: version one was the lowest. C: the value lists alone stayed at 1 of 44.

**7. C.** No single step lost questions in a way the sign test calls real (each step flipped one to three questions). But the costs were real: the full prompt did not beat a prompt a quarter of its size, 7 fewer queries ran, 3 replies were cut at the 600-token limit, model calls rose from 67 to 82, the median model time per question went from 12.1 to 23.4 s, and three queries put `AT TIME ZONE` on order times that are already on the shop's clock.
*Why not the others:* A: the sample rows added nothing to the score, alone or on top of descriptions. B: it scored 3 of 44. D: the window is 40,960 tokens; 6,011 fit easily.

**8. A.** A rule that only one question needs is that question's answer in disguise. The test: would the shop's data team give this rule to every new analyst? The revenue rule, the person and the clock pass: every question in both halves uses them, and the pages of 'Questions in SQL' wrote them first.
*Why not the others:* B: the shop's revenue rule, from 'Window functions: running totals', used by every revenue question in both halves. C: the person rule, from 'Meet the data: load the shop into Postgres', true for every question about people. D: the clock rule, from 'Time, dates and missing days', true for every daily number.

**9. B.** cost = tokens per question × questions × price per token = 5,492 × 10,000 × 0.000001 = 54.92, about 55 dollars a month, for the description alone, before the question, the rules and the answer.
*Why not the others:* A: that is ten times too little. C: that forgets the price per token. D: the server is stateless; the system prompt is sent and read with every question.

**10. B.** The exam scores whole answers, and most failures had other causes, so the score cannot show a fix of one kind of mistake. The meaning checks can: with the lists alone, no invented values and fewer empty results. That is why the page reports both, and why a part can be worth keeping while the score stays flat.
*Why not the others:* A: they cost 199 tokens. C: no question flipped at all (p = 1.000). D: the dictionary is changed whenever the data change; `check` says when.

### Answers: interview questions

#### 1. What do you put into the context of a model, and why?

What the model needs for this task and cannot know by itself, in a form it reads easily, within a budget, and nothing that must not leave the company. For a text-to-SQL assistant that means: the **rules** (dialect, today's date, the answer format); the **schema** read from the database (tables, columns, types); a **data dictionary** on top (what one row of each table is, what each column means and its unit, which column is the person); the **values** of the short lists (event types, statuses), because a wrong value fails silently; **business definitions** (revenue is item prices without freight; a day is a day in São Paulo), because a perfect query with the wrong definition gives the wrong number on every row; maybe a few **sample rows** for the form of the values; later, **solved examples** that resemble the question; and the question itself. Order matters too: rules first, then the tables, definitions that span tables after them, the question last.

Every part has a cost, paid at every question: tokens, time before the first word, money with a paid model, and the window (a warehouse of 500 tables does not fit, so you first pick the relevant tables). And some things never go in: real personal data, secrets, anything you would not want in a log. So I decide by measuring, part by part, on an exam I do not tune on. On our shop's exam, the business definitions were worth the most per token (alone 4 of 44 against version one's 1, and every revenue query used the right column), the value lists cost 199 tokens and ended every invented value, and the sample rows cost 2,905 tokens and helped nothing, so the product keeps all layers but the samples: a 3,074-token prompt that scored 4 of 44, with no real row of data in it.

#### 2. How do you describe a database to a text-to-SQL model?

In layers, each with its own source. **Names and types** come from `information_schema`, so they never describe a column that does not exist. **Descriptions** come from a data dictionary that people write and review: the grain of each table (one row per order, per item, per payment), what each column means, its unit, and how it joins ("customer_id is new for every order; join customers for the person"). **Value lists** for columns with few values, read from the data. **Sample rows**, a few per table, read through the same read-only tool the model's queries use, with personal columns hidden. **Business definitions** last: revenue, a person, the shop's clock, late, active, a session, conversion, each traced to the page or team that owns it.

Then keep it true: a check compares the dictionary with the database (every column described, every listed value really in the data, nothing extra), and runs in CI or before every release. And measure each layer: on our exam the definitions fixed the meaning of revenue in every revenue query and the value lists ended invented values, while the sample rows were the most expensive part. For a big warehouse, add schema linking: pick the relevant tables first, then describe only those. The same dictionary can live in the database itself (`COMMENT ON COLUMN`) or in a semantic layer, so that people and the model share one source.

#### 3. Is more context always better?

No, and we measured it. Our full description of the database made the system prompt about 12 times longer (5,980 tokens against 488) and scored 3 of 44, while the business definitions alone (1,689 tokens per request) scored 4. The long prompt did not lose questions in a way a sign test can call real, but it cost: 7 fewer queries ran, more replies hit the token limit, the model took twice as long per question (23.4 s against 12.1), reading the prompt took 1.78 s instead of 0.14 s before the first token, and three queries applied a rule meant for one table to another. The sample rows, the most expensive part (2,905 tokens), helped nothing alone or on top of the descriptions. Research shows the same: models use information at the beginning and the end of a long context better than in the middle (Liu and others, *Lost in the Middle*, 2023), and context is a finite resource with diminishing returns. So each part must earn its place on an exam, cheap parts that help a lot first, and the context of a big system is chosen per question (the relevant tables, the similar examples) instead of everything at once.

#### 4. What are the risks of putting sample rows of a database into a prompt?

The main risk is **personal data**. A prompt leaves the database: it goes to a model server (maybe an outside API), into request logs, into caches (our reply cache keeps every prompt in a file), into traces and evaluation reports, and the model can repeat it in an answer to anyone. A sample row of a customers table is a customer. So: never put real personal data into a prompt; mark personal columns in the dictionary and hide them (we show `<hidden>`), or use made-up rows that have the right form, or show only values from value lists. Our shop's data are anonymized (Olist replaced customers with random ids and company names in reviews with Game of Thrones houses) and the contacts are made up, but the code hides them anyway, because the habit is what protects real data.

The second risk is **cost**: our 33 sample rows were 2,905 tokens, more than every other layer, because a 32-character id is 28 tokens. The third is **misleading the model**: three rows show only some values (all three of our event rows were page views) and can suggest a pattern that is not there. Rows are good at showing form; definitions and value lists are better at showing meaning.

#### 5. How do you measure which part of a prompt helps?

With an **ablation**: build the prompt from parts, then measure on the same fixed questions with one part added (or removed) at a time, everything else equal: same model, temperature 0, same limits, same comparison rules. Measure each part alone too, next to the minimal prompt, because parts can overlap. Develop on a dev set (we used the examples half of the library) and report on the exam once, so that the exam does not become what you tuned on. Compare versions question by question, with a paired test (the sign test on the questions that flipped), and report the cost of each part (tokens per request, seconds).

On a hard exam the final score moves little, so also count what each part was meant to fix, in the generated SQL: did the revenue queries use the right column, did queries on visits use the shop's clock, did invented values disappear. Our value lists alone left the score at 1 of 44 but ended every invented value; the score alone would have called them useless. And read the flips: a "gain" can be a coincidence, a "loss" can be an unrelated syntax error.

#### 6. Your text-to-SQL model keeps summing the wrong column for "revenue". What do you do?

Tell it the definition, in two places. A **business definition** in the context: "Revenue is the sum of order_items.price of the orders placed in the period, without freight, all statuses, dated by the purchase time; never payment_value". And a **column description** on the wrong column: "payment_value: what the customer paid, delivery included; NOT the shop's revenue". The definition should come from the team that owns the metric (in our case the pages of 'Questions in SQL'), so it is the company's definition, not a prompt hack.

Then check that it worked, below the final score: count the revenue questions whose query uses `price` and not `payment_value`. Ours went from 0 of 11 with names only to 11 of 11 with the full description. For the long run, put the definition where every tool reads it (a semantic layer or a view such as `daily_revenue`), so the model can select a ready number instead of re-deriving it, and show the definition used next to every answer, so a person can see what was summed.

<!-- nav:start -->
**Previous:** [109 · An exam made of your own queries](109-an-exam-made-of-your-own-queries.md) · **Next:** [111 · Examples that fit the question](111-examples-that-fit-the-question.md) · [Phase 10: Ask the data](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Orbit has a console, with three tabs to click.* (The Orbit console, in 11 iterations)
<!-- nav:end -->
