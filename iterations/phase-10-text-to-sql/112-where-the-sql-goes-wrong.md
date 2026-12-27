# 112 · Where the SQL goes wrong

`AI` · `Lab` · [Phase 10: Ask the data](README.md) · 30 minutes

**Goal:** find out what to fix first. Take the 34 exam questions the product failed, sort every failure by kind with a written rule for each kind, have a second rater sort them too, count the kinds and cut the questions into slices, then fix the largest group (queries that PostgreSQL refuses) in product code, choosing the fix on the development questions only, and run the exam once to say honestly what the fix rescued and what it broke.

**You will learn:** what failure analysis is, and the five steps from a score to a fix; what an error taxonomy is and the ten kinds of SQL failure we found; how one failure can have several kinds, and the decision rule that gives it one primary kind; how to check a taxonomy with a second rater and Cohen's kappa, read out loud with our numbers; the three counts per kind, and why the largest group is not always the largest gain; what a slice is and how far a small slice can be trusted; why the repair loop kept sending the same query back, and the candidate fixes, thinking mode among them; how to choose among them without looking at the exam; what the exam said; and how to answer "Your text-to-SQL system is right 70% of the time. How do you find out what to fix first?" in an interview.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **uv:** the tool that installs Python and the libraries the project needs; `uv run python ...` runs a Python file with them ('Setup and first LLM call').
- **SQL, query, PostgreSQL:** SQL is the language of databases; a **query** is a question to the database, such as `SELECT count(*) FROM orders`; PostgreSQL is the database that holds the shop's data ('Meet the data: load the shop into Postgres').
- **CTE (step):** a named part of a query written with `WITH name AS (SELECT ...)`; later parts read it like a table ('CTEs, subqueries and views').
- **The repair loop:** when PostgreSQL refuses a query, the model gets its query and the error back and tries again, three tries in all ('Text-to-SQL, version one').
- **The exam and the examples half:** the question library (87 questions with verified SQL from 'Questions in SQL') was split once into 44 exam questions and 43 solved examples; the exam compares the result of the generated query with the result of the verified one ('An exam made of your own queries'). The examples half doubles as the **development questions**: the questions a change is tried on before the exam.
- **The product, before this page:** the variant `shots-embed-3`, the data dictionary plus three solved examples chosen by meaning: **10 of 44** on the exam, 4 of 43 on the development questions ('Examples that fit the question').
- **Open coding, sign test:** open coding is a first reading where each bad answer gets a short note in your own words ('Look at the answers first'); the sign test asks whether the flips between two versions (cases that passed in one and failed in the other) are more uneven than coin tosses ('Is the difference real?').

> **From Ravi, head of ads:** I asked the assistant which channel brought the most paying visitors last month, and it told me it could not answer. The week before it gave me a number that was wrong. Before you add anything new, tell me why it fails, which reason is the most common, and fix that one. And when you say it is better, show me what got worse too.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Count the kinds, slice the exam, read the errors, see the hints, compare the exam runs | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you saw, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what this page builds on: the product's examples ('Examples that fit the question'), its context ('The schema as context'), the exam ('An exam made of your own queries'), version one ('Text-to-SQL, version one') and the safe tool ('A safe SQL tool'). Three come from further back, from the pages whose methods this page reuses: reading failures ('Look at the answers first'), the sign test ('Is the difference real?') and funnels ('Funnels and pivots'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 112` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **query** is a question to the database written in SQL; the **model** is the language model that writes the queries (Qwen3-8B); the **exam** is the 44 library questions it is scored on, by comparing the result of its query with the result of a verified query; the **repair loop** sends a failed query and the database's error back to the model for another try.

**1.** *(review: 'Examples that fit the question')* Without examples, 3 exam questions were repaired and none of them came out right; with three examples chosen by meaning, 8 were repaired and 3 of them passed. Why did the repair loop start to work?

- A. The examples made the database's errors shorter
- B. The examples stay in the conversation at every repair, so the second try has a solved pattern to fall back on
- C. The repair loop got more tries with examples
- D. The examples were exam queries

**Your answer:**

**2.** *(review: 'Examples that fit the question')* For "Of the contacts who named interests, how many named at least one category they really bought?" the closest example had a cosine of 0.385 (a cosine is a score of closeness in meaning, from -1 to 1), and the three examples were about mail providers and seller rankings. What does that show?

- A. That the embedding model is broken for questions about contacts
- B. That the pool contained the question's own answer
- C. That similarity search always returns k examples, however far they are; questions whose best cosine was at or above the median passed 7 of 22, those below it 3 of 22, so a threshold or a fallback is worth measuring
- D. That a cosine below 0.5 means the question is ambiguous

**Your answer:**

**3.** *(review: 'The schema as context')* That page added four general lines to the data dictionary (the file that describes the shop's tables, columns and words) after reading failures. Which failures did it read to write them?

- A. The exam's failures, question by question
- B. Failures reported by users of the assistant
- C. None: the lines came from a textbook
- D. The failures of the examples half, the development questions; the exam was run after the lines were fixed, never to choose them

**Your answer:**

**4.** *(review: 'An exam made of your own queries')* On the exam, version one wrote a query that ran for 36 of 44 questions, and 1 of 44 was right. What does "a query ran" tell you?

- A. That 36 answers were right but formatted differently
- B. That the exam's comparison is broken
- C. Very little about being right: a query that runs can still answer another question; the score that counts compares results
- D. That the model needs fewer tries

**Your answer:**

**5.** *(review: 'An exam made of your own queries')* The notes of the exam (evals/sql_exam_notes.json: which columns a question really asks for, and accepted second readings) have a hash in the version block of every report. Why?

- A. To make the reports smaller
- B. Because the notes are secret
- C. A change in the notes changes what passes, so it changes the exam: two reports with different notes hashes did not take the same exam and cannot be compared as if they had
- D. Because the model reads the notes

**Your answer:**

**6.** *(review: 'Text-to-SQL, version one')* On the twenty questions of that page's own set, version one got 15 right. Which kind of mistake did NOT appear among the 5 wrong ones?

- A. Wrong column names, a wrong dialect, syntax errors: every query ran at the first try; the mistakes were about meaning (people counted with the wrong column, orders instead of items, the wrong "today")
- B. Counting orders where the question asked for items
- C. Using the real date instead of the shop's today
- D. Counting people with the wrong column

**Your answer:**

**7.** *(review: 'A safe SQL tool')* In the demo of the safe tool, 14 of 17 attacks were stopped by the check (sqlglot reads the query before it runs). What stopped the query that joined `order_items` with itself?

- A. The reader account, which may not read `order_items`
- B. The statement timeout, after 3.00 s: the query was an honest-looking SELECT on an allowed table, so only the time limit could stop it
- C. The row limit
- D. The check, because a self-join is on the deny-list

**Your answer:**

**8.** *(review: 'Look at the answers first')* Which note on a bad answer follows the habits of open coding (the first pass of reading, where each bad answer gets a short note in your own words)?

- A. "Promises a R$ 20 code for 2 days late; that code is for 4 to 10 days. Took a line from the wrong row of the table"
- B. "The model is bad at dates"
- C. "Retrieval failure"
- D. "Wrong"

**Your answer:**

**9.** *(review: 'Is the difference real?')* The sign test compares two versions on the same cases. Why does it count only the cases that flipped (passed in one version and failed in the other)?

- A. A case that passed in both, or failed in both, says nothing about which version is better; if the change did nothing, each flip would be a coin toss, and the test asks how unlikely the split of the flips is
- B. Because the other cases are too many to count
- C. Because flips are always caused by the change
- D. Because cases that pass in both are mistakes of the exam

**Your answer:**

**10.** *(review: 'Funnels and pivots')* That page wrote a note "For the assistant" about funnels (the steps from a page view to a payment). What default did it give?

- A. One visitor over the whole data, steps in any order
- B. One session, steps in any order
- C. One order, with the payment first
- D. A visitor on a shop day as the unit, with the steps in order; say the unit with every number, and compute a total rate as a sum divided by a sum

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

This theory has ten short parts. Parts 1 to 3 say how to sort failures, part 4 checks the sorting, parts 5 and 6 count, parts 7 to 9 fix the largest group and measure it, and part 10 is the answer to the interview question in one paragraph.

### 1. Seventy percent, then what

A score is one number: **10 of 44** for the product (the variant `shots-embed-3`: the data dictionary, the description of the shop's tables, columns and words, plus three solved examples chosen by meaning, 'Examples that fit the question'). It says how often the assistant is right. It does not say why it is wrong, so it does not say what to fix. Thirty-four failed questions can be thirty-four different stories, or the same story thirty-four times.

**Failure analysis** is the work of reading the failures and turning them into a short list of reasons with counts. A doctor does the same with a ward of patients: she does not try a new medicine on everybody because the average temperature is high; she sorts the patients by illness, counts each illness, and treats the most common one that she knows how to treat. The steps:

1. Collect the failures with everything needed to read them: the question, the generated query, its result or its error, and the verified answer.
2. Read each one and write what you see, in your own words: the habit of open coding from 'Look at the answers first' ("joins orders.customer_id to customer_unique_id: 0 rows", not "bad at joins").
3. Group the notes into **kinds**, and write one rule per kind that says which failures belong to it. The list of kinds with their rules is an **error taxonomy**.
4. Sort every failure with the rules, count each kind, and cut the questions into **slices** (groups by a property, such as folder or length) to see where the failures sit.
5. Pick the largest group that a change can reach, fix it on development questions, and run the exam once to measure the fix, the questions it rescued and the questions it broke.

The interview question asks about 70%; our product is at 23%. The method is the same: at 70% the failures are fewer and stranger, and reading them matters even more.

### 2. An error taxonomy for SQL

We read the 34 failures of the exam and the 39 failures of the development questions (the examples half, the 43 solved questions that are not the exam). The notes fell into ten kinds. The rules are in [`evals/sql_failures.json`](../../evals/sql_failures.json), with one note for every failure.

| Kind | The rule: a failure has this kind when | One of ours |
|---|---|---|
| **exam-rule** | a person would accept the result, but the comparison rules of the exam fail it | `revenue_day_over_day`: right query, the percent rounded twice (theory part 5) |
| **ambiguous** | the question can honestly be read two ways, and the query is right for the reading the verified query did not take | none on our exam |
| **sql-rule** | no query ran: PostgreSQL refused the last try because it breaks a rule of the language, and the repair loop did not fix it | `visitors_per_month_and_in_all`: `ORDER BY` before `UNION ALL` (which puts two results one under the other), three times |
| **schema-linking** | a wrong table or column: a column taken from a table that does not have it, a table that does not hold what the question means, or keys that do not match | `share_of_contacts_who_bought_an_interest`: `orders.customer_id` joined to a person's `customer_unique_id`, 0 rows |
| **definition** | a word of the question or a definition of the data dictionary read wrongly | `funnel_by_device`: steps counted in any order; the question says "in order" |
| **date-time** | a mistake with the calendar or the clock | `daily_events_with_empty_days`: the 3 days without events are missing |
| **join** | a join that loses rows, multiplies rows, or joins on a wrong condition | `median_order_value_per_category`: an inner join drops the 3 categories without an English name |
| **filter** | a missing or wrong row condition that is not about dates | all events counted as payments |
| **calculation** | the numbers are computed wrongly: the aggregate (sum, count, average), the window function (a function computed over neighboring rows, with `OVER`), the grouping level, a ranking that cuts ties | `states_with_fewest_sellers`: `LIMIT 3` cuts the ties the question keeps |
| **output-shape** | every asked value is there and right, but laid out differently | `newsletter_subscribers_per_device`: also split by the newsletter's raw value |

Two of the words are the standard names of the field. **Schema linking** is the step of text-to-SQL that connects the words of a question to the tables and columns of the database ("the customer's state" to `customers.customer_state`); a schema-linking error picks the wrong one. **Ambiguity** is a question with more than one honest reading ("the busiest hour": of a day, or over the whole data?); there, a wrong answer is the question's fault, and the fix is a question back to the person (the subject of 'Numbers you can trust: tables and charts').

### 3. The decision rule: one failure, several kinds

A failure often has more than one mistake. `top_category_per_customer_state` used an alias `p` (a short name the query gives to a table, as in `FROM products AS p`) in a step that does not know it (PostgreSQL refused), took the sellers' state instead of the customers' state, and counted orders instead of items. So every failure gets **every** kind that applies (the kinds are **multi-label**), and one **primary kind**: the first of its kinds in a fixed order, written down before counting:

exam-rule, ambiguous, sql-rule, schema-linking, definition, date-time, join, filter, calculation, output-shape.

Why this order:

- **exam-rule** and **ambiguous** come first, and only when a person would accept the result: they are not mistakes of the model, and they must not be fixed by changing the model.
- **sql-rule** comes next because a query that did not run hides everything else: nobody can see its result. When no query ran, the final error decides between sql-rule and schema-linking: schema-linking when it names a real column of the shop taken from a table that does not have it (`customer_state` from `orders`), sql-rule for every other refusal.
- The meaning kinds come before **calculation** and **output-shape**, because a wrong idea of the question usually drags wrong numbers and a wrong layout with it.

On the exam, 19 of 34 failures had more than one kind; on the development questions, 19 of 39. This is why we keep three counts per kind (theory part 5).

### 4. Two raters, and Cohen's kappa

A taxonomy is only useful if another person, given the same rules, sorts the same failures the same way. Otherwise the counts measure the person who sorted. So a second rater (a separate session of an AI assistant, which saw the 34 failures and the written rules, and not our labels) sorted the exam's failures, and we compared.

The raw agreement is the share of failures that got the same primary kind: 32 of 34, or 0.94. Part of that agreement would happen by chance: if both raters put most failures under sql-rule, they agree often without reading much. **Cohen's kappa** removes the chance part:

kappa = (p_o − p_e) / (1 − p_e)

Read it out loud: "kappa is the observed agreement minus the chance agreement, divided by one minus the chance agreement". **p_o** is the observed agreement (the share of failures where both raters chose the same kind). **p_e** is the agreement expected by chance: for each kind, the share of failures one rater gave it times the share the other gave it, added up over the kinds. Kappa is 1 when the raters agree on everything, 0 when they agree only as often as chance would make them.

With our numbers: p_o = 32/34 = 0.941. For p_e, we gave sql-rule to 12 of 34 failures, and so did the other rater: 12/34 × 12/34. For definition, 6 and 5: 6/34 × 5/34. Adding all ten kinds gives (12×12 + 6×5 + 4×4 + 3×3 + 3×3 + 2×1 + 2×3 + 1×1 + 1×2) / (34×34) = 219/1156 = 0.189. So kappa = (0.941 − 0.189) / (1 − 0.189) = 0.752 / 0.811 = **0.93**. A common reading calls a kappa above 0.8 almost perfect agreement.

The disagreements are worth more than the number:

- `library_category_share_of_month` (right shares plus a column with the month's total): we said output-shape, the other rater said exam-rule. The rule for exam-rule overlaps with output-shape when the extra column is harmless.
- `monthly_churn`: we said definition, the other rater said join. Both mistakes are there; the order decided.
- On all the kinds, not only the primary one, the raters agreed less: 53 kinds given by both, of 85 given by either (62%). The secondary kinds are softer than the primary one.

The other rater also wrote which rules were hard to apply: the line between exam-rule and output-shape, a missing value that the rules give no kind, a join on wrong keys (schema-linking or join?), and the line between definition, date-time and calculation. These are the places to sharpen the rules before the next round.

### 5. The counts, and what a perfect fix could win

Three counts per kind. **Primary**: failures whose primary kind it is (they add up to the number of failures). **Any**: failures that have the kind at all. **Alone**: failures that have only this kind. The alone count is the most a perfect fix of that kind could win, because a failure with two mistakes still fails when only one is fixed.

| Kind | Exam: primary | any | alone | Development: primary | any | alone |
|---|---|---|---|---|---|---|
| sql-rule | **12** | 12 | 1 | **9** | 9 | 3 |
| definition | 6 | 9 | 5 | 5 | 9 | 0 |
| date-time | 4 | 7 | 3 | 8 | 8 | 5 |
| calculation | 3 | 9 | 1 | 7 | 14 | 6 |
| schema-linking | 3 | 6 | 1 | 3 | 3 | 0 |
| output-shape | 2 | 9 | 2 | 1 | 6 | 1 |
| join | 2 | 3 | 1 | 0 | 2 | 0 |
| filter | 1 | 2 | 0 | 1 | 3 | 0 |
| exam-rule | 1 | 1 | 1 | 5 | 5 | 5 |
| ambiguous | 0 | 0 | 0 | 0 | 0 | 0 |
| **failures** | 34 | | | 39 | | |

How to read it:

- **sql-rule is the largest group on both halves**: 12 of the 34 exam failures and 9 of the 39 development failures never produced a result. It is also the most mechanical kind: PostgreSQL says exactly what is wrong.
- **Its alone count is small**: on the exam, 1. Eleven of the twelve hide a second mistake behind the refusal (a wrong state, a wrong streak, a wrong definition). A perfect fix of sql-rule makes those queries run; most of them will then fail on their next mistake. So the expected gain is small, and we say so before measuring.
- **definition** has the largest alone count on the exam (5): three of those five are the funnel questions that ignore "in order". Fixing that with an exam-shaped rule in the dictionary would be fitting the exam: the development failures of the same kind have 0 alone.
- **exam-rule** is 1 on the exam and 5 on the development questions. The 5 are helper columns the exam does not accept, because only the exam has notes that mark optional columns ('An exam made of your own queries'). The exam's one is a hole in the comparison: the model rounded a percent to 2 decimals (81.8459 to 81.85), and the exam rounds both sides to the decimals both columns show (rule 4 of the comparison: here 1, the verified answer's), so 81.85 became 81.9 against the verified 81.8. That is 37 of 616 rows. Rounding twice moves a number that sits near the middle; the person reading 81.85 would accept it. We report it and do **not** change the rule after seeing the exam: a comparison that changes when it suits a version is no longer an exam. A later rule change would be its own decision, rerun on every report.

### 6. Slices: where do the failures sit?

A **slice** is a group of questions that share a property: a folder, a length, a table. The score of each slice shows where the system is weak, even when the kinds do not. A data scientist would say "look at the error by segment". Our slices of the exam (passed of asked):

| Slice | Passed |
|---|---|
| folder 042, active users, retention and churn | 0 of 6 |
| folder 046, messy data | 0 of 6 |
| folder 043, funnels and pivots | 1 of 7 |
| folders 038 and 039, window functions | 4 of 8 |
| questions up to 20 words (the median) | 7 of 23 (30%) |
| questions of more than 20 words | 3 of 21 (14%) |
| reads `customer_contacts` (made-up contacts) | 0 of 4 |
| reads `events` (made-up visits) | 4 of 19 |
| reads only the Olist shop tables | 6 of 21 |
| the verified query has 1 step | 3 of 8 |
| the verified query has 2 steps | 3 of 18 |
| the verified query has 3 steps or more | 4 of 18 |

Read it with care. Long questions pass half as often as short ones, and two folders pass nothing: these are hints, and the slices are tiny. A slice of 4 questions cannot prove anything: 0 of 4 happens to a system that is right 23% of the time about one time in three (0.77 × 0.77 × 0.77 × 0.77 = 0.35). Slices say where to read next; counts of kinds say what to fix. Inside the two empty folders, the kinds differ: 042 is mostly definition (churn, retention), 046 mostly sql-rule (types: `string_to_array` with one argument, `integer = integer[]`).

### 7. Why the SQL does not run, and what could fix it

On the exam, 13 questions ended with no result (the 12 of sql-rule and one schema-linking: `customer_state` taken from `orders`). The repair loop of 'Text-to-SQL, version one' had sent each refused query back to the model with PostgreSQL's error, up to three tries in all. Counting the errors of those 13 questions try by try ([`failure_kinds.py errors`](../../labs/112-where-the-sql-goes-wrong/failure_kinds.py)) shows why it did not work: **22 of the 39 errors were the same error as the try before**. The model read `column "grp" does not exist`, wrote the same query again, and got the same error. The message says what is wrong, not why: the model had named `grp` itself, with `AS`, two lines higher, and could not see why PostgreSQL did not find it.

The refusals fall into three groups, on both halves:

- **Scope** (6 on the exam, 6 on the development questions): a name used where it is not visible. A name given with `AS` used in the same `SELECT` (`grp` inside a window function, `dwell_time_bucket` inside `ORDER BY CASE`), a step that reads a column another step made (`active_day`), a table used before it is joined.
- **Types** (5 and 1): `interval > integer`, `date_part` on a number, `integer = integer[]`. PostgreSQL does not convert types by itself.
- **Syntax** (1 and 1, plus one grouping error on the development questions): `ORDER BY` before `UNION ALL`, a reserved word (`end`) used as a name.

The candidates, each a change in a different place of the product:

| Candidate | What changes | Paid at |
|---|---|---|
| **Rules in the prompt** | six short lines about these PostgreSQL rules in the system prompt (`repair.POSTGRES_RULES`) | every question: about 270 more prompt tokens per call |
| **Repair hints** | when PostgreSQL refuses, code reads the query and the error and adds a line `Hint:` to the repair message: which rule was broken and how to write it instead (`repair.hint_for`) | only at a repair |
| **More tries** | five tries in all instead of three | only for questions that keep failing |
| **Thinking mode** | Qwen3 writes its reasoning before the answer (`enable_thinking=True`, 'Thinking models and choosing a model') | every question: hundreds or thousands of tokens written before the query |
| Dictionary or examples | more definitions or other solved examples | does not reach rules of the language |
| A check before running | sqlglot (the SQL reader of 'A safe SQL tool') checks the query | sqlglot does not know PostgreSQL's scope and types; the database is the check that knows |

A repair hint is a small rule written in code. For the development question `dau_mau_stickiness_per_month`, PostgreSQL said `column "shop_day" does not exist` three times. The hint added to the repair message:

```
Hint: The step monthly_active uses shop_day, but the tables it takes it from do not have it
(events has event_id, visitor_id, event_time, event_type, device, channel, state, product_id,
order_id). shop_day is a column of the step(s) daily_active: read it from there (FROM or JOIN
that step); a step that reads other tables does not have it.
```

To write it, the code reads the query with sqlglot, finds the step (`monthly_active`, a CTE: a named step of the query written with `WITH`) whose own tables do not have the column, and finds which step makes it. There are eight such rules: column does not exist, missing FROM entry, GROUP BY, window function, types, syntax, ambiguous column, timeout. All of them, and the six lines of `POSTGRES_RULES`, were written from errors of the development questions only (the product's and earlier pages' development reports); the exam's errors were counted, never used to write a rule. Specific feedback beats general feedback: the repair loop of 'Text-to-SQL, version one' already showed that "wrong, try again" gets the same query back at temperature 0.

### 8. Choosing the fix on the development questions

Each candidate ran on the 43 development questions (`run --half examples`: every question asked with the other 42 as its pool of examples, never itself), against the product on the same questions. The exam was not touched.

| Variant, development questions | Right (strict) | A query ran | The 9 sql-rule failures: run / right | Model calls | Prompt tokens per call | Model seconds per question (median) |
|---|---|---|---|---|---|---|
| the product, `shots-embed-3` | 4 of 43 | 32 | 0 / 0 | 70 | 4,074 | 16.6 |
| + rules in the prompt, `shots-embed-3-rules` | 5 | 31 | 1 / 0 | 74 | 4,347 | 16.2 |
| + repair hints, `shots-embed-3-hints` | 5 | 35 | 2 / 0 | 69 | 4,120 | 15.9 |
| + repair hints and five tries, `shots-embed-3-hints-5` | 5 | 37 | 3 / 0 | 84 | 4,454 | 17.8 |
| thinking mode, only the 9 sql-rule questions (`thinking_lab.py`) | 0 of 9 | 5 of 9 | 5 / 0 | 24 | 4,228 | 395 |

What the table says:

- **No candidate made a refused query right.** Each of the three that ran on all 43 questions rescued the same question, `second_highest_seller_revenue_per_state`, which was a schema-linking failure that a different repair path happened to fix: one flip, sign test p = 1.0. On 43 questions, the score cannot tell these candidates apart.
- **The share of queries that run can.** It measures the job of the fix directly. Repair hints moved it from 32 to 35, five tries to 37; the rules in the prompt moved it down, to 31.
- **The rules in the prompt broke three questions that ran before** (`revenue_feb_to_jul_2018_vs_2017`, `cancellation_rate_per_day_without_banned_sellers`, `shop_days_not_24_hours`). A line in the system prompt changes the first query of every question; some get better, some worse. A repair hint changes nothing at the first try (a test checks that the first request is byte for byte the same), so it can only touch the questions that PostgreSQL refused. That is a property worth more than a point of score.
- **Five tries** made 2 more queries run, none of them right, for 15 more model calls (about a fifth more). Seven questions used all five tries.
- **Thinking mode** (the product with thinking switched on, without hints) made the most refused queries run: 5 of the 9 (repair hints 2, five tries 3), and none of them right. It wrote 2,849 tokens per call instead of 218 (the median thinking was 2,299 tokens, and 3 of the 24 replies hit the limit of 6,000 tokens without finishing their thinking, so they had no answer at all), and took a median of 395 s of model time per question instead of 16.6: about 24 times slower, on the same card with the same library. The thinking runs with sampling (temperature 0.6, the model card's setting), so its replies are not repeatable the way the product's temperature 0 is; the script starts the random generator from a seed made of the request, so a rerun on this machine should give the same reply (and the replies are kept in a cache file anyway). Thinking is worth remembering for the questions that stay stuck, not as the product's default.

**The choice: repair hints, three tries** (the variant `shots-embed-3-hints`). It does the job of the fix (more queries run), cannot break a question whose first query ran, costs about 46 prompt tokens per call on average, and keeps the product's three tries. The hints went through two versions on the development questions: the first, which only named the rule, made 34 queries run (report `dev-shots-embed-3-hints-first`); the second added the step analysis of theory part 7 and made 35 run, with the same score.

### 9. The exam, once

The chosen fix took the exam once (`shots-embed-3-hints`, 543.6 s; 29 model calls asked and 45 answered by the reply cache, because the first try of every question is the product's own request):

| Score | The product, `shots-embed-3` | With repair hints, `shots-embed-3-hints` |
|---|---|---|
| right, strict | 10 of 44 | **11 of 44** |
| right, lenient (extra columns forgiven) | 11 of 44 | 13 of 44 |
| a query ran | 31 of 44 | **38 of 44** |
| errors that repeated the try before, where no query ran | 22 of 39 | 10 of 18 |
| model calls | 79 | 74 |
| prompt tokens per call | 4,129 | 4,102 |
| model seconds per question (median) | 18.0 | 18.1 |

**Better 1, worse 0, sign test p = 1.0** (strict); lenient: better 2, worse 0, p = 0.5. One flip in one direction is what a coin gives half the time, so the exam cannot say the score is better. What it can say:

- **The fix did its job.** Of the 12 sql-rule questions, 6 now run. None of them is right by the strict rule; one (`revenue_vs_usual_weekday`, the `round()` of a `double precision` that PostgreSQL refused three times) is right with one extra column, a lenient pass. The other five run into their second mistake, as the alone count of theory part 5 predicted: a histogram with 7 buckets instead of 6, a retention table without the asked shares, a streak without the asked columns, a count by gap without the asked columns, and a join of product ids to category names (0 rows instead of 74).
- **The question it rescued was not one of the twelve.** `customers_by_number_of_orders` was sorted as calculation and output-shape: its final query counted people by their order number. Its first try had been refused (`aggregate functions are not allowed in GROUP BY`); without a hint, the repair turned into that wrong query; with the hint of the rule "window function" ("compute them in a CTE and filter or group on the result in the next step"), the repair counted the orders per customer first, and the result was right. A sorting by the last query hides what happened along the loop.
- **Nothing broke.** No question that passed before failed after. The 23 questions whose first query ran got the same query as before, because their first request did not change; 30 of the 44 final queries are the same text. Only repairs changed.
- **Six questions stay stuck**, and some of them ignore a correct hint. `visitors_with_3_day_streak` got the hint "grp is a name this query gives with AS ... it cannot be used ... in a window function of the same SELECT", and wrote the same query a second and a third time. An 8-billion-parameter model at temperature 0 does not always follow advice.
- **The cost did not grow.** Fewer questions needed a third try (9 instead of 14), so the calls went down from 79 to 74, and the hints (a few sentences each) are paid only at a repair.

**The decision.** The product's variant becomes `shots-embed-3-hints`: the same score or better on both halves, seven more queries that run on the exam, nothing broken, no extra cost. In code, the hints stay an option of `ask()` (`repair_hints=`), off by default, so the earlier pages and their tests are unchanged; the exam's variant is the product's recipe. The next group to work on is not more SQL rules: it is the meaning kinds (definition, date-time, calculation), which hold most of the failures whose only mistake is one kind.

### 10. What to fix first, in one paragraph

Answering "your text-to-SQL is right 70% of the time; what do you fix first?": I do not guess, I read. I take every failed question with its generated query, its result or its error, and the verified answer, and write a short note on each in my own words. I group the notes into kinds with one written rule per kind (ours: exam-rule, ambiguous, sql-rule, schema-linking, definition, date-time, join, filter, calculation, output-shape), give each failure every kind that applies plus one primary kind by a fixed order, and have a second person sort the same failures from the rules alone (our kappa was 0.93; their disagreements showed which rules to sharpen). Then I count three ways: primary, any, and alone, the last being the most a perfect fix could win. I cut the questions into slices (topic, length, tables, steps) to see where the failures sit, keeping in mind that a slice of four questions proves nothing. I fix the largest group that a change can reach, cheapest first: for us, 12 of 34 exam failures were queries PostgreSQL refused, and 22 of 39 repair errors were the same error again, so a hint in the repair message was the fix. I choose the fix on development questions, run the exam once, report the sign test and every question the fix broke, and say in advance what the "alone" count promises: most of those twelve had a second mistake behind the refusal. Finally, I separate the failures that are not the model's: the exam's own rule (a number rounded twice) and questions with two honest readings, which need a question back to the person, not a better model.

### Key terms

| Term | Meaning |
|---|---|
| **Failure analysis** | Reading the failures of a system and turning them into a short list of reasons with counts, to decide what to fix first |
| **Error analysis** | Another name for failure analysis, the usual one in machine learning |
| **Error taxonomy** | A list of kinds of failure, each with a written rule that says which failures belong to it |
| **Primary kind** | The one kind a failure is counted under when it has several: the first of its kinds in a fixed order |
| **Multi-label** | Sorting where one item can get several labels at once |
| **Schema linking** | The step of text-to-SQL that connects the words of a question to tables and columns; a schema-linking error picks the wrong ones |
| **Ambiguity** | A question with more than one honest reading; the fix is a question back to the person, not a change to the model |
| **Slice** | A group of test questions that share a property (folder, length, table), scored on its own |
| **Inter-rater agreement** | How often two people sorting the same items with the same rules give the same label |
| **Cohen's kappa** | Agreement between two raters with the agreement expected by chance taken out: (p_o − p_e) / (1 − p_e) |
| **Repair hint** | A sentence added by code to the repair message: which rule of the database the query broke and how to write it instead |
| **Regression** | A question that passed before a change and fails after it: what the fix broke |

### Common mistakes

- Fixing what you guess instead of what you counted. A score says how often, not why; read the failures first.
- Sorting without written rules. Then the counts measure the mood of the person sorting. Write one rule per kind and a decision rule for failures with several mistakes, and give them to a second rater.
- Giving each failure only one kind and stopping there. 19 of our 34 failures had two or more mistakes; a fix of one kind rescues only the failures that have that kind alone.
- Reading the largest group as the largest gain. Our largest group, SQL that never ran, had 12 failures and 1 of them with no other mistake.
- Trusting a slice of four questions. 0 of 4 happens about one time in three to a system that is right 23% of the time.
- Choosing the fix on the exam. Develop on the development questions, then run the exam once; a rule written from an exam failure is copying the exam into the product.
- Changing the exam's rules after seeing a failure they cause. Our double-rounding case is reported, not fixed in the middle of a comparison.
- Reporting only what got better. Name the questions a change broke, and check the sign test before calling a gain real.
- Putting every fix into the system prompt. A prompt change touches every question; a repair hint touches only the queries the database refused.

### Read more

- Mohammadreza Pourreza and Davood Rafiei, [*DIN-SQL: Decomposed In-Context Learning of Text-to-SQL with Self-Correction*](https://arxiv.org/abs/2304.11015) (NeurIPS 2023): section 3 sorts 500 failed queries of a few-shot model on the Spider benchmark by hand into six kinds (schema linking the largest, then JOIN, GROUP BY, nesting and set operations, invalid SQL, miscellaneous) and builds one part of the system for each large kind. On their easier questions invalid SQL was a small group; on ours it was the largest.
- Hamel Husain, [*A Field Guide to Rapidly Improving AI Products*](https://hamel.dev/blog/posts/field-guide/) (2025): error analysis first, a bottom-up taxonomy from the data, then fix the most common failure mode.
- Vincent S. Chen and others, [*Slice-based Learning: A Programming Model for Residual Learning in Critical Data Slices*](https://arxiv.org/abs/1909.06349) (NeurIPS 2019): slices as written functions over the data, and models that pay attention to the slices that matter.
- Xinyun Chen and others, [*Teaching Large Language Models to Self-Debug*](https://arxiv.org/abs/2304.05128) (2023): a model that sees the result of running its code and an explanation fixes more of its mistakes, text-to-SQL on Spider among the tasks.
- [Cohen's kappa](https://en.wikipedia.org/wiki/Cohen%27s_kappa) on Wikipedia: the formula, a worked example, and the usual words for its ranges.

## Practice

You count the kinds, cut the exam into slices, read the errors of the repair loop, see what a repair hint says, compare the exam runs, and run the tests. The lab script is [`labs/112-where-the-sql-goes-wrong/failure_kinds.py`](../../labs/112-where-the-sql-goes-wrong/failure_kinds.py); its top explains its steps and words. It reads the sorting file [`evals/sql_failures.json`](../../evals/sql_failures.json) (the kinds, their rules, the order, and one entry per failure with its kinds and a note) and the exam reports in `evals/reports/` (a report is the JSON file the exam writes after a run, with every question, its query, its result and its score). Steps 1 to 3 need no database and no graphics card.

### 1. Count the kinds (2 min)

```bash
uv run python labs/112-where-the-sql-goes-wrong/failure_kinds.py check
uv run python labs/112-where-the-sql-goes-wrong/failure_kinds.py kinds
```

`check` makes sure that every failed question of both product reports is sorted exactly once and uses only written kinds (ours: `34 failures, 34 sorted` and `39 failures, 39 sorted`). `kinds` prints the table of theory part 5, both halves. Then open `evals/sql_failures.json`, find `busiest_week_per_state_2018`, and read its three kinds and its note. Ask yourself whether you would have given it the same primary kind with the rule of theory part 3.

Then compare with the second rater:

```bash
uv run python labs/112-where-the-sql-goes-wrong/failure_kinds.py agree labs/112-where-the-sql-goes-wrong/second_rater.json
```

Ours: `primary kind the same for 32`, `Cohen's kappa 0.93`, and the two disagreements of theory part 4. [`second_rater.json`](../../labs/112-where-the-sql-goes-wrong/second_rater.json) holds the other rater's kinds and notes. Sort a few failures yourself, from the rules of theory part 2 and the notes, into a file of the same form, for example `mine.json` with `{"busiest_week_per_state_2018": {"kinds": ["schema-linking", "date-time"]}}`, and run `agree mine.json`: it compares the failures your file sorts and takes your primary kind from the written order.

### 2. Cut the exam into slices (2 min)

```bash
uv run python labs/112-where-the-sql-goes-wrong/failure_kinds.py slices
```

Each line is a slice, its passed questions of its questions, the share, and its two most common primary kinds. Ours, the first block shortened:

```
By folder (one page of 'Questions in SQL', one pattern):
  042-product-metrics-active-users-retention-churn    0/6      0%   definition 2, sql-rule 2
  043-funnels-and-pivots                              1/7     14%   definition 3, filter 1
  046-messy-data-in-sql                               0/6      0%   sql-rule 3, join 1
```

`--report dev-shots-embed-3` slices the development questions instead. Find the slice by question length, and say out loud why 7 of 23 against 3 of 21 is a hint and not a proof (theory part 6).

### 3. Read the errors of the repair loop (2 min)

```bash
uv run python labs/112-where-the-sql-goes-wrong/failure_kinds.py errors | head -30
```

For every exam question where no query ran, one line per try: `new` or `same as before`, the hint rule that matches the error (in brackets), and the error. Ours, one question:

```
visitors_with_3_day_streak (3 tries)
  new             [column does not exist] column "grp" does not exist
  same as before  [column does not exist] column "grp" does not exist
  same as before  [column does not exist] column "grp" does not exist
```

The last lines count the errors that repeated the try before (ours: 22 of 39) and the rules that match them. This is the reading that led to the repair hints.

### 4. See what a repair hint says (1 min)

The hints are in a new module of the product, [`src/orbit/text_to_sql/repair.py`](../../src/orbit/text_to_sql/repair.py). Give it a query and its error:

```bash
uv run python -m orbit.text_to_sql.repair "SELECT date_trunc('month', order_purchase_timestamp) AS month, count(*) AS n FROM orders WHERE n > 100 GROUP BY month" 'column "n" does not exist'
uv run python -m orbit.text_to_sql.repair --schema "SELECT customer_state, count(*) FROM orders GROUP BY customer_state" 'column "customer_state" does not exist'
uv run python -m orbit.text_to_sql.repair --rules
```

The first says that `n` is a name given with `AS` and cannot be used in the `WHERE` of the same `SELECT`. The second (`--schema` reads the shop's tables with the reader account of 'A safe SQL tool', so it needs the database running) says that `orders` has no `customer_state` and that the table `customers` has it. The third prints the six lines of `POSTGRES_RULES`, the candidate "rules in the prompt". In `ask()` of [`generate.py`](../../src/orbit/text_to_sql/generate.py), the new option `repair_hints=` takes a function that returns such a hint; the repair message gets a line `Hint: ...` after the error. Without the option the messages are those of the earlier pages, word for word (a test checks it).

### 5. Compare the runs (2 min)

The candidates are variants of the exam ([`sql_exam.py`](../../src/orbit/evals/sql_exam.py), section 5: `shots-embed-3-hints`, `shots-embed-3-rules`, `shots-embed-3-hints-5`, and `shots-embed-3-rules-hints`, both together, which we did not run because the rules alone made fewer queries run). Our reports are in `evals/reports/` already. To run one yourself, start the model server on GPU 0 in a second terminal (it loads Qwen3-8B, about 17 GB, onto the graphics card; wait for "Application startup complete."):

```bash
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
```

and then, in the first terminal, the development run and the exam run (our measured runs used another card of the same server, with the same model):

```bash
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.evals.sql_exam run --name dev-shots-embed-3-hints --variant shots-embed-3-hints --half examples
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.evals.sql_exam run --name shots-embed-3-hints --variant shots-embed-3-hints
```

The first try of every question is the product's own request, so the reply cache (the file of model replies kept by 'Text-to-SQL, version one') answers it; only the repairs are new. Ours: the exam run took 543.6 s, with 29 model calls asked and 45 answered by the cache. Then compare:

```bash
uv run python labs/112-where-the-sql-goes-wrong/failure_kinds.py fix dev-shots-embed-3 dev-shots-embed-3-hints
uv run python labs/112-where-the-sql-goes-wrong/failure_kinds.py fix shots-embed-3 shots-embed-3-hints
uv run python labs/112-where-the-sql-goes-wrong/failure_kinds.py cost shots-embed-3 shots-embed-3-hints
uv run python -m orbit.evals.sql_exam compare shots-embed-3 shots-embed-3-hints
```

`fix` prints the scores, the questions rescued (with the kinds they had) and broken (with their new reason), the sign test, and what became of every question whose primary kind was sql-rule. Ours, the second command:

```
A = shots-embed-3, B = shots-embed-3-hints
strict 10 -> 11 of 44; a query ran 31 -> 38
better 1, worse 0, sign test p = 1.000
  rescued  customers_by_number_of_orders                was: calculation, output-shape

primary kind sql-rule: 12 questions; a query runs now for 6, right for 0
  stuck top_category_per_customer_state              no result (database error: missing FROM-clause entry for tab
  ran   page_dwell_time_histogram                    7 rows, the verified answer has 6
```

`cost` prints the model calls, the prompt tokens and the written tokens per call, the median model seconds per question, and how many tries the questions took. The thinking-mode lab loads the model itself, so the server must be stopped first; it takes about 7 minutes per question on a V100:

```bash
CUDA_VISIBLE_DEVICES=0 uv run python labs/112-where-the-sql-goes-wrong/thinking_lab.py --name dev-shots-embed-3-thinking --only library_state_shares,sessions_by_device
```

### 6. The tests (1 min)

```bash
uv run pytest -q tests/test_text_to_sql_repair.py
```

[`tests/test_text_to_sql_repair.py`](../../tests/test_text_to_sql_repair.py) needs no graphics card, no model and no database. It checks how sqlglot finds the names of a query and the step that lacks a column, each hint rule on a real kind of error, that the repair message without a hint is the old message word for word, that `ask()` with hints puts the hint after the error and sends the same first request as without, that the fix variants are registered, and that the sorting file uses only written kinds. Ours: `22 passed`.

### What you built

- **Repair hints**, [`src/orbit/text_to_sql/repair.py`](../../src/orbit/text_to_sql/repair.py), a new module of the product: eight hint rules (`HINT_RULES`) recognized from PostgreSQL's error, a scope analysis with sqlglot (`steps_missing()`: which step uses a column its own tables do not have), `hint_for()`, `hinter()` for `ask()`, and `POSTGRES_RULES`, the same knowledge as six lines for a system prompt.
- Two small changes to earlier code, both off by default: `ask()` of 'Text-to-SQL, version one' takes an optional `repair_hints=` (without it every message is what it was), and the exam has four new variants (`FIX_VARIANTS` in `sql_exam.py`).
- **The sorting**, [`evals/sql_failures.json`](../../evals/sql_failures.json): ten kinds with their rules, the order, the decision rule, and 73 failures sorted by hand with a note each (34 on the exam, 39 on the development questions).
- Two scripts in [`labs/112-where-the-sql-goes-wrong/`](../../labs/112-where-the-sql-goes-wrong/): `failure_kinds.py` (check, kinds, slices, errors, agree, fix, cost; its top lists the commands of every run on this page) and `thinking_lab.py` (Qwen3 with thinking switched on, behind the exam's own `run` command); and `second_rater.json`, the second rater's sorting.
- Measured on the exam (one run, temperature 0): the product 10 of 44; with repair hints **11 of 44** (1 better, 0 worse, sign test p = 1.0), 38 queries ran instead of 31, 74 model calls instead of 79. On the development questions: rules in the prompt 5 of 43 and 31 ran, hints 5 and 35, hints with five tries 5 and 37, thinking mode on the 9 sql-rule questions 0 of 9 and 5 ran at about 24 times the model time. Second rater: kappa 0.93.
- 22 tests in [`tests/test_text_to_sql_repair.py`](../../tests/test_text_to_sql_repair.py).
- What comes next: 'Numbers you can trust: tables and charts' shows the query and the row count with every answer and asks a question back when a request has two readings, the kind of failure a better model cannot fix.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

A few words used below: a **kind** is one class of mistake with a written rule; the **primary kind** of a failure is the first of its kinds in a fixed order; **sql-rule** is the kind for questions where PostgreSQL refused the last query; the **development questions** are the 43 questions of the examples half, used to choose a fix before the exam.

**1.** `top_category_per_customer_state` failed for three reasons: an alias PostgreSQL could not see, the sellers' state instead of the customers', and orders counted instead of items. How is it sorted?

- A. Under the first mistake noticed, and nothing else
- B. It gets all three kinds (sql-rule, schema-linking, calculation), and sql-rule as its primary kind, because sql-rule comes first in the written order
- C. Under calculation, because the numbers were wrong
- D. It is left out of the counts, because it has more than one mistake

**Your answer:**

**2.** On the exam, sql-rule was the primary kind of 12 failures, and the kind of only 1 failure that had no other mistake. What does that 1 tell you?

- A. That sql-rule is a rare kind
- B. That the second rater disagreed on 11 of them
- C. That the 12 were sorted wrongly
- D. That a perfect fix of sql-rule could rescue at most about 1 exam question by itself: the other 11 would run and then fail on their next mistake

**Your answer:**

**3.** Two raters gave the same primary kind to 32 of 34 failures (0.94), yet Cohen's kappa is 0.93 and not 0.94. Why is kappa lower?

- A. It takes out the agreement expected by chance: both raters put many failures under the same big kinds (sql-rule 12 of 34 for both), so some agreement would happen without reading (p_e = 0.19), and kappa = (0.94 − 0.19) / (1 − 0.19)
- B. Because one of the raters was an AI assistant
- C. Because kappa counts all kinds, not only the primary one
- D. Because kappa is always 0.01 below the raw agreement

**Your answer:**

**4.** The slices said: questions of up to 20 words passed 7 of 23, longer ones 3 of 21; questions on `customer_contacts` passed 0 of 4. What is the right reading?

- A. Long questions should be refused
- B. They show where to read next; they prove little, because the slices are small: 0 of 4 happens about one time in three to a system that is right 23% of the time
- C. The table `customer_contacts` is broken
- D. Slices replace the counts of kinds

**Your answer:**

**5.** On the 13 exam questions where no query ran, 22 of the 39 errors were the same error as the try before. What does it show about the repair loop of version one?

- A. The model got the error but not the reason: "column "grp" does not exist" says what is wrong, not that the name was given with AS in the same SELECT, so it wrote the same query again
- B. The database gave a different error every time
- C. The loop had too many tries
- D. The errors were not sent to the model

**Your answer:**

**6.** On the development questions, the six PostgreSQL rules in the system prompt made one fewer query run (31 instead of 32), and three questions that ran before stopped running. Repair hints cannot do that to a question whose first query ran. Why not?

- A. Hints are shorter than the rules
- B. Hints are only used on the exam
- C. A line in the system prompt changes the first query of every question; a hint is added only to a repair message, so the first request stays byte for byte the same, and only refused questions can change
- D. The rules in the prompt contain exam queries

**Your answer:**

**7.** The exam, run once with repair hints: strict 10 of 44 became 11 of 44, queries that ran 31 became 38, 1 question better and 0 worse. What is the honest summary?

- A. The fix did its job (6 of the 12 refused questions now run, 7 more queries in all) and broke nothing, but one flip is a sign test of p = 1.0: the exam cannot say the score is better, and most of the twelve fail now on their second mistake
- B. The score went up by 10%, so the fix is proven
- C. The fix failed, because none of the 12 sql-rule questions became right by the strict rule
- D. The exam should be run again until the sign test falls under 0.05

**Your answer:**

**8.** `revenue_day_over_day` was right, but failed: the model rounded 81.8459 to 81.85, and the exam, rounding both sides to the 1 decimal of the verified answer, turned it into 81.9 against 81.8. What did the page do?

- A. Changed the rounding rule of the exam and reran only this question
- B. Added a line to the prompt: "never round to two decimals"
- C. Counted it as a model failure of the kind calculation
- D. Sorted it as exam-rule, reported it, and left the comparison unchanged: a rule changed after seeing a result changes the exam, and would need its own decision and a rerun of every report

**Your answer:**

**9.** Thinking mode (Qwen3 writes its reasoning before the query) was tried on the 9 development questions whose primary kind is sql-rule. What did it give?

- A. All 9 right, at the same speed
- B. Nothing: no query ran
- C. The most queries that run (5 of 9, against 2 with repair hints), none of them right, about 2,850 written tokens per call instead of about 220, a median of 395 s per question instead of 16.6, and 3 of 24 replies that never finished thinking
- D. The same queries as without thinking, because the temperature was 0

**Your answer:**

**10.** Where did the eight hint rules and the six lines of `POSTGRES_RULES` come from?

- A. From the 13 exam questions where no query ran
- B. From errors on the development questions only (the product's and the earlier pages' development runs); the exam's errors were counted, never used to write a rule, and the exam was run once with the chosen fix
- C. From the verified queries of the exam
- D. From PostgreSQL's manual, without looking at any error

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after), then go on to the interview questions.

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Text-to-SQL:** a system where a language model turns a question in plain words into a database query.
- **Failure analysis:** reading the failures, sorting them into kinds with written rules, and counting the kinds, to decide what to fix.
- **Slice:** a group of test questions that share a property (a topic, a length, a table), scored on its own.

**1. Your text-to-SQL system is right 70% of the time. How do you find out what to fix first?**

*Think of reading the failures with everything needed (question, query, result or error, the right answer), open notes, kinds with written rules, several kinds per failure, the counts and the "alone" ceiling, slices, the cheapest fix for the largest reachable group, development questions, one exam run, what broke.*

**2. What is slice-based failure analysis, and what can go wrong with it?**

*Think of cutting the test set by a property, the score per slice, what slices find that kinds do not, the size of a slice and luck, and slicing after the fact until something looks bad.*

**3. How do you make sure two engineers sort failures the same way?**

*Think of written rules per kind, a decision rule for failures with several mistakes, a second rater who sees only the rules, Cohen's kappa, and reading the disagreements to sharpen the rules.*

**4. Many of your generated queries never run. What do you do?**

*Think of reading the errors try by try, the same error coming back, scope, types and syntax, a hint in the repair message against a rule in the prompt, more tries, a thinking model, and what each one costs.*

**5. You fixed the largest group of failures, and the score barely moved. Why?**

*Think of failures with several mistakes, the "alone" count, a query that runs being far from a query that is right, and the noise of a small test set.*

**6. A failure is caused by the exam's comparison, not by the model. What do you do?**

*Think of a person's judgment, reporting it apart, never changing the rule in the middle of a comparison, a rule change as its own decision rerun on every report.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the question below. Ask it yourself. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 207 | Slice-based failure analysis: how do you cut your test results into groups to find where the system fails? | [Interview questions 1 and 2](#answers-interview-questions), [Theory, parts 5, 6 and 10](#5-the-counts-and-what-a-perfect-fix-could-win) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 112 | [Where the SQL goes wrong](phase-10-text-to-sql/112-where-the-sql-goes-wrong.md) | Lab | 7/10 | 9/10 | 2027-04-07 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from steps 1 and 5 of the practice (put the next free number in the first column):

```
| N | 112 · Where the SQL goes wrong | The product's 34 exam failures (and 39 development failures) sorted by hand into 10 kinds with written rules, checked by a second rater; the largest group (sql-rule: PostgreSQL refused the last query) fixed with repair hints chosen on the development questions; Qwen3-8B, 3 tries, temperature 0; the 44 exam questions, 1 run | repair hints (shots-embed-3-hints): strict 11/44 vs 10/44 (1 better, 0 worse, sign test p = 1.0), 38/44 ran (31), 74 model calls (79), 4,102 prompt tokens per call (4,129), 18.1 s per question (18.0) | kinds on the exam, primary: sql-rule 12 (alone 1), definition 6, date-time 4, calculation 3, schema-linking 3; kappa 0.93 (32/34); dev: rules in the prompt 5/43 and 31 ran, hints 5/43 and 35, hints with 5 tries 5/43 and 37, thinking on the 9 sql-rule questions 0/9 and 5 ran at 395 s per question | uv run python labs/112-where-the-sql-goes-wrong/failure_kinds.py kinds; uv run python -m orbit.evals.sql_exam run --name shots-embed-3-hints --variant shots-embed-3-hints; failure_kinds.py fix shots-embed-3 shots-embed-3-hints |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git add -A
git commit -m "Iteration 112: Where the SQL goes wrong"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'Examples that fit the question', theory part 8: the examples are chat turns at the start of the conversation, and every repair continues that conversation, so the second try still has a solved query of the same pattern to copy from. This page reads the repair loop again: 22 of 39 errors were the same as the try before, and adds the missing piece, a hint about the broken rule.
*Why not the others:* A: the database's errors do not depend on the prompt. C: the product had three tries with or without examples. D: the examples come only from the examples half; a test checks that no exam question is in the pool.

**2. C.** Taught in 'Examples that fit the question', theory parts 6 and 9: a search by meaning returns the k closest examples, however far they are; the lowest best cosine was 0.385, and questions below the median best cosine passed 3 of 22. A far question gets examples that mislead as easily as they help.
*Why not the others:* A: the same model found close examples for other contact questions. B: the pool holds no exam question. D: a low cosine says the pool has nothing close, not that the question has two readings.

**3. D.** Taught in 'The schema as context', theory part 8: the rules (the grain of `orders` and `events`, the shop's clock, "periods and filters") came from the failures of the development run on the examples half; the exam was run after. This page keeps the same discipline: the repair hints were written from development errors only, and the exam was run once.
*Why not the others:* A: writing rules from exam failures would copy the exam into the product. B: the assistant had no users yet. C: they came from our own failures.

**4. C.** Taught in 'An exam made of your own queries', theory part 8: "ran" only says PostgreSQL accepted the query; the comparison of the results is the score. On this page the same lesson returns: the repair hints made more queries run, which is not the same as more right answers.
*Why not the others:* A: lenient scoring forgives extra columns, and it was 1 of 44 too. B: the comparison was checked on the verified queries. D: the number of tries does not make a running query right.

**5. C.** Taught in 'An exam made of your own queries', theory parts 5 and 7: the notes decide which columns are optional and which readings are accepted, so they are part of the exam. This page meets the same question from the other side: the double-rounding case is a fault of a comparison rule, and changing the rule would make a new exam, so it is reported, not changed.
*Why not the others:* A: a hash does not shrink a report. B: the notes are a file in the repo. D: the model never sees the notes.

**6. A.** Taught in 'Text-to-SQL, version one', theory part 8: all 20 queries ran at the first try, and the five mistakes were about meaning: people counted in the wrong table, orders for items, the real date for the shop's today, no average, times for dates. On the harder exam questions of this page, a third of the failures are queries that never run: the kinds depend on the questions.
*Why not the others:* B, C, D: these three were among the five mistakes.

**7. B.** Taught in 'A safe SQL tool', theory part 8 and the demo of its practice: the self-join is a valid read-only `SELECT` on an allowed table, so the check lets it through, and the server's `statement_timeout` stopped it after 3.00 s. One of this page's hint rules reads that timeout error and tells the model to avoid joins that multiply rows.
*Why not the others:* A: the reader may read every table of the shop. C: the row limit cuts the rows sent back; the work had to stop first. D: the check has no rule against joining a table to itself.

**8. A.** Taught in 'Look at the answers first', theory part 4: an open-coding note says what you see, specifically, with the evidence, in your own words; the grouping comes later. This page does the same with the SQL failures ("joins orders.customer_id to customer_unique_id: 0 rows"), then groups the notes into ten kinds.
*Why not the others:* B: a guess at a cause, too vague to act on. C: a ready-made category chosen before reading. D: says nothing.

**9. A.** Taught in 'Is the difference real?', theory part 5: only the flipped cases differ between the versions; if the change did nothing, each flip would be a fair coin, and the sign test asks how often a coin gives a split as uneven as ours. This page uses it for the exam run of the fix.
*Why not the others:* B: counting is cheap; the other cases carry no information. C: a flip can come from luck, such as a different repair path. D: cases that pass in both are correct answers.

**10. D.** Taught in 'Funnels and pivots', the note "For the assistant": a visitor on a shop day, steps in order, the unit said with every number, and a total rate as a sum divided by a sum. Three of the product's exam failures on this page ignored exactly that "in order".
*Why not the others:* A, B, C: none of them is the default of that note.

### Answers: quiz after

**1. B.** Theory part 3: a failure gets every kind that applies (the kinds are multi-label), and its primary kind is the first of them in the written order, so that the primary counts add up to the number of failures. sql-rule comes before schema-linking and calculation because a query that did not run hides everything behind it.
*Why not the others:* A: "the first noticed" depends on the reader; the rules are written so that two readers agree. C: calculation comes late in the order, and the query never produced numbers. D: 19 of 34 failures had more than one mistake; leaving them out would leave out most of the failures.

**2. D.** Theory part 5: the alone count is the number of failures that have only this kind, the most a perfect fix of it could rescue. Eleven of the twelve refused queries hid a second mistake. The exam run confirmed it: 6 of the 12 ran with the hints, none right by the strict rule.
*Why not the others:* A: sql-rule was the largest primary kind (12 of 34). B: the second rater agreed on all twelve as sql-rule. C: the sorting followed the written rules, and the second rater got the same primary kinds.

**3. A.** Theory part 4: p_e is the agreement expected by chance, the sum over the kinds of the share one rater gave it times the share the other gave it: 219/1156 = 0.19. Kappa = (0.94 − 0.19) / (1 − 0.19) = 0.93: the share of the agreement above chance that the raters reached.
*Why not the others:* B: who the rater is does not enter the formula. C: kappa here was computed on the primary kinds; on all the kinds the agreement was lower (62%). D: the gap depends on p_e; with p_e = 0.5 the same 0.94 would give a kappa of 0.88.

**4. B.** Theory part 6: slices show where the failures sit and where to read next. A small slice swings by luck: with a 23% pass rate, 0 of 4 happens with probability 0.77⁴ = 0.35, about one time in three.
*Why not the others:* A: long questions are real questions; the slice says where to look, not what to refuse. C: the verified queries on `customer_contacts` all run and pass the exam's own check. D: slices say where, kinds say what; you need both.

**5. A.** Theory part 7: the error names the missing column but not the rule that hides it, so the model, at temperature 0, wrote the same query again. With the hints, 10 of 18 errors repeated, instead of 22 of 39.
*Why not the others:* B: the errors were mostly the same, which is the point. C: three tries in all; more tries without new information would repeat too. D: every error was sent, word for word, with PostgreSQL's own hint.

**6. C.** Theory part 8: a system prompt is read at every question, so every first query can change, for better or worse; the repair hints only appear after PostgreSQL refused a query, and a test checks that the first request with hints is byte for byte the one without.
*Why not the others:* A: length is not the reason; a short line in the prompt also changes every first query. B: the hints were developed and measured on the development questions first. D: the six lines contain no query of the exam or of the examples.

**7. A.** Theory part 9: the job of the fix was to make refused queries run, and it did (38 of 44 ran instead of 31), with nothing broken and no extra cost; but one flip is what a coin gives half the time, so the score gain is not shown. The alone count had predicted it.
*Why not the others:* B: one question of 44 is within luck; the relative 10% hides that. C: the fix did make queries run and rescued a question; strict rightness was never in reach for most of the twelve. D: running the exam until it says yes is choosing on the exam; the comparison has to be decided once.

**8. D.** Theory part 5: the result is right for a person, so the failure is the exam's own (exam-rule), not the model's; the rule stays, because a comparison that changes when it suits a version stops being an exam. A rule change would be a new version of the exam, rerun on every report.
*Why not the others:* A: changing the rule for one question, after seeing it, bends the comparison. B: that tunes the product to one exam question. C: the calculation was right; only the double rounding failed it.

**9. C.** Theory part 8: thinking made 5 of the 9 run, more than any other candidate, and none right; the median thinking was 2,299 tokens, 3 of 24 replies hit the limit of 6,000 tokens without an answer, and a question took about 24 times the model time. It is a tool for questions that stay stuck, not the product's default.
*Why not the others:* A: none of the 9 became right, and it was far slower. B: 5 of 9 ran. D: thinking runs with sampling (temperature 0.6, the model card's setting), not at temperature 0.

**10. B.** Theory part 7: the rules came from the errors of the development runs (the product's and those of 'The schema as context'), each rule checked to have occurred there; the exam's errors were only counted. That keeps the exam a test of the product, not of what was copied from it.
*Why not the others:* A: writing rules from the exam's failures would copy the exam into the product. C: the verified queries are never shown to the model or used for a rule. D: the rules were chosen by the errors that actually happened.

### Answers: interview questions

#### 1. Your text-to-SQL system is right 70% of the time. How do you find out what to fix first?

I read before I fix. For every failed question I collect the question, the generated query, its result or its error, and the verified answer, and write a short note in my own words. I group the notes into kinds, each with a written rule (for SQL: queries the database refuses, wrong tables or columns, a misunderstood word, dates, joins, filters, calculations, the shape of the output, and two kinds that are not the model's fault: the exam's own rule and honestly ambiguous questions). A failure gets every kind that applies and one primary kind by a fixed order, and a second person sorts the same failures from the rules alone; we got a kappa of 0.93, and the two disagreements showed which rules were soft. I count three ways: primary, any, and alone, the last being the most a perfect fix could win. I cut the questions into slices (topic, length, tables) to see where they fail, without trusting a slice of four. Then I fix the largest group that a cheap change can reach: for us, 12 of 34 failures were refused queries, and the repair loop sent the same error back 22 times of 39, so the fix was a hint about the broken rule in the repair message. I choose the fix on development questions, run the exam once, and report the sign test and every question the fix broke. At 70% the same method works; the failures are fewer and stranger, so reading them matters more.

#### 2. What is slice-based failure analysis, and what can go wrong with it?

A slice is a group of test questions that share a property: a topic (our folders), the length of the question, the tables it needs, the number of steps of the right query, the kind of user. Scoring each slice shows where the system is weak even when no single kind of mistake stands out: our long questions passed 3 of 21, short ones 7 of 23; the retention folder and the messy-data folder passed nothing. Then I read the failures inside the weak slice to find out why. What goes wrong: slices are small, and small groups swing by luck (0 of 4 happens about one time in three to a system right 23% of the time); and if you cut the data in enough ways, some slice will look terrible by chance. So I decide the slices before looking, report their sizes, treat a weak slice as a place to read, and confirm a finding on new data. In production, the slices that matter are the ones users care about (a big customer, a new table), and you watch them over time.

#### 3. How do you make sure two engineers sort failures the same way?

Write the rules down before counting: one sentence per kind saying which failures belong to it, an example for each, and a decision rule for failures with several mistakes (ours: every kind that applies, and the primary kind is the first in a fixed order). Then give a second rater only the rules and the failures, not your labels, and compare. Raw agreement overstates it, because two raters who put most failures in the same big kind agree by chance; Cohen's kappa takes chance out: (p_o − p_e) / (1 − p_e). Ours: 32 of 34 the same, p_o 0.94, p_e 0.19, kappa 0.93. The disagreements are the useful part: ours showed that "exam-rule" and "output-shape" overlap when an extra column is harmless, and that "definition" and "join" can both be right for one failure. Sharpen those rules and sort again. On all kinds, not only the primary one, agreement was 62%, so I trust the primary counts more than the secondary ones.

#### 4. Many of your generated queries never run. What do you do?

Read the errors try by try. Ours showed the repair loop sending the same error back 22 times out of 39: the error said what was wrong ("column grp does not exist") but not why (the name was given with AS in the same SELECT). The refusals fall into scope, types and syntax. Then compare cheap fixes on development questions: a hint in the repair message, written by code from the error and the query (it costs tokens only at a repair, and the first try stays the same, so no question that ran at once can break); the same rules in the system prompt (every question pays, and every first query can change: on our development questions three queries that ran before stopped running); more tries; a thinking model (much slower). Measure the share of queries that run and the share that are right, separately: a query that runs can still be wrong.

#### 5. You fixed the largest group of failures, and the score barely moved. Why?

Because most failures have more than one mistake. A refused query hides everything behind it; once it runs, the next mistake shows up. That is why I count, for each kind, the failures that have only that kind: it is the most a perfect fix can win. Our refused queries were 12 of 34 exam failures, and only 1 of them had no other mistake. Also, a small test set is noisy: a gain of one or two questions out of 44 is within luck (the sign test needs at least 6 flips, all in one direction, to get under 0.05: 2 × (1/2)⁶ = 0.031). So I say in advance what the fix can win, and I look at the intermediate measure too (how many queries now run), which shows whether the fix did its job even when the final score cannot move much yet.

#### 6. A failure is caused by the exam's comparison, not by the model. What do you do?

First check it with a person's judgment: would a person accept this result? Ours: the model rounded a percent to 2 decimals and the exam rounded it again to the 1 decimal of the verified answer, 81.85 to 81.9 against 81.8; a person would accept it. I sort it under its own kind (exam-rule), report it apart, and do not change the model for it. Nor do I change the rule in the middle of a comparison: a rule bent when it suits one version makes the scores incomparable. If the rule should change, that is its own decision, written down, with a new version of the exam, and every report rerun with it, so that old and new scores are measured the same way.

<!-- nav:start -->
**Previous:** [111 · Examples that fit the question](111-examples-that-fit-the-question.md) · **Next:** [113 · Numbers you can trust: tables and charts](113-numbers-you-can-trust-tables-and-charts.md) · [Phase 10: Ask the data](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Orbit has a console, with three tabs to click.* (The Orbit console, in 9 iterations)
<!-- nav:end -->
