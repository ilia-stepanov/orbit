# 109 · An exam made of your own queries

`AI` · `Build` · [Phase 10: Ask the data](README.md) · 30 minutes

**Goal:** turn the question library of the SQL phases into an exam. Split its 87 verified questions once, with a fixed seed, into an exam half and an examples half; write down the rules by which a generated table counts as the same as the verified table; run version one of the assistant on the exam, and keep its score as the baseline that every later page of the phase must beat.

**You will learn:** why an exam must be fixed before anyone tunes a prompt, and how a split by folder and a hash of every entry keep it fixed; the two old ways to call a generated query right, exact match and execution accuracy, and what each one gets wrong; the ten rules of our result-set comparison (row order, column names, rounding, NULL, shares, dates, extra columns); what to do with a question that can honestly be read two ways, and with verified queries that show more columns than their question asks; how a wrong query can return the right table by coincidence, and the "test suite" idea of Zhong, Yu and Klein against it; how the exam command keeps a version block and two caches so that a repeated exam takes about a second; how version one did on the 44 exam questions; and how to answer "How do you measure whether generated SQL is correct?" and "How do you build a golden dataset?" in an interview.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **uv:** the tool that installs Python and the libraries the project needs; `uv run python ...` runs a Python file with them ('Setup and first LLM call').
- **SQL, query, PostgreSQL:** SQL is the language of databases; a **query** is a question to the database, such as `SELECT count(*) FROM orders`; PostgreSQL is the database that holds the shop's data ('Meet the data: load the shop into Postgres').
- **The question library:** the 87 questions about the shop in plain English, each with a SQL query you verified by hand, saved by the pages of 'Questions in SQL' in `sql/*/library.sql` (one folder per page, one pattern per folder: ranking, running totals, funnels...) and read by `orbit.data.question_library` ('Window functions: ranking').
- **The safe tool:** `run_sql()` in `orbit.text_to_sql.safe_sql`: it checks a query with the SQL parser sqlglot, runs it as the read-only account `orbit_reader`, with a time limit and a row limit, and returns errors as values ('A safe SQL tool').
- **Version one, `ask()`:** the model reads the names and types of the shop's columns and writes one query, which the safe tool runs; on an error the model sees the error and tries again, up to three tries ('Text-to-SQL, version one').
- **Golden set, dev and test:** a fixed exam of cases with checked answers that every version takes, and the rule that you tune on one part and only report the other ('Build a golden set').
- **Hash, baseline, version:** a hash is a short fingerprint of a text; the baseline is the score of the product as it is now; the version is the record of what produced a score ('The eval harness and the gate').

> **From Noor, chief executive:** Maya showed me the assistant answering a question with a table, and it looked impressive. Before anyone types a question into it at the board meeting, I want one number: how often is its table right? And I want the same test next month and the month after, so that when someone says "the new prompt is better", we can check it on the same questions instead of on a new demo each time.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Look at the split, test the rules on queries of your own, take the exam, read the results | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you saw, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about the parts this exam is built from: version one and its results ('Text-to-SQL, version one'), the safe tool, the golden set, the harness and the question of luck. Two come from further back: ranking with ties ('Window functions: ranking') and days with no data ('Time, dates and missing days'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 109` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **query** is a question to the database written in SQL; a **model** here is a language model, a program that writes text; **version one** is the first text-to-SQL system, which shows the model only the names and types of the columns.

**1.** *(review: 'Text-to-SQL, version one')* How did version one do on the twenty questions of that page's own set (not the library)?

- A. 20 of 20 right
- B. 10 of 20 right, and half of the queries needed a repair
- C. None of its queries ran
- D. 15 of 20 right, all at the first try; all 20 queries ran, and the 5 wrong ones ran without any error

**Your answer:**

**2.** *(review: 'Text-to-SQL, version one')* What does `ask(question, client)` return?

- A. Only the text of the SQL query
- B. A single number: the answer to the question
- C. A table of the pandas library, without the query
- D. An `Answer`: the question, the final SQL, the safe tool's result (columns, rows, row count, error) and every try with its error and timings

**Your answer:**

**3.** *(review: 'A safe SQL tool')* Through the safe tool, eight verified answers of the library had more than 1,000 rows (the longest 10,063), and the slowest query took 9.55 s. What follows for an exam that compares whole answers?

- A. Nothing: the default row limit of 1,000 and a 3-second timeout are enough
- B. The exam must skip the eight long answers
- C. The exam must ask the tool for more rows than the default 1,000 and keep the 30-second timeout; otherwise verified answers would come back cut, or fail
- D. The exam must run the queries without the safe tool

**Your answer:**

**4.** *(review: 'Text-to-SQL, version one')* The prompt said "never CURRENT_DATE or now()", yet "How many orders were placed in the last 7 days?" came back as 0. Why?

- A. The shop had no orders in August 2018
- B. The model wrote `CURRENT_TIMESTAMP`, a third name for the real date of today, so the query looked at December 2026; a prompt is a request, not a guarantee
- C. The safe tool refused the query and returned 0
- D. The row limit cut the answer to 0 rows

**Your answer:**

**5.** *(review: 'Build a golden set')* In a golden set of 60 cases, how much does one case move the score?

- A. 0.6 percentage points
- B. 6 percentage points
- C. About 1.7 percentage points (1 divided by 60): 49 of 60 is 81.7%, 50 of 60 is 83.3%
- D. Nothing, because only the average counts

**Your answer:**

**6.** *(review: 'The eval harness and the gate')* The harness writes a hash of every case into the scorecard, and `compare` counts a case only if both scorecards have it with the same hash. What does that prevent?

- A. Comparing an answer to an old question with an answer to an edited question, as if nothing had changed
- B. Running the exam twice on the same day
- C. Using more than one model
- D. Saving the scorecard in git

**Your answer:**

**7.** *(review: 'Is the difference real?')* The prompt "neither" scored 32 of 50 against the baseline's 29, with 6 cases better and 3 worse; the sign test gave p = 0.51. What does that mean?

- A. "neither" is clearly better, by three cases
- B. A split of 6 against 3 is what luck gives often: the gain cannot be told from luck
- C. The baseline is clearly better
- D. The sign test cannot be used on 50 cases

**Your answer:**

**8.** *(review: 'Documents or database?')* Two report tables were put into the prompt as a whole page (14,916 tokens), so every needed row was in front of the model. How did it do on the 23 questions about numbers?

- A. 6 of 23 right: it made arithmetic slips, such as 109 + 8,334 + 503 + 38 = 8,884, while SQL got all 23 right in a median of 41 ms
- B. 23 of 23 right, as fast as SQL
- C. 0 of 23, because the page did not fit
- D. 18 of 23, better than SQL

**Your answer:**

**9.** *(review: 'Window functions: ranking')* "In each city, which sellers have one of the three highest numbers of orders, counting each different number once?" Which window function gives the place that this question needs?

- A. `DENSE_RANK()`: tied sellers share a place and no place is skipped, so place 3 is the third different number of orders
- B. `ROW_NUMBER()`: every seller gets a different number
- C. `RANK()`: tied sellers share a place and the next place is skipped
- D. `count(*)`, because a window function cannot rank

**Your answer:**

**10.** *(review: 'Time, dates and missing days')* A daily report must show 0 on the days that had no events. What is a **date spine**, and how does it help?

- A. An index on the date column, which makes the query faster
- B. A list of the days that had events, made with `GROUP BY day`
- C. A complete list of days made without looking at the data (for example with `generate_series`); the counts are joined to it with a LEFT JOIN and `COALESCE(count, 0)` puts 0 on the missing days
- D. A column that stores the date as text

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Why an exam, how it is split, how a table is called right, what to do with questions that have two readings, why a right table can still come from a wrong query, how the exam runs, and how version one did. The code is [`src/orbit/evals/sql_exam.py`](../../src/orbit/evals/sql_exam.py); the split is [`evals/sql_split.json`](../../evals/sql_split.json); the notes on single questions are [`evals/sql_exam_notes.json`](../../evals/sql_exam_notes.json); the reports are in [`evals/reports/`](../../evals/reports/). Every number was measured on our server with Qwen3-8B on one Tesla V100 graphics card at temperature 0 (the model always takes its most likely next token). Every new word is explained the first time it appears.

### 1. Why an exam, and why made of your own queries

'Text-to-SQL, version one' measured the first version on twenty questions of its own and said honestly that twenty questions only show the kinds of mistakes: 15 against 13 of 20 is inside the luck. To decide whether a new prompt is better, as Noor asks, we need more questions, each with an answer we trust, and the **same** questions every time.

We have them. The pages of 'Questions in SQL' wrote 87 questions in plain English, each with a SQL query that was checked by hand and whose number of rows is written next to it. That is a **golden dataset** for SQL: a fixed set of inputs with verified answers, as the golden set of 'Build a golden set' is for the handbook. Three things make it a good one:

- **The answers are verified**, by a person, before any model saw the question. Nobody wrote them to fit a model's output.
- **It covers the patterns**: ten folders, one per page, from ranking and running totals to funnels, sessions, time zones and messy text. A model that only manages simple counts cannot pass it.
- **Nobody has tuned on it.** Version one was measured on another set on purpose, so that the library would stay unseen.

It also has limits you should say out loud: the questions were written by one person (you) in one style, many are harder than a typical colleague's question (window functions, date spines, the made-up visits table `events`), and 87 is small (part 8 puts a range on the score).

### 2. The split: made once, by folder, with a seed and a hash

The library has two jobs in this phase. It is the **exam**, and it is the source of **solved examples** that 'Examples that fit the question' will put into the prompt. One entry cannot do both: if a question's verified query is shown to the model as an example, the model can copy it, and the exam then measures copying. So the library is split in two halves, and each entry gets exactly one job.

**How the split was made.** The command `uv run python -m orbit.evals.sql_exam split` ran once, on this page:

1. Group the 87 entries by their folder, for example `038-window-functions-ranking` (8 entries) or `047-why-did-the-number-drop` (3 entries).
2. For each folder, shuffle its entries with a random generator started from the **seed** 109. A seed is the number a random generator starts from: the same seed gives the same shuffle every time, so anyone can make the split again and get the same halves.
3. Give the first half of each folder to the exam, the rest to the examples. A folder with an odd number of entries has one left over; the left-overs go to the exam and the examples in turn.

The result: **44 questions in the exam, 43 examples**, and every folder on both sides except the one-question folder of 'Review: the SQL round', whose single question went to the exam. Why by folder and not one big shuffle? A shuffle of all 87 could put all three questions of 'Why did the number drop?' into the exam, and 'Examples that fit the question' would then have no example of that pattern to show. Balancing by folder is the same idea as a **stratified split** in machine learning: each group keeps its share in both parts.

**Why the hashes.** For every entry the file stores its name, its folder, its half, and two hashes (short fingerprints made with SHA-256): one of the question, one of the SQL. Every run of the exam reads the library again and compares. If someone fixes a typo in a question or a bug in a query, the hash changes and the exam **refuses to run**:

```
The question library no longer matches the exam's split:
  states_with_fewest_sellers: its SQL changed since the split was made
Undo the change in sql/*/library.sql, or knowingly make a new exam.
```

Without this, a change to the library would quietly change the exam, and a score of March would be compared with a score of April on different questions. The split's own hash (`fa1bf1219489`) goes into every report. A new library entry is in neither half until someone decides; it never slips in by accident. The command `split` refuses to run a second time: a new split is a new exam, and no old score compares with it.

**The rules of the two halves**, which every later page of the phase keeps:

| | Exam half (44) | Examples half (43) |
|---|---|---|
| Its questions are asked by | `run`, to score a version | nobody, in the exam |
| Its verified SQL may go into a prompt | **never** | yes: 'Examples that fit the question' picks from here |
| You may read its failures | yes, to understand kinds of mistakes | yes |
| You may write a prompt line to fix one exam question | no: fix the kind of mistake, and check it helps questions you did not look at | yes |

This is the dev and test rule of 'Build a golden set', adapted: reading a failure is allowed, because 'Where the SQL goes wrong' must sort them by kind, but copying an exam query, or a rule written for one exam question ("for the newsletter question use `->>`"), into a prompt turns the exam into a memory test. A good habit: when a page changes the prompt to fix a kind of mistake, it says which exam questions it read, and watches whether the questions it did not read improve too.

### 3. Two ways to call a query right: exact match and execution accuracy

Version one wrote this for "Per device in the profile, how many contacts want the newsletter, reading both true and the text "yes" as a yes?":

```sql
SELECT profile ->> 'device' AS device, COUNT(*) AS count
FROM customer_contacts
WHERE profile ->> 'newsletter' IN ('true', 'yes')
GROUP BY profile ->> 'device'
```

The verified query of the library is written differently: it counts with `count(*) FILTER (WHERE profile -> 'newsletter' IN ('true', '"yes"'))` (a count of only the rows that pass the condition) and also shows all contacts per device. Is the generated query right?

**Exact match** compares the text of the two queries. Raw text differs for silly reasons (spaces, line breaks, capital letters, comments), so the text is first written in one standard form: sqlglot parses each query and writes it back with names in small letters and without comments (`normalize_sql()` in the code). "Exact match" then means the two standard texts are identical. For the newsletter query they are not, so exact match says **wrong**. The *Spider* paper (Tao Yu and others, EMNLP 2018, the paper of this phase) graded models this way, with a refinement: it compared the parts of a query as sets (the columns of `SELECT`, the conditions of `WHERE`...) so that `a AND b` equals `b AND a`. It still calls a correct query wrong whenever it is built another way, and the paper says so: exact matching "is possible to provide false negative evaluation". A **false negative** is a "no" that should have been a "yes".

**Execution accuracy** runs both queries and compares their **results**: a generated query passes when its table is the same as the verified table. The newsletter query returns desktop 645, mobile 1,259, tablet 146, exactly the verified numbers: execution accuracy says **right**. The Spider paper defined execution accuracy too, but its first version did not report it (its task did not ask models to write the values inside a query, such as `'SP'`, so the predicted queries could not always run), and it warned that execution accuracy "can create false positive evaluation when a predicted SQL returns the same result": a **false positive** is a "yes" that should have been a "no" (part 6).

So the exam scores by result, and reports exact match beside it, only to show how far off text comparison is. On our exam, version one had **0 of 44 exact matches** and **1 of 44 right results**; part 8 has the measurements.

### 4. Result-set comparison: the ten rules

A **result set** is the table a query returns: its columns and its rows. **Result-set comparison** is the code that decides whether two result sets count as the same. "The same" needs rules, because two correct queries rarely return identical tables: one names a column `orders`, the other `count`; one sorts by state, the other by number. The rules are decided once, here, and every later page keeps them, or scores stop being comparable. They live in `compare_results()`:

| Rule | What counts as the same | Example |
|---|---|---|
| 1. Row order | Rows are a **bag**: order does not count, repeats do ({a, a, b} is not {a, b, b}). Only a question marked `ordered` in the notes needs the same order; none of the 44 is, because every row carries its own key (a day, a state, a seller) | SP 10, RJ 5 = RJ 5, SP 10 |
| 2. Column names | ignored | `revenue` = `sum` |
| 3. Column order | ignored: columns are paired by their values | (state, n) = (n, state) |
| 4. Numbers | rounded to the decimals **both** columns show, at most 4, then compared; an integer, a decimal and a float with the same value are equal | verified 48.3 (rounded to one decimal) = generated 48.27; 0.0512 is not 0.0480 |
| 5. NULL | NULL equals NULL | a missing change on the first day matches |
| 6. Shares | a whole column may be 100 times the verified one, or a hundredth of it | share 0.483 = percent 48.3 |
| 7. Dates and words | a timestamp at midnight equals its date; the text `2017-11` equals the date 2017-11-01; `yes`/`no` and `true`/`false` equal true and false; a weekday's name, long or short, in any case, equals itself | `2017-11` = 2017-11-01 00:00; `Mon` = `monday` |
| 8. Extra columns | the **strict** score wants exactly the verified columns; the **lenient** score forgives extra columns, as long as every verified column is found | (n) against (n, state): strict no, lenient yes |
| 9. No result | an error, no SQL, or a result cut at the row limit fails | |
| 10. One row as rows | a verified answer of one row with several numbers may come as one column of rows, with labels beside it | (672287, 606021, 599952) = "10 min, 672287 / 30 min, 606021 / 60 min, 599952" |

**How rule 4 reads.** "Rounded to the decimals both columns show" means: look at how many digits after the point each column shows (the most any of its values shows), take the smaller of the two, never more than 4, and round both to that. Worked example: the verified query wrote `round(..., 1)`, so its column shows 1 decimal (48.3); the generated column shows 4 (48.2714). The smaller is 1, so both are rounded to 1 decimal: 48.3 and 48.3, equal. If the generated value had been 48.36, it rounds to 48.4, and the answer fails. Rounding is the school way (`ROUND_HALF_UP`: 12.25 becomes 12.3), done on exact decimals, so a float such as 0.1 stays 0.1 and does not turn into 0.1000000000000000055.

**How the pairing works**, and why it matters. Column names are ignored, so the code must find which generated column stands for which verified column. It does it in two steps. First, for each verified column, it lists the generated columns that hold the same values as a bag (after rounding and maybe scaling). Then it tries the pairings and accepts one only if the rows match **together**. Two columns can each hold the right values and still be wrong together: the right list of states next to the right list of totals, but SP with RJ's total. The first step alone would call that right; the second catches it (the test `test_right_values_in_each_column_but_wrong_together`).

**Strict and lenient.** Both are reported. The strict score is the one that ranks versions; the lenient score shows how many answers were right but wordy.

### 5. Ambiguous questions, helper columns, and the notes

An **ambiguous question** is a question that can honestly be read two ways. Our library was written to be clear, but reading all 44 exam questions next to their verified results turned up two kinds of trouble, and the exam handles both in one small file, [`evals/sql_exam_notes.json`](../../evals/sql_exam_notes.json), written on this page before any later page tuned a prompt. Its hash goes into every report, like the split's.

**Helper columns.** Many verified queries show more than their question asks, to help a person check the answer. "On which day did the shop's running total of revenue pass half of all its revenue?" returns the day, the running total and the grand total. A generated query that returns only the day answers the question, yet by rule 8 it would fail: it lacks two verified columns. So the notes list the columns each question **asks for** (`"asked": [["day"]]`); the other verified columns are helpers, which a generated answer may show or leave out, and the strict score still holds as long as it shows nothing that the verified query does not have. 27 of the 44 questions have such a list. Some list two ways, such as the peak of sessions by its moment on the UTC clock **or** on the shop's clock (`[["moment", "open_sessions"], ["shop_time", "open_sessions"]]`). One allows free labels: the buckets of the dwell-time histogram can be named in any words ("under 10 s", "0 to 10 seconds"), so their labels are not checked, only the counts.

**Two honest readings.** For these the notes add an **accepted query**: a second verified query, written and run on this page, that answers the other reading.

- "How many customers (people) placed 1, 2, 3 or more orders in the shop?" The library answers with one row per number of orders (1, 2, 3, ... up to 17: 9 rows). "1, 2, 3 or more" can also mean **three groups**: one order, two orders, three or more. Both are fair, so the accepted query returns the three groups (and rule 10 lets them come as one row or as three).
- "What was the revenue of each day, and how did it change against the day before?" The library gives the change in percent; "how did it change" can also be the change in reais. The accepted query gives that.

What is **not** ambiguous, by decision: a word the business has defined. "Revenue" in this shop is the sum of the items' prices, the definition of every page of 'Questions in SQL'. A query that sums payments (which include the freight) answers a different question, and that is a mistake of meaning, which 'The schema as context' will fight with a data dictionary. Accepting it would hide exactly what the next page must fix. The notes are for real double meanings, not for forgiving mistakes.

### 6. Right by coincidence, and test suites

Execution accuracy has the opposite weakness of exact match: a **wrong** query can return the right table by coincidence. Take the exam question "Which three states have the fewest sellers? Include every state that ties with the third one." The verified query counts sellers per state and keeps the three smallest counts with their ties (`FETCH FIRST 3 ROWS WITH TIES`): AC, AM, MA, PA and PI, five states with one seller each. Now this query:

```sql
SELECT seller_state FROM sellers GROUP BY seller_state HAVING count(*) = 1
```

It answers "which states have exactly one seller?", another question. On our data it returns the same five states, and the exam calls it **right**. It is right only because five states happen to have one seller.

It happened in our runs too, without anyone trying. For "On which day did the shop's running total of revenue pass half of all its revenue?", the JSON variant of version one (part 8) summed `payment_value`, the wrong definition of revenue. The running total of payments passes half of all payments on the same day as the running total of item prices: 19 January 2018. The exam counts that answer right, by coincidence: a query built on the wrong number.

The fix researchers found is to run both queries on **more than one database**. *Semantic Evaluation for Text-to-SQL with Distilled Test Suites* (Ruiqi Zhong, Tao Yu and Dan Klein, EMNLP 2020) generates many random databases with the same tables, keeps a small set of them on which the verified query behaves in many different ways (a **test suite**, "distilled" because it is boiled down to the databases that tell queries apart), and calls a query right only if it matches the verified result on **every** database of the suite. They report that this "test suite accuracy" is a tight upper bound on real correctness (it can still be fooled, but rarely); they checked 100 examples by hand and found it right on all of them, and they found that Spider's exact-set-match metric called correct queries wrong 2.5% of the time on average, 8.1% at worst, over 21 models of the Spider leaderboard.

We can feel the idea with one hand-made neighbor database. Give AC, MA and PI one made-up extra seller each, inside the query (a `WITH sellers AS (...)` in front replaces the table for that query only; nothing is written):

| Query | On the shop | With three made-up sellers |
|---|---|---|
| verified (three smallest counts, with ties) | AC, AM, MA, PA, PI | AM, PA, then AC, MA, PI, RO, SE with 2 sellers each: 7 states |
| `HAVING count(*) = 1` | AC, AM, MA, PA, PI | AM, PA: 2 states |

On the neighbor database the two queries disagree, and the coincidence is exposed. Our exam uses one database, so it can be fooled this way; when a later page reports a gain, a few passes by coincidence are possible, and reading the passing queries of the questions that flipped is part of checking a gain. A full test suite for our shop is a project of its own (generating databases that keep the shop's keys and meanings); the idea is worth naming in an interview.

### 7. How the exam runs: limits, two caches, a version, and variants

One command takes the exam:

```bash
uv run python -m orbit.evals.sql_exam run --name v1 --variant v1
```

For each of the 44 questions it runs the verified query through the safe tool, asks the variant (part 9) for the generated answer, compares the two by the rules, and writes a row. The settings:

- **Through the safe tool, with the exam's limits:** 20,000 rows (the longest verified answer has 10,063) and 30 seconds (the slowest verified query took about 10 s in 'A safe SQL tool'). A generated query that runs longer is stopped and fails; one that returns more than 20,000 rows fails as "cut at the row limit".
- **Two caches.** Every model reply goes into the reply cache of 'Text-to-SQL, version one' (key: the fingerprint of the model's name and the whole request). Every query result, verified and generated, goes into a second cache, `data/text_to_sql/exam-results.jsonl`, whose key is the database's name, the exact SQL and the two limits. To make that possible, `ask()` got one optional argument, `runner=`, the function that runs a query (by default `run_sql`; the exam passes `run_sql` with the result cache in front). Values keep their types in the cache file (a `Decimal('12.50')` stays a decimal with two places, a date stays a date), so a cached result compares exactly like a fresh one.
- **The version block**, as in the harness: the git commit (and "dirty" when there are uncommitted changes), a hash of the code, the variant and its description, the hash of the system prompt each question got, the model, the database, the limits, the split's hash and the notes' hash. `compare` refuses two reports whose split hashes differ: they took different exams.
- **The report**: `evals/reports/sql-exam-<name>.json` (every question with both queries, the verdict and its reason, the tries, the errors, the times, the first rows of both tables) and a short `.md` summary beside it.

The first run of version one took **1,050 s** (17.5 minutes: 67 model calls, many of them long queries, at about 18 tokens per second, plus the slow queries on `events`). The second run, with every reply and every result cached, took **0.9 s** inside the program (1.4 s for the whole command; later cached reruns 0.6 s and 1.2 s). That difference is what makes the next pages possible: they will run the exam many times with small changes to the prompt, and only the questions whose request changed cost model time.

### 8. Version one on the exam: the baseline

| Score | Version one | 95% range |
|---|---|---|
| execution accuracy, strict | **1 of 44** (2%) | 0.00 to 0.07 |
| execution accuracy, lenient | 1 of 44 | 0.00 to 0.07 |
| exact match | 0 of 44 | |
| a query ran | 36 of 44 (82%) | 0.70 to 0.93 |

The range is the normal rule of 'Is the difference real?': the standard error is SE = √(p × (1 − p) / n), read "the square root of p times one minus p, divided by n", where p is the share right and n the number of questions; the range is p ± 1.96 SE, cut at 0 and 1. For the queries that ran: p = 36/44 = 0.818, SE = √(0.818 × 0.182 / 44) = 0.058, so 0.818 ± 0.114 gives 0.70 to 0.93. (For 1 of 44 the rule is rough, because the range touches 0; it says "very low" honestly enough.)

**One right answer of 44.** On its own twenty questions version one got 15 right; on the library, 1. Part of the gap is difficulty (the library is full of window functions, sessions and time zones), but reading the failures shows that most are not about hard SQL at all. A few concrete cases (sorting all of them into kinds is the work of 'Where the SQL goes wrong'):

- **"Revenue" means something else to the model.** 11 exam questions ask about revenue. In 8 the model summed `payment_value` from `order_payments`, in 3 it added the freight to the price, and in **none** did it sum the items' prices, the shop's definition. A query can be perfect SQL and still answer with the wrong number on every row.
- **It invents the values of columns.** The visits table `events` has four event types: `page_view`, `add_to_cart`, `checkout`, `payment`. The model wrote `'basket'`, `'first_visit'`, `'session_start'`, `'Started'`, `'Viewed'`, `'Bought'`... A filter on a value that does not exist returns 0 rows without any error. Six questions came back with 0 rows, most of them because of such a filter or a join on columns that never match (`visitor_id = customer_id`).
- **It does not know the shop's clock.** 19 exam questions read `events`, whose times are moments in UTC; the library takes the day on the shop's clock (`AT TIME ZONE 'America/Sao_Paulo'`). None of the 19 generated queries did (one wrote `AT TIME ZONE 'UTC'`). Months came back as numbers (`EXTRACT(MONTH ...)` gives 4, not 2018-04-01).
- **It counts the wrong thing.** "People" became `customer_id` (new for every order) instead of `customer_unique_id` in the one query about people that ran; "the three states with the fewest sellers, with ties" became `LIMIT 3` (3 rows instead of 5).

**The repair loop on hard questions.** 30 questions ran at the first try. 14 needed a repair: 6 then ran (5 at the second try, 1 at the third), and none of those 6 was right. 8 never ran: 7 ended on a database error after three tries, mostly the **same** error three times (`missing FROM-clause entry for table "c"`, `operator does not exist: date - bigint`), and one reply was cut off at the 600-token limit three times in a row, a query too long for the limit of version one. On its own twenty questions the repair loop worked 2 of 2 times; on longer, harder queries it mostly repeats itself.

**Where exact match and execution accuracy disagree.** The one right answer, the newsletter query of part 3, is not an exact match. No exact match was wrong by result. If we had scored by text, version one would have 0 of 44; by result, 1. With better versions the gap grows, because there are many ways to write a right query and only one verified text.

**How many runs.** Version one took the exam twice for real: the first run (1,050 s) and a run with `--fresh`, which asks the model every question again and ignores the reply cache (909 s; faster, because the results of the same SQL came from the result cache). The second run wrote the same SQL as the first for **44 of 44** questions (`compare` of the two reports: nothing flipped), so the scores are those of one run, repeated exactly. Every rerun after that came from the caches in about a second.

**Two variants, measured the same way** (one run each, `--variant v1-json` and `--variant v1-names-only`):

| Variant | Right (strict) | Ran | Needed all 3 tries | Same SQL as version one |
|---|---|---|---|---|
| version one (SQL in a code fence) | 1 of 44 | 36 | 9 | |
| the SQL as an enforced JSON object | 1 of 44 | 31 | 13 | 0 of 44 |
| no column types | 0 of 44 | 33 | 11 | 5 of 44 |

'Text-to-SQL, version one' left the choice between a fence and JSON to this exam. At this level the exam cannot settle it: the JSON variant got one question right and lost another (`compare v1 v1-json`: 1 better, 1 worse, sign test p = 1.000), and its one right answer is the coincidence of part 6. The fence stays. Without the column types the newsletter question was lost too (0 better, 1 worse). Differences of one question in 44 are noise; the next pages need gains of several questions to show anything.

**Speed.** The model took 12.1 s per question in the median (the exam's queries are long: 15,917 tokens written in 67 calls, about 238 per call), the generated queries 0.22 s in the database, the verified ones 0.40 s.

This is the baseline: **1 of 44**. It is low on purpose: version one knows only names and types. Every later page reports its score next to this one, with the same command and the same rules.

### 9. How the next pages use the exam

The next pages change the prompt (descriptions of columns, sample rows, chosen examples) and measure each change. A change is a **variant**: a name, one line about it, and a small function that answers one question. Version one is registered like this in `sql_exam.py`:

```python
@variant("v1", "version one as it is: names and types, PostgreSQL, today 2018-09-01, fence")
def _version_one(ctx: Context, question: str):
    from orbit.text_to_sql.generate import ask

    return ask(question, ctx.client, **ctx.ask_settings())
```

`ctx` (the context) carries the model client with its cache, the database connection, the schema, the cached safe tool and the exam's limits (`ctx.ask_settings()` passes them on), and `ctx.examples`: the 43 entries of the examples half, the only solved examples a variant may show the model. A later page adds one entry of the same size, runs `run --name <its name> --variant <its variant>`, and compares:

```bash
uv run python -m orbit.evals.sql_exam compare v1 <its name>
```

`compare` prints what changed in the version, the four scores side by side, the questions that got better and worse, and the **sign test** of 'Is the difference real?' on the questions that flipped. With 44 questions, only big gains will be clearly real: a gain of three questions with no losses gives p = 0.25; six better and none worse gives p = 0.031.

### 10. Measuring generated SQL, in one paragraph

This is the bank question of the page. Measure generated SQL against a **golden dataset** of real questions with verified queries, fixed and split once, with hashes, so the exam never changes silently, and with solved examples kept apart from it. Score by **execution accuracy** (run both queries, compare the result sets by written rules: order only when asked, names and column order ignored, numbers rounded, NULLs equal, a strict and a lenient score), not by **exact match**, which calls correct queries wrong. Handle questions with two honest readings with accepted answers, and helper columns with a list of asked columns, written before any tuning. Know the false positives: a wrong query can match by coincidence, which **test suites** of several databases catch. Report the score with a range, the tries and repairs, the times and the version; read the failures and sort them by kind; and compare versions on the same questions with a paired test.

### Key terms

| Term | Meaning |
|---|---|
| **Golden dataset (for SQL)** | A fixed set of questions with queries verified by hand, which every version of a system takes |
| **Exam half, examples half** | The two parts of the library: the questions a version is scored on, and the solved examples a prompt may show |
| **Seed** | The number a random generator starts from; the same seed gives the same shuffle, so a split can be made again |
| **Stratified split** | A split that keeps each group's share in both parts; ours splits every folder (pattern) of the library in half |
| **Exact match** | Calling a generated query right when its text, in a standard form, equals the verified query's text |
| **Execution accuracy** | The share of questions whose generated query returns the same result as the verified query |
| **Result set** | The table a query returns: its columns and its rows |
| **Result-set comparison** | The code and the rules that decide whether two result sets count as the same |
| **Bag** | A collection where order does not count but repeats do |
| **Strict and lenient score** | Strict wants exactly the verified columns; lenient forgives extra columns |
| **Helper column** | A column a verified query shows to help a person check the answer, which the question does not ask for |
| **Ambiguous question** | A question that can honestly be read two ways; the exam accepts a second verified query for it |
| **False negative, false positive** | A "wrong" that should be "right" (exact match's weakness); a "right" that should be "wrong" (execution accuracy's weakness) |
| **Test suite** | A small set of databases on which a generated query must match the verified result on every one, to catch matches by coincidence |
| **Variant** | One named way of asking the model, registered in the exam so a later page can measure it with one command |

### Common mistakes

- Tuning the prompt on the exam's questions, or showing an exam query as an example. The score then measures memory.
- Making a new split when the library changes. A new split is a new exam; old scores no longer compare.
- Scoring generated SQL by its text. Version one had 0 exact matches; its one right answer was written another way.
- Comparing tables with their column names or their row order when the question asked for neither.
- Comparing decimals without rounding, or rounding to two places for every column: 48.3 against 48.27 is the same answer, 0.0512 against 0.0480 is not.
- Forgetting that a verified query may show helper columns, and failing a right answer for leaving them out.
- Forgiving mistakes of meaning as "ambiguity". "Revenue" is defined; a query that sums payments is wrong.
- Trusting a pass without reading it. `HAVING count(*) = 1` passes the fewest-sellers question by coincidence.
- Running the exam without the exam's limits: with 1,000 rows and 3 seconds, verified answers themselves fail.
- Reporting 1 of 44 without a range, or calling a gain of two questions real.

### Read more

- The paper of the phase: Tao Yu and others, [*Spider: A Large-Scale Human-Labeled Dataset for Complex and Cross-Domain Semantic Parsing and Text-to-SQL Task*](https://arxiv.org/abs/1809.08887) (EMNLP 2018): section 4 defines component matching, exact matching and execution accuracy.
- Ruiqi Zhong, Tao Yu, Dan Klein, [*Semantic Evaluation for Text-to-SQL with Distilled Test Suites*](https://arxiv.org/abs/2010.02840) (EMNLP 2020): test suite accuracy.
- PostgreSQL docs, [*Numeric Types*](https://www.postgresql.org/docs/current/datatype-numeric.html): why `numeric` keeps the decimals its rounding gave, which rule 4 reads.
- Python docs, [*random*](https://docs.python.org/3/library/random.html): `random.Random(seed)` and `shuffle`, the generator of the split.
- [sqlglot](https://github.com/tobymao/sqlglot): the parser that writes queries in one standard form for exact match.

## Practice

You look at the split, test the rules with queries of your own, take the exam with version one, read a result, and run the tests. The code is [`src/orbit/evals/sql_exam.py`](../../src/orbit/evals/sql_exam.py), a Python module; its top explains its steps and words. You need the database running (`docker compose -f infra/docker-compose.yml up -d`), the reader account `orbit_reader` from 'A safe SQL tool' with its password in `.env`, and the tables `events` and `customer_contacts` (step 1 of that page): the exam's questions read them.

### 1. Look at the split (1 min)

```bash
uv run python -m orbit.evals.sql_exam list --half exam | head -12
```

(`list` reads the split file `evals/sql_split.json`, checks every entry's hashes against the library, and prints the half you ask for; `head -12` shows only the first 12 lines.) Ours:

```
split fa1bf1219489, seed 109, made 2026-12-26

EXAM (44)
  038  sellers_with_top3_order_counts_per_city
        In each city, which sellers have one of the three highest numbers of orders (counting each different number once)?
  038  states_with_fewest_sellers
        Which three states have the fewest sellers? Include every state that ties with the third one.
  038  top3_sellers_by_revenue_per_city
        Who are the three sellers with the highest revenue in each city? Sellers with the same revenue share a place.
  038  top_category_per_customer_state
        Which product category sells the most items to the customers of each state? ...
```

Open `evals/sql_split.json` and find one entry: its `name`, `folder`, `half`, `rows`, `question_hash` and `sql_hash`. Then try `uv run python -m orbit.evals.sql_exam split`: it refuses, because the exam is fixed.

### 2. Test the rules with queries of your own (3 min)

The command `try` judges any query against an exam question, by the rules of theory part 4 and the notes of part 5. Three tries at the fewest-sellers question; first a right query written differently from the verified one:

```bash
uv run python -m orbit.evals.sql_exam try states_with_fewest_sellers \
  "SELECT seller_state FROM sellers GROUP BY seller_state ORDER BY count(*) FETCH FIRST 3 ROWS WITH TIES"
```

Ours:

```
Question: Which three states have the fewest sellers? Include every state that ties with the third one.
Verdict: PASS: right [matched verified: seller_state]
Exact match: no
Rows: yours 5, verified 5
```

Right, and not an exact match. The verified query also shows the number of sellers, a helper column; the notes say the question asks only for the states (`matched verified: seller_state`), so a query that shows only the states passes the strict score. Now the query that answers another question, and the one that forgets the ties:

```bash
uv run python -m orbit.evals.sql_exam try states_with_fewest_sellers \
  "SELECT seller_state FROM sellers GROUP BY seller_state HAVING count(*) = 1"
uv run python -m orbit.evals.sql_exam try states_with_fewest_sellers \
  "SELECT seller_state FROM sellers GROUP BY seller_state ORDER BY count(*) LIMIT 3"
```

Ours: the first `PASS: right` (a pass by coincidence: five states happen to have one seller), the second `FAIL: 3 rows, the verified answer has 5`. To see the coincidence break, run both on a neighbor database: the `WITH` in front gives AC, MA and PI one made-up seller each, for this query only (the safe tool runs it read-only, so nothing is written):

```bash
P="WITH sellers AS (SELECT seller_id, seller_state FROM public.sellers UNION ALL VALUES ('made-up-1', 'AC'), ('made-up-2', 'MA'), ('made-up-3', 'PI')) "
uv run python -m orbit.text_to_sql.safe_sql run "$P SELECT seller_state, count(*) AS sellers FROM sellers GROUP BY seller_state ORDER BY sellers FETCH FIRST 3 ROWS WITH TIES"
uv run python -m orbit.text_to_sql.safe_sql run "$P SELECT seller_state FROM sellers GROUP BY seller_state HAVING count(*) = 1"
```

Ours: 7 states for the verified query, 2 for the other. That is one database of a test suite, made by hand.

### 3. Take the exam (3 min to start and read; the first run takes about 18 minutes)

Start the model server on GPU 0 in a second terminal (it loads Qwen3-8B, about 17 GB, onto the graphics card; wait for "Application startup complete."):

```bash
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
```

(`CUDA_VISIBLE_DEVICES=0` lets the program see only graphics card 0. Our measured runs used another card of the same server, with the same model.) Then take the exam with version one:

```bash
uv run python -m orbit.evals.sql_exam run --name v1 --variant v1
```

It prints one line per question as it goes, then the totals. Our end:

```
 39 PASS  newsletter_subscribers_per_device                right
 40 FAIL  people_you_may_know                              no result (database error: function jsonb_array_elements(integer[]) does not exist ...)
 41 FAIL  price_outliers_per_category                      68 rows, the verified answer has 74
 42 FAIL  share_of_contacts_who_bought_an_interest         no generated column has the values of 'named_one_they_bought'
 43 FAIL  revenue_vs_usual_weekday                         31 rows, the verified answer has 616
 44 FAIL  busiest_week_per_state_2018                      cut at the row limit

strict 1/44, lenient 1/44, exact 0/44, ran 36/44; 1049.9 s (67 model calls asked, 0 reused)
Saved evals/reports/sql-exam-v1.json and sql-exam-v1.md
```

While it runs, read the failure reasons as they appear: "0 rows", "633 rows, the verified answer has 616", "no result". When it ends, run the same command again: our cached reruns took 0.6 to 0.9 s, because every reply and every result came from the caches. Our reports are in `evals/reports/` already; yours replace them (a model on another graphics card may write a few queries differently).

### 4. Read one question (2 min)

```bash
uv run python -m orbit.evals.sql_exam show library_running_total
```

(`show` prints the question, both queries, the verdict and both tables, from the report and the result cache.) Ours, shortened:

```
library_running_total  (039-window-functions-running-totals)
Question: What was the shop's revenue on each day, and the running total since its first day?
Verdict: FAIL: 633 rows, the verified answer has 616
Exact match: no; tries 1, stopped by ['']
...
Verified result:
day | revenue | running_total
2016-09-04 | 72.89 | 72.89
...
Generated result:
order_date | daily_revenue | running_total
2016-09-04 | 136.23 | 136.23
```

Two mistakes in one: the generated query sums payments (136.23 on the first day instead of 72.89 of items), and it counts 633 days instead of 616, because days whose only orders have payments but no items count too. Read `show newsletter_subscribers_per_device` too: the one pass, written differently from the verified query.

### 5. Compare two reports, and the tests (1 min)

```bash
uv run python -m orbit.evals.sql_exam compare v1 v1-json
uv run pytest -q tests/test_evals_sql_exam.py
```

`compare` puts our version one next to the variant that asks for the SQL as a JSON object (theory part 8). The tests, [`tests/test_evals_sql_exam.py`](../../tests/test_evals_sql_exam.py), need no graphics card and no model: they check every rule of the comparison on small tables written by hand, the split (balanced by folder, the same for the same seed, a changed library detected), the caches, the exam with a fake variant, the range and the sign test. Two use the real database and are skipped (`s`) without it. Ours: `29 passed in 1.12s` with the database.

### What you built

- **The exam**, [`src/orbit/evals/sql_exam.py`](../../src/orbit/evals/sql_exam.py): the split (`make_split`, `check_split`, `halves()` for the later pages), the result cache and the cached safe tool, the ten rules of `compare_results()` with the notes (asked columns, accepted queries, free labels), exact match with sqlglot, the registry of variants, the report with its version block, and the commands `split`, `list`, `variants`, `run`, `show`, `try`, `compare`.
- **The split**, [`evals/sql_split.json`](../../evals/sql_split.json): 44 exam questions and 43 examples, seed 109, a hash of every question and query; and **the notes**, [`evals/sql_exam_notes.json`](../../evals/sql_exam_notes.json): asked columns for 27 questions, accepted queries for 2.
- **The baseline**, [`evals/reports/sql-exam-v1.md`](../../evals/reports/sql-exam-v1.md): version one, 1 of 44 by result, 0 of 44 by text, 36 of 44 queries ran.
- One small change to `ask()` in 'Text-to-SQL, version one': an optional `runner=` argument, so the exam can put its result cache in front of the safe tool.
- 29 tests in [`tests/test_evals_sql_exam.py`](../../tests/test_evals_sql_exam.py).
- What comes next: 'The schema as context' describes what the columns mean (revenue, people, event types, the shop's clock), and measures each part of the description with this exam.

## Quiz after

All 10 questions are about what you did and saw. A few words used below: the **exam half** is the 44 library questions a version is scored on, the **examples half** the 43 kept as solved examples; **execution accuracy** compares the results of two queries, **exact match** their text; a **verified query** is the query of the library, checked by hand. Answer all 10 first, then check them in [Answers: quiz after](#answers-quiz-after).

**1.** When does a generated query pass the exam?

- A. When its result set is the same as the verified query's result set by the exam's written rules, however its text is written
- B. When its text, in sqlglot's standard form, equals the verified query
- C. When it runs without an error
- D. When the model says it is confident

**Your answer:**

**2.** Why was the library split folder by folder, and not by one shuffle of all 87 entries?

- A. Because the folders are sorted by difficulty
- B. So that every pattern (ranking, funnels, sessions...) is in the exam and among the examples: one big shuffle could put all three questions of one folder into the exam, leaving no example of that pattern
- C. Because a seed works only inside a folder
- D. To put exactly 50 questions into the exam

**Your answer:**

**3.** The split file stores a hash of every entry's question and SQL. What happens if someone fixes a bug in a verified query of the exam?

- A. The exam runs with the new query and nobody notices
- B. The split is made again automatically with the same seed
- C. The exam skips that question
- D. The exam refuses to run and names the entry whose SQL changed: otherwise a later score would be compared with an earlier one on a different exam

**Your answer:**

**4.** The verified query rounded a percent to one decimal: 48.3. A generated query returns 48.2714 in that column. What does rule 4 say?

- A. Wrong: the numbers differ
- B. Right only if the column names match
- C. Wrong, because one is a float and the other a decimal
- D. Right: both are rounded to the decimals both columns show (the smaller, here 1), and 48.2714 rounds to 48.3

**Your answer:**

**5.** A generated answer has every verified column with the right values, plus one more column that the verified query does not have. What do the two scores say?

- A. Both fail
- B. Lenient passes, strict fails
- C. Both pass
- D. Strict passes, lenient fails

**Your answer:**

**6.** How did version one do on the exam, by result and by text?

- A. 15 of 44 by result, 15 of 44 by text
- B. 1 of 44 by result (the newsletter question, written differently from the verified query) and 0 of 44 by exact match; 36 of 44 queries ran
- C. 44 of 44 by result, because all queries ran
- D. 0 of 44 by result and 1 of 44 by text

**Your answer:**

**7.** `SELECT seller_state FROM sellers GROUP BY seller_state HAVING count(*) = 1` passes the question "Which three states have the fewest sellers, with ties?". What does that show, and what is the research idea against it?

- A. A wrong query can return the right table by coincidence (five states happen to have one seller); a test suite runs both queries on several databases, and on a neighbor database with three more sellers the two queries disagree
- B. The verified query is wrong
- C. Exact match would have caught it, so the exam should score by text
- D. The query is right, because the result is what counts

**Your answer:**

**8.** 'Examples that fit the question' will put solved examples into the prompt. Where may it take them from?

- A. From the whole library, picking the most similar entries
- B. From the exam half, because those are the questions being asked
- C. Only from the examples half; an exam query in a prompt turns the exam into a memory test
- D. From the reports of this page

**Your answer:**

**9.** "How many customers placed 1, 2, 3 or more orders?" The library answers with one row per number of orders. How does the exam treat a generated answer with three groups (one order, two orders, three or more)?

- A. It passes, because the notes hold an accepted query for that second honest reading, written on this page before any tuning
- B. It fails: only the verified query counts
- C. It passes, because every answer about customers passes
- D. The question was removed from the exam

**Your answer:**

**10.** The first run of the exam took 1,050 s; the second 0.9 s. Why, and why does it matter for the next pages?

- A. The model got faster after warming up
- B. The database kept the tables in memory, so the model was not needed
- C. Both the model's replies and the queries' results came from caches keyed by exactly what was sent; the next pages run the exam many times with small changes, and only the changed requests cost model time
- D. The second run skipped the questions that failed

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Text-to-SQL:** a model turns a question in plain English into a SQL query, which code runs on a database.
- **Execution accuracy:** run the generated and the verified query and compare their results. **Exact match:** compare their text.
- **Golden dataset:** a fixed set of questions with verified answers that every version is measured on.

**1. How do you measure whether generated SQL is correct?**

*Think of comparing results and not text, the rules of the comparison, ambiguous questions, and the right answer by coincidence.*

**2. How do you build a golden dataset for an LLM system?**

*Think of where the cases come from, who verifies them, coverage, a split that never moves, hashes, and what you must not do with it.*

**3. What is the difference between exact match and execution accuracy, and what does each get wrong?**

*Think of a false negative and a false positive, with one example of each.*

**4. Your text-to-SQL system scores 1 of 44 on your exam. What do you do next?**

*Think of reading the failures, the kinds you found, and what to change first.*

**5. Two prompts score 20 and 23 of 44. Is the second one better?**

*Think of paired questions, flips, and the sign test.*

**6. How do you keep an evaluation honest while you improve the system?**

*Think of the exam half and the examples half, the hashes, the version block, and reading versus copying.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask them yourself. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 168 | How do you build a golden dataset for evaluating an LLM system? | [Interview question 2](#answers-interview-questions), [Theory, parts 1, 2 and 5](#1-why-an-exam-and-why-made-of-your-own-queries) |
| AI 385 | Design a text-to-SQL analytics assistant: how do you measure that its SQL is right? | [Interview questions 1 and 4](#answers-interview-questions), [Theory, parts 3, 4, 8 and 10](#3-two-ways-to-call-a-query-right-exact-match-and-execution-accuracy) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 109 | [An exam made of your own queries](phase-10-text-to-sql/109-an-exam-made-of-your-own-queries.md) | Build | 7/10 | 9/10 | 2027-04-04 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column):

```
| N | 109 · An exam made of your own queries | Execution accuracy of text-to-SQL version one (Qwen3-8B; names and types; fence; 3 tries) on the 44 exam questions of the question library, split once by folder with seed 109; result sets compared by 10 written rules plus notes (asked columns, 2 accepted queries); 2 runs, the second asked fresh and gave the same SQL for 44 of 44; temperature 0 | strict 1/44 (95% range 0.00 to 0.07), lenient 1/44, exact match 0/44; a query ran for 36/44; 14 needed a repair, 6 then ran, 0 of them right; model 12.1 s per question (median); first run 1,050 s, cached rerun 0.6 to 0.9 s | version one on its own 20 questions: 15/20; SQL as enforced JSON 1/44 (ran 31, a right answer by coincidence); no column types 0/44 (ran 33) | uv run python -m orbit.evals.sql_exam run --name v1 --variant v1; ... run --name v1-json --variant v1-json; ... compare v1 v1-json |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git add -A
git commit -m "Iteration 109: An exam made of your own queries"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'Text-to-SQL, version one', theory part 8: 15 of 20 right, all 15 at the first try; all 20 queries ran and none needed a repair; the 5 wrong ones (people counted as visitors, orders instead of items, `CURRENT_TIMESTAMP`, no average, "late" compared in times) ran without any error. On this page the same version meets the library.
*Why not the others:* A: five were wrong. B: no query needed a repair on those twenty. C: all twenty ran.

**2. D.** Taught in 'Text-to-SQL, version one', theory part 9: `Answer` holds the question, the SQL that ran last, the safe tool's `SqlResult` and the list of `Attempt`s, with `ok`, `repaired` and the times. The exam of this page compares `answer.result` with the verified result.
*Why not the others:* A: the SQL is one field of several. B: the model never computes the number; the database does. C: the result is the safe tool's own object, and the query comes with it.

**3. C.** Taught in 'A safe SQL tool', theory part 8 and practice step 4: the default limit of 1,000 rows would cut eight verified answers, and a 3-second timeout would fail 13 correct queries. That page said the exam must ask for more rows; this exam runs with 20,000 rows and 30 seconds.
*Why not the others:* A: those defaults would make verified answers fail. B: skipping the long answers would drop real questions from the exam. D: the generated queries need the fence, and the verified ones run the same way so that both are treated alike.

**4. B.** Taught in 'Text-to-SQL, version one', theory part 4: the model wrote `CURRENT_TIMESTAMP - INTERVAL '7 DAYS'` although the prompt named the shop's today 2018-09-01 and forbade `CURRENT_DATE` and `now()`. The real date is in 2026, so the count was 0, and a 0 raises no error.
*Why not the others:* A: August 2018 had 6,512 orders. C: the query ran; the safe tool does not refuse `CURRENT_TIMESTAMP`. D: one row with a 0 is not cut.

**5. C.** Taught in 'Build a golden set', theory part 8: one case is 1/60 of the score, 0.0167, about 1.7 percentage points. With 44 questions here, one question is 1/44, about 2.3 points, which is why this page puts a range on the score.
*Why not the others:* A and B: 1/60 is neither 0.6 nor 6 points. D: every case moves the share.

**6. A.** Taught in 'The eval harness and the gate', theory part 3: a case counts in a comparison only if it is in both scorecards with the same case hash, so an answer to an edited question is never compared with an answer to the old one. This page goes further: a changed library entry stops the exam altogether.
*Why not the others:* B: running twice is fine; the cache makes it cheap. C: the model's name is in the version, and changing it is allowed (it shows as a change). D: scorecards are kept in git on purpose.

**7. B.** Taught in 'Is the difference real?': only the flipped cases count, and 6 against 3 is a split that luck gives often (p = 0.51). The compare command of this page prints the same test for two exam reports.
*Why not the others:* A: three cases of fifty can be luck. C: nothing says the baseline is better either. D: the sign test works on any number of paired cases.

**8. A.** Taught in 'Documents or database?', theory parts 4 and 5: with the whole page in the prompt, 6 of 23 were right, with slips like 109 + 8,334 + 503 + 38 = 8,884 (the right sum is 8,984); SQL got all 23 right in a median of 41 ms. That is why the assistant writes queries, and this page measures how often they are right.
*Why not the others:* B and D: the model added badly even with every row in front of it. C: the page fit, at 14,916 tokens.

**9. A.** Taught in 'Window functions: ranking', theory part 2: `DENSE_RANK` gives tied rows the same place and skips nothing, so "the three highest numbers, counting each different number once" is `DENSE_RANK() <= 3`. In our exam, version one used `RANK` and joined the sellers to `geolocation` (many rows per zip code), and its answer passed 20,000 rows.
*Why not the others:* B: `ROW_NUMBER` breaks ties arbitrarily. C: `RANK` skips places after a tie, so place 3 may not exist. D: ranking is exactly what window functions do.

**10. C.** Taught in 'Time, dates and missing days', theory part 1: a date spine is made without looking at the data, so a day with no rows still appears, with 0 after `COALESCE`. In our exam, the generated query for "events on each day from 1 April to 31 July 2018, with 0 on the days without any events" grouped by day and returned 121 rows instead of 122.
*Why not the others:* A: an index speeds up reading; it adds no missing days. B: `GROUP BY day` is exactly what leaves the empty days out. D: storing dates as text adds nothing and breaks date arithmetic.

### Answers: quiz after

**1. A.** The exam scores by execution accuracy: it runs both queries through the safe tool and compares the result sets by the ten rules of theory part 4 and the notes of part 5. The text of the query does not matter; exact match is reported only to show how often text comparison would be wrong.
*Why not the others:* B: that is exact match, which called the one right answer wrong. C: 36 queries ran and 35 of them were wrong. D: the model's confidence is not measured at all.

**2. B.** A split by folder is a stratified split: each pattern keeps half its entries on each side. 'Examples that fit the question' needs examples of every pattern, and the exam must test every pattern.
*Why not the others:* A: the folders follow the pages of 'Questions in SQL', not difficulty. C: the seed starts one generator used for all folders. D: the halves are 44 and 43.

**3. D.** Every run compares the library with the hashes in `evals/sql_split.json` and refuses to run if a question or a query changed, naming the entry. A change to the exam must be a decision, because it ends the comparison with every earlier score.
*Why not the others:* A: that is what the hashes prevent. B: `split` refuses to run again; a new split is a new exam, made on purpose. C: the exam does not skip; it stops.

**4. D.** Rule 4 rounds both columns to the smaller number of decimals they show, at most 4: the verified column shows 1 (48.3), the generated 4, so both are rounded to 1 decimal, and 48.2714 becomes 48.3. A generated 48.36 would become 48.4 and fail.
*Why not the others:* A: the verified number was itself rounded; the answers agree at its precision. B: column names never count (rule 2). C: integers, decimals and floats with the same value are equal.

**5. B.** Rule 8: the lenient score forgives columns the verified answer does not have, as long as every verified column is found; the strict score wants exactly the verified columns (helper columns of the verified query, listed in the notes, are not counted as extra).
*Why not the others:* A: lenient forgives the extra column. C: strict does not. D: it is the other way round.

**6. B.** Version one: 1 of 44 right by result (2%, range 0.00 to 0.07), 0 of 44 by exact match; 36 of 44 queries ran, 8 never did. The one pass, the newsletter question, used `->>` and `WHERE` where the verified query used `->` and `FILTER`.
*Why not the others:* A: 15 of 20 was its score on its own twenty questions. C: running is not being right; 35 of the 36 that ran were wrong. D: no query was an exact match.

**7. A.** The query answers "which states have exactly one seller", and the answer happens to be the same five states. Zhong, Yu and Klein's test suites run both queries on a small set of databases chosen to tell queries apart; on our hand-made neighbor (three made-up sellers), the verified query gave 7 states and this one 2.
*Why not the others:* B: the verified query keeps the three smallest counts with their ties, as asked. C: exact match would also call every right query written differently wrong; it is no cure. D: the result matched by chance, not because the query answers the question.

**8. C.** Only the 43 entries of the examples half (`ctx.examples` in a variant). The exam half's verified queries never go into a prompt; failures may be read to understand kinds of mistakes, but not copied.
*Why not the others:* A: the whole library includes the exam. B: showing the model the answer to the question it is asked measures copying. D: the reports hold the exam's queries.

**9. A.** "1, 2, 3 or more orders" can honestly mean three groups, so `evals/sql_exam_notes.json` holds an accepted query for that reading (and rule 10 lets the three numbers come as one row or as three). The notes were written on this page, before any prompt was tuned, and their hash is in every report.
*Why not the others:* B: that would fail a fair answer. C: the notes do not forgive mistakes; "people" counted as `customer_id` still fails. D: the question stays.

**10. C.** The reply cache keys a model call by the model's name and the whole request; the result cache keys a query by the database, the exact SQL and the limits. A rerun with nothing changed costs no model time and no database time; a new prompt is a new key and is really asked.
*Why not the others:* A: the model does not get a thousand times faster. B: the model was not asked, and the results came from the cache file, not from the database. D: every question was judged again.

### Answers: interview questions

#### 1. How do you measure whether generated SQL is correct?

Against a golden dataset of real questions with verified queries, fixed and split once, and by **execution accuracy**: run the generated and the verified query on the same database, with the same limits and a read-only account, and compare the result sets. The comparison needs written rules, decided once: rows as a bag unless the question asks for an order, column names and column order ignored, numbers rounded to the precision both answers show, NULLs equal, a share as a fraction or a percent, dates in any common form. I report a strict score (exactly the verified columns) and a lenient one (extra columns forgiven), plus exact match only as a contrast: on our exam version one had 0 of 44 exact matches, and its one right answer was written differently from the verified query.

Two more things make it honest. Ambiguity: for a question with two honest readings, keep an accepted second answer; for a verified query that shows helper columns, list the columns the question asks for; write both before tuning. And coincidence: a wrong query can return the right table (`HAVING count(*) = 1` passed "the three states with the fewest sellers, with ties"); test suites (several databases on which both queries must agree, Zhong, Yu and Klein 2020) catch that, and at least read the passing queries of questions that flipped. Report the score with a range and compare versions with a paired test.

#### 2. How do you build a golden dataset for an LLM system?

Take real tasks, not invented ones: ours were 87 analytics questions that people had answered by hand, each with a verified query and its number of rows. Each case needs a checked reference answer, written before any model saw it, and enough coverage: we have ten patterns (ranking, running totals, retention, funnels, sessions, time zones, messy text...). Then fix it: split once with a fixed seed, stratified by pattern (44 exam, 43 examples), store a hash of every case so that an edit stops the exam instead of quietly changing it, and record the exam's hash in every report.

Rules of use: never put exam cases into prompts or few-shot examples; read failures to understand kinds, fix kinds, and watch the cases you did not read; keep notes for ambiguous cases written before tuning; grow the set by adding new cases as a new, versioned exam. Know its limits: one author and one style, harder than typical traffic, and small (one question of 44 is 2.3 points), so put a range on every score and use paired tests. The same holds for the handbook's golden set ('Build a golden set'): dev and test there, exam and examples here.

#### 3. What is the difference between exact match and execution accuracy, and what does each get wrong?

Exact match compares the text of the generated query with the verified one, after writing both in a standard form (Spider compared the parts of the query as sets). It gives **false negatives**: a correct query written another way fails. Our version one's one right answer used `->>` and a `WHERE` where the verified query used `->` and a `FILTER`: exact match said wrong. Zhong, Yu and Klein found that Spider's exact-set-match metric called correct queries wrong 2.5% of the time on average and 8.1% at worst over 21 models.

Execution accuracy runs both and compares results. It gives **false positives**: a wrong query can return the right result by coincidence on one database. `HAVING count(*) = 1` passed the fewest-sellers question because five states happen to have one seller; on a database with three more sellers the two queries disagree (7 states against 2). The fix is a test suite: several databases on which the generated query must match every time. In practice: execution accuracy as the score, written comparison rules, and a look at the passing queries.

#### 4. Your text-to-SQL system scores 1 of 44 on your exam. What do you do next?

First read the failures and count kinds, because the score alone says nothing about what to fix. Ours were mostly meaning, not syntax: 11 questions about revenue, and the model never used the shop's definition (it summed payments in 8, price plus freight in 3); it invented values of columns (`'basket'`, `'first_visit'`, while the real event types are `page_view`, `add_to_cart`, `checkout`, `payment`), which silently returns 0 rows; it ignored the shop's clock (0 of 19 queries on `events` used it); it counted `customer_id` for people. Then there were repair failures: 14 queries needed a repair, 6 then ran and none was right, often the same error three times.

That points at context: a data dictionary with definitions ("revenue is the sum of item prices"), the allowed values of short text columns, the time zone, sample rows; then solved examples from the examples half. Fix the largest kind first, run the exam, compare with a paired test, and check that questions you did not read improved too. Keep the exam and its rules fixed while you do it.

#### 5. Two prompts score 20 and 23 of 44. Is the second one better?

Not from the totals. Compare them question by question: what matters is how many questions flipped and in which direction. If the 3-point gain is 3 better and 0 worse, the sign test gives p = 0.25: it could well be luck. If it is 8 better and 5 worse, it is even weaker. With 44 questions only large, one-sided gains are clearly real (6 better and 0 worse gives p = 0.031).

Then look at the flips themselves: are the new passes real, or coincidences (a wrong query that happens to match)? Did the prompt fix a kind of mistake, or one exam question that someone read? And check that nothing else changed between the runs: same split hash, same notes hash, same model, only the prompt hash different. Our compare command prints all of that, including the sign test.

#### 6. How do you keep an evaluation honest while you improve the system?

Fix the exam and the rules before improving anything, and write down everything that produced each score. Concretely: the library was split once with a seed, by pattern, into an exam half and an examples half; the split stores a hash of every question and query, and the exam refuses to run if one changed; the comparison rules and the notes for ambiguous questions were written on the first page, and their hashes go into every report with the prompt hash, the model, the database and the git commit. Solved examples come only from the examples half.

While improving, read failures but do not copy them: a prompt line that fixes one exam question by name turns the exam into a memory test. Prefer fixes of kinds, and watch the questions you did not read. Compare every change with the baseline on the same questions with a paired test, and report ranges. When the exam must change (a bug in a verified query), make a new exam on purpose and say that old scores no longer compare.

<!-- nav:start -->
**Previous:** [108 · Text-to-SQL, version one](108-text-to-sql-version-one.md) · **Next:** [110 · The schema as context](110-the-schema-as-context.md) · [Phase 10: Ask the data](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Orbit has a console, with three tabs to click.* (The Orbit console, in 12 iterations)
<!-- nav:end -->
