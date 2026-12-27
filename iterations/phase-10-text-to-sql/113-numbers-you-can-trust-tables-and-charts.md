# 113 · Numbers you can trust: tables and charts

`AI` · `Build` · [Phase 10: Ask the data](README.md) · 30 minutes

**Goal:** turn the bare result of the model's SQL into an answer a person can trust and check. Build `answer.py`: every answer shows the table, the query, the row count (and whether it was cut), and where its numbers come from (the tables, the period, the filters, the business definitions); code, never the model, does the arithmetic and fills the chart; quick sanity checks stop impossible or misleading results; the model's short explanation is written from the result only, and code checks every number in it; and an unclear question gets a question back instead of a guess. Measure how often the model's numbers fail the check, and how often the questions back are right and wrong.

**You will learn:** why a wrong number that looks right is worse than no number; what provenance is, and what an answer must show so that anyone can trace a number back to its query; why arithmetic belongs to code (deterministic computation), how a share and a change are computed, and why exact decimals beat floats for money; how code can find the numbers in a sentence and decide whether each one is allowed, with a tolerance worked out on a real number; which mistakes such a check cannot see; what a sanity check is, which ones stop an answer and which only warn, and the one that matters most in our data (the thin last days of August 2018); what a chart specification is and why code, not the model, chooses and fills it; when an assistant should ask a clarifying question, how to measure caught questions and false alarms, and why we combine rules with the model; and how to answer "What happens in your product when the model is wrong?" in an interview.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **uv:** the tool that installs Python and the libraries the project needs; `uv run python ...` runs a Python file with them ('Setup and first LLM call').
- **SQL, query, PostgreSQL:** SQL is the language of databases; a **query** is a question to the database, such as `SELECT count(*) FROM orders`; PostgreSQL is the database that holds the shop's data ('Meet the data: load the shop into Postgres').
- **Model, prompt, token:** the model is Qwen3-8B, a language model (a program that writes text one small piece at a time); the **prompt** is the text it reads; a **token** is a small piece of text, about three quarters of an English word ('Tokens and generation').
- **The safe tool:** `run_sql()` in `orbit.text_to_sql.safe_sql`: it checks a query with the SQL parser sqlglot and runs it as the read-only account `orbit_reader`, with a time limit and a row limit; its result says how many rows came back and whether the table was cut ('A safe SQL tool').
- **`ask()`:** the model reads the description of the database and writes one query, which the safe tool runs; on an error it tries again, up to three tries ('Text-to-SQL, version one'). It reads the product's context of 'The schema as context': names, descriptions, value lists and 14 business definitions, such as "revenue is the sum of item prices".
- **The shop's today:** 2018-09-01. The shop's data end in 2018, so words such as "last month" are read against this agreed date ('Text-to-SQL, version one').
- **Structured output:** an answer in an exact JSON form (a text format of names and values, such as `{"kind": "clear"}`) that the model server enforces while the model writes ('Structured output').

> **From Priya, head of the shop:** Yesterday I asked the assistant for last week's revenue. It answered in one confident sentence: 55,900 reais. The week before was about 245,000, so I nearly phoned our biggest sellers to ask what went wrong. Then Maya showed me two things: the orders of the last days of August are not all in the data, and the assistant's "week" ran from 23 to 31 August, nine days. Nothing in the answer told me either. I would rather get no number than a wrong one that looks right: show me where every number comes from, and ask me when my question is unclear.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Ask questions and read every part of the answer, catch a wrong number, measure the clarifier and the number check | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you saw, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what this page builds on: the product's context and how to read a small gain ('The schema as context'), the repair loop on the exam ('An exam made of your own queries'), a query that runs and counts the wrong days ('Text-to-SQL, version one') and the tables a query reads ('A safe SQL tool'). Four come from further back, where the course already checked numbers and decided by cost: citations that hold numbers ('Grounded answers and citations'), a number check without a reference ('Hallucinations: measure and reduce'), checking the data before believing a drop ('Why did the number drop?') and the price of a mistake ('The threshold is a business decision'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 113` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **query** is a question to the database written in SQL; a **model** here is a language model, a program that writes text; the **exam** is the 44 questions of the question library kept apart to score text-to-SQL; a **layer** is one part of the description of the database in the prompt.

**1.** *(review: 'The schema as context')* Which layers of the database's description does the product send to the model from now on (`DEFAULT_LAYERS`)?

- A. The names and types of the columns only, as version one did
- B. All five layers, sample rows included
- C. The sample rows and the value lists only
- D. All layers but the sample rows: names, descriptions, value lists and business definitions

**Your answer:**

**2.** *(review: 'The schema as context')* Against version one, the product's context made 3 exam questions right that were wrong, and none wrong that were right: a sign test p of 0.25. What does that say?

- A. The new context is proven better, because no question got worse
- B. Three flips all in one direction happen by luck one time in four, so 44 questions cannot yet call the gain real; the change is kept for the mistakes it fixes, not for the score
- C. The new context is worse, because p is below 0.5
- D. The exam has too many questions to show a difference

**Your answer:**

**3.** *(review: 'An exam made of your own queries')* On the exam, 14 of version one's queries failed and went into the repair loop (the model reads the database's error and writes the query again). What happened?

- A. 6 then ran, and none of those 6 was right; most of the others repeated the same error three times
- B. All 14 were repaired and right at the second try
- C. The safe tool refused to run repaired queries
- D. The repair loop raised the score from 1 to 15 of 44

**Your answer:**

**4.** *(review: 'Text-to-SQL, version one')* For "orders placed on a Saturday or a Sunday", the model wrote `EXTRACT(DOW ...) IN (0, 1)`. What happened?

- A. PostgreSQL returned an error, and the repair loop fixed the numbers
- B. The query ran without any complaint and counted Sundays and Mondays (in PostgreSQL `DOW` 0 is Sunday and 1 is Monday): 28,156 orders instead of 22,847
- C. The safe tool refused `EXTRACT`
- D. The query returned 0 rows

**Your answer:**

**5.** *(review: 'A safe SQL tool')* `check_sql()` reads `WITH o AS (SELECT * FROM orders) SELECT count(*) FROM o JOIN customers c ON c.customer_id = o.customer_id`. What does its list `tables` hold?

- A. `('customers', 'orders')`: the real tables the query reads; `o` is the name of a CTE (a named step written with `WITH`), not a table
- B. `('o', 'customers')`, because `o` is read in the `FROM`
- C. `('customers', 'o', 'orders')`
- D. Nothing: queries with `WITH` are refused

**Your answer:**

**6.** *(review: 'Grounded answers and citations')* Before the automatic check of the handbook questions looks for the required numbers in an answer, it removes the citation labels with `strip_citations()`. Why?

- A. Labels make the answer too long for the check
- B. The model is not allowed to write square brackets
- C. A label can hold a number, such as `[damaged-and-wrong-items § The time limit: 90 days]`, so a wrong answer could pass the check because of its label
- D. To hide from the customer where the answer came from

**Your answer:**

**7.** *(review: 'Hallucinations: measure and reduce')* The code check flags every number of an answer that no chunk of the prompt holds. For a TV of R$ 1,000 with a warranty that costs 10% of the price, the answer said R$ 100. What did the page conclude?

- A. A number computed right is in no chunk either, so a number check alone also flags correct arithmetic; on the golden set it compares with the reference answer, and in production a person reads the flagged numbers
- B. R$ 100 is a hallucination and the answer must be blocked
- C. The model should never compute a percent, so the answer was wrong
- D. The check should ignore every number below 1,000

**Your answer:**

**8.** *(review: 'Why did the number drop?')* "A thermometer that shows 35 °C is either a cold patient or a broken thermometer." What does that page do first when a number on a report drops?

- A. It calls the seller team to ask what happened
- B. It splits the drop by state straight away
- C. It checks the data first: row counts, load times, duplicates, segments that vanished, definitions; data problems have sharp edges and fix themselves when the late data arrive
- D. It waits a month to see whether the number comes back

**Your answer:**

**9.** *(review: 'The threshold is a business decision')* How did that page choose the line (threshold) of the late-delivery model?

- A. At 0.5, because it is in the middle
- B. At the best F1 score
- C. At the number of calls Leo's team can make
- D. By money: a price for each kind of right and wrong decision (a call R$ 5, a late parcel nobody warned about R$ 80, a warned one R$ 20), and the line with the lowest total cost

**Your answer:**

**10.** *(review: 'The schema as context')* The description of `payment_value` said it is "NOT the shop's revenue", and with descriptions the model still summed it in 9 of 11 revenue questions; with the business definition "revenue" it used the item prices in 11 of 11. Why?

- A. The descriptions were cut off at the token limit
- B. A column description reads as a fact about one column, while a definition is a rule for a word of the question
- C. The definitions were written in capital letters
- D. Descriptions are never sent to the model

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

A wrong number that looks right, the parts of a trusted answer, provenance, arithmetic by code, the check of the model's numbers, sanity checks, the chart specification, questions back, and what happens when the model is wrong. The code is [`src/orbit/text_to_sql/answer.py`](../../src/orbit/text_to_sql/answer.py); the measurements are in [`labs/113-numbers-you-can-trust-tables-and-charts/`](../../labs/113-numbers-you-can-trust-tables-and-charts/). Every number was measured on our server with Qwen3-8B on one Tesla V100 graphics card at temperature 0 (the model always takes its most likely next token), one run each. Every new word is explained the first time it appears.

### 1. A wrong number that looks right

Priya's answer was perfect SQL. It ran, it summed the right column (the item prices, as the shop defines revenue), and it gave a number with two decimals: 55,900.46. It was still useless, for two reasons that nothing in the sentence showed:

- **The period was not what she meant.** The model read "last week" as 23 to 31 August, nine days. The shop's weeks start on Monday, so last week, seen from the shop's today (Saturday 1 September 2018), is 20 to 26 August.
- **The data at that edge are thin.** Orders per day fall from 256 on Monday 20 August 2018 to 14 on the 29th, then 4, then 1. The shop did not stop selling: the data set (Olist's public data) ends there, with only 25 stray orders after August. Any week that touches those days is incomplete.

The true revenue of the Monday week of 20 August is 126,434.29, against 245,609.63 the week before. Even the right week shows a "drop" of 48.5% that the shop never had.

A wrong number that looks right is **worse than no number**. With no number, Priya asks Maya and gets the truth a little later. With a wrong number in a confident sentence, she acts: she phones sellers, writes to the board, changes a budget. Nothing in a number shows that it is wrong. 'Text-to-SQL, version one' met the same thing: its five wrong answers of twenty ran without an error, and the exam found queries that summed `payment_value` (what customers paid, delivery included) where the shop means item prices.

The model will keep making such mistakes; the exam says it writes the right query for a minority of hard questions. So this page does not try to make the model perfect. It builds the answer around the model's work so that a wrong number is caught, shown with its warning, or traceable to its cause by anyone who reads it.

### 2. The parts of a trusted answer

`answer()` in `answer.py` runs seven steps around the `ask()` of 'Text-to-SQL, version one':

1. **Clarify.** Is the question clear enough to answer? If not, ask the user a question back and run nothing (part 8).
2. **Generate.** `ask()` writes the query and runs it through the safe tool, with the product's context.
3. **Provenance.** Code reads the query that ran: its tables, its period, its filters, its grouping (part 3).
4. **Compute.** Code computes the totals, shares and changes from the table (part 4).
5. **Check.** Sanity checks on the table and the query. A serious problem stops the answer (part 6).
6. **Explain.** The model reads the question, the table and the computed facts, and writes two or three sentences. Code checks every number in them (part 5).
7. **Chart.** Code chooses a chart from the column types, fills it from the table and draws it with characters (part 7).

This is what the user sees for one question (our run; the table and the chart are shortened here, and the model's seconds on the last line are those of the first time each reply was asked, on a card shared with other work):

```
Question: What was the revenue of each month in 2017?

Answer: The revenue for each month in 2017 was: January 120,312.87, February 247,303.02, March 374,344.30, April 359,927.23, May 506,071.14, June 433,038.60, July 498,031.48, August 573,971.68, September 624,401.69, October 664,219.43, November 1,010,271.37, and December 743,914.17. The highest revenue was in November, which accounted for 16.4% of the total revenue.

Table:
month | revenue
2017-01-01 | 120,312.87
2017-02-01 | 247,303.02
2017-03-01 | 374,344.30
...
2017-11-01 | 1,010,271.37
2017-12-01 | 743,914.17
(12 rows)

Chart {"type": "line", "x": "month", "y": "revenue", "series": null, "title": "What was the revenue of each month in 2017?"}
What was the revenue of each month in 2017?
  2017-01-01 █████ 120,312.87
  2017-02-01 ██████████ 247,303.02
  2017-03-01 ███████████████ 374,344.30
  ...
  2017-11-01 ████████████████████████████████████████ 1,010,271.37
  2017-12-01 █████████████████████████████ 743,914.17

Computed by code:
  total of revenue over the 12 rows: 6,155,806.98   (120,312.87 + 247,303.02 + 374,344.30 + ...)
  largest revenue: 2017-11-01: 1,010,271.37
  share of 2017-11-01 in the total of revenue: 16.4%   (1,010,271.37 / 6,155,806.98 × 100 = 16.4%)
  smallest revenue: 2017-01-01: 120,312.87
  share of 2017-01-01 in the total of revenue: 2.0%   (120,312.87 / 6,155,806.98 × 100 = 2.0%)
  first period: 2017-01-01: 120,312.87
  last period: 2017-12-01: 743,914.17
  change from 2017-11-01 to 2017-12-01: -266,357.20   (743,914.17 - 1,010,271.37 = -266,357.20)
  change from 2017-11-01 to 2017-12-01 in percent: -26.4%   ((743,914.17 - 1,010,271.37) / 1,010,271.37 × 100 = -26.4%)

Where the numbers come from:
  SQL: SELECT CAST(DATE_TRUNC('MONTH', order_purchase_timestamp) AS DATE) AS month, SUM(order_items.price) AS revenue FROM orders JOIN order_items ON orders.order_id = order_items.order_id WHERE order_purchase_timestamp >= '2017-01-01' AND order_purchase_timestamp < '2018-01-01' GROUP BY 1 ORDER BY 1
  tables: order_items, orders
  period: 2017-01-01 to 2017-12-31  (order_purchase_timestamp >= '2017-01-01'; order_purchase_timestamp < '2018-01-01')
  filters: none
  grouped by month; sorted by month
  rows: 12, 0.110 s in the database
  definition used: revenue: Revenue is the sum of order_items.price of the orders placed in the period: without freight_value, with orders of every status, dated by orders.order_purchase_timestamp. It is never order_payments.payment_value (what customers paid, freight included).
  definition used: months and weeks: A month is shown as its first day, date_trunc('month', day)::date (2018-04-01), not as a month number; a week starts on Monday (date_trunc('week', day)::date).
  the shop's today: 2018-09-01; data from 2016-09-04 to 2018-10-17
  query written in 2 tries; model: clarify 1.9 s, sql 12.3 s, explain 11.6 s
```

Read it from the top. The **answer** comes first, in words. The **table** is the result itself, with its row count. The **chart** is its specification in JSON plus a drawing. **Computed by code** lists the facts code worked out. **Where the numbers come from** is the provenance. Any warning would stand in **Read with care**, and a serious problem in **CHECK FIRST**, above everything else.

### 3. Provenance: where the numbers come from

**Provenance** means where something comes from and how it was made; for a painting, the list of its owners; for a number, the query, the data and the rules behind it. An answer with provenance lets anyone check it without asking the person (or the model) who made it, like a receipt that lists every item instead of only the total.

`provenance()` reads the query that ran with sqlglot (the SQL parser of 'A safe SQL tool'; it turns the text of a query into a tree of its parts) and writes down:

- **the SQL itself**, exactly as it ran;
- **the tables** it read (the CTE names left out, as `check_sql()` does);
- **the period**: every condition that compares a date column with a day (`>=`, `>`, `<`, `<=`, `BETWEEN`, `=`), turned into a first and a last day. `order_purchase_timestamp >= '2017-01-01' AND order_purchase_timestamp < '2018-01-01'` becomes "2017-01-01 to 2017-12-31";
- **the filters**: the other conditions, such as `order_status = 'canceled'`;
- **the grouping**: what one row of the table stands for (`GROUP BY 1` becomes the name of the first column);
- **the row count**, and whether the safe tool cut the table at its row limit ("cut at 1,000 rows": then any total of the table is a total of a part);
- **the business definitions** the question touches (revenue, people, the shop's clock, ...), quoted from the data dictionary of 'The schema as context', so the user reads which meaning of "revenue" was used;
- **the shop's today and how far the data reach**: "2018-09-01; data from 2016-09-04 to 2018-10-17";
- **the tries and the time** of each step: how many tries the query needed, and the model's seconds for each step.

In Priya's case, the line "period: 2018-08-23 to 2018-08-31" alone would have shown that the "week" had nine days. Provenance does not make a number right; it makes a wrong number visible to the person who reads it.

### 4. Deterministic computation: code does the arithmetic

A computation is **deterministic** when the same input always gives the same output: 2 + 2 gives 4 every time. Code that adds numbers is deterministic. A model that writes "the total is ..." is not guaranteed to be: it predicts the next token, and the digits of a sum are tokens like any other. 'Documents or database?' saw it: with every needed row in its prompt, the model still wrote 109 + 8,334 + 503 + 38 = 8,884 (the true sum is 8,984).

So `compute_facts()` does every computation of the answer itself, and the model only copies. First it decides what kind each column is, from the query's own expressions (read by sqlglot) and the values: a date, a text, a key (a number used as a label, such as a year), a count, a distinct count, a sum, an average, a share, or a flag (yes or no). The kind decides what may be computed:

- A count or a sum is **additive**: its rows may be added up. 12 monthly revenues add up to the year's revenue.
- An average or a share is not. The average of 12 monthly average order values is not the year's average order value, because the months have different numbers of orders.
- A **distinct count** is not additive either: customers who ordered in January and in February are counted in both months, so the months add up to more people than there are.

Then the facts. For the monthly revenue of 2017, code computed the total, the largest and smallest month, and for a time series the first, the last and the change between the last two rows. Two formulas do the work.

**The share** of a part in a whole:

> share = part ÷ whole × 100

Read it out loud: "the share is the part divided by the whole, times one hundred". November 2017 had a revenue of 1,010,271.37 reais, and the year 6,155,806.98: 1,010,271.37 ÷ 6,155,806.98 = 0.1641, times 100 is **16.4%**. One month of twelve, the month of Black Friday, brought a sixth of the year's revenue.

**The change** from an old value to a new one, in percent:

> change % = (new − old) ÷ old × 100

Read it: "the change is the new value minus the old one, divided by the old one, times one hundred". December 2017 had 743,914.17 reais: (743,914.17 − 1,010,271.37) ÷ 1,010,271.37 = −266,357.20 ÷ 1,010,271.37 = −0.2636, times 100 is **−26.4%**. The minus sign says it fell. The old value is the one you divide by: from 100 to 50 is −50%, but from 50 to 100 is +100%.

**Exact decimals.** A computer stores an ordinary decimal number (a **float**) in binary, where 0.1 has no exact form, as 1/3 has none in decimal (0.3333...). In Python, `0.1 + 0.2` gives `0.30000000000000004`. For one sum the error is far below a cent, but it can show up in a printed digit, and money should add up exactly. Python's `decimal` module stores decimal digits as they are: `Decimal("0.1") + Decimal("0.2")` is exactly `0.3`. PostgreSQL returns sums of prices as exact `numeric` values, which Python receives as `Decimal`, and `compute_facts()` keeps them that way: the 112,650 item prices of the shop add up to 13,591,643.70 exactly. (We did not use pandas, the table library of the course, for these few sums: plain Python with `Decimal` keeps every digit, and a fact needs no more.)

Code also writes the facts as text, in one fixed format: a thousands separator, two decimals for numbers of 100 and more, and at most four decimals for small ones (16.41% and 0.0821). The model then copies a string that already has the right form, so it has no reason to round.

### 5. Checking the model's numbers

The model still writes the explanation, and it can still write a number of its own. The prompt (`EXPLAIN_PROMPT`, version 3) says: use only the table and the facts; copy every number exactly as it is written there, and do no arithmetic; the table may show only its first rows, so say "highest" or "total" only when a fact says it; two or three short sentences. The model reads the question, the first 30 rows of the table, the facts and the query's period. It does **not** see the SQL or the database: it can only describe the result. A rule in a prompt is a request, though, so code checks the text afterwards.

`check_numbers()` finds every number and date in the explanation and looks for it among the **allowed values**: every cell of the table, every computed fact, the numbers of the question, the row count, and the days of the query's period. Then it decides whether each written number agrees with an allowed one.

**The tolerance.** A person writes "13.6 million" for 13,591,643.70, and that is fine; "13.7 million" is wrong. The rule: a written number agrees with an allowed value when the value, rounded to the digits that were written, gives the written number. In a formula:

> tolerance = ½ × 10^(−d) × scale

Read it: "the tolerance is one half of one unit of the last written digit". Here d is the number of decimals written and scale is the word after the number (1 for none, 1,000 for "thousand", 1,000,000 for "million"). For "13.6 million": d = 1, scale = 1,000,000, so the tolerance is ½ × 0.1 × 1,000,000 = **50,000**. The written number is 13,600,000, and |13,600,000 − 13,591,643.70| = 8,356.30, below 50,000: it agrees. For "13.7 million" the gap is 108,356.30: it does not. For "16.4%", d = 1 and the tolerance is 0.05 percentage points. A few more rules: after "about", "around" or "nearly" a whole number may be rounded to its written digits ("about 41,700" for 41,746); a percent may match a share stored as a fraction (0.4231 and "42.3%") only for a column judged to be a fraction; a year agrees with a year of the dates; durations ("608 days, 23:29:38"), dates and ids are read whole, so their digits are not checked one by one.

**A sentence whose number agrees with nothing is removed**, and the answer says so: "(1 sentence removed: its numbers were not in the table: 62.85%)". If no sentence with a number is left, the explanation becomes "(No explanation: its numbers did not match the table.)". Code also removes a sentence that says "no rows" when the table has rows.

**Measured on 43 real results.** The lab took the 43 questions of the examples half of the library (never the exam), ran their **verified** queries, so every table is right, and let the model explain each one twice: with the computed facts (the product) and with the table only.

| Variant | Explanations with an unknown number | Unknown / checked numbers | Sentences removed |
|---|---|---|---|
| table and facts (the product) | 4 of 43 | 8 of 197 | 4 |
| table only | 3 of 43 | 6 of 203 | 3 |

(`trust_lab.py explain`; median 3.68 s per explanation.) We read every removed sentence. Each one held a wrong number:

- "The shop received 15,622 payments on mobile, 12,255 on desktop, and 1,743 on tablet": 15,622 was a fact computed by code; 12,255 and 1,743 were the model's own sums of four months, and wrong (the true totals are 7,992 and 1,828).
- "144,886 visitors reached each step of the funnel": the number is in no row (the first step had 173,122).
- "The longest wait between orders was 443 days, ...": the longest wait in the table is 608 days.
- "The query returns 1,006 orders": the table has 10,063 rows.

So about one explanation in ten held a made-up number, and the check caught them all. The facts did not lower that rate here (4 against 3 of 43, a difference of one), but they gave the model the totals it needs, so it had no reason to add up rows; in an earlier run without the facts, the model summed visitors as 190,111 (the true count is 173,122). The check also removes numbers the model computed **right**, such as 2,965 (25,442 − 22,477): code cannot tell a right sum from a wrong one when the sum is in no table, so by our rule any number that code did not compute goes.

**What the check cannot see.** It checks numbers, not claims. A sentence made of allowed numbers can still be wrong, and reading the 43 explanations found at least five:

- "The highest moving average was 6,992.03 on 2016-10-10": both are cells of the table, but the true highest is 49,159.88, in a row further down.
- "Amazonas had 21 orders on both clocks": the table says 21 and 22; both numbers are allowed.
- "exactly 10% ... confirmed by the facts": no fact says so.
- A sentence with no number at all ("payments without a page view were higher than with one") cannot be checked by this method.

So the check is a net with holes: it catches invented numbers, which are the commonest slip, and not wrong comparisons. That is why the table and the provenance stay in front of the user, and why the explanation is short.

### 6. Sanity checks

A **sanity check** is a quick test that a result is possible at all, or at least not suspicious: a share above 100% cannot be right, whatever the query. Like a cashier who looks twice when a bill comes to 0.00 or to 10,000, a sanity check does not prove a number right; it catches the plainly impossible ones cheaply.

`sanity_checks()` has two levels:

- **Stop.** The answer cannot be trusted. The assistant writes **no explanation** and puts "CHECK FIRST" at the top. Stops: the query used the database server's real clock (`CURRENT_DATE`, `now()`: our data end in 2018, so the real "today" finds nothing); the query's period differs from the period the question names (part 8 reads "last month" as August 2018; a query over July is answering another question); days after or before the data; a share above 100% or below zero; a negative count or a negative sum of money.
- **Warn.** The numbers may be right, but read them with care. Warnings: the period reaches into the thin days ("12 of the period's 31 days lie from 2018-08-20 on, where the data thin out ... those days are incomplete"); the model added a period that the question did not name; zero rows came back (maybe a filter on a value that does not exist); the table was cut at the row limit; dates outside the data; a single result of 0 or empty; a suspiciously round number (a multiple of 1,000), which often means a limit or a made-up value.

The thin days come from the data itself. Orders per day fall from 256 on Monday 20 August 2018 to 14 on Wednesday the 29th; weekly orders go 1,988 (week of 6 August), 1,875 (13 August), 1,071 (20 August), 130 (27 August). So `THIN_FROM` is 20 August 2018, and a test checks it against the database. For the visits table `events`, which covers 1 April to 31 July 2018, the window is those four months.

**Measured on the whole answer** (`trust_lab.py answers`: clarify, SQL, checks, explanation and chart for 48 questions; 26 clear, 22 unclear): 7 of the 24 answers that ran had a check. The stop fired once, and rightly: for "What was the revenue last month?" (`c04`) the model filtered **July** 2018, and its explanation, which the stop then left out, gave July's 895,507.22 reais as the answer to a question about last month. The user saw instead:

```
CHECK FIRST: the question's 'last month' is 2018-08-01 to 2018-08-31, but the query used 2018-07-01 to 2018-07-31
```

Four answers got the thin-data warning (`c01`: "12 of the period's 31 days"; `c03` and `c14`: 59 of 290; `c19`: 10 of 725), two came back with zero rows (`c18`, `c22`), and two had a period the model added on its own (`c19`, `c22`).

The checks missed two wrong answers that we found by reading. For "the 10 best-selling product categories by items sold" (`c10`) the model counted distinct values of `order_item_id` (the position of an item inside its order: 1, 2, 3, ...), so health_beauty came out with 21 items; the numbers are small but possible, so no check fired. For "the week of 2018-08-13" (`c24`) the model counted 7 to 13 August instead of the Monday week 13 to 19 August: 1,908 orders where the shop's week has 1,875; the explanation then added "the highest number of orders recorded in any week", a claim no fact supported. Sanity checks catch the impossible, not the plausible.

### 7. The chart specification

A **chart specification** is a small description of a chart with no numbers in it: which kind, which column goes on which axis, what the title is. A recipe says "flour, sugar, eggs" and the cook fills in the amounts from the pantry; here the specification names the columns, and code fills the numbers from the table. Ours has five fields:

```json
{"type": "line", "x": "month", "y": "revenue", "series": null, "title": "What was the revenue of each month in 2017?"}
```

`type` is line, bar, number or table; `x` the column across; `y` the column of the measure; `series` a column that splits the data into several lines or groups (`null` when there is none); `title` the question. Charting tools such as Vega-Lite use the same idea, a chart described as JSON and drawn by a program.

`chart_spec()` chooses by **rules**, not by the model: a date column and a measure give a line; a text column with at most 25 rows gives bars; one row gives one big number; anything else stays a table. A rule cannot name a column that does not exist, and it cannot be talked into a pie chart of averages. `fill_chart()` takes the points from the table, and `render_chart()` draws them with characters: one bar of `█` per row for categories and for a line of up to 25 dates (theory part 2 shows one), or, for a longer line, a **sparkline**, a tiny line chart made of eight heights of a bar (`▁▂▃▄▅▆▇█`), one character per date, with its lowest and highest value. On the 43 verified results the rules chose 13 lines, 9 bar charts, 12 single numbers and 9 tables.

Why not let the model draw? A chart is numbers too. A model that writes the points of a chart can invent one, and a bar that is too short looks as convincing as a right one. When code fills the chart from the table, every bar is a row of the result.

### 8. Clarifying questions

A **clarifying question** is a question the assistant asks back before it answers, when the request has more than one honest reading or cannot be answered from the data. A good waiter asks "still or sparkling?" instead of guessing. But a waiter who asks five questions about every glass of water is worse: asking back costs the user time, so every question back about a clear request is a **false alarm**.

We wrote down what deserves a question back in our shop:

- **A period the data do not cover.** "Revenue yesterday" is 31 August 2018, in the thin days; "orders in 2019" is after the data. A relative period (today, yesterday, this or last week, month or year, the last N days) is compared with the usable data: if less than half of it is covered, ask. If it is mostly covered, answer, and say how it was read ("Read as: 'last year' = 2017-01-01 to 2017-12-31").
- **A ranking without a measure.** "Top customers": by money spent, by number of orders, by reviews?
- **A word the data do not have.** Profit, margin, refunds, stock, salaries, coupons: the shop's tables have no column for them, and a query would answer something else.
- **A vague question.** "How is the shop doing?" names nothing to count.

`clarify()` combines two judges. **Rules** (regular expressions, patterns of text that code matches, plus the shop's calendar) are fast and never call the model: the median time was 0.00 ms. They know the calendar exactly and catch every period problem, but only the words on their list. **The model**, with structured output (a JSON form with `unknown_words`, `kind` and `question_back`), understands words that no list has ("customer lifetime value", "support tickets"). We tuned the model's prompt on 7 questions of our own, then measured on 48 others: 26 clear questions and 22 a careful analyst would ask about. The rules' word list was written together with that set, so the rules' score on it is flattering; the 16 questions of the second table were written after the first run.

| Mode | Unclear questions caught (of 22) | False alarms (of 26 clear) |
|---|---|---|
| rules alone | 14 | 0 |
| model alone | 18 | 5 |
| either says ask (union) | 22 | 5 |
| **both** (the product) | **22** | **1** |

(`trust_lab.py clarify`; a model call took a median of 2.41 s when asked fresh.) The rules missed every word not on their list and every vague question (8 of 22). The model missed 4 of 6 period questions: told that relative dates are clear, it does not know where the data end. Its 5 false alarms: four times "no measure" for rankings that named their measure ("the 10 best-selling product categories **by items sold**", "the top 10 customers **by money spent**"), and once "revenue" as an unknown word, although revenue is one of the business definitions. So the product mode **both** asks back when the rules ask, or when the model asks for any reason but "no measure", which the rules judge better (they look for a measure word next to the ranking). It caught 22 of 22 with one false alarm ("What was the revenue last year?", where the model again called revenue unknown).

We changed the mode after seeing the first results, so we wrote 16 new questions to confirm it (8 clear, 8 unclear):

| Mode | Caught (of 8) | False alarms (of 8) |
|---|---|---|
| rules alone | 3 | 0 |
| model alone | 8 | 2 |
| union | 8 | 2 |
| **both** | **6** | **1** |

(`trust_lab.py clarify --set confirm`.) On new questions "both" missed two that the model had caught, because the model had called them "no measure": "What is the return rate per category?" (the rules know "returns" and "returned", not "return rate") and "Which are our most loyal customers?". That is the honest trade-off. Union catches more and asks more needlessly; "both" asks less often and misses some. Which is better depends on the price of each mistake, as in 'The threshold is a business decision': a needless question costs a few seconds; a missed one gives a wrong number, which the sanity checks and the provenance then have to catch. We kept "both" and wrote down its misses; with 22 and 8 unclear questions, a difference of two is far from proven.

When the clarifier asks back, the assistant runs no query at all. For "What was the revenue last week?" it says (our run):

```
Question: What was the revenue last week?

Before I answer (period, found by the rules): On the shop's calendar (today = 2018-09-01), 'last week' = 2018-08-20 to 2018-08-26, but the orders hold usable data only from 2016-09-04 to 2018-08-19. Which period do you mean?
  - the same length of time, moved back into the data: 2018-08-13 to 2018-08-19
  - 2018-08-20 to 2018-08-26 as it is, with its missing days
```

The options are computed by code: "last week" moved back to the last full week before the thin days, or the period as it is, with the warning.

### 9. What happens when the model is wrong

This is the interview question of the page. Every way our model was wrong on this page, and what the user saw:

| The model is wrong ... | What catches it | What the user sees | Measured |
|---|---|---|---|
| about whether the question is clear | rules and the model together; a wrong "clear" goes on to the checks | a question back, or an answer with "Read as" | 22/22 caught, 1/26 false alarm; 6/8 and 1/8 on new questions |
| writes a query that fails | the safe tool and the repair loop of 'Text-to-SQL, version one' | "No answer", with the error; nothing made up | 1 of 26 clear questions (`c16`) |
| answers another period | the period check | CHECK FIRST, no explanation | 1 (`c04`) |
| writes a number of its own | the number check | the sentence removed, with a note | 4 of 43 explanations; every removed number was wrong |
| a plausible query with the wrong meaning | nothing automatic | the query, the period and the definitions to read | 2 of 23 answers (`c10`, `c24`), found by reading |

Four habits make the difference. **Show the work**: the table, the query and the provenance travel with every answer, so a wrong number can be traced. **Let code compute**: whatever code can do (sums, shares, charts, dates), the model does not do. **Fail loudly**: a stop is better than a smooth wrong answer; "No answer" or "CHECK FIRST" costs a minute, a wrong number can cost a decision. **Measure the failures**: count questions back and false alarms, removed sentences, stops and misses, on questions written for that purpose, so that "the model is sometimes wrong" becomes "1 explanation in 10 held a made-up number, and the check removed it". Google's People + AI guidebook says the same in its chapter on errors: an AI product will fail, and the design question is how the user finds out and what they can do next.

### 10. Consistent, accurate outputs, in one paragraph

To make a model's outputs consistent and accurate, take the jobs that must be exact away from the model and give them to code: the query runs in a database, the arithmetic is done with exact decimals, the chart is chosen by rules and filled from the table, and dates are read against one agreed calendar. Keep the model at temperature 0 with fixed, versioned prompts (`answer-explain` version 3, `answer-clarify` version 1) and structured output where code reads its reply, and cache replies so the same request gives the same answer. Then check what the model still writes: every number in its text against the table (4 of 43 explanations held a made-up number, all removed), sanity checks on the result (a stop for a query that answered July when the user asked for August), and a question back when the request is unclear (22 of 22 caught, 1 false alarm in 26). Show the provenance, so a person can verify any number, and measure all of it on questions written for the purpose, because the checks have holes: a sentence of allowed numbers can still be wrong.

### Key terms

| Term | Meaning |
|---|---|
| **Provenance** | Where a number comes from: the query, the tables, the period, the filters, the definitions, how far the data reach |
| **Deterministic computation** | A computation that gives the same output for the same input every time, such as code adding numbers; a model writing digits is not guaranteed to |
| **Decimal** | Python's exact decimal numbers: `Decimal("0.1") + Decimal("0.2")` is exactly 0.3, while the float sum is 0.30000000000000004 |
| **Additive column** | A column whose rows may be added up, such as a count or a sum; an average, a share or a distinct count is not additive |
| **Computed fact** | A total, share, largest row or change worked out by code from the table, which the model may copy into its text |
| **Number check** | Code that finds every number in the model's text and looks for it among the table, the facts, the question and the period |
| **Tolerance** | How far a written number may be from the true one and still agree: half a unit of its last written digit |
| **Sanity check** | A quick test that a result is possible or not suspicious, such as no share above 100% |
| **Stop check** | A sanity check so serious that no explanation is written and the answer says CHECK FIRST |
| **Thin data** | The last days of the data set, from 20 August 2018, where most orders are missing; totals that touch them are too low |
| **Chart specification** | A small description of a chart (type, x, y, series, title) with no numbers in it; code fills the numbers from the table |
| **Sparkline** | A tiny line chart drawn with characters of eight heights, one per row |
| **Clarifying question** | A question the assistant asks back before answering, when the request is unclear or the data cannot answer it |
| **False alarm** | A question back about a request that was clear |
| **Assumption ("Read as")** | How the assistant read a vague part of a clear question, shown with the answer, such as "'last year' = 2017" |

### Common mistakes

- Letting the model write the totals. It predicts digits; it does not add them. Compute every total, share and change in code, and give the model the results to copy.
- Showing a number without its query and period. The reader cannot tell "last week" from "the last nine days", or a whole table from one cut at 1,000 rows.
- Adding up columns that are not additive: averages, shares, distinct counts of people.
- Computing money with floats. Use exact decimals, and keep what the database returns as `numeric`.
- Believing the number check proves an explanation right. It catches invented numbers, not a wrong claim made of allowed numbers ("the highest" when it is not).
- Writing an explanation when a check has already found a serious problem. A fluent paragraph around a wrong number makes it more convincing; stop instead.
- Reading "today", "last week" or "this month" with the server's clock. Our data end in 2018; use the shop's agreed today and know where the data thin out.
- Asking back about everything. Every needless question costs the user time; count false alarms as carefully as caught questions.
- Measuring the clarifier on the questions you tuned it on. Keep a few questions for tuning, measure on others, and write new ones after you change the design.
- Letting the model choose and fill the chart. A bar is a number too; rules choose, code fills from the table.

### Read more

- Python docs, [*decimal: Decimal fixed-point and floating-point arithmetic*](https://docs.python.org/3/library/decimal.html): why 0.1 + 0.2 is not 0.3 in floats, and how `Decimal` keeps exact digits.
- [*Vega-Lite*](https://vega.github.io/vega-lite/): "a high-level grammar of interactive graphics. It provides a concise, declarative JSON syntax": charts described as JSON, the idea of our chart specification.
- [*sqlglot* API documentation](https://sqlglot.com/sqlglot.html): the parser that reads the query's tables, conditions and grouping for the provenance.
- Google PAIR, [*People + AI Guidebook: Errors + Graceful Failure*](https://pair.withgoogle.com/chapter/errors-failing/): designing for the moments an AI product is wrong.
- Tao Yu and others, [*Spider: A Large-Scale Human-Labeled Dataset for Complex and Cross-Domain Semantic Parsing and Text-to-SQL Task*](https://arxiv.org/abs/1809.08887) (EMNLP 2018): the paper of this phase; its questions were written by people together with the query that answers each one, while real users' questions are often less clear.

## Practice

You ask one question and read every part of its answer, ask unclear questions, look at a wrong number that was caught, measure the clarifier and the number check, and run the tests. The code is [`src/orbit/text_to_sql/answer.py`](../../src/orbit/text_to_sql/answer.py), a Python module; its top explains its steps and words. You need the database running (`docker compose -f infra/docker-compose.yml up -d`), the reader account `orbit_reader` from 'A safe SQL tool' with its password in `.env`, and the made-up tables `events` and `customer_contacts` (step 1 of that page).

### 1. Ask one question and read every part (3 min)

Start the model server on GPU 0 in a second terminal (it loads Qwen3-8B, about 17 GB, onto the graphics card; wait for "Application startup complete."):

```bash
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
```

(`CUDA_VISIBLE_DEVICES=0` lets the program see only graphics card 0. Our measured runs used another card of the same server, with the same model.) Then ask:

```bash
uv run python -m orbit.text_to_sql.answer "What was the revenue of each month in 2017?"
```

The command runs the seven steps of theory part 2: it asks the clarifier, writes and runs the query with `ask()` and the product's context, reads the provenance, computes the facts with `Decimal`, runs the sanity checks, lets the model explain, checks the numbers and draws the chart. Ours is in theory part 2. Find in your output: the period in "Where the numbers come from", the definition of revenue, the share of November under "Computed by code", and the chart's JSON. Add `--json` to get the same answer as one JSON object (JSON is a text format of names and values), the form a user interface would read.

### 2. Ask unclear questions (2 min)

```bash
uv run python -m orbit.text_to_sql.answer "What was the revenue last week?"
uv run python -m orbit.text_to_sql.answer "Who are our top customers?"
uv run python -m orbit.text_to_sql.answer "What was our profit in 2017?"
uv run python -m orbit.text_to_sql.answer --clarify off "What was the revenue last week?"
```

The first three ask back and run no query. The fourth turns the clarifier off (`--clarify` chooses the mode: `both`, the default, or `union`, `rules`, `model`, `off`) and shows what Priya got. Ours:

```
Question: What was the revenue last week?

Answer: The revenue last week was $55,900.46. This is the total revenue for the entire period from August 23 to August 31, 2018.

Table:
revenue
55,900.46
(1 row)

Chart {"type": "number", "x": null, "y": "revenue", "series": null, "title": "What was the revenue last week?"}
What was the revenue last week?
  revenue: 55,900.46

Read with care:
  - 9 of the period's 9 days lie from 2018-08-20 on, where the data thin out (orders fall from 256 on 20 August 2018 to 14 on the 29th): those days are incomplete

Where the numbers come from:
  SQL: SELECT SUM(price) AS revenue FROM order_items JOIN orders ON order_items.order_id = orders.order_id WHERE CAST(orders.order_purchase_timestamp AS DATE) >= '2018-08-23' AND CAST(orders.order_purchase_timestamp AS DATE) < '2018-09-01'
  tables: order_items, orders
  period: 2018-08-23 to 2018-08-31  (CAST(orders.order_purchase_timestamp AS DATE) >= '2018-08-23'; CAST(orders.order_purchase_timestamp AS DATE) < '2018-09-01')
  filters: none
  rows: 1, 0.050 s in the database
  definition used: revenue: Revenue is the sum of order_items.price of the orders placed in the period: without freight_value, with orders of every status, dated by orders.order_purchase_timestamp. It is never order_payments.payment_value (what customers paid, freight included).
  the shop's today: 2018-09-01; data from 2016-09-04 to 2018-10-17
  query written in 1 try; model: clarify 0.0 s, sql 4.5 s, explain 2.5 s
```

The model's "week" has nine days, and the warning tells you so. (The model also wrote "$": the shop's money is reais. The number check compares digits, not currency signs.)

### 3. Look at a wrong number that was caught (2 min)

The lab script [`trust_lab.py`](../../labs/113-numbers-you-can-trust-tables-and-charts/trust_lab.py) holds the measurements of this page; its questions are in [`clarify_questions.json`](../../labs/113-numbers-you-can-trust-tables-and-charts/clarify_questions.json). Print the whole answer to one of them:

```bash
uv run python labs/113-numbers-you-can-trust-tables-and-charts/trust_lab.py show c04
```

`c04` is "What was the revenue last month?". Ours stopped with CHECK FIRST, because the query summed July (theory part 6). Your model may write another query; if it writes the right one, the answer goes through. Then open [`results-explain.json`](../../labs/113-numbers-you-can-trust-tables-and-charts/results-explain.json), search for `"removed"`, and read the four sentences theory part 5 lists.

### 4. Measure the clarifier and the number check (2 min to start; the runs take minutes)

```bash
uv run python labs/113-numbers-you-can-trust-tables-and-charts/trust_lab.py clarify
uv run python labs/113-numbers-you-can-trust-tables-and-charts/trust_lab.py clarify --set confirm
uv run python labs/113-numbers-you-can-trust-tables-and-charts/trust_lab.py explain
uv run python labs/113-numbers-you-can-trust-tables-and-charts/trust_lab.py answers
```

`clarify` asks the 48 questions in four modes and prints the first table of theory part 8 with every miss and false alarm (the three modes that use the model send the same request, so it is about 48 model calls of 2.4 s: two minutes). `--set confirm` asks the 16 questions written later. `explain` runs the 43 verified queries of the examples half and lets the model explain each result twice (86 explanations of about 3.7 s: five to six minutes). `answers` runs the whole answer on the 48 questions (about 11 s of model time for each of the 26 that get a query: five to six minutes). Every model reply goes into the reply cache of 'Text-to-SQL, version one' (`data/text_to_sql/model-cache.jsonl`), so a second run takes seconds; put `--fresh` before the command to ask again. Our results are in the lab folder (`results-clarify.json`, `results-clarify-confirm.json`, `results-explain.json`, `results-answers.json`); yours replace them.

### 5. The tests (1 min)

```bash
uv run pytest -q tests/test_text_to_sql_answer.py
```

[`tests/test_text_to_sql_answer.py`](../../tests/test_text_to_sql_answer.py) needs no graphics card and no model: a fake model and a fake safe tool stand in for them. The tests check the rules of the clarifier, the provenance of a query, the column kinds and the facts (with exact decimals), every stop and warning, the number check (a sentence with "4 million" for 2.8 million is removed; "62.85%" for a value that is already a percent does not pass), the chart specifications, and the whole answer: an unclear question runs nothing, a stop writes no explanation. Two tests use the real database (the data range and the thin days; the facts against the database's own sum) and are skipped (`s`) without it. Ours: `46 passed in 0.94s` with the database, `44 passed, 2 skipped` without it.

### What you built

- **The trusted answer**, [`src/orbit/text_to_sql/answer.py`](../../src/orbit/text_to_sql/answer.py): `answer(question, ...)` returns a `TrustedAnswer` with `as_text()` and `as_dict()`; `clarify()` (rules and model, modes both, union, rules, model, off), `provenance()`, `compute_facts()` with `Decimal`, `sanity_checks()` (stop and warn), `explain()` and `check_numbers()`, `chart_spec()`, `fill_chart()` and `render_chart()`; the command `uv run python -m orbit.text_to_sql.answer "question"`. It builds on `ask()` with the product's context, and passes solved examples on to `ask()` when 'Examples that fit the question' gives it some (`answer(question, examples=[(question, sql), ...])`); it does not need them.
- **The lab**, [`labs/113-numbers-you-can-trust-tables-and-charts/`](../../labs/113-numbers-you-can-trust-tables-and-charts/): 48 questions plus 16 for confirmation, and the commands `clarify`, `explain`, `answers`, `show`.
- Measured (Qwen3-8B, temperature 0, one run each): the clarifier caught 22 of 22 unclear questions with 1 false alarm in 26 clear ones (6 of 8 and 1 of 8 on new questions); 4 of 43 explanations of verified results held a number that was in nothing code knew, and every one of those numbers was wrong; on the whole answer, 1 stop (a query over the wrong month), 4 thin-data warnings, 2 wrong answers that no check caught.
- 46 tests in [`tests/test_text_to_sql_answer.py`](../../tests/test_text_to_sql_answer.py).
- What comes next: the drill 'Drill: did you mean? Edit distance' finds the closest word to a typo, and the review of the phase puts the whole assistant together.

## Quiz after

A few words used below: **provenance** is where a number comes from (query, tables, period, filters, definitions); a **computed fact** is a number code worked out from the table; a **sanity check** is a quick test that a result is possible; a **chart specification** is a description of a chart with no numbers in it; a **clarifying question** is a question the assistant asks back before it answers.

**1.** Priya's answer, 55,900.46 reais for "last week", came from a query that ran and summed the right column. Why is such a number worse than no number at all?

- A. Because the model should never answer questions about money
- B. Nothing in a number shows that it is wrong: in a confident sentence it gets acted on (Priya nearly phoned sellers), while no number sends the person to ask someone who knows
- C. Because the number had two decimals
- D. Because a query over nine days is slower than one over seven

**Your answer:**

**2.** What does the part "Where the numbers come from" of an answer show?

- A. The SQL that ran, the tables, the period read from its conditions, the filters, the grouping, the row count and whether the table was cut, the business definitions the question touches, the shop's today and how far the data reach, and the tries and times
- B. The model's reasoning, step by step
- C. The names of the people who checked the number
- D. Only the SQL

**Your answer:**

**3.** Under "Computed by code", November 2017 has 16.4% of the year's revenue. Who worked out 16.4%, and how?

- A. The model, in its explanation
- B. PostgreSQL, because the query asked for a share
- C. The chart, from the length of the bars
- D. Code, from the table: share = part ÷ whole × 100, 1,010,271.37 ÷ 6,155,806.98 × 100, with exact decimals; the model may only copy it

**Your answer:**

**4.** The true revenue is 13,591,643.70. Does the number check accept "13.6 million" in an explanation?

- A. Yes: one decimal of millions gives a tolerance of ½ × 0.1 × 1,000,000 = 50,000, and 13,600,000 is 8,356.30 away; "13.7 million" (108,356.30 away) would be refused
- B. No: only the exact digits 13,591,643.70 are accepted
- C. Yes, because every number with "million" is accepted
- D. No, because words such as "million" cannot be checked

**Your answer:**

**5.** An explanation said "12,255 on desktop and 1,743 on tablet"; neither number was in the table or the facts. What did the assistant do?

- A. It showed the sentence in red and kept it
- B. It removed the sentence and said so under the answer; both numbers were the model's own wrong sums (the true totals are 7,992 and 1,828)
- C. It asked the model to try again until the numbers matched
- D. It replaced the numbers with the right ones from the table

**Your answer:**

**6.** Which mistake can the number check NOT catch?

- A. A number that is in no row of the table
- B. A total the model added up itself
- C. "No rows" written about a table that has rows
- D. A wrong claim made of allowed numbers, such as "the highest moving average was 6,992.03" when a row further down has 49,159.88

**Your answer:**

**7.** For "What was the revenue last month?" the model's query summed July 2018. What did the user see?

- A. The July revenue, explained as last month's revenue
- B. "CHECK FIRST: the question's 'last month' is 2018-08-01 to 2018-08-31, but the query used 2018-07-01 to 2018-07-31", and no explanation, because a stop check fired
- C. A question back about which month
- D. An error message from the database

**Your answer:**

**8.** Who chooses the chart, and where do its numbers come from?

- A. Rules in code choose it from the column kinds (a date and a measure give a line, a few categories give bars, one row a single number); the specification holds no numbers, and code fills them from the table
- B. The model chooses it and writes the points
- C. The user draws it by hand from the table
- D. PostgreSQL draws it

**Your answer:**

**9.** On the 48 questions, the clarifier in mode "both" caught 22 of 22 unclear questions with 1 false alarm in 26 clear ones; on 16 questions written later it caught 6 of 8 with 1 false alarm. What is the honest reading?

- A. "Both" is perfect, because it caught 22 of 22
- B. The model alone is better, because it caught 8 of 8 later, so the rules can be removed
- C. "Both" trades caught questions for fewer false alarms: it ignores the model's "no measure" verdict, which removed 4 false alarms and, on new questions, 2 right questions back; with so few questions a difference of two is not proven, and the misses are written down
- D. The clarifier cannot be measured, because "unclear" is a matter of taste

**Your answer:**

**10.** A user asks "What was the revenue yesterday?" on the shop's today, 1 September 2018. What does the assistant do?

- A. It sums the revenue of 31 August 2018 and explains it
- B. It uses the server's real date and returns 0 rows
- C. It asks back: yesterday (31 August 2018) lies in the thin days where the data are incomplete, so it offers an earlier period or the day as it is, with a warning, and runs no query until the user answers
- D. It refuses to answer questions with relative dates

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Text-to-SQL:** a system in which a language model turns a question in words into a database query, which then runs.
- **Provenance:** where a number comes from: the query, the tables, the period, the filters, the definitions.
- **Sanity check:** a quick test that a result is possible at all, such as no share above 100%.

**1. What happens in your product when the model is wrong?**

*Think of each way it can be wrong (unclear question, failing query, another period, a made-up number, a plausible wrong query), what catches each one, what the user sees, and the numbers you measured.*

**2. How do you make the outputs of a language model consistent and accurate?**

*Think of what you take away from the model (SQL runs in the database, arithmetic in code, charts by rules), fixed prompts and temperature 0, checks on what it still writes, and measuring.*

**3. Why should the model not do the arithmetic in an analytics assistant?**

*Think of tokens versus numbers, a sum slip you saw, deterministic code with exact decimals, additive and non-additive columns.*

**4. When should an assistant ask a clarifying question, and how do you know it asks well?**

*Think of the kinds of unclear questions, rules and a model, caught questions and false alarms, a confirmation set, and the cost of each mistake.*

**5. How would you check the numbers in a generated explanation?**

*Think of finding numbers and dates in text, the allowed values, a tolerance for rounding, what to do with a failure, and what the check cannot see.*

**6. What sanity checks would you put on a text-to-SQL answer?**

*Think of impossible values, the real clock, the period of the question against the query, incomplete data, zero rows and cut tables, and which checks stop an answer.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask them yourself. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 185 | How do you make sure a model's outputs are consistent and accurate? | [Interview question 2](#answers-interview-questions), [Theory, parts 4, 5 and 10](#4-deterministic-computation-code-does-the-arithmetic) |
| AI 405 | What happens in your product when the model is wrong? | [Interview question 1](#answers-interview-questions), [Theory, part 9](#9-what-happens-when-the-model-is-wrong) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 113 | [Numbers you can trust: tables and charts](phase-10-text-to-sql/113-numbers-you-can-trust-tables-and-charts.md) | Build | 7/10 | 9/10 | 2027-04-12 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 4 of the practice (put the next free number in the first column):

```
| N | 113 · Numbers you can trust: tables and charts | The trusted answer around text-to-SQL (Qwen3-8B, product context, temperature 0, 1 run): a clarifier of rules plus the model with structured output, provenance read by sqlglot, facts computed with Decimal, stop and warning checks, an explanation from the result only with every number checked, a chart specification filled by code | clarifier (mode both): 22/22 unclear questions caught, 1/26 false alarms; on 16 later questions 6/8 and 1/8; explanations of the 43 verified examples-half results: 4/43 held a number found in nothing code knew (8 of 197 numbers), all removed and all wrong | rules alone 14/22 and 0/26; model alone 18/22 and 5/26; union 22/22 and 5/26; model call 2.41 s, rules 0.00 ms (medians); table-only explanations 3/43; whole answer on 48 questions: 23 answered, 1 stop (query over July for 'last month'), 1 no answer, 23 asked back, 4 thin-data warnings, 2 wrong answers no check caught; model 11.3 s per answered question (median) | uv run python labs/113-numbers-you-can-trust-tables-and-charts/trust_lab.py clarify (--set confirm); ... explain; ... answers |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git add -A
git commit -m "Iteration 113: Numbers you can trust: tables and charts"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'The schema as context', theory part 8: the product keeps all layers but the sample rows (`ctx-no-samples`, now `DEFAULT_LAYERS`): 4 of 44 on the exam, the meaning fixes (revenue as item prices in 11 of 11), and no real row of data in the prompt. This page's `answer()` calls `ask()` with exactly that context.
*Why not the others:* A: names only is version one, 1 of 44. B: the sample rows cost about 2,900 tokens and helped nothing. C: those two alone left the model without the definitions.

**2. B.** Taught in 'The schema as context', theory part 9: with 3 flips, all in one direction, the sign test asks how often a fair coin gives 3 heads or 3 tails in 3 throws: 2 × (½)³ = 0.25. Not yet more than luck. The context was kept because it fixes real meaning mistakes, not because of the score. This page counts its own small numbers the same way: a difference of two questions back is not proven.
*Why not the others:* A: "none worse" with three flips is still luck one time in four. C: a small p is evidence for a difference, not against; 0.25 is not small. D: more questions make a difference easier to show, not harder.

**3. A.** Taught in 'An exam made of your own queries', theory part 8: 14 queries needed a repair, 6 then ran, and none of those 6 was right; 8 never ran, mostly with the same error three times. A repair makes a query run, not right. This page adds checks after the query runs, because "it ran" says nothing about the number.
*Why not the others:* B: none of the repaired ones was right. C: the tool runs every query that passes its check, repaired or not. D: the score stayed 1 of 44.

**4. B.** Taught in 'Text-to-SQL, version one', theory part 8: in PostgreSQL `DOW` counts Sunday as 0 and Monday as 1, so `IN (0, 1)` counted Sundays and Mondays: 28,156 instead of 22,847. No error, no warning: a wrong number that looks right, the subject of this page.
*Why not the others:* A: there was no error to repair. C: `EXTRACT` is allowed. D: the query returned a plausible count.

**5. A.** Taught in 'A safe SQL tool', theory part on the check: sqlglot's scopes tell a CTE's name from a real table's, so `tables` lists `customers` and `orders` and leaves out `o`. This page's provenance reads the tables the same way and shows them under "Where the numbers come from".
*Why not the others:* B and C: `o` is a named step of the query, not a table of the database. D: `WITH ... SELECT` is an allowed kind of query; only a CTE that writes is refused.

**6. C.** Taught in 'Grounded answers and citations', theory part on checking the numbers: a label such as `[damaged-and-wrong-items § The time limit: 90 days]` holds the number 90, so "It depends [...90 days]" would pass a check for 90. The eval strips the labels first. This page's number check reads dates, durations and ids whole for the same reason: their digits must not count as separate numbers.
*Why not the others:* A: length has nothing to do with it. B: the labels are required. D: the labels are shown to the customer; they are removed only inside the eval.

**7. A.** Taught in 'Hallucinations: measure and reduce', theory part 3: "R$ 100" was computed right (10% of R$ 1,000) and is in no chunk; a number check alone flags it. On the golden set the reference answer holds the right result; in production a person reads the flags. This page avoids the problem for its own facts by letting code compute them and giving them to the model as allowed numbers; a number the model computes itself is still removed, right or wrong.
*Why not the others:* B: the answer was right. C: the percent was correct. D: a size limit would let large wrong numbers through.

**8. C.** Taught in 'Why did the number drop?', theory part 2: check the thermometer before treating the patient: row counts, load times, duplicates, segments that vanished, definitions. Data problems have sharp edges (an exact zero, a clean cut) and fix themselves when the late data arrive. This page builds one such check into every answer: the warning for the thin days after 20 August 2018.
*Why not the others:* A: calling people about a broken number is the embarrassing case. B: splitting comes after the data are checked. D: waiting is no investigation.

**9. D.** Taught in 'The threshold is a business decision', theory parts 2 and 3: a price for each of the four boxes, the total cost of every threshold, the cheapest line. This page's clarifier is a line of the same kind: a needless question back and a missed one have different prices, and the mode is chosen with them in mind.
*Why not the others:* A: 0.5 is a habit, not a decision. B: F1 knows nothing about the prices. C: the limit of calls was a constraint on top of the cost, not the way the line was chosen.

**10. B.** Taught in 'The schema as context', theory part 8: a description says something about a column; a definition says what a word of the question means, which is what the model looks up when it reads "revenue". This page shows the definitions the question touched under "Where the numbers come from", so the user reads which meaning was used.
*Why not the others:* A: nothing was cut. C: the form of the letters was not the cause. D: the descriptions were in the prompt of `ctx-descriptions`.

### Answers: quiz after

**1. B.** Theory part 1: a wrong number has the same digits, decimals and confidence as a right one, so it is believed and acted on; Priya nearly phoned sellers about a drop that the shop never had. No number makes her ask Maya and get the truth a little later. That is why this page stops, warns and asks back instead of always answering.
*Why not the others:* A: money questions are what the assistant is for; it must answer them traceably. C: decimals are not the problem; a wrong period and thin data are. D: speed has nothing to do with it.

**2. A.** Theory part 3: provenance is everything needed to trace the number: the SQL, the tables, the period (read from the conditions by sqlglot), the filters, the grouping, the row count and whether it was cut, the definitions, the shop's today, the data range, the tries and the times. Priya's "period: 2018-08-23 to 2018-08-31" alone would have shown the nine-day week.
*Why not the others:* B: the model's reasoning is not shown, and could be made up too. C: no person checks each answer. D: the SQL alone does not say how far the data reach or which definition was used.

**3. D.** Theory part 4: `compute_facts()` computes every share, total and change from the table with Python's exact `Decimal`: 1,010,271.37 ÷ 6,155,806.98 = 0.1641, times 100 is 16.4%. The model receives the fact as text and may only copy it; the number check accepts it because code knows it.
*Why not the others:* A: the model never computes; when it did, it got sums wrong. B: the query returned monthly revenues, not shares. C: the chart is drawn from the same table; it computes nothing.

**4. A.** Theory part 5: the tolerance is half a unit of the last written digit, ½ × 10^(−d) × scale: with d = 1 and scale 1,000,000 it is 50,000. 13,600,000 is 8,356.30 from the true value, so it agrees; 13,700,000 is 108,356.30 away, so it does not.
*Why not the others:* B: a person may round; the tolerance allows exactly the rounding that was written. C: "13.7 million" is refused. D: the check reads scale words: thousand, million, billion.

**5. B.** Theory part 5: `check_numbers()` removes a sentence with a number found in nothing code knows, and the answer says which number. Both were the model's own sums over four months, and wrong (true 7,992 and 1,828); the third number of the sentence, 15,622, was a fact. Every removed number on the 43 verified results was wrong.
*Why not the others:* A: a wrong number in red is still a wrong number to read; it is removed. C: no second try: the table and the facts stay, and the explanation is optional. D: code cannot know which number the model meant.

**6. D.** Theory part 5: the check compares numbers, not claims. 6,992.03 and the date are cells of the table, so the sentence passes, although the true highest value is 49,159.88. At least five such explanations were found by reading. Rule 3 of the prompt (say "highest" only when a fact says it) reduces them; it does not end them.
*Why not the others:* A and B: those are exactly what the check removes. C: code removes "no rows" when the table has rows.

**7. B.** Theory part 6: code reads "last month" from the question as 1 to 31 August 2018 (the shop's today is 1 September), and the query's period as July. Two different periods are a stop: no explanation is written, and the answer starts with CHECK FIRST. Without the check, July's 895,507.22 would have been explained as the answer.
*Why not the others:* A: that is what happens without the check. C: "last month" is fully covered by the data, so it is clear; it is the query that is wrong. D: the query ran without an error.

**8. A.** Theory part 7: `chart_spec()` applies rules to the column kinds; the specification (type, x, y, series, title) names columns, never values; `fill_chart()` takes the points from the table. A rule cannot invent a column, and a bar cannot be shorter than its row.
*Why not the others:* B: a model that writes the points can invent one. C: the code draws it as text. D: the database returns the table; the chart is drawn by our code.

**9. C.** Theory part 8: "both" leaves the "no measure" verdict to the rules, because the model called rankings with a measure "no measure" four times; on the new questions the same choice dropped two of the model's right questions back. Union would catch more and ask needlessly more often. With 22 and 8 unclear questions, a difference of two is not proven; the misses are written down, and the price of each mistake decides.
*Why not the others:* A: 22 of 22 on the set the rules were written with flatters them; the new set shows misses. B: the model alone missed 4 of 6 period questions and had 5 false alarms in 26. D: we measured it with questions labeled in advance, by kind.

**10. C.** Theory part 8: the rules read "yesterday" on the shop's calendar as 31 August 2018, compare it with the usable data (up to 19 August for orders), find it not covered, and ask, offering an earlier period or the day as it is. No query runs until the user answers.
*Why not the others:* A: that day's numbers are incomplete; a sum of it is a wrong number that looks right. B: the server's real clock is never used; a query that uses it is a stop. D: a relative period that the data cover, such as "last year", is answered, with "Read as" under the answer.

### Answers: interview questions

#### 1. What happens in your product when the model is wrong?

It depends on how it is wrong, so I list the ways and what catches each. If it misjudges whether the question is clear, the clarifier of rules plus the model asks back (22 of 22 unclear questions caught, 1 false alarm in 26 clear ones; 6 of 8 caught on questions written later). If it writes a query that fails, the safe tool and the repair loop try again, and otherwise the user gets "No answer" with the error, never a made-up number. If the query answers another period than the question, a stop check fires: no explanation, "CHECK FIRST" with both periods; it caught a query over July for "last month". If the explanation contains a number of its own, code removes the sentence and says so: 4 of 43 explanations of verified results had one, and every removed number was wrong. What nothing automatic catches is a plausible query with the wrong meaning, such as counting `order_item_id` values as items: for that, every answer shows its table, its SQL, its period, its filters and the business definition it used, so a person can trace it. The design rule: let code do whatever must be exact, fail loudly instead of smoothly, show the work, and measure the failure rates on questions written for it.

#### 2. How do you make the outputs of a language model consistent and accurate?

Take the exact jobs away from the model. In our analytics assistant the model writes a query and two or three sentences; the database computes the result; code computes totals, shares and changes with exact decimals and fills the chart from the table, chosen by rules; dates are read against one agreed calendar. For consistency: temperature 0, versioned prompts, structured output where code reads the reply, a reply cache. For accuracy: check what the model still writes. Every number in the explanation is looked up in the table and the facts with a tolerance for rounding, and a sentence with an unknown number is removed; sanity checks stop impossible or mismatched results; unclear questions get a question back. Then measure: the share of explanations with made-up numbers (4 of 43), the stops, the questions back and the false alarms, and read the failures, because a sentence made of right numbers can still make a wrong claim.

#### 3. Why should the model not do the arithmetic in an analytics assistant?

A language model writes digits as tokens; it predicts them, it does not add them. With every row in front of it, ours wrote 109 + 8,334 + 503 + 38 = 8,884 (true: 8,984), summed visitors to 190,111 (true: 173,122), and gave desktop payments as 12,255 (true: 7,992). The answers look perfect. Code is deterministic: the same table always gives the same sum, and with Python's `Decimal` (or the database's `numeric`) money adds up to the cent: 13,591,643.70. Code also knows what may be added: counts and sums are additive, averages, shares and distinct counts are not. So code computes the facts, the model copies them, and a check removes any number it wrote on its own.

#### 4. When should an assistant ask a clarifying question, and how do you know it asks well?

When the request has more than one honest reading, or the data cannot answer it: a period the data do not cover ("yesterday" in incomplete data, "2019"), a ranking without a measure ("top customers"), a word the data do not have ("profit", "refunds"), or a question with nothing to count. Rules are fast and exact for the calendar and a known list of words; the model understands words no list has; we combine them. To know it asks well, label questions in advance (clear or unclear, by kind), count caught questions and false alarms, tune on a few and measure on others, and confirm on new questions after any change: ours caught 22 of 22 with 1 false alarm, then 6 of 8 with 1 on new questions. Both kinds of mistake have a price: a needless question costs seconds, a missed one a wrong number, so the line is a business decision.

#### 5. How would you check the numbers in a generated explanation?

Find every number and date in the text with patterns (thousands separators, decimals, percents, "million", dates in several forms; durations and ids read whole). Build the set of allowed values: every cell of the table, the facts code computed, the numbers in the question, the row count and the period. A written number agrees when an allowed value, rounded to the written digits, gives it: the tolerance is half a unit of the last written digit, so "13.6 million" passes for 13,591,643.70 and "13.7 million" fails. Remove a sentence whose number agrees with nothing, and say so; never patch the number, because code cannot know what the model meant. Then be honest about the limit: the check sees numbers, not claims. "The highest value was X" passes when X is in the table but not the highest; that needs facts from code, a prompt rule, and the table shown next to the text.

#### 6. What sanity checks would you put on a text-to-SQL answer?

Two levels. Stops, where no explanation is written: the query uses the server's real clock instead of the agreed date; the query's period differs from the period in the question; days outside the data; a share above 100% or below 0; a negative count or sum of money. Warnings, shown with the answer: the period touches incomplete data (ours: orders thin out from 20 August 2018, "12 of the period's 31 days" are incomplete); the model added a period the question did not name; zero rows (often a filter on a value that does not exist); a table cut at the row limit; a single 0; a suspiciously round number. They are cheap and catch the impossible; they do not catch a plausible wrong query, so the provenance is shown as well.

<!-- nav:start -->
**Previous:** [112 · Where the SQL goes wrong](112-where-the-sql-goes-wrong.md) · **Next:** [114 · Drill: did you mean? Edit distance](114-drill-did-you-mean-edit-distance.md) · [Phase 10: Ask the data](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Orbit has a console, with three tabs to click.* (The Orbit console, in 8 iterations)
<!-- nav:end -->
