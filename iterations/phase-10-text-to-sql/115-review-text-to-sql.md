# 115 · Review: text-to-SQL

`AI` · `Review` · [Phase 10: Ask the data](README.md) · 30 minutes

**Goal:** check what stayed from the whole phase, with two quizzes that cover all nine pages; read the exam's scoreboard from the first version to the product honestly (which gains are real, which are not, and what the score really measures); then do the design exercise of this phase on paper, an analytics assistant for a whole company, with permissions per person, defined metrics, cost, caching and people who review new queries; and practice the follow-up questions interviewers ask about any project: what exactly did you do, why this way and not another, which ablations, which prompt problem was the hardest.

**You will learn:** how the nine pages are one system and one chain of decisions, each with the alternatives it beat and the number that decided; how to read a chain of small gains that no single sign test can prove (1 → 4 → 10 → 11 of 44), and why version one against the product is a different question (11 better, 1 worse); what a **trade-off**, an **alternative**, an **ablation** and **ownership** are, and the four-part answer to "Why did you choose this approach over the alternatives?"; what changes when one database and one user become a company: row-level security, a semantic layer, schema linking, answering, asking back or refusing, human review of new queries, caching that respects rights; and the ladder of eight follow-ups of a project deep dive, with honest answers built on this project.

**Words you need first:**

- **Text-to-SQL:** a language model turns a question in plain English into a SQL query (a question to the database), a safe tool runs it, and the database computes the answer ('Documents or database?', 'Text-to-SQL, version one').
- **The safe tool:** `run_sql()`: a parser check (sqlglot, a SQL reader in Python), the read-only account `orbit_reader`, a read-only transaction, a 30-second timeout and a row limit ('A safe SQL tool').
- **The exam:** 44 of the 87 verified questions of the SQL phases, split once from the 43 kept as solved examples; a generated query passes when its result matches the verified result by ten written rules (**strict**: exactly the asked columns; **lenient**: extra columns forgiven) ('An exam made of your own queries').
- **The product:** the variant `shots-embed-3-hints`: the data dictionary without sample rows ('The schema as context'), three solved examples chosen by meaning ('Examples that fit the question'), and repair hints written by code ('Where the SQL goes wrong'); `answer.py` wraps it with provenance, checks and questions back ('Numbers you can trust: tables and charts').
- **Sign test:** compare two versions only on the questions that flipped (passed in one, failed in the other); p is the chance that a fair coin splits the flips at least as unevenly ('Is the difference real?').
- **Mock round:** a practice interview, timed like a real one ('Review: measuring models' had the last one).

> **From Kenji, head of the machine learning platform:** Every team now asks for the SQL assistant on its own data: rides, ads, payments, support. Before I promise anyone, show me on one page how it would work for the whole company: who may see what, which numbers it may compute freely, what it costs, and how we would know it is right. And next month you sit on our hiring panel: I want you to have answered, about your own project, the follow-up questions we ask every candidate.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered. This page takes about 35 minutes instead of 30: the design and the follow-ups teach something only when you write and say them yourself.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 review questions about the whole phase, then check them | 5 min |
| [Theory](#theory) | The phase in one table, the scoreboard read honestly, the decisions and their alternatives, the design for a company, the deep-dive ladder | 7 min |
| [Practice](#practice) | Fill in the design on paper; answer the deep-dive ladder out loud and score it | 11 min |
| [Quiz after](#quiz-after) | Answer 10 harder questions that join the pages, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer "Why did you choose this approach over the alternatives?" out loud, then compare | 5 min |
| [Finish](#finish) | Write down your scores and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

This is the review that ends the phase, so both quizzes cover all of it. These ten questions come back to all nine pages of the phase ('A safe SQL tool' twice, because the design of this page leans on it), and none of them repeats a question those pages asked. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 115` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page. Each question says in which iteration it was taught.

A few words used below: a **query** is a question to the database in SQL; a **chunk** is one piece of a document that a search returns; a **prompt** is the text sent to the model, and a **token** is a small piece of text the model reads as one unit; **the exam** is the 44 verified questions that score each version; a **sibling** is a solved example from the same folder (the same page and pattern of SQL) as the question.

**1.** *(review: 'Documents or database?')* A team insists that its sales spreadsheet must stay in the knowledge base (the search index next to the handbook). What did that page advise for this case?

- A. Put the whole sheet into every prompt, so that every row is there
- B. Raise the context budget until all rows fit
- C. Ask the model to add the rows carefully, step by step
- D. Use it only for lookups of single values, with the column names repeated in every chunk (or each row written as a sentence); totals, counts and averages go to a database table and SQL

**Your answer:**

**2.** *(review: 'A safe SQL tool')* A regional sales manager should see only the orders of her own region. Why can the reader account `orbit_reader` not do that, and what would?

- A. It can: add "show only her region" to the system prompt
- B. It can: the check's allow-list of tables already hides the other regions
- C. One shared account reads every row it is allowed to read, for whoever asks, so it cannot know who is asking; that needs rights per person, such as a view per region or PostgreSQL's row-level security
- D. Nothing can, because SQL has no idea of users

**Your answer:**

**3.** *(review: 'A safe SQL tool')* The check uses an allow-list for tables but a deny-list for functions (`pg_...`, `lo_...`, `dblink`, `set_config`, ...). Why not an allow-list for functions too?

- A. sqlglot cannot see the names of functions
- B. An allow-list is weaker than a deny-list
- C. It would be stronger, but a model may honestly need a function no library query uses (`string_agg`, `greatest`), each refusal costs a repair, and layers 2 to 4 still stop a missed function from writing or hanging; a tool that answers the public should switch to an allow-list
- D. PostgreSQL has too few functions for a list to be worth it

**Your answer:**

**4.** *(review: 'Text-to-SQL, version one')* The design of an analytics assistant at the end of that page has a step for a database with hundreds of tables, so that the prompt stays small. What is it?

- A. Show only the names of the tables, without their columns
- B. Let the model read `information_schema` itself, as it needs
- C. Split every question into one query per table
- D. **Schema linking:** first pick the tables (and columns) that matter for this question, then describe only those

**Your answer:**

**5.** *(review: 'An exam made of your own queries')* Version one ran a query for 36 of the 44 exam questions, and the page reported a 95% range of 0.70 to 0.93 for that share. How was the range computed?

- A. By asking the model the 44 questions a thousand times at temperature 0
- B. p ± 1.96 × SE (the standard error), with p = 36 ÷ 44 = 0.818 and SE = √(p × (1 − p) ÷ n) = √(0.818 × 0.182 ÷ 44) = 0.058, so 0.818 ± 0.114
- C. With the sign test on the questions that flipped
- D. From exact match, which gives a range where execution accuracy does not

**Your answer:**

**6.** *(review: 'The schema as context')* Version one's prompt (519 tokens) took 0.14 s to read, all five layers of the description (6,011 tokens) 1.78 s, before the first word of the answer. This reading is called **prefill**. Why is that time paid again at every question?

- A. Because the reply cache keeps only the answer, not the time
- B. Because a long prompt makes the model write each word more slowly
- C. Because the server keeps nothing between requests, so the model reads the whole system prompt again for every question and every repair
- D. Because the tokenizer is loaded again for each question

**Your answer:**

**7.** *(review: 'Examples that fit the question')* For "How many orders were canceled each month?", the strategy "shared words" chose `visitors_and_buyers`, `funnel_per_visitor_four_months` and `payments_per_month_by_device_pivot`, while "meaning" chose `cancellation_rate_per_day_without_banned_sellers` first. Why did shared words choose so badly?

- A. It counts exact words only, every word the same: "many" is not a stop word, so every "How many ...?" shares a word with every other, and "canceled" does not match "cancellation"
- B. It compared the new question with the examples' SQL instead of their questions
- C. It is BM25, which gives common words the most weight
- D. Its random generator happened to draw badly for this question

**Your answer:**

**8.** *(review: 'Where the SQL goes wrong')* In the fixed order that gives each failure its primary kind, **exam-rule** and **ambiguous** come first. Why?

- A. They are failures a person would accept, or that the question itself caused; they are not mistakes of the model, so they are counted apart and never "fixed" by changing the model
- B. They are the most common kinds on the exam
- C. They are the easiest to fix with a line in the prompt
- D. Cohen's kappa (the agreement of two raters with chance removed) can be computed only when the rare kinds come first

**Your answer:**

**9.** *(review: 'Numbers you can trust: tables and charts')* Under "Computed by code", the assistant may add up a column of monthly revenues or monthly order counts, but never a column of monthly average order values or of distinct customers per month. Why?

- A. Code cannot add decimal numbers exactly
- B. Averages are always rounded, so their total is off by a few cents
- C. The model computes averages better, so code leaves them to it
- D. Counts and sums are additive; an average is not (the months have different numbers of orders), and neither is a distinct count (a customer who ordered in two months is in both), so their total would be wrong

**Your answer:**

**10.** *(review: 'Drill: did you mean? Edit distance')* The lab sent typos to PostgreSQL. For a misspelled column it answered with a hint ("Perhaps you meant ..."). What did it answer for a misspelled table, and where does `did_you_mean()` help most?

- A. The same kind of hint, so the function adds nothing to the product
- B. No hint at all (`relation "oders" does not exist`), so a line "did you mean `orders`?" in the repair message turns a vague error into a precise one
- C. It corrected the table name by itself and ran the query
- D. It refused the query with a syntax error before reading the name

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Part 1 puts the whole phase into one table. Part 2 reads the exam's scoreboard from version one to the product, with the honesty it needs. Part 3 lists the decisions with the alternatives they beat. Part 4 gives the words and the answer for "why this and not that?". Part 5 is the design round: an analytics assistant for a whole company. Part 6 is the ladder of follow-ups of a project deep dive. Every number comes from a page of the phase, measured on our server with Qwen3-8B on one Tesla V100 graphics card at temperature 0 (the model always takes its most likely next token), except two sign tests in part 2, which this page computed from the existing reports (the command is given). Every word is explained the first time it appears.

### 1. The phase in one table

Nine pages, one assistant. What each page taught, and the numbers that prove it. Words in the table, each taught on its page: **coverage** is the share of the rows a question needs that reached the prompt; a **layer** is one part of the schema description; **leave-one-out** means asking each development question with every other example but never its own; **kappa** is agreement between two raters with chance removed; **prefill** is the model reading the prompt before it writes.

| Iteration | The idea in one line | Numbers we measured |
|---|---|---|
| 'Documents or database?' | A total needs every row and exact arithmetic; search gives neither; a router sends each question to the right tool | from documents: lookups 5/5, aggregations 0/18 (whole table in the prompt 1/18: "109 + 8,334 + 503 + 38 = 8,884"); median coverage 33%; SQL 23/23 in 41 ms; router: keyword rule 32/48, model with a form 42/48 (p 0.052) |
| 'A safe SQL tool' | Five layers before any model's SQL runs: parser check, read-only account, read-only transaction, timeout, row limit; errors come back as values | 14 of 17 attacks stopped by the check, the other three by the timeout, the row limit and the database; each layer alone refused the writes (42501, 25006, 57014); 87/87 library queries pass, the slowest in 9.55 s, so the default timeout is 30 s |
| 'Text-to-SQL, version one' | Question → schema read from the database → model → SQL in a code fence → safe tool → table; up to three tries; the shop's "today" is 2018-09-01 | 15/20 of its own questions, all at the first try; the repair worked 2 of 2 on its own questions and the dialect probe, 0 of 3 with a prompt that named MySQL; fence 15, JSON 13; 2.78 s per question, 0.019 s of it in the database |
| 'An exam made of your own queries' | 87 verified queries split once by folder (seed 109): 44 exam, 43 examples; scored by result with ten written rules; hashes; two caches | version one 1/44 strict (range 0.00 to 0.07), 0/44 exact match, a query ran for 36/44; 6 repaired, 0 of them right; a fresh rerun wrote the same SQL for 44/44; 1,050 s fresh, 0.9 s cached |
| 'The schema as context' | A data dictionary in five layers, each measured on the exam (an ablation), each counted in tokens | names 1, + descriptions 3, + samples 1, + values 2, all five 3, definitions alone 4, all but samples 4 of 44 (kept, 3,506 tokens per call); revenue as item prices 0/11 → 11/11; invented values 13 → 0; prefill 0.14 s against 1.78 s |
| 'Examples that fit the question' | Three solved examples from the examples half, chosen by the meaning of their questions, as chat turns, the closest last | none 4, fixed 5, random 4, words 8, one 4, three 10, five 7 of 44; three against none 7 better, 1 worse, p 0.070; all 10 passes had a sibling, without siblings 3/44 (p 0.016) |
| 'Where the SQL goes wrong' | Read every failure, sort it into ten kinds with written rules, check with a second rater, count three ways, fix the largest group a change can reach | 34 exam failures, sql-rule 12 (alone 1); kappa 0.93; 22 of 39 repair errors repeated the try before; repair hints: queries that ran 31 → 38, strict 10 → 11, lenient 11 → 13, nothing broke; rules in the prompt broke 3 development questions; thinking mode 0 of 9, about 24 times slower |
| 'Numbers you can trust: tables and charts' | Provenance with every answer; code computes; a number check on the explanation; sanity checks; a chart chosen by rules; questions back | questions back: 22 of 22 unclear caught, 1 false alarm in 26 clear (6 of 8 and 1 of 8 on new questions); 4 of 43 explanations held a made-up number, all removed; 1 stop (July for "last month"); 2 plausible wrong answers passed every check |
| 'Drill: did you mean? Edit distance' | Dynamic programming: edit distance by recursion, memo and table; "did you mean?" with PostgreSQL's cut-off; the longest increasing subsequence; coins | 72,958 calls for 64 different questions at 7 letters; `reveneu` gets nothing (the nearest name, `review_id`, is 5 changes away); one search over 54 names 5.26 ms; PostgreSQL gives no hint for a misspelled table |

### 2. The exam across the phase, read honestly

The same exam, the same ten rules, the same command, four steps of the product (each a variant of `orbit.evals.sql_exam`; "model s" is the median model time per question, all tries together):

| Step | Variant | What it added | Strict | Lenient | A query ran | Prompt tokens per call | Model s |
|---|---|---|---|---|---|---|---|
| 'An exam made of your own queries' | `v1` | names and types of the columns | **1/44** | 1/44 | 36/44 | 779 | 12.1 |
| 'The schema as context' | `ctx-no-samples` | the data dictionary without sample rows | **4/44** | 4/44 | 29/44 | 3,506 | 14.8 |
| 'Examples that fit the question' | `shots-embed-3` | three solved examples chosen by meaning | **10/44** | 11/44 | 31/44 | 4,129 | 18.0 |
| 'Where the SQL goes wrong' | `shots-embed-3-hints` | repair hints written by code | **11/44** | 13/44 | 38/44 | 4,102 | 18.1 |

**Which gains are real?** Each step was compared with the one before it on the same 44 questions, by the sign test:

| Comparison | Better | Worse | p | Where |
|---|---|---|---|---|
| version one → the dictionary | 3 | 0 | 0.25 | 'The schema as context' |
| the dictionary → three examples | 7 | 1 | 0.070 | 'Examples that fit the question' |
| three examples → repair hints | 1 | 0 | 1.0 | 'Where the SQL goes wrong' |
| the dictionary → the product | 8 | 1 | **0.039** | measured for this page |
| **version one → the product** | **11** | **1** | **0.006** | measured for this page |

The last two rows are new: this page computed them from the reports the earlier pages left in `evals/reports/`, with no model, no graphics card and no database (`uv run python -m orbit.evals.sql_exam compare v1 shots-embed-3-hints`, and `compare ctx-no-samples shots-embed-3-hints`). Read the formula of the sign test out loud: "p equals two times the sum, for i from 0 to the smaller count, of n choose i, divided by 2 to the power n", where n is the number of flips and C(n, i), "n choose i", is the number of ways to pick i of them. For 11 better and 1 worse, n = 12:

> p = 2 × (C(12, 0) + C(12, 1)) ÷ 2¹² = 2 × (1 + 12) ÷ 4,096 = 26 ÷ 4,096 = **0.006**

So: **no single step proved itself, and the whole chain did.** A staircase of small steps can be real even when no single step is tall enough to see alone, the way a child's growth is invisible from one week to the next and obvious over a year. Each page reported its own p-value honestly ("not proven"), and that was right; the phase as a whole is the comparison that answers "did all this work help?". One question went the other way: `newsletter_subscribers_per_device`, the one question version one got right, fails in the product.

**How sure is 11 of 44?** The rule of 'Is the difference real?': p = 11 ÷ 44 = 0.25, SE = √(0.25 × 0.75 ÷ 44) = 0.065, and 0.25 ± 1.96 × 0.065 gives a 95% range of about **0.12 to 0.38**. A colleague who asks "how often is it right on our hard questions?" gets "about a quarter, somewhere between one in eight and two in five".

**What the score measures: the sibling finding.** All 10 passes of three examples by meaning had a sibling (an example from the same folder, the same pattern of SQL) as their closest example; with the question's own folder removed from the pool, the same strategy scored **3 of 44**, and that was the one difference of its page that the sign test called real (7 better, 0 worse, p 0.016). The eleventh pass of the product came from a repair hint. And the dictionary plus examples **without** siblings, against version one: 3 better, 1 worse, p 0.625 (`compare v1 shots-embed-3-no-siblings`). So "11 of 44" measures how well the assistant adapts a solved question of the same pattern. For a question of a kind nobody has solved before, the honest estimate is close to the dictionary alone. Say this before anyone asks.

**Below the score, the changes are clear.** Revenue with the right column went from 0 of 11 revenue questions to 11 of 11; the shop's clock on the visits table from 0 of 19 to 10 to 14 of 19; invented column values from 13 different ones to none ('The schema as context'); queries that ran from 31 to 38 of 44 with repair hints ('Where the SQL goes wrong'). Counts like these, which happen in many questions, move more than a pass that needs every part of a hard query right.

**What the phase promised, and what it got.** The plan's outcome says the assistant "passes most of an exam built from your own verified queries". It does not: it passes about a quarter, on an exam that is hard on purpose (window functions, sessions, retention, two made-up tables, questions written by one person). On version one's own simpler questions it was 15 of 20. The honest report is the number, its range, and what it measures; bending a comparison rule or copying an exam query into a prompt would have raised the score and destroyed the exam. Two holes are known and written down: a wrong query can pass by coincidence (`HAVING count(*) = 1` for "the three states with the fewest sellers"), and one right answer failed on a percent rounded twice (`revenue_day_over_day`); the rule was not changed after seeing the exam.

**The other half of the product** is not in the exam at all: the fence (no write ever reached a table), and the answer around the query (provenance, code arithmetic, the number check, the period stop, the questions back). A wrong query that the exam fails still reaches the user with its query, its period and its definitions, so a person can catch it.

### 3. The decisions, and the alternatives they beat

Every page chose something and measured at least one alternative. Each row is a decision you can defend in an interview:

| Decision | Alternatives measured | The evidence | When the other side would win |
|---|---|---|---|
| Numbers come from the database | report tables in the search index; the whole table in the prompt | 0/18 and 1/18 aggregations against SQL 23/23 ('Documents or database?') | single values written in text: documents are fine |
| A router chosen by a model with a form | a keyword rule | 42/48 against 32/48, p 0.052, 1.82 s against 0.2 ms per question ('Documents or database?') | a high volume of simple questions where 0.2 ms matters, if its mistakes are cheap |
| A fence of five layers | "only write SELECT" in the prompt; a search for bad words | a prompt is a request; each layer alone held ('A safe SQL tool') | never: a prompt rule may stay, but only on top |
| Allow-list of tables, deny-list of functions | an allow-list of functions | functions a model honestly needs would cost repairs; layers 2 to 4 cover a missed one ('A safe SQL tool') | a tool that answers the public: allow-list of functions |
| A 30-second timeout | the usual 3 seconds | 13 correct library queries took longer than 3 s ('A safe SQL tool') | a chat where people wait: `timeout_s=3` per call |
| The SQL in a code fence | an enforced JSON object | 15 against 13 of 20; 1 against 1 of 44; readable logs ('Text-to-SQL, version one', 'An exam made of your own queries') | a program that reads more fields than the SQL |
| Score by result with written rules | exact match of the text | 0/44 exact match for version one, the right answer included ('An exam made of your own queries') | never as the score; as a side number it shows copying |
| Split once, by folder, with hashes | one shuffle; a fresh split per run | every pattern in both halves; no silent change of the exam ('An exam made of your own queries') | measuring new kinds of question: keep some folders out of the examples |
| Definitions and value lists, no sample rows | descriptions alone; all five layers | definitions alone 4/44 and revenue 11/11; samples 2,905 tokens for nothing; all five layers 3/44 with fewer queries that ran ('The schema as context') | data whose format is the hard part (odd codes) with no personal data: a few made-up rows |
| Three examples by meaning, as turns | none, fixed, random, words, one, five; a block in the system prompt | 10 against 4, 5, 4, 8, 4, 7 of 44; the block tied on the development set and was slower ('Examples that fit the question') | no solved question of the same pattern exists: the examples add nothing (3/44 without siblings) |
| Repair hints written by code | rules in the prompt; five tries; thinking mode | ran 31 → 38, nothing broke; the rules broke 3 questions; five tries 2 more ran for 15 more calls; thinking 0 of 9 right and about 24 times slower ('Where the SQL goes wrong') | thinking mode for a few stuck questions where time does not matter |
| Code computes, the model writes words | the model writes the totals | "8,884" for 8,984; 4 of 43 explanations held a made-up number, all removed ('Documents or database?', 'Numbers you can trust: tables and charts') | never for numbers |
| Questions back by rules and model together ("both") | rules alone; the model alone; either one (union) | 22/22 caught with 1 false alarm, against union 22/22 with 5 ('Numbers you can trust: tables and charts') | where a missed question costs more than a needless one: union |
| Suggest a name only within PostgreSQL's cut-off | always suggest the nearest name | "reveneu" would get `review_id` (5 changes, another meaning) ('Drill: did you mean? Edit distance') | never: say nothing rather than guess |

### 4. Why this and not that: trade-off, alternative, ablation, ownership

"Why did you choose this approach over the alternatives?" is the question of this page, and it comes back in almost every deep dive (the AI engineering bank estimates 55 interviews in 100). Four words make the answer:

- A **trade-off** is what you give up to get what you chose. Three examples by meaning bought 6 more right answers (10 against 4) for about 620 more prompt tokens per question and about 3 more seconds.
- An **alternative** is another way you could have done it, and a strong answer names one you really considered. "Why not put the rules into the system prompt?" has a measured answer here: they broke 3 questions that ran before.
- An **ablation** is a measurement of a system with one part removed or changed and everything else kept the same, on the same exam, to see what that part is worth. The word comes from medicine (removing tissue). Its rules: one change at a time; the same questions; a paired comparison (the sign test on the flips); and the honest reading of the p-value. This phase ran many: the five layers of the description, four ways of choosing examples, one, three and five examples, examples without siblings, a fence against JSON, column types, the dialect line, rules against hints against more tries against thinking.
- **Ownership** is being able to say what *you* did, decided and are responsible for, and what you did not. In a deep dive it is checked directly: "what exactly was your part?", "who made that decision?". For a course project the honest answer is part of ownership (part 6).

**The four-part answer** (from 'Drill: build a RAG from an empty file'): the **decision**, the **alternative**, the **evidence** (a number from your run), the **limit** (when the decision would be wrong). One example, said in about 30 seconds:

> "I give the model three solved examples chosen by the meaning of their questions. I compared it with no examples, the same three for every question, random ones, examples by shared words, and one or five examples: on my 44-question exam they scored 4, 5, 4, 8, 4 and 7; three by meaning scored 10. The limit: when I removed the examples of the question's own pattern, the score fell to 3, so the examples help only when the team has solved a similar question before. For new kinds of question I would grow the pool with every checked answer."

What makes it strong: the alternatives were measured on the same questions, the limit is a number too, and it ends with what the limit means for the product. What makes an answer weak: "it is the best practice", "the paper said so", "it worked".

### 5. The design round: an analytics assistant for a whole company

"Design an assistant that answers analytics questions with SQL" was the bank question of 'Text-to-SQL, version one', for one database and one kind of user. Kenji's version adds what a company brings: many databases and teams, a right for each person, words that must mean the same everywhere, cost, and people who check. The design file is [`interview/designs/company-analytics-assistant.md`](../../interview/designs/company-analytics-assistant.md), in the seven steps of the template, with the facts of this phase and your decisions in *italics*, and a model answer at the end.

**The requirements to ask about, and what each answer changes:**

| Ask | Why it changes the design | What this phase measured |
|---|---|---|
| Who asks, and who may see which rows and columns? | Rights must be enforced inside the database, per person | one shared reader account reads everything it may, for anyone ('A safe SQL tool') |
| How many databases and tables, and are they described? | Schema linking above a few dozen tables; a dictionary per database | about 530 tokens per described table: about 77 tables fill 40,960 tokens ('The schema as context') |
| Which business words have an agreed definition? | Defined metrics (a semantic layer) before free SQL | revenue 0/11 → 11/11 with a written definition ('The schema as context') |
| How many questions, how fast? | Cards, a serving engine, a cache | 2.78 s per simple question, 18.1 s per hard one, 1.7 model calls per question ('Text-to-SQL, version one', 'Where the SQL goes wrong') |
| What does a wrong number cost? | Questions back, stops, review by a person | a wrong number that looks right is worse than none ('Numbers you can trust: tables and charts') |
| May data or schemas leave our servers? | A model we run ourselves, or a model service | everything in this phase ran on our own server |

**The picture:**

```
question ──> route: database, documents, both, neither
         ──> clarify: ask back if unclear (rules + model)
         ──> refuse: data this person may not see, a request to change data
         ──> choose a path, safest first:
               1. a verified query with parameters (the library, reviewed by people)
               2. a defined metric of the semantic layer (code writes the SQL)
               3. free SQL: schema linking -> dictionary -> 3 examples by meaning -> model
         ──> run safely AS THIS PERSON: parser check, read-only, timeout, row limit,
             row-level security and column grants in the database
         ──> repair with hints (and "did you mean?")
         ──> answer: table, query, row count, period, definitions; code computes;
             number check; sanity checks; "new query" mark on free SQL
         ──> log the trace; cache by exact key (question, rights, data version)
         ──> people review a sample of new queries -> they become verified examples
```

**Deep dive 1: permissions per person.** In this phase one account, `orbit_reader`, read every row of eleven tables for whoever asked, which is fine for one shop and wrong for a company. **Row-level security** is a PostgreSQL feature that filters rows per user inside the database: a **policy** on a table says which rows a role may see, and the database adds that condition to every query on the table, whatever the query says. The documentation says that once it is enabled, a table with no policy shows **no** rows (a "default-deny" policy), that the table's owner normally bypasses it, and that superusers and roles with `BYPASSRLS` always bypass it; `orbit_reader` was created `NOBYPASSRLS` ('A safe SQL tool'). A sketch for a made-up table `sales` with a `region` column and a table `staff` that maps each login to a region:

```sql
ALTER TABLE sales ENABLE ROW LEVEL SECURITY;
CREATE POLICY own_region ON sales FOR SELECT
    USING (region = (SELECT region FROM staff WHERE login = current_user));
```

Read it as: "turn on row security for `sales`; a role may read a row of `sales` only when the row's region is the region of the person logged in". Columns are protected with grants (finance alone gets `SELECT` on payment columns). The query of the model then runs as a role mapped to the person (or through a connection that sets the role), so even a perfect prompt injection reads only that person's rows. The assistant's check, logs and refusals come on top, never instead. 'Who may see what', in the phase 'Trusted data', builds this for Orbit.

**Deep dive 2: a semantic layer or free SQL.** A **semantic layer** (also a metrics layer) is code that defines each important number once: revenue is the sum of `order_items.price` by `order_purchase_timestamp`, with the dimensions it may be grouped by (month, state, category) and the filters it allows. Asked "revenue per state in 2017", the model fills a small form, `{metric: revenue, group_by: state, period: 2017}`, and code writes the SQL. Compare the two:

| | Defined metric | Free SQL by the model |
|---|---|---|
| Right meaning | by construction: the same number on every dashboard | only if the model reads the definition (11 of 11 with it, 0 of 11 without) |
| What the model must do | pick a metric, a grouping, a filter | write a whole query (the product: 11 of 44 on hard questions) |
| Coverage | only the metrics someone defined | any question the data can answer |
| Cost of change | a person defines a new metric | none, until it is wrong |

The design uses both, in order: a defined metric when one covers the question, free SQL as the fallback, marked "new query" so the reader knows it was not checked by anyone. 'Define a number once: the semantic layer', in the phase 'Pipelines on a schedule', hands Orbit's definitions to the SQL assistant.

**Deep dive 3: answer, ask back, or refuse.** Three different outcomes, each with its trigger:

| Outcome | When | Example from this phase or the design |
|---|---|---|
| **Answer** | the question is clear, the data cover it, the person may see it | "revenue of each month in 2017": 12 rows, 6,155,806.98 in all |
| **Ask back** | a period the data barely cover; a ranking without a measure; a word the data do not have; a vague question | "revenue last week" on 1 September 2018 (the thin days of late August); "top customers" |
| **Refuse, and say why** | data this person may not see; a request to change data; a question that no data can answer | "e-mail addresses of the customers in Rio who complained", from a role without personal columns: no question back makes it allowed |

A refusal says what the assistant cannot do and who can help; it is not "I do not know". The questions back were measured (22 of 22 caught, 1 false alarm in 26); refusals by rights are rules in code, and their test is a set of questions that must be refused, with the target zero leaks.

**Deep dive 4: people who review new queries.** A **verified query** (some products call it a certified query) is a query a person has checked and named, with parameters for the parts that change. The phase started with 87 of them, and they were the most valuable thing it had: the exam, the examples, and the only reason the score is above 4. So the design keeps a loop: a free SQL answer to a new kind of question is marked; analysts review a sample, plus every answer that someone marks for a decision; a reviewed query joins the verified examples of its team; a common one becomes a defined metric. "A question answered and checked today is tomorrow's sibling" ('Examples that fit the question').

**Deep dive 5: caching that respects rights.** The exam's two caches (replies keyed by the model and the whole request; results keyed by the database, the exact SQL and the limits) made a repeated exam take about a second instead of 17 minutes ('An exam made of your own queries'). For a company, the key of a cached **result** must also hold the person's rights (or two people with different regions share an answer) and the version of the data (or yesterday's numbers come back after the nightly load). Caching by meaning (serving a stored answer to a question that is merely similar) is dangerous for numbers: "revenue last week" and "revenue last month" are close in meaning and different in answer, as the 30-day and the 90-day rule had a cosine of 0.987 ('Embeddings: meaning as numbers'). 'Caching: exact, then by meaning', in the phase 'Running it for real', measures both kinds.

**Deep dive 6: cost, evaluation, monitoring.** The estimate of the design file turns the measured rates into cards and tokens; with the model answer's assumptions (3,000 questions a day, 600 in the busiest hour, half of them hard), one card writing one answer at a time would need about 6,264 seconds of model time per hour: more than one card, so a serving engine that writes several answers at once ('Many users at once: batching'). Evaluation is an exam per team, built from that team's verified questions the way this phase built its exam, with a gate on every change; monitoring is a trace of every answer (route, context, tries, checks, time), feedback, and alarms on rights, stops and a dictionary that no longer matches its database.

### 6. The project deep dive: eight follow-ups

A **project deep dive** is the part of an interview in which the interviewer picks one of your projects and asks deeper and deeper questions about it ('Review: the whole loop, small' named it; 'Review: RAG basics' prepared the three-minute walkthrough that opens it). The walkthrough is prepared; the follow-ups test whether it was yours. The file [`interview/project-deep-dive.md`](../../interview/project-deep-dive.md) has the ladder and fills it in for this project:

| # | Follow-up | What it checks | This project's material |
|---|---|---|---|
| 1 | What exactly did you do? Who decided? | ownership | only what is true for you; the honest frame below |
| 2 | Why this way and not another? | alternatives | the table of part 3, said in four parts |
| 3 | How do you know it works? | evaluation | the exam, its rules, 1 → 11 of 44 with p 0.006, the range 0.12 to 0.38, the sibling finding |
| 4 | Which ablations? Why this model? | what each part is worth | layers, examples, k, no siblings, fence, types, dialect, thinking; the model chosen in phase 00, not compared here |
| 5 | The hardest prompt problem? | thinking when the obvious fix fails | "revenue": a description failed (9 of 11 still summed payments), a definition worked (11 of 11); or the repair loop that repeated itself |
| 6 | Show me a failure | honesty, reading failures | items counted as orders; the funnel that copied its sibling and ignored "in order" |
| 7 | What would you do differently? | judgment | a split that keeps patterns unseen; more questions from more people; a second model; rights and metrics first |
| 8 | What did tools or AI do? | standing behind the work | [`interview/stories/how-i-use-ai-assistants.md`](../../interview/stories/how-i-use-ai-assistants.md) |

**The honest frame.** Say what the project is in your first sentence: a course project of your own, built to learn, on your own server, with a real model and real measurements; the company and its people (Maya, Ines, Ravi and the others) are made up; the data are public (Olist) plus two made-up tables; no real user ever asked it anything. And about your part, only what is true: if the pages, code or measurements were prepared with AI assistants, say so, and say what you ran, checked, changed and can explain line by line. Interviewers dig; an invented team or user falls apart at the second question, while a learning project told plainly holds up and shows judgment.

**The hardest prompt problem, told well.** The shape: the problem, the obvious fix that failed, why it failed, what worked, the number, what it taught. "The model summed what customers paid instead of the item prices. I first wrote in the column's description that `payment_value` is not the shop's revenue; it still summed payments in 9 of 11 revenue questions. The description reads as a fact about one column; the question says 'revenue', a word. When I wrote it as a business definition, a rule for the word, it used item prices in 11 of 11. Since then I write the company's words as definitions, and I check below the score whether a change fixed what it was written for." (Say "I" only for what you did; otherwise "the project".)

**Strong and weak lines, side by side:**

| Weak | Strong |
|---|---|
| "It gets most questions right." | "11 of 44 on a hard exam of my own verified queries, range 0.12 to 0.38; on simpler questions 15 of 20; it gains most where a similar question was solved before." |
| "We added RAG for examples and it improved a lot." | "Three examples chosen by meaning: 10 against 4 of 44, p 0.070 on its own; without examples of the same pattern, 3 of 44." |
| "The model is safe because the prompt forbids writes." | "The model's SQL runs behind five layers; each one alone refused the writes in the demo; the prompt rule is only on top." |
| "I would use a bigger model." | "I did not compare models in this phase; the next ablation would be a smaller and a larger model on the same exam, with the same caches." |

### Key terms

| Term | Meaning |
|---|---|
| **Trade-off** | What you give up to get what you chose, such as about 620 more prompt tokens per question for 6 more right answers |
| **Alternative** | Another way you could have done something, ideally measured on the same questions, so that "why this?" has an answer with numbers |
| **Ablation** | Measuring a system with one part removed or changed and everything else the same, on the same exam, to see what that part is worth |
| **Ownership** | Being able to say what you did, decided and answer for, and what you did not; checked in a deep dive by "what exactly was your part?" |
| **Project deep dive** | The part of an interview in which one of your projects is questioned layer by layer: role, decisions, evaluation, ablations, failures, what you would change |
| **Four-part answer** | Decision, alternative, evidence, limit: the shape of an answer to "why this approach?" |
| **Row-level security** | A PostgreSQL feature that filters the rows of a table per role with policies, inside the database, whatever the query says |
| **Semantic layer** | Code that defines each important metric once (its formula, dimensions and filters) and writes the SQL for it, so every answer gives the same number |
| **Verified query** | A query a person has checked and named, with parameters for the parts that change; also called a certified query |
| **Refusal** | An answer that declines because the person may not see the data or the request is not allowed, saying why and who can help |

### Common mistakes

- Reading a chain of "not proven" steps as "nothing works": no step from 1 to 11 of 44 was proven alone, and version one against the product is 11 better, 1 worse, p 0.006.
- Reading the opposite way: calling each step a win because its score went up. 10 → 11 was one flip, p 1.0.
- Reporting "11 of 44" without what it measures: every pass of the examples had a sibling, and without siblings the score was 3.
- Calling the outcome met because the number grew: the plan said "most of an exam", the exam says a quarter.
- Answering "why this approach?" with "best practice" or a paper, instead of the alternatives you measured and the limit of your choice.
- An ablation that changes two things at once, or runs on other questions, or reads a difference of one question as a finding.
- Designing a company assistant with one shared reader account and the rule "only show the user's region" in the prompt.
- Letting the model write free SQL for a number the company has defined, or caching an answer without the person's rights and the data's version in the key.
- Telling a course project as a job with a team and users, or saying "I decided" for a decision you did not make.

### Read more

- Jinyang Li and others, [*Can LLM Already Serve as A Database Interface? A BIg Bench for Large-Scale Database Grounded Text-to-SQLs*](https://arxiv.org/abs/2305.03111) (BIRD, NeurIPS 2023): 12,751 questions on 95 databases (33.4 GB) from 37 domains, with dirty values and "external knowledge" (business definitions) like ours; its abstract reports 40.08% execution accuracy for ChatGPT against 92.96% for people. The closest public benchmark to a company's warehouse.
- PostgreSQL docs, [*Row Security Policies*](https://www.postgresql.org/docs/current/ddl-rowsecurity.html): policies, the default-deny rule, and who bypasses them.
- dbt docs, [*dbt Semantic Layer*](https://docs.getdbt.com/docs/use-dbt-semantic-layer/dbt-sl): metrics defined once in a project (with MetricFlow) and queried by tools, the idea of deep dive 2.
- Chip Huyen, [*Building A Generative AI Platform*](https://huyenchip.com/2024/07/25/genai-platform.html) (2024): context, guardrails, routers, caches and monitoring around a model, a map for the design round.
- Tech Interview Handbook, [*Behavioral interview questions*](https://www.techinterviewhandbook.org/behavioral-interview-questions/): the project questions and their follow-ups.
- The paper of this phase: Tao Yu and others, [*Spider*](https://arxiv.org/abs/1809.08887) (EMNLP 2018). Reread its section on evaluation now: exact matching and execution accuracy, and the false negatives and false positives it warns about, which you met on 'An exam made of your own queries'. Then Ruiqi Zhong, Tao Yu, Dan Klein, [*Semantic Evaluation for Text-to-SQL with Distilled Test Suites*](https://arxiv.org/abs/2010.02840) (EMNLP 2020), the cure for coincidences.

## Practice

In a Review, what you write goes into the `interview/` folder (the place for everything you prepare for the interview itself). Two files are ready for you: a design file and a deep-dive file, each with the facts measured in this phase (with the page each comes from) and short prompts in *italics* where you write. They are Markdown files: plain text with a few marks, such as `#` for a heading. Write short notes; use only true facts about yourself, and only the measured facts about the project. Nothing here needs the model server, a graphics card or the database.

### 1. Set up (1 min)

1. Open [`interview/designs/company-analytics-assistant.md`](../../interview/designs/company-analytics-assistant.md) (the design, made from the template of 'From a business goal to an ML task') and [`interview/project-deep-dive.md`](../../interview/project-deep-dive.md) (the ladder of follow-ups) in your editor.
2. Have a timer ready, and your phone's voice recorder if you can.

### 2. The design on paper (6 min)

The situation: Kenji's ticket, the SQL assistant for every team of Orbit.

1. **0 and 1, the goal and the requirements (2 min).** For each question in *italics*, write the answer you assume, marked *assumed*: how many people ask, which databases and tables, which rows and columns each role may see, which words have a definition, what a wrong number costs.
2. **The estimate (1 min).** Put your numbers into the formulas of the file: questions per hour on one card, cards for the busiest hour, prompt tokens per month, tables that fit into the window.
3. **4 to 7, the design (2 min).** Fill in the prompts about schema linking, the semantic layer, refusals, row-level security, caching and human review: one or two lines each, a decision and its reason.
4. **Risks and trade-offs (1 min).** Pick two trade-offs and write each in four parts: decision, alternative, evidence, limit.

Only then read **A model answer** at the end of the file, and mark one thing it has that yours does not.

### 3. The deep-dive ladder, out loud (4 min)

Answer these eight follow-ups about the SQL assistant **out loud**, about 30 seconds each, from the part "Filled in" of [`interview/project-deep-dive.md`](../../interview/project-deep-dive.md). Write the seconds and two or three words per answer in the practice log at the end of the file. Do not open the model answers before the timer rings.

1. What exactly did you do in this project, and who made the decisions?
2. Why did you choose text-to-SQL, and not documents in a search index?
3. How do you know it works?
4. Did the examples really help, or did the model copy?
5. Why this model? Did you compare others?
6. What was the hardest prompt problem?
7. Show me one failure, and tell me its cause.
8. What would you do differently?

Then score each answer by the rule of the file (2: its shape and a correct number; 1: the core but a number, the alternative or the limit missing; 0: vague, wrong or invented), out of 16. Compare with the model answers of interview questions 1 to 4 and 6 below, and with theory parts 2 and 6 for follow-ups 3 and 7.

### What you built

- [`interview/designs/company-analytics-assistant.md`](../../interview/designs/company-analytics-assistant.md): your design of an analytics assistant for a whole company, in the seven steps of the template, with the facts of this phase, your assumptions, an estimate, the trade-offs you would defend, and a model answer to compare with
- [`interview/project-deep-dive.md`](../../interview/project-deep-dive.md): the eight follow-ups of a project deep dive, filled in for the SQL assistant with measured facts and your own sentences, and a practice log; copy its ladder for your other projects
- An answer for Kenji: the assistant can serve every team if the database, not the prompt, enforces who sees what (row-level security, column grants, a role per person); if defined metrics answer the company's words before the model writes free SQL; if every team builds an exam from its own verified questions; and if people review new queries so that the pool of solved examples grows. Its honest score today is about a quarter of hard questions (11 of 44), mostly where a similar question was solved before; every answer shows its query, its period and its definitions, and code checks its numbers.

**For the product:** nothing new in the code. What the phase leaves is a text-to-SQL package in `src/orbit/text_to_sql/` (the safe tool, generation with repair, the data dictionary and its layers, examples by meaning, repair hints, trusted answers), an exam in `src/orbit/evals/sql_exam.py` with its split, notes and reports in `evals/`, and a failure taxonomy in `evals/sql_failures.json`. This page adds the two files in `interview/` and two comparisons read from the existing reports.

## Quiz after

These questions cover the whole phase and this page's theory. Most join two or more pages and use their numbers; the last four are about the design and the deep dive. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: **strict** means exactly the asked columns, **lenient** forgives extra columns; the **sign test** looks only at the questions that flipped between two versions; a **sibling** is a solved example of the same folder (the same pattern) as the question; **row-level security** filters a table's rows per role inside the database; a **semantic layer** defines each metric once in code and writes its SQL; an **ablation** changes one part and keeps everything else the same.

**1.** Across the phase the exam's strict score went 1 → 4 → 10 → 11 of 44 (version one; the dictionary; three examples by meaning; repair hints). Which reading of the sign tests is right?

- A. Every step is proven, because each one raised the score
- B. No single step is under 0.05 (p 0.25, 0.070 and 1.0), yet version one against the product is 11 better and 1 worse, p = 0.006: the small steps add up to a gain that no step could show alone
- C. Nothing can be proven, because 44 questions can never show anything
- D. Only the last step counts, because the product is the last version

**Your answer:**

**2.** The library was split folder by folder, so that every pattern of SQL is in both halves. What did that do to the meaning of "10 of 44" (and of 11)?

- A. 43 of the 44 exam questions have a sibling in the pool; every pass of three examples by meaning had a sibling as its closest example, and without siblings the score fell to 3 of 44 (p 0.016): the score measures adapting a solved query of the same pattern, not skill on a new kind of question
- B. Nothing: a split by folder guarantees that the score measures general skill
- C. It leaked the exam's own queries into the prompts, so the score measures copying of exam answers
- D. It made the exam easier for version one too, which is why version one scored 15 of 20

**Your answer:**

**3.** Three times in this phase a rule written into a prompt did not hold: "never CURRENT_DATE or now()" (the model wrote `CURRENT_TIMESTAMP`), six PostgreSQL rules in the system prompt (three development questions that ran before stopped running), and "copy every number exactly" (4 of 43 explanations held a made-up number). What did the product do instead?

- A. It wrote the rules in capital letters and repeated them twice
- B. It switched on thinking mode for every question
- C. It moved each job into code that acts around the model: a sanity check that stops a query using the server's real clock, repair hints added only when PostgreSQL refuses, a number check that removes sentences with numbers code did not compute
- D. It trained the model again on its failures

**Your answer:**

**4.** The full description of the shop (6,412 prompt tokens per call), five examples instead of three, and the PostgreSQL rules in the system prompt have one thing in common. Which?

- A. Each one raised the strict score by at least two questions
- B. Each one was chosen because it was the cheapest
- C. Each one was tuned on the exam's own failures
- D. Each one added more to every prompt and did worse than a smaller choice: all five layers 3 of 44 with only 29 queries that ran against version one's 36 (definitions alone 4), five examples 7 of 44 against three's 10, the rules broke three questions; more context is not automatically better context

**Your answer:**

**5.** The repair loop worked 2 of 2 times on version one's own questions, mostly repeated itself on the exam (22 of 39 errors the same as the try before), and repaired more once examples and hints were added. What is the common lesson?

- A. A repair can use only what the error message and the prompt give it: a vague or misleading message (a prompt that names the wrong dialect, `column "grp" does not exist`) brings the same query back at temperature 0, while specific feedback (a hint naming the rule, an example to fall back on) changes the next try
- B. More tries always fix it: five tries is the answer
- C. The repair loop also fixes queries that ran but answered the wrong question
- D. Errors should be hidden from the model, so that it does not get confused

**Your answer:**

**6.** Noor types "reveneu per month". Which parts of the phase together give her the right number, and which part must stay silent?

- A. `did_you_mean()` suggests `review_id`, and the model sums the review ids per month
- B. The router sends the question to the handbook, which has a page about revenue
- C. `did_you_mean()` finds no name within the cut-off (`review_id` is 5 changes away: spelling, not meaning) and says nothing; the business definition in the dictionary maps "revenue" to the sum of `order_items.price`; the database computes it; the answer's provenance quotes the definition used
- D. The assistant asks back every time it sees a word with a typo

**Your answer:**

**7.** In the company design, each region's sales team may see only its own rows, and finance alone sees payments. Where does the design enforce this?

- A. In the system prompt: "answer only about the user's region"
- B. Inside the database, with the person's identity: the query runs as a role mapped to that person, with row-level security policies on the tables and column grants for payments, so even a perfect prompt injection reads only that person's rows; the check, logs and refusals come on top
- C. In the answer: code deletes the other regions' rows from the table before showing it
- D. By giving each region its own copy of the system prompt

**Your answer:**

**8.** Why does the design send a question about "revenue" or "active customers" to the semantic layer (metrics defined once in code, which writes their SQL) before it lets the model write free SQL?

- A. Because free SQL written by a model is always wrong
- B. Because a defined metric gives the same number in every answer and every dashboard, and the model's job shrinks to choosing a metric, a grouping and a filter; the phase saw a written definition turn revenue from 0 of 11 to 11 of 11 in the prompt, and a semantic layer makes that rule code; free SQL stays as the marked fallback for questions no metric covers
- C. Because the semantic layer computes faster than the database
- D. Because the semantic layer needs no permissions

**Your answer:**

**9.** In the design, which request should the assistant refuse (saying why and who can help), rather than answer or ask back?

- A. "What was the revenue last week?", on the shop's today, 1 September 2018
- B. "Who are our top customers?"
- C. "How is the shop doing?"
- D. "List the e-mail addresses of the customers in Rio who complained", from a person whose role may not see personal columns

**Your answer:**

**10.** An interviewer asks: "Did the examples really help, or did the model copy?" Which answer shows an ablation and its limit?

- A. "I ran the same strategy with the question's own folder removed from the pool: 3 of 44 instead of 10, and with siblings 7 better, 0 worse, p 0.016. So the gain is adapting a solved query of the same pattern; for a new kind of question I expect no gain, so the pool must grow with every checked answer."
- B. "Yes, they helped a lot: 10 of 44 is the best score of the phase."
- C. "We tuned the examples until the exam passed."
- D. "They were chosen by an embedding model, so they are the best possible examples."

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

Start with question 1, the plan's question for this page: answer it out loud about this project, with a timer, in about two minutes, then compare with the model answer. If time is left, answer question 5, the design, in five minutes on paper.

A few words that appear below:

- **Text-to-SQL:** a model writes a database query for a question in plain English; the database computes the answer.
- **Trade-off, alternative:** what you give up for what you chose; another way you could have chosen.
- **Ablation:** a measurement with one part removed or changed and everything else the same.
- **Deep dive:** an interview in which one of your projects is questioned layer by layer.
- **Row-level security, semantic layer:** rows filtered per person inside the database; metrics defined once in code.

### Project deep dive

**1. Why did you choose this approach over the alternatives?**

*Two or three decisions of the project in four parts each: the decision, the alternative you measured, the evidence, the limit. Start with the biggest one (SQL, not documents), end with the one whose limit says most (examples and siblings).*

**2. What was your actual role, and who made the decisions?**

*The honest frame first; then what you did, ran, checked and can explain; one decision you would defend as yours; what you did not do.*

**3. Tell me about a hard prompt-engineering problem you solved.**

*The problem, the obvious fix that failed and why, what worked, the number, what it taught. "Revenue" or the repair loop.*

**4. Why this model, and which ablations did you run?**

*What chose the model, and that no other model was compared here; the ablations with their numbers and their p-values; the ablation you would run next.*

### System design

**5. Design an assistant that answers analytics questions about all of a company's data.**

*Requirements first (who sees what, how many tables, which words are defined, how many questions); then the picture with three paths (verified query, defined metric, free SQL); then deep dives on rights in the database, the semantic layer, answer or ask or refuse, review of new queries, caching, cost and the exam per team.*

**6. What would you do differently, and what breaks first at ten times the users and tables?**

*Tie each change to a measured weakness: the sibling finding, the small exam, one model, one shared reader, the context window and the cards.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 455 | What was your actual role in the project, and who made the decisions? | [Interview question 2](#answers-interview-questions), [Theory, part 6](#6-the-project-deep-dive-eight-follow-ups) (the honest frame) and rung 1 of [`interview/project-deep-dive.md`](../../interview/project-deep-dive.md) |
| AI 456 | Why did you choose that approach over the alternatives? | [Interview question 1](#answers-interview-questions), [Theory, parts 3 and 4](#3-the-decisions-and-the-alternatives-they-beat) |
| AI 474 | A hard prompt-engineering problem you solved | [Interview question 3](#answers-interview-questions), [Theory, part 6](#6-the-project-deep-dive-eight-follow-ups) ("the hardest prompt problem, told well") |
| ML 494 | Deep dive: why this model, and which ablations did you run? | [Interview question 4](#answers-interview-questions), [Theory, parts 2 and 4](#2-the-exam-across-the-phase-read-honestly) |

The design exercise also brings back, for a whole company, the bank questions that the pages of the phase answered for one database: text-to-SQL against RAG ('Documents or database?'), what can go wrong when a model's SQL runs ('A safe SQL tool'), designing an analytics assistant ('Text-to-SQL, version one'), measuring generated SQL ('An exam made of your own queries'), what goes into the context ('The schema as context'), choosing few-shot examples ('Examples that fit the question'), what to fix first ('Where the SQL goes wrong') and what happens when the model is wrong ('Numbers you can trust: tables and charts').

## Finish

1. Finish the two files: the design (with your assumptions marked, and one thing the model answer had that yours did not) and the practice log of the deep dive, with your score out of 16. Put a reminder in your calendar to answer the follow-ups that scored 0 again in one day, three days and a week.

2. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 115 | [Review: text-to-SQL](phase-10-text-to-sql/115-review-text-to-sql.md) | Review | 7/10 | 8/10 | 2027-03-20 |
```

3. Add the comparison this page read from the reports to the [scoreboard](../../docs/scoreboard.md) (put the next free number in the first column):

```
| N | 115 · Review: text-to-SQL | The SQL assistant over the whole phase on the exam of 44 verified questions: the product (dictionary without samples, 3 examples by meaning, repair hints) against version one, Qwen3-8B, temperature 0, one run each | strict 11/44 (95% range 0.12 to 0.38), lenient 13/44, a query ran 38/44 | version one: strict 1/44, ran 36/44; 11 better, 1 worse, sign test p = 0.006; against the dictionary alone 8 better, 1 worse, p = 0.039 | `uv run python -m orbit.evals.sql_exam compare v1 shots-embed-3-hints` |
```

4. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

5. Save a snapshot of your work in git (the project's history) and upload it. `git add -A` also takes your two files in `interview/`:

```bash
git status
git add -A
git commit -m "Iteration 115: review of phase 10, company analytics assistant on paper, deep-dive follow-ups"
git push
```

**Phase 10 is over.** You can now say why a number that lives in a table needs SQL and not a search; build a fence of five layers around a model's SQL and show each layer holding alone; connect a question to a table with a repair loop and say where the loop stops helping; build an exam from your own verified queries, scored by result with written rules, and keep it fixed; describe a database to a model in layers and measure what each layer is worth; choose solved examples by meaning and say honestly what they measure; sort failures into kinds and fix the largest group without breaking anything; wrap a model's answer in provenance, code arithmetic, checks and questions back; compute an edit distance in a table; read a chain of small gains with a sign test; design the assistant for a whole company; and answer the follow-ups of a deep dive about it. If a quiz score was low on this page, the answers say where each idea was taught: reread that part before you move on.

**Next: Phase 11, [*Ship the first model*](../phase-11-ship-the-first-model/README.md).** The late-delivery model leaves the notebook: code others can test, a service that answers requests, and a record of every training run.

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'Documents or database?', theory part 7. From documents, lookups were right 5 of 5 and aggregations 0 of 18 in the product. So a table that must stay searchable is used only for single values, with its header in every chunk (the categories table lost its column names in 10 of its 11 chunks, and "R$ 4.14" for a price was the review column), and anything that combines rows goes to a database table and SQL.
*Why not the others:* A: the whole table in the prompt (14,916 tokens) got 1 of 18 aggregations; the model added badly with every row in front of it. B: a bigger budget brings more rows, still not all of them, and the model still adds badly. C: with the whole page, 16 of its 17 wrong answers were "added badly"; asking for care does not give a model a calculator.

**2. C.** Taught in 'A safe SQL tool', theory part 6. The reader account has the right to read every row of the allowed tables, and it is the same account for every question, so it cannot tell a manager of the South from one of the North. Rights per person need the database to know the person: a view per region, or row-level security with a role per person.
*Why not the others:* A: a prompt is a request, not a lock; that page's whole point. B: the allow-list names tables, not rows; every row of an allowed table is readable. D: PostgreSQL has roles, grants and row-level security exactly for this.

**3. C.** Taught in 'A safe SQL tool', theory part 5. An allow-list is stronger because its mistakes are safe, and the library uses only 44 functions. But a model may need one more (`string_agg`, `greatest`, `date_part`), and each refusal costs a round of repair; a function the deny-list misses still cannot write (the account and the read-only transaction) or hang (the timeout). The page said a stricter tool, for example one that answers the public, should switch.
*Why not the others:* A: sqlglot's tree holds every function call; the deny-list is checked on it. B: the reverse: the allow-list fails closed. D: the database holds 3,431 functions, which is why nobody can list all the dangerous ones.

**4. D.** Taught in 'Text-to-SQL, version one', theory part 10 (and measured in tokens in 'The schema as context', part 7). With hundreds of tables the descriptions do not fit, and most would only distract; schema linking chooses the tables that matter for the question first. Our shop did not need it: 11 tables fit easily.
*Why not the others:* A: names alone were version one, 1 of 44; the meaning is what the model lacked. B: the check refuses `information_schema` on purpose, and reading it would not tell the model what the columns mean. C: most questions need joins across tables.

**5. B.** Taught in 'An exam made of your own queries', theory part 8, with the rule of 'Is the difference real?'. The standard error of a share is √(p × (1 − p) ÷ n); 1.96 of them on each side give the 95% range: 0.818 ± 0.114 = 0.70 to 0.93. For 11 of 44 (this page, part 2) the same rule gives 0.12 to 0.38.
*Why not the others:* A: at temperature 0 the same request gives the same reply (a fresh rerun wrote the same SQL for 44 of 44), so repeating it measures nothing. C: the sign test compares two versions; a range is about one. D: exact match was 0 of 44 and gives no range of its own; both are shares and can have one.

**6. C.** Taught in 'The schema as context', theory part 7. The model server is stateless: it keeps nothing between requests, so the whole system prompt is read again for each question, and again at each repair, which carries the whole conversation. That is why every token of context must earn its place.
*Why not the others:* A: the reply cache stores replies; a cached reply needs no reading at all, which is a different matter. B: writing speed (about 17 tokens per second) is a separate cost; prefill is the reading before the first word. D: the tokenizer is loaded once with the server.

**7. A.** Taught in 'Examples that fit the question', theory part 4. Shared words reuse the keyword search's word cutter: whole words, all with the same weight, "many" not a stop word. Two shared words ("many" plus "order" or "month") won. Meaning saw that "canceled each month" is close to "cancellation rate per day".
*Why not the others:* B: both strategies compare questions; the SQL form was measured separately and was the worst. C: it is not BM25; BM25 ('Keyword search from scratch: BM25') gives rare words more weight, which would have helped here. D: shared words has no randomness; that is the `random` strategy.

**8. A.** Taught in 'Where the SQL goes wrong', theory part 3. exam-rule (a person would accept the result, but the comparison fails it, such as a percent rounded twice) and ambiguous (the question has two honest readings) are not the model's mistakes. Putting them first keeps them out of the counts of the model's kinds, so nobody "fixes" the model for them.
*Why not the others:* B: on the exam exam-rule was 1 and ambiguous 0; sql-rule (12) was the most common. C: they must not be fixed in the prompt at all. D: kappa compares two raters' labels; the order of the kinds does not enter its formula.

**9. D.** Taught in 'Numbers you can trust: tables and charts', theory part 4. Twelve monthly revenues add up to the year's revenue. The average of twelve monthly averages is not the year's average, because the months have different numbers of orders; distinct customers per month add up to more people than there are. `compute_facts()` decides each column's kind before it computes anything.
*Why not the others:* A: code adds prices exactly with `Decimal` (13,591,643.70 for all items). B: rounding is not the problem; the arithmetic is wrong at any precision. C: the model never computes in the product; code does all the arithmetic.

**10. B.** Taught in 'Drill: did you mean? Edit distance', theory part 7. For a column PostgreSQL computes the Levenshtein distance itself and hints within its cut-off; for a table it says only that the relation does not exist. A hint "did you mean `orders`?" added by code is most useful exactly there, in the repair message the model reads.
*Why not the others:* A: no hint was given for tables (`oders`, `order_item`, `selers`). C: PostgreSQL never rewrites a query; and the product's rule is to suggest, not correct silently. D: `SELECT * FROM oders` is valid syntax; the error is about the name.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. B.** Theory part 2. The steps were 3/0 (p 0.25), 7/1 (p 0.070) and 1/0 (p 1.0), each honestly "not proven" on its page. Version one against the product counts the flips of the whole chain: 11 better, 1 worse, p = 2 × (1 + 12) ÷ 4,096 = 0.006 (`compare v1 shots-embed-3-hints`). Small gains in the same direction add up.
*Why not the others:* A: a higher score is not a proven gain; 10 → 11 was one flip. C: 44 questions can show a one-sided gain of about six questions or more, and the whole chain is eleven to one. D: the last step was the smallest; what counts depends on the question asked.

**2. A.** Theory part 2, with 'An exam made of your own queries' (the split) and 'Examples that fit the question' (part 9). The split by folder was right for version one, and it means that almost every exam question has a solved twin in the pool. Without siblings: 3 of 44. So the honest sentence is "it adapts solved patterns well; on new kinds of question it is close to the dictionary alone".
*Why not the others:* B: the no-siblings run shows the opposite. C: no exam query is ever in the pool (a test checks it); siblings are other questions of the same pattern. D: the 20 questions of version one were its own set, not the library.

**3. C.** Theory part 3, with 'Text-to-SQL, version one' (part 4), 'Where the SQL goes wrong' (part 8) and 'Numbers you can trust: tables and charts' (parts 5 and 6). Each time, the rule stayed in the prompt as a request, and code that runs after the model became the guarantee: a stop on `CURRENT_DATE`, `now()` and a wrong period; hints that touch only refused queries; a check that removes unknown numbers.
*Why not the others:* A: repeating a request does not make it a rule; the model wrote a third name for "today". B: thinking mode was measured: about 24 times slower and 0 of 9 refused queries right. D: no model was trained in this phase.

**4. D.** Theory part 3, with 'The schema as context', 'Examples that fit the question' and 'Where the SQL goes wrong'. The full description made the model write longer, more ambitious queries that broke more often (29 of 44 ran against 36); five examples lost three questions that three had won; the rules changed the first query of every question, some for the worse. A part earns its place only if the exam says it helps.
*Why not the others:* A: none of them beat the smaller choice. B: each was the more expensive choice. C: they were chosen on the development half or measured once on the exam; nothing was tuned on exam failures.

**5. A.** Theory part 3, with 'Text-to-SQL, version one' (part 6), 'An exam made of your own queries' (part 8) and 'Where the SQL goes wrong' (parts 7 to 9). At temperature 0 nearly the same text gives nearly the same reply; only new information changes the next try. The MySQL prompt made the error look wrong to the model; "grp does not exist" did not say why; a hint naming the rule, or an example still in the conversation, did.
*Why not the others:* B: five tries made 2 more queries run, none right, for 15 more model calls. C: a query that runs raises no error, so the loop never sees it (items counted as orders were never repaired). D: the error is the only feedback the model gets.

**6. C.** Theory parts 1 and 5, with 'Drill: did you mean? Edit distance' (part 7), 'The schema as context' (part 5) and 'Numbers you can trust: tables and charts' (part 3). Edit distance measures spelling; revenue is not a column but a definition. The right chain: no suggestion, the definition maps the word, the database computes, and the answer quotes the definition so the reader sees which "revenue" was used.
*Why not the others:* A: that is exactly what the cut-off prevents: `review_id` is 5 changes away and means something else. B: revenue is a number in the tables; documents cannot total it (0 of 18). D: the clarifier asks about unclear meaning, not spelling; "reveneu" is understood.

**7. B.** Theory part 5, deep dive 1, with 'A safe SQL tool' (part 6). Only the database sees every query, whatever the model wrote; a policy adds its condition to every read of the table. The prompt can be talked out of a rule, and code that filters after the query has already read the rows.
*Why not the others:* A: a prompt is a request, not a lock. C: filtering after reading means the rows were read and could leak through a total or an explanation; and a cached result could go to the wrong person. D: the same as A, repeated per region.

**8. B.** Theory part 5, deep dive 2, with 'The schema as context'. A definition in the prompt fixed revenue in 11 of 11 questions, but it still depends on the model reading it; a defined metric makes the meaning code, the same in every answer. The cost is coverage: only defined metrics, so free SQL stays, marked as a new query.
*Why not the others:* A: free SQL answers many questions right (11 of 44 hard ones, 15 of 20 simpler ones); it is the fallback, not banned. C: the semantic layer writes SQL that the same database runs. D: its SQL runs with the person's rights like any other.

**9. D.** Theory part 5, deep dive 3. A question back cannot make forbidden data allowed: the person's role may not see personal columns, so the assistant says it cannot show personal data to this role, and who can help. The other three are questions back: A reaches into the thin days after 19 August 2018 (the assistant offers the last full week or the week with its warning); B is a ranking without a measure; C names nothing to count.
*Why not the others:* A: 'Numbers you can trust: tables and charts' showed this exact question back, with two options computed by code. B: "by money spent or by number of orders?". C: "what would you like to know: revenue, orders, deliveries?".

**10. A.** Theory parts 2, 4 and 6, with 'Examples that fit the question' (part 9). An ablation changes one thing (the siblings) and keeps everything else; the answer gives both numbers, the paired test, and what the limit means for the product.
*Why not the others:* B: a score without the alternative and the limit is a claim, not an answer. C: nothing was tuned on the exam, and saying so would be false and damaging. D: "the best possible" is an opinion; the measured fact is that examples from other folders added nothing.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud.

#### 1. Why did you choose this approach over the alternatives?

Frame it first, then three decisions in four parts, then one sentence on what you would test next.

- **The frame.** "This is a course project of my own: an assistant that answers questions about a public e-commerce dataset by writing SQL, run on my own server with an open model, Qwen3-8B. Every decision was measured against at least one alternative on the same questions."
- **SQL, not documents.** Decision: the database computes every number. Alternative: put the report tables into the search index, which is what people ask for. Evidence: from documents, single values 5 of 5, totals and counts and averages 0 of 18, and 1 of 18 even with the whole table in the prompt, which wrote 109 + 8,334 + 503 + 38 = 8,884; SQL 23 of 23 in 41 ms. Limit: single facts written in text stay in documents, so a router sends each question to the right side.
- **The fence in the system, not in the prompt.** Decision: the model's SQL runs behind a parser check, a read-only account, a read-only transaction, a timeout and a row limit. Alternative: "only write SELECT" in the prompt. Evidence: a prompt is a request; in the demo each layer alone refused the writes, and 87 of 87 verified queries still passed. Limit: the fence stops harm, not wrong answers; that is the exam's job.
- **Examples chosen by meaning.** Decision: three solved examples whose questions are closest in meaning, as chat turns. Alternatives: none, fixed, random, by shared words, one, five: 4, 5, 4, 8, 4, 7 of 44 against 10. Limit: without examples of the same pattern it scored 3, so it helps only where a similar question was solved before.
- **Optional fourth: repair hints, not rules in the prompt.** Hints made 38 of 44 queries run instead of 31 and broke nothing; the rules in the prompt broke three questions that ran before. A change that acts only on failures cannot break successes.
- **The honest total.** Version one 1 of 44, the product 11 of 44 (11 better, 1 worse, p 0.006), a range of about 0.12 to 0.38; next I would compare a second model and build a split that keeps some patterns unseen.

#### 2. What was your actual role, and who made the decisions?

- **The honest frame, first sentence:** a course project of your own, built to learn; the company and its colleagues are made up; the data are public plus two made-up tables; the model and every measurement are real; no real user.
- **Your part, true for you.** What you ran yourself (the setup of the reader account, the exam command, the comparisons), whether your numbers matched, which code you read until you could explain it, which pages' decisions you checked. If the pages and code were prepared with AI assistants, say so: "the plan and much of the code were prepared with AI assistants; I ran every command, checked the numbers, and can explain each decision and its alternative." Only if it is true.
- **One decision you would defend as yours,** in four parts (for example, reporting 11 of 44 honestly instead of loosening the comparison rule after the double-rounding failure; or keeping "both" for questions back after the new questions showed its two misses), and one you took from the plan.
- **What you did not do:** you did not choose the model here (phase 00 did), you did not have a team, and no customer used it. Saying this plainly is ownership.

#### 3. Tell me about a hard prompt-engineering problem you solved.

- **The problem:** the model computed revenue from what customers paid (`payment_value`, delivery included), while the company means the sum of item prices. Version one did this in 8 of 11 revenue questions, and added the freight in the other 3.
- **The obvious fix that failed:** the column description said `payment_value` is "NOT the shop's revenue". With descriptions, the model still summed it in 9 of 11.
- **Why it failed, as far as the runs show:** a description is a fact about one column, read when the model looks at that column; the question says "revenue", a word, and nothing tied the word to a column.
- **What worked:** a business definition, written as a rule for the word, at the end of the prompt, next to the question: "Revenue is the sum of order_items.price ... never order_payments.payment_value". With definitions, 11 of 11 revenue queries used the item prices, in every variant that had them.
- **What it taught:** write a company's words as definitions; check below the score whether a change fixed what it was written for (the score moved only from 1 to 4, not proven, while the meaning check moved 0 to 11); and a defined metric in code is the next step.
- **A second story, if asked:** the repair loop repeated the same error (22 of 39); rules in the prompt broke three questions; hints at repair time made 38 of 44 run and broke nothing.

#### 4. Why this model, and which ablations did you run?

- **Why Qwen3-8B:** chosen at the start of the course with a checklist ('Thinking models and choosing a model'): open weights under Apache 2.0, 16.4 GB of weight files that run in fp16 on one V100 of my server, so the data and the schema never leave it; thinking switched off for speed. **No other model was compared in this phase**, and I say so.
- **The ablations,** each one change on the same 44 questions, one run at temperature 0, read with the sign test:
  - the schema description: names 1, plus descriptions 3, plus sample rows 1, definitions alone 4, all but samples 4 (kept); samples cost 2,905 tokens for nothing;
  - examples: four strategies and three sizes (10 of 44 for three by meaning, p 0.070 against none);
  - examples without siblings: 3 of 44 (p 0.016), the most informative ablation: it says what the score measures;
  - the reply format (fence against JSON, 1 against 1 of 44), column types, the dialect line;
  - repair: rules in the prompt, hints, five tries, thinking mode (0 of 9, about 24 times slower).
- **What I would run next:** Qwen3-1.7B and a larger model on the same exam with the same caches, to price the model against the context; and a split that keeps some patterns out of the examples.

#### 5. Design an assistant that answers analytics questions about all of a company's data.

- **Requirements first:** who asks and who may see which rows and columns; how many databases and tables, and whether they are described; which words have one definition; how many questions and how fast; what a wrong number costs; whether data may leave our servers.
- **The estimate:** with the measured rates, one card writing one answer at a time handles about 199 hard questions an hour (18.1 s each) or 1,295 simple ones (2.78 s); about 4,100 prompt tokens per call and 1.7 calls per question; about 530 tokens per described table, so above a few dozen tables schema linking is required.
- **The picture:** route; clarify; refuse what the person may not see; three paths, safest first: a verified query with parameters, a defined metric, free SQL with schema linking, the dictionary and three examples by meaning; run as the person behind the safe tool's layers plus row-level security and column grants; repair with hints; answer with provenance, code arithmetic and checks; log; cache by exact key.
- **Deep dives:** rights in the database, never in the prompt; the semantic layer for defined words, free SQL as a marked fallback; answer, ask back, refuse; analysts review new queries, which grow the pool of examples; cache keys with rights and data version, no caching by meaning for numbers.
- **Measure:** an exam per team from its verified questions, scored by result with written rules, a gate on every change, the score with its range and what it measures; traces, feedback and alarms after launch.
- **Trade-offs:** coverage against consistency (free SQL against metrics); setup against safety (a role per person); tokens against right answers (examples help only where siblings exist).

#### 6. What would you do differently, and what breaks first at ten times the users and tables?

- **Differently:** split the exam so that some patterns have no sibling in the examples, to measure new kinds of question; more questions from more people, closer to real requests (44 questions show only one-sided gains of about six); a test suite of several databases against coincidences; a second model; a semantic layer and rights per person before more users.
- **At ten times:** the context window first (hundreds of tables need schema linking); the cards (one answer at a time is about 199 hard questions an hour; a serving engine that batches); the shared reader account (rights per person); the cache (keys with rights and data version); and the people who review new queries, who become the real limit on quality: the pool of verified examples must grow with the users.

<!-- nav:start -->
**Previous:** [114 · Drill: did you mean? Edit distance](114-drill-did-you-mean-edit-distance.md) · **Next:** [116 · Python that other people can read](../phase-11-ship-the-first-model/116-python-that-other-people-can-read.md) · [Phase 10: Ask the data](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Orbit has a console, with three tabs to click.* (The Orbit console, in 6 iterations)
<!-- nav:end -->
