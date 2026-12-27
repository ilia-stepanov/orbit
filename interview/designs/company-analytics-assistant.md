# Design: an analytics assistant for a whole company

Started in iteration 115, *Review: text-to-SQL*, from [the template](template.md). This is the answer to "Design an assistant that answers analytics questions about all of our data", asked in AI engineering design rounds in many forms ("design a text-to-SQL system for the company", "let every employee ask the data warehouse in English", "design a data agent for analysts"). **Text-to-SQL** means: a language model turns a question in plain English into a SQL query (a question to a database), a safe tool runs it, and the database computes the answer.

The situation, from Kenji's ticket: Orbit's SQL assistant works on one database, the shop's. Now every team wants it on its own data (rides, ads, payments, support tickets), with many people asking, each allowed to see different things.

How to read this file:

- The parts in plain text are **facts from phase 10**, each with the page it comes from. They were measured on our server with Qwen3-8B (the language model) on one Tesla V100 graphics card, at temperature 0, on one database: the shop of Olist (a Brazilian marketplace), 9 tables plus two made-up ones. They are evidence for the *method*, not numbers about a whole company.
- The parts in *italics* are **yours to decide**: the company's size, its teams, its rules, its budget. The course does not know them. Write your choice and mark it *assumed*; in an interview, say it out loud as an assumption.
- The seven steps of the template fit this assistant with words changed: the **data** are the databases, their meaning and the exam; the **features** are the context the model reads (the data dictionary, the metric definitions, the solved examples); the **model** is the chain of steps from the question to the checked answer; **serving** includes permissions, caching and cost; **monitoring** includes people who review new queries.
- At the end, **a model answer**: one way to fill this page, with every assumption marked. Read it only after you wrote yours.

## 0. The goal in one sentence

- **The business goal, in the words of the person who asked:** *write it in one line, for example "people get the number themselves, in a minute, instead of waiting a day for the data team", and what the company fears, for example "a wrong number in a board meeting" or "a salesperson who sees another region's customers".*
- **The decision or action that changes:** a person acts on a number (a budget, a call to a seller, a report), so the number must be right, traceable, and allowed for that person.
- **The task:** for each question, decide whether data can answer it; if the question is unclear, ask back; if the person may not see the data, refuse and say why; otherwise compute the answer in the database with the person's own rights, and return the table, the query, the row count, where the numbers come from and a short explanation whose numbers code has checked.
- **Is a language model needed? The simpler ways, measured on the shop:**
  - Documents cannot answer numbers: two report tables put into the handbook's search got lookups 5 of 5 and totals, counts, maximums and averages 0 of 18; the whole table in the prompt still 1 of 18, with sums like 109 + 8,334 + 503 + 38 = 8,884 (it is 8,984); SQL 23 of 23 in a median of 41 ms ('Documents or database?').
  - Most questions of a data team repeat a pattern with a new filter (Maya's ticket of 'Text-to-SQL, version one'). A library of verified, named queries with parameters, or a semantic layer (metrics defined once, part 4 below), answers those without a model writing SQL at all. *What share of your questions are repeats? Count a month of requests to the data team.*

## 1. Requirements

*Each answer changes the design. Write yours, marked assumed.*

- **Who asks, and who may see what?** *How many people? Which teams? Which rows (a region, a team's own customers) and which columns (payments, personal data) may each role see? Where do the rights live today (the warehouse, a directory of employees)?* One shared read-only account reads every row it may read, for whoever asks, so it cannot know who is asking; rights per person need a view per group or PostgreSQL's row-level security ('A safe SQL tool', part 6).
- **Which databases, how big, how described?** *How many databases and tables? Is there a data catalog or a data dictionary? Who owns each table?* The shop's description costs about 530 tokens per table, so a context window of 40,960 tokens holds about 77 tables before anything else; above that, the tables must be chosen per question (**schema linking**) ('The schema as context', part 7).
- **Which questions, and which words?** *Collect real questions. Which business words (revenue, active customer, churn, late) have one agreed definition, and where is it written?* Without definitions the model summed what customers paid (`payment_value`) where the shop means item prices in 8 of 11 revenue questions, and price plus freight in the other 3 ('The schema as context').
- **What does a mistake cost?** *A wrong number that looks right against "I cannot answer that" against a question back: which is worse, and for whom?* A wrong number that looks right is worse than no number: Priya nearly phoned her sellers over a "week" of nine days at the thin edge of the data ('Numbers you can trust: tables and charts').
- **How fast, how many?** *Questions per day, the busiest hour, the wait people accept (seconds for a chat, minutes for a report).*
- **Limits:** *may data or schemas leave the company's servers (a model you run yourself, like Qwen3-8B, or a model service)? Which data must never be in a prompt or a log? A budget per month? Must every answer be kept for an audit?*

## The estimate (back of the envelope)

*Put your numbers from step 1 into the formulas. The rates in them were measured in this phase; they come from one card that writes one answer at a time.*

| Formula | Measured rate | Your numbers | Result |
|---|---|---|---|
| questions per hour on one card = 3,600 s ÷ model seconds per question | 2.78 s for simple questions ('Text-to-SQL, version one', 20 own questions); 18.1 s for the exam's hard questions with the product ('Where the SQL goes wrong') | *3,600 ÷ ___* | *___ per hour* |
| cards for the busiest hour = questions in that hour ÷ questions per hour on one card | as above; a serving engine that writes many answers at once raises the rate ('Many users at once: batching') | *___ ÷ ___* | *___ cards* |
| prompt tokens per month = questions × model calls per question × prompt tokens per call | the product: 74 calls for 44 questions (1.7 per question), 4,102 prompt tokens per call ('Where the SQL goes wrong') | *___ × 1.7 × 4,102* | *___ tokens* |
| cost of prompts = prompt tokens per month × price per token | the formula of 'The schema as context'; on our own cards the cost is the cards' time | *___ × ___* | *___ per month* |
| tables that fit = (window − other prompt) ÷ tokens per table | 40,960 tokens; about 530 tokens per described table ('The schema as context') | *(40,960 − ___) ÷ 530* | *___ tables* |

- **Reading time grows with the prompt:** 519 tokens were read in 0.14 s, 6,011 tokens in 1.78 s, paid again at every question and every repair ('The schema as context', part 7). *How big will your prompt be after schema linking?*
- **The database's time is small next to the model's:** 0.019 s per query in the median against 2.78 s for the whole question ('Text-to-SQL, version one'); but the slowest verified query of the library took 9.55 s, which is why the timeout is 30 s ('A safe SQL tool'). *Where will heavy queries run: a replica (a copy of the database that only answers reads), a warehouse?*

## 2. Metrics

- **Business metric:** *what Kenji or Maya would watch: requests to the data team per week, time from a question to a number, decisions made on a wrong number. Today's value: ___ (assumed).*
- **Offline metric (the exam):** execution accuracy on a golden set of real questions with verified queries, by written comparison rules (row order only when asked, column names ignored, numbers rounded to the decimals both show, NULL equals NULL, strict and lenient), never exact match, which called every one of version one's queries wrong, the right one included ('An exam made of your own queries'). Report it with its range and compare versions question by question with a sign test.
- **Below the score:** the share of queries that run (31 to 38 of 44 with repair hints), meaning checks (revenue with the right column: 0 of 11 to 11 of 11; invented column values: 13 to none), the kinds of failure ('The schema as context', 'Where the SQL goes wrong').
- **Trust metrics:** questions back on unclear questions and false alarms on clear ones (22 of 22 caught with 1 false alarm in 26 on our set; 6 of 8 and 1 of 8 on new questions), explanations with a number code did not compute (4 of 43, all removed), stops by the sanity checks ('Numbers you can trust: tables and charts').
- **Guardrails, the target is zero:** a row or a column shown to someone who may not see it; a write to any table; a query that harms the database for others. *Add yours.*
- **Online metrics, after launch:** *thumbs down, a question asked again in other words, answers sent to a person for review, the share answered from defined metrics against free SQL.*

## 3. Data: the databases, their meaning, and the exam

- **The schema, read from the database itself** (`information_schema`), so it never names a column that does not exist ('Text-to-SQL, version one').
- **A data dictionary per database,** written by its owners: what one row of each table is (its grain), what each column means, the values of short lists, the business definitions, and a check that compares it with the data, because a dictionary that lies is worse than none ('The schema as context'). *Who writes it for each team, and who reviews a change?*
- **No personal data in prompts:** sample rows cost the most (2,905 tokens), helped nothing on our exam, and are the easiest way to leak a customer into a log; personal columns are marked and hidden ('The schema as context'). *Which columns are personal in your company?*
- **The exam, per team:** each team's verified questions, split once with a seed into an exam half and an examples half, with a hash of every entry so the exam never changes silently, and notes for helper columns and questions with two honest readings ('An exam made of your own queries'). *How many questions per team, from whom, verified by whom?*
- **Know the exam's holes:** a wrong query can match by coincidence (`HAVING count(*) = 1` for "the three states with the fewest sellers"), which a test suite of several databases would catch; a number rounded twice failed a right answer ('An exam made of your own queries', 'Where the SQL goes wrong').

## 4. Features: what the model reads

- **The rules:** the dialect with a few of its words, the company's "today", the answer format ('Text-to-SQL, version one'). A fixed "today" mattered for data that end in 2018; *in a live company "today" is the real date, but the time zone and the start of the week still need a rule.*
- **The context of the shop, measured layer by layer:** names 1 of 44; plus descriptions 3; plus the business definitions alone 4; all but the sample rows 4, at half the tokens of everything (3,506 against 6,412 prompt tokens per call); all five layers 3, with fewer queries that ran ('The schema as context').
- **Solved examples chosen by meaning:** three examples whose questions are closest in meaning, as earlier chat turns, the closest last: 10 of 44 against 4 without; one example 4, five 7 ('Examples that fit the question').
- **Schema linking, which the shop did not need:** *with hundreds of tables, choose the tables first (by the question's words and meaning, by the team that asks, by the tables the closest solved examples use), then describe only those. How will you measure that the right tables were chosen?*
- **Defined metrics instead of free SQL** where they exist: *a semantic layer (metrics such as revenue defined once in code, with their dimensions and filters, compiled to SQL), so the model only picks a metric, a grouping and a filter. Which metrics exist today? Who owns them? ('Define a number once: the semantic layer' builds one for Orbit.)*

## 5. The steps from the question to the answer

- **Route:** documents, database, both or neither; a model with structured output chose right for 42 of 48 questions, a keyword rule for 32 ('Documents or database?').
- **Clarify:** rules (the calendar, a ranking without a measure, words the data do not have) and the model together, asking back before any query runs ('Numbers you can trust: tables and charts').
- **Refuse:** *a question about data the person may not see, a request to change data, a question no data can answer. Say why, and who to ask.*
- **Choose the path, cheapest and safest first:** *a verified query with parameters, then a defined metric, then free SQL written by the model with the context of step 4.*
- **Run safely:** a parser check (one statement, a query, nothing that writes anywhere in the tree, tables on an allow-list, no dangerous function), a read-only account, a read-only transaction, a 30 s timeout, a row limit ('A safe SQL tool'). *For a company: the account of the person, or a role with their rights, not one shared reader.*
- **Repair:** on an error, the error goes back to the model with a hint written by code; on our exam the queries that ran went from 31 to 38 of 44, nothing broke, and a refused query with a second mistake behind it still fails ('Where the SQL goes wrong'). A "did you mean `orders`?" helps where PostgreSQL gives no hint, for tables ('Drill: did you mean? Edit distance').
- **Answer with provenance:** the table, the query, the row count, the period, the filters and the definitions used; code computes totals, shares and changes; a number check removes sentences with numbers code did not compute; sanity checks stop an answer for the wrong period ('Numbers you can trust: tables and charts').

## 6. Serving: permissions, caching, cost

- **Permissions inside the database:** *row-level security policies and column grants per role, or views per group; the query runs with the person's identity; the assistant's check and logs come on top, never instead. ('Who may see what' builds this for Orbit.)*
- **Caching:** a reply cache keyed by the model and the whole request, and a result cache keyed by the database, the exact SQL and the limits, made a repeated exam take about a second instead of 17 minutes ('An exam made of your own queries'). *For many users the key must also hold the person's rights and the data's version, or a cached answer shows one person another's rows, or yesterday's numbers. Caching by meaning is risky for numbers: "revenue last week" and "revenue last month" are close in meaning and different in answer ('Caching: exact, then by meaning').*
- **Heavy queries:** *a replica or the warehouse, a limit on connections per role, a queue for long reports.*
- *How many cards, which model size, and what happens when a card is busy?*

## 7. Monitoring, and people in the loop

- **A trace of every answer:** the question, the route, the context, every try with its query and error, the result's size, the checks that fired, the time and the cost.
- **Human review of new queries:** *a free SQL answer to a new kind of question is marked "new"; a data analyst reviews a sample (and every answer that a decision will use); a reviewed query becomes a verified example, and a common one a defined metric. A checked answer today is tomorrow's sibling: every pass of three examples by meaning had a solved question of the same pattern as its closest example, and without such siblings the score fell to 3 of 44 ('Examples that fit the question').*
- **The exam after every change** of model, prompt, dictionary or examples, with the version of each in the report, and a gate that refuses a change that breaks questions ('An exam made of your own queries', 'The eval harness and the gate').
- **Alarms:** *a row shown to the wrong role (at once), the share of stops or of "no answer" jumping, a dictionary that no longer matches its database.*

## Risks and trade-offs

- **A plausible query with the wrong meaning:** no automatic check caught 2 of 23 wrong answers on our set (items counted by their position number, a week that started on the wrong day) ('Numbers you can trust: tables and charts'). *What would you add: review, defined metrics, a second query that checks the first?*
- **Prompt injection that only reads:** a trick can make the model read allowed data it should not summarize for this user ('A safe SQL tool', part 10). *What stops it in your design?*
- **The score measures repeats, not new kinds of question** (the sibling finding above).
- *Pick two trade-offs and write each as decision, alternative, evidence, limit (the four-part answer of theory part 4 of 'Review: text-to-SQL'):* free SQL against a semantic layer; one shared reader against a role per person; the model writing every answer against verified queries with parameters; a cache by meaning against an exact cache.
  1. *...*
  2. *...*

## Questions they may ask

- "Why not give the model the whole warehouse schema?" *...*
- "How do you stop a salesperson from seeing another region's customers?" *...*
- "How do you know it is right before launch, and after?" *...*
- "What happens when the model is wrong?" *...*
- "What does it cost per question, and what breaks first at ten times the users?" *...*

## A model answer

*One way to fill this page, for the made-up Orbit; every number marked "assumed" is an assumption, every other number comes from phase 10. Read it after you wrote your own.*

- **Goal:** people get a trusted number in about a minute instead of a day; nobody sees data they may not see; a wrong number is caught, flagged or traceable.
- **Requirements (assumed):** 2,000 employees, 300 who ask, 10 questions a day each: 3,000 a day, 600 in the busiest hour; 6 databases with 400 tables; rights by region and by team; payments visible to finance only; nothing leaves our servers.
- **Estimate:** at 18.1 s per hard question one card answers about 199 an hour, at 2.78 s per simple question about 1,295; for 600 an hour, if half are hard, one card writing one answer at a time needs about 300 × 18.1 + 300 × 2.78 = 6,264 s of model time per hour, almost two cards' full hour: plan a serving engine that writes several answers at once, and a cache. Prompts: 3,000 × 1.7 × 4,102 ≈ 21 million tokens a day. 400 tables at about 530 tokens each are about 212,000 tokens: schema linking is required.
- **Paths, in order:** a verified query with parameters (the library), then a defined metric of the semantic layer, then free SQL with the product's recipe: the data dictionary without sample rows, three examples by meaning from the asking team's pool, repair hints.
- **Safety and rights:** the safe tool's five layers, but the query runs as a role mapped to the person, with row-level security on regional tables and column grants on payments, so even a perfect injection reads only that person's rows. Personal columns never enter a prompt or a log.
- **Trust:** clarify before running (rules plus the model); refuse what the role may not see, with who to ask; provenance on every answer; code computes; the number check and the sanity checks; free SQL answers marked "new query".
- **Evaluation:** an exam per team built from its verified questions, split once, scored by result with written rules; a gate on every change; the honest number reported with its range (ours: 11 of 44, 95% range 0.12 to 0.38) and with the warning that it measures questions like ones already solved.
- **Monitoring and people:** a trace per answer; analysts review a sample of new queries and every answer marked for a decision; reviewed queries join the examples, common ones become metrics; alarms on rights, stops and a stale dictionary.
- **Caching:** exact keys that include the role and the data's version; results expire when the data load; no answer served by meaning alone.
- **Trade-offs said out loud:** a semantic layer is right and consistent but covers only defined metrics, so free SQL stays as a marked fallback; a role per person costs setup and a mapping of rights, and is the only way the database itself can refuse; three examples cost about 620 tokens per question and are worth it only where solved siblings exist.
