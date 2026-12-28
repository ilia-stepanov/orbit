# 140 · Review: the data modeling round

`DE` · `Review` · [Phase 12: Tables built for questions](README.md) · 30 minutes

**Goal:** check what stayed from the whole phase, with two quizzes that cover all twelve pages; sit a short **mock modeling round**: ten minutes, one business you have never modeled (a network of parcel lockers), your reasoning said out loud, scored against a model answer; and prepare two interview habits: a story about a task that was unclear at the start, and how to talk about salary and notice period without harming yourself. You leave with one table of everything the phase built and measured, a mock round with its score, and two new files in `interview/`.

**You will learn:** how the twelve pages are one model built in a chain, and one list of questions to ask of any data model; how to spend ten minutes on an unfamiliar business, minute by minute, and what to say out loud at each step; what **requirements gathering** is, the kinds of **ambiguity** this phase met (which grain, which version, which definition, which window), and five moves that turn a vague request into something you can build; what interviewers listen for in "tell me about a time the requirements were unclear", and how to tell it in STAR form without inventing anything; what a **salary range** and a **notice period** are, when to name a number, how to answer "what are your expectations?", and why this page gives no market salaries.

**Words you need first:**

- **Grain:** what one row of a table stands for, said in business words: "one order item" ('Grain, facts and dimensions').
- **Fact table, dimension table, measure:** a fact table has one row per event or measurement, with numbers to add up (**measures**, such as a price); a dimension table describes the who, what, where and when that you filter and group by ('Grain, facts and dimensions').
- **Star schema:** one fact table in the middle with its dimension tables around it, each joined by one key ('A star schema for the shop'). Ours lives in the PostgreSQL schema `star` (a named group of tables inside the database).
- **Surrogate key:** a number the warehouse makes up only to name a row, and controls itself ('Keys').
- **Slowly changing dimension (SCD), type 2:** a dimension that keeps every version of a row, with the moments it was valid ('History: slowly changing dimensions').
- **Fan-out:** a row that meets several partners in a join and appears once for each, so a sum over it grows ('Joins and their traps').
- **Mock round:** a practice interview, timed like a real one. Your earlier mock rounds are in `interview/mocks/`; the last one was the rapid round of 'Review: measuring models'.
- **STAR:** the shape of a behavioral answer: Situation, Task, Action, Result ('Review: the SQL round').

> **From Tomás, head of rides:** Next month I sit on the panel for our new analytics engineer, and Maya gave me the modeling round. Before I hand a candidate ten minutes on a business they have never seen, I want to watch you do it, out loud, so that I know what a good ten minutes sounds like. Two more things the panel asks every time: a story about a task that was unclear at the start (last month I asked for "a dashboard of driver happiness", and it took the team a week to find out what I meant), and the salary question, which the recruiter says most candidates answer badly.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered. This page takes about 35 minutes instead of 30: the mock round teaches something only at the pace of a real interview.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 review questions about the whole phase, then check them | 5 min |
| [Theory](#theory) | The phase in one table, the model as a chain, ten minutes on a new business, unclear requirements, the story, the salary conversation | 5 min |
| [Practice](#practice) | The mock round: ten minutes, out loud; score it; start the two habit files | 15 min |
| [Quiz after](#quiz-after) | Answer 10 harder questions about the whole phase and this page, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer "tell me about a time the requirements were unclear" out loud, then compare | 5 min |
| [Finish](#finish) | Write down your scores and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

This is the review that ends the phase, so both quizzes cover all of it. These ten questions come back to ten pages of the phase, one question per page (the two drills, 'Drill: model five businesses' and 'Drill: intervals and stacks in Python', return in the quiz after), and none of them repeats a question those pages asked. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 140` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page. Each question says in which iteration it was taught.

A few words used below: the **grain** of a table is what one row stands for; a **fact table** holds events with numbers, a **dimension table** their descriptions; the **star** is the shop's model in the PostgreSQL schema `star`, with `fact_order_items` (112,650 order items) in the middle; a **version** is one row of a type 2 history, valid from one moment to the next.

**1.** *(review: 'Grain, facts and dimensions')* What is the **atomic grain** of a business process, and why should a fact table use it when it can?

- A. The finest grain the source data has (for sales, one item of an order); fine rows can always be added up to coarse ones (items to orders, orders to days), but coarse rows can never be split back into fine ones
- B. The grain with the fewest rows (one day of sales), because a smaller table is always faster
- C. The grain of the date dimension, one row per day, because every fact has a date
- D. A grain that puts the order's payment on every item row, so that every question can be answered from one table

**Your answer:**

**2.** *(review: 'A star schema for the shop')* The star's calendar, `dim_date`, marks 8 fixed national holidays and Good Friday for 2016 to 2018, but not 20 November. Why?

- A. 20 November falls on a weekend in all three years, so it is already in `is_weekend`
- B. A law made 20 November a national holiday only in December 2023, after the data ends; a list copied from today would mark it in 2017 by mistake. (Good Friday and Carnival are not on fixed days either: they move with Easter, which the build computes for each year)
- C. The build forgot it, and a later page adds it
- D. Brazil has no holiday in November

**Your answer:**

**3.** *(review: 'Keys')* After the keys step, the fact table shrank from 31.4 MB to 19.0 MB, about 110 bytes per row, but the whole schema grew from 52.6 MB to 65.0 MB because of the key map. Is size the main reason for surrogate keys?

- A. No. The extra tables (24.8 MB) pay for themselves only after about 24,800,000 ÷ 110 ≈ 225,000 fact rows, twice the shop's items; in a real warehouse with many fact rows per customer the saving wins easily, but the bigger reason is control: source ids change, repeat and get reused (99,441 `customer_id`s for 96,096 people, 789 `review_id`s on two or three orders)
- B. Yes: surrogate keys exist only to save bytes, so the shop should go back to text keys
- C. No: surrogate keys make tables bigger everywhere, and are used only because Kimball's book says so
- D. Yes, because integer keys made every query four times faster

**Your answer:**

**4.** *(review: 'One big table or a star?')* One question looked up a single order (21 items, ten columns). Which shape answered it fastest, and why?

- A. DuckDB on the star's Parquet files, because a column store is always fastest
- B. PostgreSQL's star, because joins are cheap for one row
- C. PostgreSQL's one big table (OBT, every description copied onto each fact row): its primary key found the order's rows in 5 to 8 pages, in under 1 ms, while the star needed 8 joins (about 10 ms) and DuckDB, which has no index to find one order, scanned the `order_id` column (44 to 86 ms)
- D. All four took the same time, because the order has only 21 items

**Your answer:**

**5.** *(review: 'History: slowly changing dimensions')* Person `47c1a303...` had zip code 06634, then 06624, then 06634 again. Why does the full rebuild compare each row with the row before (`lag`), instead of grouping by address and taking the first moment of each?

- A. `lag` is faster than `GROUP BY` on every database
- B. Grouping by address would give more versions than there are orders
- C. The zip code is not part of the address in the history
- D. Grouping by address would merge the first and the third period into one version, two versions instead of three, and the history could no longer say which address was valid when; comparing with the row before keeps three versions, so the August order counts at 06624 and every order at the address it really had

**Your answer:**

**6.** *(review: 'The right version at the right time')* On a copy of `d44ccec1...`'s history, version 2 (SC) was made to start on 20 September instead of 13 September, leaving a gap. What do the two ways of writing the join return for the order of 13 September?

- A. The range condition (`valid_from <= t AND t < valid_to`) finds no version, so the fact goes to the unknown row and a check can count it; `LATERAL ... ORDER BY valid_from DESC LIMIT 1` returns version 1, SP, a version that had already ended: a wrong answer that looks right. So the module uses the range condition, and LATERAL only as a second opinion
- B. Both return version 2, because the order is closer to it
- C. Both return nothing, so the gap is harmless
- D. The range condition returns two versions, LATERAL returns none

**Your answer:**

**7.** *(review: 'Kinds of fact table')* Each row of `fact_payments` has `amount` and `installments` (how many monthly parts the payment is split into). Which is a measure?

- A. Both: every number in a fact table is a measure
- B. `installments`, because it is a whole number and can be counted
- C. Neither: payments have no measures, only keys
- D. Only `amount`: adding up amounts makes sense, adding up installments means nothing; installments describe the payment, as the weight describes a product

**Your answer:**

**8.** *(review: 'Many-to-many and hierarchies')* In the made-up category tree, `auto` sits directly in a department, with no group between them. How does the flattened table `category_levels` (one column per level) handle it?

- A. It leaves the group and the subgroup empty (NULL), so that reports show a blank row
- B. It repeats the level above (`auto`: business, business, business), Kimball's advice for a slightly ragged tree; when the depth varies a lot, a closure table or a path string fits better
- C. It moves `auto` down two levels by inventing two groups for it
- D. It drops `auto` from the table, since it does not fit three levels

**Your answer:**

**9.** *(review: 'From a business question to a schema')* Ravi's old `campaign_report` stored CTR (clicks ÷ impressions) and CPA next to clicks and impressions. What did the review measure, and what is the rule?

- A. Nothing was wrong: a stored ratio is faster to read
- B. The stored CTR was right, but used too many decimals
- C. 38 of the 203 daily rows had a CTR that disagreed with their own clicks ÷ impressions (the clicks were corrected later, the CTR was not); store the top and the bottom of every ratio, and divide in the query
- D. The ratios were stored as text, so they could not be sorted

**Your answer:**

**10.** *(review: 'Kimball, Inmon and Data Vault')* Which four words did Bill Inmon use to define a data warehouse?

- A. Fast, cheap, flat, denormalized
- B. Subject-oriented (organized by the company's subjects, such as customers), integrated (one customer is one customer, whichever system mentions her), time-variant (keeps history) and non-volatile (loaded and read, not edited)
- C. Hubs, links, satellites and references
- D. Facts, dimensions, grain and keys

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Part 1 puts the whole phase into one table. Part 2 shows the model as one chain and gives one list of questions for any model. Part 3 is how to spend ten minutes on a business you have never modeled. Parts 4 and 5 are about requirements that are unclear, and the story interviewers ask for. Part 6 is the salary conversation. Every word is explained the first time it appears.

### 1. The phase in one table

Twelve pages, one question: how do you build tables that answer questions? What each page taught, and the numbers that prove it, all measured on this server and quoted from the pages. Words in the table, each taught on its page: **additive** measures may be added up across everything, **semi-additive** ones (levels, such as stock) not across time, **non-additive** ones (averages, ratios, distinct counts) never; a **junk dimension** is one small table of the combinations of small flags that occur; a **key map** is the table that remembers which number each source id got; **OBT** is one big table, every description copied onto each fact row; a **bridge** holds the pairs of a many-to-many link; a **closure table** holds every (ancestor, descendant) pair of a tree.

| Iteration | The idea in one line | Numbers we measured |
|---|---|---|
| 'Grain, facts and dimensions' | Decide what one row means first; one table, one grain; facts are measured per event, dimensions describe; store additive parts, compute ratios at the end; a calendar table | grains: 99,441 orders, 112,650 items, 103,886 payments, 94,591 product-days; payment copied on every item: 20,308,134.71 against 15,846,280.17; average of 74 category averages 146.32 against 120.65; 7,428 monthly seller counts for 1,784 sellers; `extract(week)` of 2018-12-31 is 1 |
| 'A star schema for the shop' | One fact table of order items with customers (the person), products, sellers, dates and a junk dimension around it; built in one transaction, checked against the shop to the cent | 96,096 people (39 in more than one state); 49 of 128 possible profiles; 1,096 days; question 1 on the shop 294 to 298 ms, on the star 75 to 87 ms; foreign keys after the insert 1.2 to 1.3 s against 3.5 to 3.8 s |
| 'Keys' | An integer surrogate key per dimension, handed out by a key map that never forgets; -1 unknown, -2 not yet; the calendar keeps its YYYYMMDD keys | fact table 31.4 → 19.0 MB; text keys 22.5 MB against integer 12.6 MB; joins 20 to 25% faster; a sequence jumped to 192,193 after a rerun; 2,454 undelivered items (370,748.59) kept on -2; 0 of 132,191 keys moved for a new person |
| 'One big table or a star?' | An OBT pays off in a column store for fixed questions; a star is cheaper to change and harder to get wrong; a rollup trades freshness for speed; events: typed columns, JSON or rows of name and value | OBT 58.1 against 43.1 MB in PostgreSQL (1.35), 7.6 against 6.7 MB in Parquet (1.14); one order 0.8 ms in the OBT; a new seller attribute: 3,096 rows against 112,650; a half-done rename gave 561 products two names; rollup orders sum to 99,470 for 98,666 |
| 'History: slowly changing dimensions' | Type 1 overwrites, type 2 adds a version with half-open [valid_from, valid_to), type 3 keeps one old value; moments, not days; close with MERGE, open with INSERT | 96,355 versions for 96,096 people, 259 changes; type 1 puts 3,450.96 reais in the wrong state, 18 states; a NULL open end found 276 of 99,441 orders; 634 daily loads = one rebuild, same fingerprint |
| 'The right version at the right time' | Join each fact to the version valid at its moment, store the version key at load time; a late fact gets the version of its own moment; a late customer gets a placeholder, filled in place | `BETWEEN` counted 324 items twice (31,438.58); the day instead of the moment moved 13 items; all items 46 to 66 ms; one day with LATERAL: 2.9 ms with a B-tree, 9 s without |
| 'Kinds of fact table' | Transaction (one row per event), periodic snapshot (one row per thing per period, dense), accumulating snapshot (one row per process, updated at milestones), factless; refunds as negative rows; two currencies stored as a pair | 103,886 payments + 1,696 made-up refunds; stock summed over March 28,097 (wrong) against 899 at the end; 26 monthly loads = one load; an UPDATE would change a reported month by 4,950.61; euros at the last rate 35,312.75 too little |
| 'Many-to-many and hierarchies' | A bridge with weights that add up to 1 per fact; weighted report against impact report; a tree as parent-child, flattened levels or closure table | plain join through the bridge 14,024,857.59 for 13,591,643.70 (433,213.89 invented); closure 355 rows; "under home" 4,197,974.71 three ways; big tree: walk 7.5 to 8.0 ms, closure 2.1 to 2.2 ms |
| 'From a business question to a schema' | Goal → questions → metrics (unit, rule, window, exclusions) → processes → grain → tables; conceptual, logical, physical models; review a schema with evidence | windows of 1, 7, 28 days credited 239, 476, 492 of 960 purchases; experiment lift +43.8% right, +17.2%, +22.3%, +59.7% wrong; 11 faults; the review script found 30 on the bad schema, 0 on ours |
| 'Drill: model five businesses' | The first two minutes: questions, processes, grain, tables, the tricky point; eight patterns that come back in every business | a score out of 6 per business; proration of a mid-month plan change: +5 dollars; half-open stays are not double bookings |
| 'Kimball, Inmon and Data Vault' | Stars sharing conformed dimensions (bottom-up); one 3NF warehouse first, marts from it (top-down); hubs, links, satellites, insert-only | 5, 7 + 3, 11 tables; Q1 in 5/1, 7/2, 15/4 lines/joins; whole shop 30 to 33 ms on the star, 172 to 204 ms on the vault; a new source updated 122, 122 and 0 rows |
| 'Drill: intervals and stacks in Python' | Say closed or half-open first; merge = sort + one sweep, O(n log n); the sweep line with +1 and −1; a stack for brackets | 3 stretches of orders on the way; peak 4,571 on 4 December 2017 at 17:51:29; sweep 134 ms; brute force grew with k ≈ 1.82 |

### 2. One model, built in a chain, and one list of questions

The pages were not twelve separate tricks. Together they built one model of the shop, module by module, each run after the ones it needs:

```bash
uv run python -m orbit.star.build      # the star: facts, dimensions, calendar ('A star schema for the shop')
uv run python -m orbit.star.keys       # surrogate keys, unknown rows, the key map ('Keys')
uv run python -m orbit.star.scd        # the customer's versions ('History: slowly changing dimensions')
uv run python -m orbit.star.as_of      # each item gets the version of its moment ('The right version at the right time')
uv run python -m orbit.star.facts      # payments, stock, fulfillment, home page ('Kinds of fact table')
uv run python -m orbit.data.discounts  # made-up discount codes, before the bridges
uv run python -m orbit.star.bridges    # bridges and the category tree ('Many-to-many and hierarchies')
uv run python -m orbit.star.review star   # the schema review, any time ('From a business question to a schema')
```

(`bridges` also needs the made-up `category_tree` of 'CTEs, subqueries and views'. `DROP SCHEMA star CASCADE;` undoes all of it; the shop's own tables are never touched.)

Read the chain as the order in which a modeling interviewer pushes on a design. Each module answers one question about any data model, and those questions make a checklist you can run on a whiteboard, on a colleague's schema, or on your own:

| # | Ask of any model | What a good answer sounds like | Page |
|---|---|---|---|
| 1 | What is it for? | three questions it must answer, each a metric with unit, rule, window, exclusions | 'From a business question to a schema' |
| 2 | Which business processes? | verbs: order, pay, deliver, review; one fact table each | 'Grain, facts and dimensions' |
| 3 | What does one row mean? | "one row per order item", said before any column | 'Grain, facts and dimensions' |
| 4 | Which kind of fact table? | event, level per period, or process with milestones; what did not happen | 'Kinds of fact table' |
| 5 | Which dimensions, and how flat? | who, what, where, when; flat unless a reason; one calendar in several roles | 'A star schema for the shop' |
| 6 | Which keys? | surrogate keys you control, business keys kept, no NULL key in a fact | 'Keys' |
| 7 | What changes, and is the past kept? | type 1, 2 or 3 per column; the price at the moment copied into the fact | 'History: slowly changing dimensions' |
| 8 | Which version does a fact see? | the one valid at its moment, half-open; late facts and late dimensions | 'The right version at the right time' |
| 9 | Any many-to-many or tree? | a bridge with weights; impact reports marked; closure or flattened levels | 'Many-to-many and hierarchies' |
| 10 | Star, OBT or something else? | conditions, not taste: column store, fixed questions, how often things change | 'One big table or a star?', 'Kimball, Inmon and Data Vault' |
| 11 | How do you know it is right? | reconciliation with the source to the cent, data tests, a written tolerance | 'A star schema for the shop', 'From a business question to a schema' |

The phase also found that most wrong numbers come from three mistakes only. **Rows repeated by a join** (fan-out): the payment copied onto every item (20.3 million instead of 15.8), two fact tables joined on `order_id`, a bridge without weights (433,213.89 reais invented); the total grows. **The wrong version**: today's address for last year's order (3,450.96 reais in the wrong states); the total stays right, the split is wrong. **A level or a ratio added up**: stock summed over days (28,097 units that never existed), an average of averages (146.32 instead of 120.65). When a number looks wrong, ask which of the three it is.

### 3. Ten minutes on a business you have never modeled

'Drill: model five businesses' trained the first two minutes on businesses you know. A real round often goes further, and the business may be one you have never thought about: a library, a gym chain, a network of parcel lockers. Ten minutes is enough for a complete small design if you spend them in this order:

| Minutes | What you do | What you say out loud |
|---|---|---|
| 0:00 to 0:30 | **Clarify**: two to four questions that change the model, then assumptions | "Who reads it, for which three numbers? What counts as one parcel? What changes over time? How many a day?" |
| 0:30 to 2:00 | **The two-minute script**: processes as verbs, the grain of each fact table, the main tables, the tricky point | "One row per parcel, updated at each step; one row per locker, size and day; ..." |
| 2:00 to 4:00 | **Draw** five to eight boxes with the cardinality on every link, and read one link out loud | "Each compartment belongs to exactly one locker; a locker has one or more compartments." |
| 4:00 to 6:00 | **Keys and history**: business key against surrogate key, the unknown row, what changes and how it is kept | "The tracking number is the business key; the locker gets a type 2 history, because it can move." |
| 6:00 to 8:00 | **Test the model** with the three questions of minute 0: which fact, which dimensions, which filter | "In-time share: count the picked-up-in-time parcels, divide by all whose deadline has passed." |
| 8:00 to 10:00 | **The twist**: the interviewer changes one rule; say what changes in the model and what does not | "A new deadline for some senders: I copy each parcel's deadline into its row." |

**Think out loud, all the time.** The interviewer scores your reasoning, not only the drawing. Silence for thirty seconds scores nothing; "I am deciding between one row per parcel and one row per event; one row per parcel answers the in-time share in one `GROUP BY`, so I take that, and keep the events in a second table" scores a lot. Three habits make it easy:

- **Say the decision and its reason in one breath**: "I copy the price into the row, because the price changes and the old parcels must keep theirs."
- **Say an assumption as a sentence with three parts**: what you assume, why, and what changes if you are wrong ('Drill: model five businesses').
- **Name what you leave out**: "I leave the app's live screen out of scope; it reads the app's own tables." A named cut is a decision; an unnamed one looks like a gap.

**The eight patterns, in one line each** (from 'Drill: model five businesses'), because the tricky point of a new business is almost always one of them: (a) an event is a row, a state is a stretch of time or a daily snapshot; (b) a price or rule at the moment is copied into the fact; (c) things valid for a while are half-open intervals [from, to); (d) a link between rows of one table (directed or symmetric); (e) one person, several roles: one person table, a table per role; (f) one thing split across several parties: a header and parts, amounts allocated; (g) what did not happen leaves no row, so a share whose bottom counts it needs rows for it (one row per attempt, or a dense snapshot); (h) one dimension in two roles (pickup and drop-off zone).

**Scoring.** The mock file of this page scores ten points of 0 to 2 each: the six of the two-minute drill, plus keys, history, testing with questions, and talking through the twist. Out of 20: **16 or more**, ready for this part of the round; **11 to 15**, redo the weak parts after one day, then the whole round after three days with a spare business; **10 or less**, reread 'Drill: model five businesses' and part 2 above, and redo the round in three days.

### 4. Unclear requirements: what they are, and five moves

**Requirements** are what the people who asked for a piece of work need from it. **Requirements gathering** (also called requirements elicitation) is finding them out: asking, listening, writing them down, and checking that you understood. **Ambiguity** means that a request can be read in more than one way, and the readings give different results. Tomás's "a dashboard of driver happiness" is ambiguous: happiness measured by surveys, by how long drivers stay, by how many hours they drive, by complaints? Each reading needs other data and other tables.

This phase met ambiguity at every step, always with a number:

| The request | The two readings | What the difference was |
|---|---|---|
| "Last year's sales" (Noor) | what the orders paid, or the items with the payment copied on each | 15,846,280.17 against 20,308,134.71 ('Grain, facts and dimensions') |
| "Revenue per customer state" (Priya, Noor) | the state at the time of the order, or where the person lives today | 3,450.96 reais in another state, 18 states differ ('The right version at the right time') |
| "Revenue per discount code" (marketing) | money the code stands for, or the money of the orders that touched it | 13,591,643.70 against 14,024,857.59 ('Many-to-many and hierarchies') |
| "Purchases thanks to ads" (Ravi) | credit within 1 day, 7 days or 28 days of a click | 239, 476 or 492 of 960 purchases ('From a business question to a schema') |
| "Measure engagement" (product team) | any of a dozen numbers | weekly engaged users, defined by unit, rule, window and exclusions ('From a business question to a schema') |

None of these readings was wrong. Each answered a different question, and the work went wrong only when nobody said which question was asked. That is the heart of the matter: **an unclear request is not a problem to hide; it is the first piece of work.**

Five moves turn a vague request into something you can build:

1. **Ask what decision it serves, and for whom.** "When you look at this dashboard, what will you do differently?" Tomás wants to know which drivers are about to leave, so that he can call them: that already rules out half the readings. A metric that changes no decision is decoration ('From a business question to a schema').
2. **Restate it in your own words, with an example.** "So for each driver, each week, you want to see whether they drove less than their usual hours, and the share of drivers who did, per zone?" A restated request with one example row is easier to correct than a question in the air.
3. **Offer two or three concrete readings, each defined**, and let the person choose, instead of asking "what do you mean?". For each: the unit counted, the rule, the time window, what is left out. People who cannot describe what they want can almost always pick from a list.
4. **Write the decision down, and the open questions with it.** A short note: what we will build, what we will not build yet, the definitions, who agreed and when. It ends the "but I meant ..." conversations a month later. When a choice is cheap to keep open, keep both: the star stores both customer keys, so "then" and "now" are both one join (type 7, 'The right version at the right time').
5. **Show something small early.** A rough first version with real numbers, after a day or two, not a finished dashboard after a month. People recognize what they want when they see it far better than they describe it beforehand.

Two warnings. **Asking is not stalling**: three good questions and a proposal beat a long list of questions sent by email and a week of waiting. And **an assumption is not a secret**: if nobody can answer, choose, say what you chose, and make it easy to change.

### 5. "Tell me about a time when the requirements were unclear"

The question comes in several forms: "tell me about a time the requirements were unclear" (30 data engineering interviews in 100, by the bank's estimate), "how did you handle an ambiguous problem?" (50 AI engineering interviews in 100), "how did you narrow down a vague task?" (about 25 machine learning interviews in 100). It is one story, told with a slightly different stress. The template is [`interview/stories/unclear-requirements.md`](../../interview/stories/unclear-requirements.md).

What the interviewer listens for, in four moves:

1. **You noticed the ambiguity and named it**, early, instead of building the first reading that came to mind and finding out at the end.
2. **You made it concrete**: whom you asked, which questions, which readings you offered, what example you showed. This is where the moves of part 4 go.
3. **You decided, and wrote it down with the person who owned the need**: what was in, what was out, which definition, and why. If the answer was "keep both", say why that was cheap.
4. **You checked early and adjusted**: the first small version, what the person said, what changed.

Then the **result with a number** (the time saved, the report used, the mistake avoided) and **what you learned** in one sentence. For the AI and ML forms, stress move 2 as narrowing: from a vague goal ("make support better") to a measurable target ("the share of tickets answered right on the first reply, measured on 200 labeled tickets"), then to a first version, which is the path of 'From a business question to a schema'.

**What weakens the story:** blaming the person who asked ("they did not know what they wanted"); a hero story with no other people in it; "we" everywhere, so that nobody knows what you did; a story with no result; and anything that did not happen.

**The honest frame.** Use a real situation from a job, a study or a project. If you have none that fits yet, the course project can show the method: the template has an example built on this phase ("revenue per customer state" had two meanings, and the model keeps both). Say "in a project of my own", say that the colleagues in it are made up, and use it to show how you think, never as a job. The phase 'Stories and leadership' comes back to this story in 'From fog to plan'.

### 6. Talking about salary and notice period

"What are your salary expectations?" is asked in about 80 AI engineering interviews in 100, and salary with notice period in about 50 data engineering interviews in 100, by the banks' estimates; it usually comes in the first call with a recruiter (the company's person who finds and screens candidates). It is not a test of knowledge, but a bad answer can cost more money than any technical round. The short guide is [`interview/salary-conversation.md`](../../interview/salary-conversation.md); 'The recruiter call' in the phase 'Stories and leadership' practices the whole first call.

**The words:**

- **Salary range:** two numbers, a bottom and a top, for the pay of a role. A company has a budgeted range for each level; you can name your own range.
- **Base salary** is the fixed pay; **total compensation** adds the bonus, shares in the company (**equity**), a one-time bonus for joining, and benefits (health insurance, pension, paid holidays). Two offers can only be compared on the same parts, the same period (per year or per month), gross (before tax) or net (after tax), and the same currency. A contractor's rate is not comparable with an employee's salary: the contractor pays their own taxes, holidays and gaps between contracts.
- **Notice period:** the time between telling your current employer that you leave and your last day there, set by your contract or by the law of the country (for example "one month" or "three months"). A new employer must wait for it.

**Four rules.**

1. **Know your three numbers before any call, and where each comes from.** The lowest you would accept (your **walk-away number**: keep it to yourself), the number you aim for, and the range you will say out loud, whose bottom is a number you would be glad to get. Base them on sources you can name: the range in the job post, pay data published by the company or required by law, sites where people report their own pay at named companies, people you know in similar roles, offers you have really had. Write the source and the date next to each number. **This page gives no salary numbers**, on purpose: pay depends on the country, the city, the level and the year, and a number without a source is a guess.
2. **Let them name a number first, when you can.** "Could you share the range budgeted for this role?" is a normal question. More and more companies print the range in the job post; in some places the law requires them to tell you (a European Union directive of 2023, number 2023/970, gives job applicants the right to know the starting pay or its range and forbids asking about their pay history; countries had to put it into their own laws by June 2026, and not all did on time). Check the rules of the country of the job.
3. **If they insist, give a researched range, for one clear thing.** Say what it covers (base or total, per year, gross, currency) and that it depends on the level and the whole offer. Do not name your current salary unless you choose to: what you earn now says nothing about what the new role is worth.
4. **Never lie, never invent an offer, never give an ultimatum.** Negotiate once, after a written offer, with reasons; take a day or two to decide; a "yes" on the phone ends the negotiation.

**Answers you can adapt** (the numbers in brackets are yours to fill from rule 1):

> "Before I name a number, could you share the range you have budgeted for this role and level?"

> "Based on what I know about the role and on [your sources], I am looking at [bottom] to [top] for base salary, per year, gross, in [currency], depending on the level and the rest of the package. How does that compare with your range?"

> "My notice period is [length], set by my contract, so the earliest I could start is [date]. I can ask my employer whether they would release me earlier, but I would plan for the full period."

The notice-period answer matters more than it looks. Promising to leave a job faster than your contract allows tells the new employer how you would leave them. A plain, honest date is a sign of reliability, and almost every company is used to waiting for it.

### Key terms

| Term | Meaning |
|---|---|
| **Mock modeling round** | A practice of the data modeling interview against the clock, here ten minutes on a business you have never modeled, said out loud and scored |
| **Thinking out loud** | Saying each decision and its reason while you design, so that the interviewer can follow and correct your reasoning |
| **Requirements** | What the people who asked for a piece of work need from it: the questions it must answer, the definitions, the limits |
| **Requirements gathering** | Finding the requirements out: asking, restating, offering concrete readings, writing down the decisions, checking with a first version; also called requirements elicitation |
| **Ambiguity** | A request that can be read in more than one way, with different results, such as "revenue per state" at the time of the order or today |
| **Salary range** | A bottom and a top for the pay of a role: the company's budgeted range, or the range you say out loud |
| **Total compensation** | Base salary plus bonus, equity, joining bonus and benefits; offers are compared on the same parts, period, tax basis and currency |
| **Walk-away number** | The lowest offer you would accept; you know it before the call and keep it to yourself |
| **Notice period** | The time between telling your current employer you are leaving and your last day there, set by contract or law |

### Common mistakes

- In the mock round: listing the columns of a users table first, and reaching the grain after five minutes.
- Thinking in silence, then presenting a finished drawing: the interviewer cannot score what they did not hear.
- Testing the model with no question: a design that was never asked "how do you compute X?" has holes nobody saw.
- Treating the twist as an attack: it is the part of the round that shows whether the model bends or breaks.
- Building the first reading of a vague request without saying that there were others (20.3 or 15.8 million?).
- Asking "what do you mean?" instead of offering two or three defined readings to choose from.
- Keeping decisions in your head: a month later nobody remembers what "active" meant.
- A requirements story that blames the person who asked, has no result, or did not happen.
- Naming a salary number before you know the level, or a single number below what you want.
- Quoting a market salary you cannot source, or an offer you do not have.
- Promising a start date that breaks your notice period.

### Read more

- The Kimball Group, [*Four-Step Dimensional Design Process*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/four-4-step-design-process/) and the whole list of [*Dimensional Modeling Techniques*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/): one short page per idea of this phase, good to reread the night before a modeling round.
- Mermaid documentation, [*Entity Relationship Diagrams*](https://mermaid.js.org/syntax/entityRelationshipDiagram.html): the crow's feet used in the model answer of the mock.
- Wikipedia, [*Requirements elicitation*](https://en.wikipedia.org/wiki/Requirements_elicitation): the techniques of part 4 (interviews, examples, prototypes) and why people cannot always say what they need.
- Wikipedia, [*Situation, task, action, result*](https://en.wikipedia.org/wiki/Situation,_task,_action,_result): the STAR shape of a behavioral answer.
- Patrick McKenzie, [*Salary Negotiation: Make More Money, Be More Valued*](https://www.kalzumeus.com/2012/01/23/salary-negotiation/) (2012): a long, well-known essay on why the first number matters and how to negotiate politely; written for the United States, so read its numbers as that market's.
- The paper of this phase: Ralph Kimball and Margy Ross, *The Data Warehouse Toolkit* (third edition, Wiley, 2013), chapters 1 and 3. Reread chapter 3 now: its four steps are minutes 0:30 to 2:00 of the mock round.

## Practice

In a Review, what you write goes into the `interview/` folder (the place for everything you prepare for the interview itself). Three files are ready for you, with headings and short prompts in *italics* where you write. They are Markdown files: plain text with a few marks, such as `#` for a heading. Nothing in this practice touches the database or a graphics card.

### 1. Set up (1 min)

1. Open the notes file [`interview/mocks/140-data-modeling-round.md`](../../interview/mocks/140-data-modeling-round.md). `interview/mocks/` holds one file of notes per **mock round** (a practice interview, timed like a real one).
2. Look at your scores in 'Drill: model five businesses' (out of 30): which of its six points did you lose most often? Usually it is the grain said as a noun ("parcels") instead of a sentence ("one row per parcel"), or the tricky point. Watch for it today.
3. Have paper and a pen (the whiteboard), a timer for 10 minutes, and, if you can, the voice recorder of your phone running.

### 2. The mock round (10 min)

Start the timer, read the task, and talk.

> **The interviewer:** "We run a network of parcel lockers: metal cabinets in supermarkets and stations, each with compartments of a few sizes. Online shops send parcels to them, a courier puts each parcel into a free compartment, and the recipient gets a code to open it. Design the data model for our reporting. You have ten minutes."

The plan for the ten minutes is the table of theory part 3. In short:

- **0:00 to 0:30:** say two to four clarifying questions out loud and write them in the notes file. Then open [The interviewer's answers](#the-interviewers-answers) at the start of *Answers: practice* and read **only** the answers to the questions you asked. For anything you did not ask, say your own assumption and mark it *assumed*.
- **0:30 to 2:00:** processes, the grain of each fact table ("one row per ..."), the main tables, the tricky point.
- **2:00 to 4:00:** draw five to eight boxes with crow's feet (a bar for one, a circle for zero, a fork for many), and read one link out loud.
- **4:00 to 6:00:** keys and history.
- **6:00 to 8:00:** test the model with the three questions the interviewer gave you: which fact, which dimensions, which filter, in two lines each.
- **8:00 to 10:00:** read the interviewer's twist (the last point of *The interviewer's answers*; open it now if you have not) and say what changes.

Talk the whole time. When you are stuck, say where and how you would decide. Do not open the model answer until the timer rings.

### 3. Score the round (2 min)

When the timer rings, stop, even mid-sentence. Open [Answers: practice](#answers-practice), read the model answer, and fill the scoring sheet of the notes file: ten points, 0, 1 or 2 each, out of 20 (theory part 3 gives the rule). Write down the three weakest moments and the page that teaches each. The model answer is one good answer, not the only one: a different grain or table scores full points if you gave a reason and it answers the three questions.

### 4. The two habits (2 min)

1. Open [`interview/stories/unclear-requirements.md`](../../interview/stories/unclear-requirements.md). Under **Your situation**, write in three lines a real moment when a task was unclear at the start: what was asked, what was unclear, what you did first. If nothing comes, read the course example and keep the prompt open for later; never fill it with something that did not happen.
2. Open [`interview/salary-conversation.md`](../../interview/salary-conversation.md). Fill in only what you know today: your notice period, from your contract, and two sources you will use to research your range. The numbers come later, each with its source and date.

### What you built

- [`interview/mocks/140-data-modeling-round.md`](../../interview/mocks/140-data-modeling-round.md): your sixth mock round, ten minutes on a parcel locker network, with your score out of 20 and the three weakest moments
- [`interview/stories/unclear-requirements.md`](../../interview/stories/unclear-requirements.md): the template of your story about unclear requirements, in STAR form, with the four moves, the forms the question takes for data, AI and machine learning roles, and the course project as a clearly marked example
- [`interview/salary-conversation.md`](../../interview/salary-conversation.md): a short guide to the salary question and the notice period, with places for your own numbers and their sources
- An answer for Tomás: a good ten minutes starts with three questions and an assumption, says the grain of every fact table as a sentence before drawing, keeps a row for what did not happen, copies the rules of the moment into the facts, tests the model with the questions it was built for, and bends when the interviewer changes a rule. His "driver happiness" request is the start of a story: the first move is to ask what he would do with the dashboard.

**For the product:** nothing new in the code. What the phase leaves is the shop's analytical model in the PostgreSQL schema `star`, built by the modules of `src/orbit/star/` in the chain of theory part 2: a star of order items with surrogate keys and unknown rows, the customer's versions and each item's version at its moment, payments with refunds and two currencies, stock per day, fulfillment per order, bridges for discount codes and payment types, the category tree three ways, and a schema review script. 'dbt: SQL as code' later moves the same SQL into a tool made for it.

## Quiz after

These questions cover the whole phase and this page's theory. Most join two or more pages, and use their numbers. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: **fan-out** is a row repeated once per partner in a join, so a sum over it grows; a **version** is one row of a type 2 history, valid in a half-open range [valid_from, valid_to) (start included, end not); a **level** is a quantity at a moment (stock, orders on the way) that must not be added up over time; a **notice period** is the time between resigning and leaving your current job.

**1.** Four wrong numbers of the phase: what the orders paid with the payment copied on every item (20,308,134.71); items and payments joined on `order_id` (also 20,308,134.71 paid); revenue per discount code through a bridge without weights (14,024,857.59); revenue per customer state through today's address (3,450.96 reais in the wrong states). Three come from one kind of mistake. Which is the odd one out, and why?

- A. The discount codes, because the codes are made up
- B. The payment copied onto items, because it happened when the table was built and not in a query
- C. The two joined fact tables, because both tables are right on their own
- D. The states: the total stays 13,591,643.70 and the money sits in the wrong states, a history mistake (today's version instead of the version valid at the order's moment); the other three repeat rows (fan-out) and make the total grow

**Your answer:**

**2.** After all the modules, a fact row of the order of 13 September 2017 carries `customer_key` 11122 and `customer_version_key` 24390. Support wants every order of that person; an analyst wants revenue per state at the time of the order; marketing wants revenue per state where customers live today. Which key serves each?

- A. The version key for all three, since it is the most precise
- B. Support: `customer_key` (the durable key, one number per person across versions); the analyst: `customer_version_key` joined to the history (state at the moment, SC); marketing: `customer_key` joined to `dim_customer`, the current row (CE). Both keys on the fact row is type 7
- C. Support: the version key; the analyst and marketing: `customer_key`
- D. None: each question needs the shop's `customers` table, because the star has lost the addresses

**Your answer:**

**3.** Sam wants one monthly report with four numbers: revenue, units in stock, refunds, and the average days from purchase to delivery. Which tables and which ways of adding up are right?

- A. Sum all four over the days of the month from `fact_order_items`, which has everything
- B. Revenue from `fact_payments` without the refunds; stock summed over the 31 days; refunds by updating the payments; delivery days as an average of monthly averages
- C. One big table for all four, because one table cannot count anything twice
- D. Revenue: a sum of `fact_order_items` (additive); stock: from `fact_stock_daily`, the level on the last day or the average over the days, never the sum (semi-additive, March 2018: 899, not 28,097); refunds: the negative adjustment rows of `fact_payments`, dated when the money went back; delivery: the average of the lag in `fact_order_fulfillment`, computed from the order rows, with open orders left NULL so they do not pull it down

**Your answer:**

**4.** Three places in the phase use the same rule: a version is valid while `valid_from <= t AND t < valid_to`; a stay [3 May, 5 May) and a stay [5 May, 7 May) do not overlap; `min_rooms` sorts `(t, -1)` before `(t, +1)`. What do they share, and what goes wrong without it?

- A. They are three different rules that only look alike
- B. Half-open intervals: the start belongs to the interval, the end does not, so the moment of a change belongs only to the new interval. Closed ends instead count the boundary twice: `BETWEEN` counted 324 items twice (31,438.58 reais), a changeover day would look like a double booking, and two back-to-back meetings would need two rooms
- C. All three need an index on the end column, or they become slow
- D. They work only on dates, never on timestamps

**Your answer:**

**5.** A startup with one analytics team, two source systems and its dashboards in a column store asks which model to build. Which answer follows the measurements of the phase?

- A. A Data Vault, because it is the most modern school
- B. One big table only, built straight from the sources, because it was faster in DuckDB
- C. A Kimball star as the model where the rules live (conformed date and customer dimensions, surrogate keys, history where it matters), plus, if a dashboard's fixed questions are slow, a wide table derived from the star and rebuilt after each load; a vault would pay off with many changing sources and strict audit, which they do not have
- D. Inmon's normalized warehouse first, since a small team should build the whole company's model before any report

**Your answer:**

**6.** In a ten-minute round on a public library, the interviewer asks for "the share of hold requests that found no free copy within a week". Which pattern does the model need?

- A. A type 3 dimension for the copies
- B. What did not happen leaves no row: the share needs a bottom (every hold request, whatever became of it), so the model keeps one row per hold request with its outcome, not only the loans that happened
- C. A bridge between members and copies, with weights
- D. Nothing new: the loans table already holds every request

**Your answer:**

**7.** Tomás asks for "a dashboard of driver happiness". What is the best first move, by this page?

- A. Start building at once with every driver table, and show him the result in a month
- B. Send him a list of fifteen questions by email and wait for all the answers before doing anything
- C. Ask what he will do differently when he looks at it; restate it with an example row; offer two or three defined readings (for example, the share of drivers whose weekly hours fell below their usual, per zone), let him choose, write the choice down, and show a rough version within days
- D. Choose the definition yourself and say nothing, since he will not notice the difference

**Your answer:**

**8.** Which version of "tell me about a time the requirements were unclear" follows this page?

- A. One sentence of situation; how you noticed the request could be read two ways; whom you asked and which readings you offered; the decision you wrote down with the person who owned the need; the first small version and what changed after it; a result with a number; what you would do sooner next time. "I" for what you did; nothing that did not happen
- B. A story about how the manager did not know what he wanted, so you built what you thought best
- C. "We had unclear requirements, we discussed them as a team, and we delivered", without details, so that no one can doubt it
- D. A detailed story about a job you never had, because a good story matters more than a true one

**Your answer:**

**9.** In the first call, before you know the level of the role, the recruiter asks: "What are your salary expectations?" Which answer follows this page?

- A. Ask for the range they have budgeted for the role and level; if they insist, give a range you researched (with sources you can name), say what it covers (base, per year, gross, currency) and that it depends on the level and the whole package, with a bottom you would be glad to get
- B. Tell them your current salary and ask for ten percent more
- C. "Any number is fine, I mostly want the job"
- D. One number far above the market, said as a condition, so that they know you are serious

**Your answer:**

**10.** Your contract says two months' notice. The company would like you to start in three weeks. Which reply follows this page?

- A. Agree to three weeks and plan to stop going to your current job
- B. Say nothing about the notice period until you have signed
- C. Ask for a higher salary in exchange for starting early
- D. Say plainly that your notice period is two months, by contract, and give the earliest start date; offer to ask your employer for an earlier release without promising it; an honest date is a sign of how you would leave them too

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

Start with question 1, the plan's question for this page. Answer it out loud, with a timer, in about two minutes, then compare with the model answer. Answer one more question out loud if time is left.

A few words that appear below:

- **Requirements:** what the people who asked for a piece of work need from it; **ambiguity:** a request that can be read in more than one way.
- **STAR:** Situation, Task, Action, Result, the shape of a behavioral answer.
- **Salary range:** a bottom and a top for the pay of a role; **notice period:** the time between resigning and leaving your current job.
- **Grain:** what one row of a table stands for; **fan-out:** rows repeated by a join, so a sum grows.

### Behavioral

**1. Tell me about a time when the requirements were unclear.**

*STAR; the four moves: noticed and named it, made it concrete (asked, restated, offered readings), decided and wrote it down with the owner, checked early; a number; what you learned. Real, "I".*

**2. You were given an ambiguous problem. How did you narrow it down?**

*The same story stressed as narrowing: from a vague goal to a decision, to a measurable target with a definition, to a first version; what you left out on purpose.*

### The recruiter call

**3. What are your salary expectations, and what is your notice period?**

*Their range first; your researched range with its basis (base, per year, gross, currency) and "depends on level and package"; no current salary unless you choose; the notice period and the earliest start date, honestly.*

### Data modeling

**4. You have ten minutes to model a business you have never seen. How do you spend them?**

*Clarify (three questions, an assumption); processes and grain as sentences; draw with cardinality; keys and history; test with the three questions; take the twist; talk throughout.*

**5. Two dashboards built on the same star show different revenue for the same month. How do you find out why?**

*Ask which question each answers; the three mistakes of the phase: fan-out (the total grows), the wrong version (the split moves), a level or ratio added up; reconcile each with the source at the finest grain where they differ.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The plan gives this iteration five questions:

| Bank | Question | Where the answer is |
|---|---|---|
| DE 133 · AI 463 · ML 477 | Tell me about a time when the requirements were unclear; how did you handle an ambiguous problem, and how did you narrow a vague task down to something you could build? | Interview questions 1 and 2 and their model answers; theory parts 4 and 5; the template [`interview/stories/unclear-requirements.md`](../../interview/stories/unclear-requirements.md) |
| DE 144 · AI 487 | What are your salary expectations, and what is your notice period? | Interview question 3 and its model answer; theory part 6; the guide [`interview/salary-conversation.md`](../../interview/salary-conversation.md) |

The mock round also makes you answer again, against the clock, the modeling questions that the other pages of the phase answered in full: the grain ('Grain, facts and dimensions'), a star for a business ('A star schema for the shop'), keys ('Keys'), history and the version at the moment ('History: slowly changing dimensions', 'The right version at the right time'), the kinds of fact table ('Kinds of fact table') and the first two minutes of the round ('Drill: model five businesses').

## Finish

1. Finish the notes file [`interview/mocks/140-data-modeling-round.md`](../../interview/mocks/140-data-modeling-round.md): the score of each point and the total out of 20, **what went well**, your **three weakest moments** with the page that teaches each, and whether a weak moment of an earlier round came back. Put a reminder in your calendar to redo the round after one day and three days, with a spare business from the notes file.

2. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 140 | [Review: the data modeling round](phase-12-data-modeling/140-review-the-data-modeling-round.md) | Review | 7/10 | 8/10 | 2027-06-14 |
```

3. Nothing about the product was measured in this iteration (every number on this page is quoted from the pages of the phase, and the sizes in the mock are the interviewer's made-up numbers), so there is no row for the [scoreboard](../../docs/scoreboard.md).

4. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

5. Save a snapshot of your work in git (the project's history) and upload it. `git add -A` also takes your three files in `interview/`:

```bash
git status
git add -A
git commit -m "Iteration 140: review of phase 12, a ten-minute modeling round, unclear requirements, salary"
git push
```

**Phase 12 is over.** You can now decide the grain of a table before its columns and say why; sort columns into facts and dimensions, and measures into additive, semi-additive and non-additive; build a star schema with a calendar, a junk dimension and a degenerate key, in one transaction checked to the cent; give it surrogate keys that never move, with rows for "unknown" and "not yet"; choose between a star, one big table and a rollup by measuring them; keep the history of a dimension in type 2 and join every fact to the version of its moment, also when facts or customers arrive late; build transaction facts, periodic and accumulating snapshots and factless tables, with refunds and two currencies; model a many-to-many link and a tree without counting twice; go from a business goal to metrics to tables, and review someone else's schema with evidence; open a modeling round on any business in two minutes and carry it through ten; compare Kimball, Inmon and Data Vault with numbers; merge intervals and check brackets in Python; tell a story about unclear requirements; and answer the salary question without harming yourself. If a quiz score was low on this page, the answers say where each idea was taught: reread that part before you move on.

**Next: Phase 13, [*Trees, forests and boosting*](../phase-13-trees-and-boosting/README.md).**

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'Grain, facts and dimensions', theory part 1. The atomic grain is the finest one the source data has; for the shop's sales it is one item of an order (112,650 rows). From fine rows you can add up to any coarser grain (orders, days, categories); from coarse rows you can never get the fine ones back, as you can count coins into a total but cannot get the coins back from the total. That is why the star's fact table is one row per order item.
*Why not the others:* B: a summary loses questions, and "one day per product" saved only 16% of the rows anyway (94,591 against 112,650). C: the date dimension has its own grain (one day); it describes facts, it does not set their grain. D: copying the order's payment onto every item mixes two grains and made the sum 20,308,134.71 instead of 15,846,280.17.

**2. B.** Taught in 'A star schema for the shop', theory part 4. The build writes Brazil's holidays from the laws in force in 2016 to 2018: eight fixed national holidays, plus Good Friday, which most cities keep. Lei 14.759 made 20 November national only in December 2023, after the data ends. Good Friday and Carnival move with Easter, so the build computes Easter Sunday for each year (`easter_sunday()`, tested on 16 April 2017 and 1 April 2018).
*Why not the others:* A: 20 November 2017 was a Monday; weekends have nothing to do with it. C: leaving it out was a decision, and the page's common mistakes warn against the opposite (copying today's list). D: 2 November and 15 November are national holidays, both in the calendar.

**3. A.** Taught in 'Keys', theory parts 2 and 3. Break-even rows = extra megabytes ÷ bytes saved per row = 24,800,000 ÷ 110 ≈ 225,000, twice the shop's 112,650 items. The shop's dimensions are almost as long as its fact table, so the saving barely shows; a real warehouse has many fact rows per customer and several fact tables on the same dimensions. The bigger reason is control: a key the warehouse hands out stays the same when the source gives a person a new id per order, puts one review id on two orders, or reuses ids.
*Why not the others:* B: size is the smaller reason; control is the bigger one. C: the fact table shrank by 40%; the growth came from the key map and from keeping both keys in the dimensions. D: the measured gain was 20 to 25% on bare joins, about 10% in a real report.

**4. C.** Taught in 'One big table or a star?', theory part 3. A lookup of one order is the work of a row store with an index: through the OBT's primary key PostgreSQL read 5 to 8 pages (8 kB blocks) in 0.8 to 0.9 ms. The star had to join 8 tables, about 10 ms. DuckDB reads columns and has no index to jump to one order, so it scanned `order_id`: 44 to 86 ms.
*Why not the others:* A: a column store is fast for questions over many rows and few columns, the opposite of this one. B: the star needed 8 joins for ten columns of one order. D: the times ranged from under 1 ms to 86 ms.

**5. D.** Taught in 'History: slowly changing dimensions', theory part 5. A version starts when an address differs from the person's **previous** row. `GROUP BY` address with `min(moment)` sees only two addresses, 06634 and 06624, and merges the first 06634 period and the third one into one version: two versions where there were three, and the stretch at 06624 is no longer cut off at the right moment. With `lag`, the person gets three versions, the August order counts at 06624, and every order counts at the address it had. This is the "gaps and islands" pattern.
*Why not the others:* A: speed is not the point; the answer would be wrong. B: grouping gives fewer versions, not more. C: the zip code is one of the three address columns (zip, city, state) that the history compares.

**6. A.** Taught in 'The right version at the right time', theory part 2. The range condition needs a version whose half-open range contains the moment; after the gap none does, so the fact would go to -1 and a check can count it. LATERAL looks only at `valid_from`: the newest version that started at or before 13 September is version 1, which had already ended. An overlap fails the other way: the range join finds two versions (the 199.00 reais count twice) while LATERAL hides it. The honest way shows a broken history; LATERAL serves as the second opinion in the module's checks.
*Why not the others:* B: neither way looks for the "closest" version. C: LATERAL does return a row, the wrong one. D: that is the overlap case reversed; with a gap the range join finds none.

**7. D.** Taught in 'Kinds of fact table', theory part 2 (and 'Grain, facts and dimensions', part 4). A measure is measured anew in each event and makes sense when added up: the amounts add up to the shop's 16,008,872.12. Installments are a number, but "the sum of installments" means nothing; they describe how the payment is split, like the weight of a product.
*Why not the others:* A: a number is not automatically a measure, the trap of 'Grain, facts and dimensions'. B: countable is not additive; you would filter or group by installments. C: `amount` is the measure of the payment process.

**8. B.** Taught in 'Many-to-many and hierarchies', theory part 9. The tree is ragged (a level is skipped in some branches) and unbalanced (leaves at different depths). A fixed-depth table must fill the missing levels by a written rule; ours repeats the level above, Kimball's advice for trees whose depth varies only a little. For trees whose depth varies a lot or is unknown, a closure table or a path string such as `all > home > kitchen` fits better.
*Why not the others:* A: NULL levels make blank groups in reports, the mistake 'A star schema for the shop' avoids with `unknown`. C: invented groups would be data nobody owns. D: dropping `auto` would lose its revenue from every report by level.

**9. C.** Taught in 'From a business question to a schema', theory part 8, fault 3. A ratio stored next to its parts drifts the day a part is corrected: 38 of the 203 daily rows disagreed with their own clicks ÷ impressions, and the TOTAL rows held an average of daily CTRs. Store the top and the bottom and divide in the query, the rule of 'Grain, facts and dimensions'.
*Why not the others:* A: reading a ratio is cheap anyway, and a wrong one is worse than a slow one. B: the problem was wrong values, not decimals. D: the ratios were numbers; the days were the column stored as text (fault 2).

**10. B.** Taught in 'Kimball, Inmon and Data Vault', theory part 4. Inmon's warehouse is subject-oriented, integrated, time-variant and non-volatile, and sits at the center of his corporate information factory: sources → a 3NF enterprise warehouse → dependent data marts.
*Why not the others:* A: flat and denormalized describe Kimball's stars or an OBT, not Inmon's definition. C: hubs, links and satellites are Data Vault's tables (with reference tables). D: those are the words of dimensional modeling in general.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** Theory part 2, with 'Grain, facts and dimensions', 'Kinds of fact table', 'Many-to-many and hierarchies' and 'The right version at the right time'. The payment copied onto items, the two facts joined on `order_id` and the bridge without weights all repeat rows: each item or payment appears once per partner, so the total grows (20.3 million against 15.8; 14,024,857.59 against 13,591,643.70). Today's address repeats nothing: all 13,591,643.70 reais are there, but 3,450.96 of them sit in the state where the person lives now instead of the state of the order, in 18 states. A total check catches the first kind and never the second; a check of each item's state against its own order catches the second.
*Why not the others:* A: made-up codes on real orders gave a real fan-out; the cause is the missing weights, not the data. B: building the copy into a table or writing the join in a query is the same mistake at two moments; every later user inherits it. C: both fact tables are right on their own, which is why drilling across (summing each by a shared dimension, then joining) gives the right numbers.

**2. B.** Theory part 4, with 'Keys', 'History: slowly changing dimensions' (type 7) and 'The right version at the right time' (part 4). The durable key `customer_key` stays the same across a person's versions, so "every order of this person" is one filter. The version key points to one row of `dim_customer_history`: the address valid at the order's moment, SC for the order of 13 September. The durable key joined to `dim_customer` gives the current row, CE. Storing both on the fact row turns both "as it was" and "as it is" into one join each.
*Why not the others:* A: the version key alone cannot give today's address without walking to the current version. C: the analyst needs the address at the time, which only the version key holds. D: the star keeps every address in the history; the shop's tables are not needed.

**3. D.** Theory part 2 (the three mistakes), with 'Grain, facts and dimensions' (part 5) and 'Kinds of fact table'. Each number lives in the table of its own grain and is added up its own way: revenue is additive; stock is a level, so a month takes the last value (899 units on 31 March 2018) or the average (906.4), never the sum (28,097); refunds are new negative rows dated when the money moved back, so a closed month never changes; the delivery time is a lag stored on each order's row, averaged over the orders, with NULL (not 0) for orders still on their way.
*Why not the others:* A: `fact_order_items` has no stock, no refunds and no delivery lags, and a level must not be summed. B: every part repeats a mistake of the phase: summing a level, updating payments (March would change by 4,950.61 after it was reported), an average of averages. C: an OBT copies descriptions; it does not make a level additive or a refund a row.

**4. B.** Theory parts 2 and 3, with 'History: slowly changing dimensions', 'The right version at the right time', 'Drill: model five businesses' and 'Drill: intervals and stacks in Python'. A half-open interval [from, to) includes its start and not its end. Two intervals then overlap only when `a.from < b.to AND b.from < a.to`, so back-to-back intervals do not overlap, and the moment of a change belongs to the new interval only. In the sweep line, sorting the end before the start at the same moment is the same rule written as a sort. With closed ends, every boundary is counted twice.
*Why not the others:* A: it is one rule in three places, the reason the drill asked "closed or half-open?" first. C: an index affects speed, not the answer; for all items PostgreSQL hash-joined in about 50 ms with or without one. D: the history uses timestamps (moments), precisely because 14 people changed address twice in one day.

**5. C.** Theory part 2, with 'One big table or a star?' and 'Kimball, Inmon and Data Vault'. The star keeps each rule in one place, needs the fewest joins (Q1: 5 lines and 1 join), and is cheap to change (a new attribute: 3,096 rows instead of 112,650). In a column store a wide table derived from it is almost free in space (1.14 times the star in Parquet) and about twice as fast for fixed dashboard questions, as long as it is rebuilt, never edited. A vault pays for itself with many sources that change and strict audit (a new source updated 0 existing rows), and costs joins in every query (15 lines, 4 joins, about 6 times slower on the whole shop).
*Why not the others:* A: fashion is not a reason; the vault's costs were measured. B: an OBT built straight from the sources repeats every rule in its build and makes every correction a rewrite (561 products got two names after a half-done rename). D: a top-down 3NF core suits a large company with many systems and a team to keep it; for one team it delays every report.

**6. B.** Theory part 3, pattern g, from 'Drill: model five businesses'. A share needs a bottom. Loans record only the holds that worked; the holds that waited in vain leave no loan. So the model needs one row per hold request, with its outcome (filled within a week, filled later, canceled, expired), as the rides needed one row per request and not per completed trip.
*Why not the others:* A: type 3 keeps one previous value of an attribute; it says nothing about requests. C: a bridge solves a many-to-many link; the problem here is missing rows. D: a loan exists only for the requests that got a copy, so the loans cannot count the others.

**7. C.** Theory part 4, the five moves. Asking what he will do with the dashboard narrows the readings at once; a restated request with an example row is easy to correct; two or three defined readings (unit, rule, window, exclusions) let him choose instead of describe; the written choice ends later arguments; a rough version within days shows whether it is what he meant.
*Why not the others:* A: a month of building on the first reading is the classic waste, the reason the phase started every model from the question. B: a long list by email stalls the work and asks him to do the thinking alone. D: a silent choice is a hidden assumption; when he notices, the work starts again.

**8. A.** Theory part 5. It follows STAR with the four moves (noticed and named it, made it concrete, decided and wrote it down with the owner, checked early), ends with a number and a lesson, says "I", and contains only what happened.
*Why not the others:* B: blaming the person who asked is the most common way to lose this question; the interviewer imagines being that person. C: "we" and no details hide what you did; the interviewer cannot score it. D: an invented story is a lie, and follow-up questions usually expose it.

**9. A.** Theory part 6, rules 1 to 3. Asking for their range first is normal, and in some places the law gives you the right to it. If they insist, a range you researched, with its basis named, shows that you know what you are worth and leaves room for the level and the package. Its bottom must be a number you would be glad to get, because the other side may well offer exactly that bottom.
*Why not the others:* B: your current salary says nothing about the new role's worth, and naming it ties the offer to it; in some places they may not even ask. C: it tells them that the bottom of their range is enough. D: an ultimatum ends conversations, and a number with no source cannot be defended.

**10. D.** Theory part 6, the notice period. The new employer must wait for your notice period, and almost every company is used to it. A plain date shows reliability; asking for an earlier release is fine, promising it is not.
*Why not the others:* A: breaking your contract can cost money and references, and shows the new employer how you would leave them. B: hiding it moves the problem to after the signature, when it is harder to solve. C: the start date and the salary are separate questions; mixing them looks like pressure.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud.

#### 1. Tell me about a time when the requirements were unclear.

A model answer cannot be your story: your situation, your numbers and your result must be real. What follows is the **shape**, with the course project as a clearly marked example of the method, the one in the template [`interview/stories/unclear-requirements.md`](../../interview/stories/unclear-requirements.md).

- **Situation (one or two sentences).** "In a project of my own, a data model of an online shop built to learn, with real public data and made-up colleagues, the first request was 'revenue per customer state'."
- **Task (one sentence, with "I").** "I was building the tables that report would come from."
- **Action: the four moves.**
  - *Noticed and named it.* "Before writing the report I checked the data: 39 people had ordered from more than one state. So 'revenue per state' could mean the state of each order, or where the customer lives now, and the two answers differed in 18 states, 3,450.96 reais in all."
  - *Made it concrete.* "Instead of asking 'what do you mean?', I showed both readings side by side with three example orders of one person: São Paulo, then Santa Catarina, then Ceará."
  - *Decided and wrote it down.* "Both readings answer real questions, finance's 'where did the money come from' and marketing's 'where do our customers live', and keeping both was cheap. So the model keeps each version of the customer with the moments it was valid, and the fact table stores two keys: the version at the order and the person. Its report prints both readings side by side, state by state, so nobody has to guess which one a number is."
  - *Checked early.* "A check in the build compares every item's state with the state written on its own order: zero differences."
- **Result.** "Both reports come from the same tables, the totals agree to the cent, and the question 'which state?' now has a written answer instead of two silent ones."
- **What I learned.** "Look at the data for the ambiguity before building; offer readings with examples; when keeping both is cheap, keep both."

Say at the start that it is your own project if you use it. With a real job story, keep the same four moves and replace every number by your own.

#### 2. You were given an ambiguous problem. How did you narrow it down?

- **The frame.** "I narrow from a decision to a definition to a first version."
- **Decision.** Who will act on the answer, and what will they do differently? That rules out most readings.
- **Definition.** Turn the goal into one measurable target with a unit, a rule, a time window and exclusions. In the course project, "measure engagement" became "weekly engaged users: users active on at least 3 different days of an ISO week, without robots and employees", with guardrails next to it ('From a business question to a schema').
- **Scope.** Say what you leave out on purpose, and why.
- **First version.** Something small with real numbers within days, then adjust.
- **Then your real story** in STAR form, stressing these steps. For AI and machine learning roles the target is often a measurement on labeled examples ("the share of answers judged right on 200 labeled questions").

#### 3. What are your salary expectations, and what is your notice period?

- **First, their range.** "Before I name a number, could you share the range budgeted for this role and level?"
- **If they insist, your range with its basis.** "Based on [sources] I am looking at [bottom] to [top] for base salary, per year, gross, in [currency], depending on the level and the rest of the package." The bottom is a number you would be glad to get; the walk-away number stays private.
- **Current salary:** only if you choose to share it; what the new role is worth does not depend on it.
- **Notice period.** "My notice period is [length], by contract, so the earliest start is [date]. I can ask for an earlier release, but I plan for the full period."
- **Later:** negotiate once, after a written offer, with reasons; take a day or two; never invent an offer.

#### 4. You have ten minutes to model a business you have never seen. How do you spend them?

- **0:00 to 0:30:** two to four questions that change the model (who reads it for which numbers, what counts as one unit, what changes over time, how much), then assumptions said out loud with their reasons.
- **0:30 to 2:00:** business processes as verbs, the grain of each fact table as "one row per ...", the main tables, the tricky point (usually one of eight patterns: an event or a state, the price at the moment, stretches of time, links inside one table, one person in two roles, one thing split across parties, what did not happen, one dimension in two roles).
- **2:00 to 4:00:** five to eight boxes with cardinality, one link read out loud.
- **4:00 to 6:00:** business keys against surrogate keys, the unknown row, which attributes change and how (type 1 or 2, or copied into the fact).
- **6:00 to 8:00:** test with the three questions of minute 0: which fact, which dimensions, which filter; ratios computed from counts; windows that are still open.
- **8:00 to 10:00:** take the interviewer's twist calmly: say what changes and what stays.
- **Throughout:** think out loud, say each decision with its reason, name what you leave out.

#### 5. Two dashboards built on the same star show different revenue for the same month. How do you find out why?

- **Same question?** First check that both answer the same question: the date (purchase, payment, delivery), the money (items, payments, net of refunds), the currency, the filters. Different questions explain most differences, and the fix is a written definition.
- **Fan-out?** If one total is too big, look for a join that repeats rows: items joined to payments (20,308,134.71 instead of 16,008,872.12), a bridge without weights (433,213.89 invented). Count rows before and after each join.
- **The wrong version?** If the totals agree and the split differs, look for history: today's address against the address at the order (3,450.96 reais in 18 states), a tree that changed.
- **A level or a ratio added up?** Stock summed over days, an average of averages, distinct counts added across months.
- **A stale copy?** A rollup or a wide table not rebuilt since the last load (the rollup said 145.00 while the star said 1,145.00).
- **Reconcile** each with the source at the finest grain where they differ (per day, then per order), with a written tolerance, as the billing check found one campaign-day and a three-hour outage.

### Answers: practice

#### The interviewer's answers

Read only the answers to the questions you asked in the first thirty seconds. Everything here is made up for this mock round.

- **Who uses it, and for which numbers?** The operations team, finance, and the sales team that signs up online shops. The three questions they need first: (1) the share of parcels picked up in time, per locker and week; (2) how full each locker is in the evening, per compartment size, to decide where to add lockers; (3) revenue per sender per month, with extension fees and refunds.
- **What counts as one parcel?** One label with one tracking number is one parcel. A shop sending three boxes to one person sends three parcels.
- **How does it work, step by step?** The sender creates the label and chooses the locker the recipient picked. A courier brings the parcel and puts it into a free compartment of the right size (small, medium or large). The recipient gets a code by text message and has 48 hours to collect it. They can buy one extension of 24 hours. After that the courier takes the parcel back to the sender (it expired). If the chosen locker has no free compartment of the right size, the courier takes the parcel to the nearest locker with space, and the recipient is told.
- **How much?** About 2,000 lockers with about 60 compartments each, and about 150,000 parcels a day.
- **What changes over time?** Compartments are added to some lockers; a locker sometimes moves to a new address; each shop's prices change once a year with its contract.
- **Money?** One country, one currency. Shops pay per parcel by size; recipients pay for extensions; a parcel lost or damaged is refunded to the shop.
- **Reports or live?** Daily reports. The live screen of the operations team reads the app's own tables and is out of scope.
- **Personal data?** Recipients' phone numbers must never appear in the reporting tables.
- **Returns?** Recipients can also drop returns into lockers, but leave that out today.
- **The twist (for minute 8):** "From 1 March, shops on the new premium plan give their recipients 72 hours instead of 48. What changes in your model?"

#### A model answer, minute by minute

**0:00 to 0:30, questions and assumptions.** "Who reads it, for which three numbers? What counts as one parcel? What happens when a locker is full? What changes over time? About how many parcels a day?" Then: "I assume one country and one currency, because you did not mention others; if not, every money column gets a currency and I add daily exchange rates."

**0:30 to 2:00, the two-minute script.**

- *Processes:* "A sender labels a parcel; a courier tries to put it into a locker; the recipient collects it, or extends, or it expires and goes back; a shop is charged. And a state: each compartment is free or holds a parcel. I start with the parcel's journey, because two of the three questions need it."
- *Grain:*
  - `fact_parcel`: **one row per parcel**, an accumulating snapshot, updated at each milestone (labeled, deposited, collected or expired).
  - `fact_deposit_attempt`: **one row per attempt to put a parcel into a locker**, with its result (deposited, no free compartment of that size, compartment broken). Without it, a full locker leaves no row.
  - `fact_locker_size_daily`: **one row per locker, compartment size and day**, a periodic snapshot: compartments available, compartments occupied at 20:00, compartment-hours used. Dense: a row also on a quiet day.
  - `fact_charge`: **one row per charge line** (parcel fee, extension fee, refund as a negative row), dated when the money is booked.
- *Tables around them:* locker (with its versions), compartment size, sender (the shop, with its plan), recipient (a key only, no phone number), courier, date.
- *The tricky point:* "A full locker is something that did not happen, so the attempts need their own rows; and how full a locker is, is a level: never added up over days."

**2:00 to 4:00, the drawing.** The entities, as the app knows them, then which fact tables come from them:

```mermaid
erDiagram
    SENDER ||--o{ PARCEL : sends
    RECIPIENT ||--o{ PARCEL : "is sent"
    LOCKER ||--|{ COMPARTMENT : has
    PARCEL ||--o{ DEPOSIT_ATTEMPT : "is tried in"
    LOCKER ||--o{ DEPOSIT_ATTEMPT : receives
    PARCEL ||--o{ COMPARTMENT_STAY : "stays as"
    COMPARTMENT ||--o{ COMPARTMENT_STAY : holds
    PARCEL ||--o{ CHARGE : "is billed by"
    SENDER ||--o{ CHARGE : pays
```

Read one link out loud: "each compartment belongs to exactly one locker; a locker has one or more compartments." A **compartment stay** is one parcel in one compartment, from the moment it was put in to the moment the door was opened for the last time, a half-open interval [in, out): a parcel taken out at 10:00 frees the compartment for a parcel put in at 10:00. In the app's own tables, an exclusion constraint (PostgreSQL's rule that refuses two rows whose ranges overlap, 'The right version at the right time') can forbid two parcels in one compartment at the same time. Most parcels have one stay; a parcel redirected after it was put in has two. In the reporting model the stays feed the daily snapshot.

**4:00 to 6:00, keys and history.**

- *Keys:* the tracking number is the business key of a parcel, kept as a degenerate dimension (a key with no table of its own) on `fact_parcel` and `fact_charge`. Every dimension gets a surrogate key from a key map; each has an unknown row (-1); milestones not reached yet point to a "not yet" date row (-2). A new locker whose record reaches the warehouse a day after its first parcels gets a placeholder row, filled in place when the record arrives ('The right version at the right time'). The recipient is a key the loading system makes from the phone number, never the number itself.
- *History:* the locker is a type 2 dimension (it can move, and compartments are added, which changes its capacity); each parcel row stores the locker version valid at the moment of the deposit (half-open, the moment, not the day). The chosen locker and the actual locker are two roles of the same dimension. The price of a parcel and its pickup deadline are **copied into the fact rows at the moment** ('Drill: model five businesses', pattern b): prices change once a year, and old parcels must keep theirs.

**6:00 to 8:00, test with the three questions.**

```sql
-- 1. Share picked up in time, per locker and ISO week of the deposit
SELECT l.locker_code, d.iso_year, d.iso_week,
       count(*) FILTER (WHERE p.picked_up_at < p.pickup_deadline_at)::numeric
         / count(*) AS in_time_share
FROM fact_parcel AS p
JOIN dim_locker AS l ON l.locker_version_key = p.actual_locker_version_key
JOIN dim_date AS d ON d.date_key = p.deposited_date_key
WHERE p.pickup_deadline_at < :data_end   -- only parcels whose window has closed
GROUP BY 1, 2, 3;

-- 2. How full in the evening: a level, so per day, or the average or the last day of a month
SELECT l.locker_code, s.size_name, d.full_date,
       f.occupied_at_20h::numeric / f.compartments_available AS share_full
FROM fact_locker_size_daily AS f
JOIN dim_locker AS l ON l.locker_version_key = f.locker_version_key
JOIN dim_size AS s ON s.size_key = f.size_key
JOIN dim_date AS d ON d.date_key = f.date_key;

-- 3. Revenue per sender per month, refunds included as negative rows
SELECT se.sender_name, d.year_month, sum(c.amount) AS revenue
FROM fact_charge AS c
JOIN dim_sender AS se ON se.sender_key = c.sender_key
JOIN dim_date AS d ON d.date_key = c.booked_date_key
GROUP BY 1, 2;
```

What to say with them: the in-time share is computed from counts, never stored; the parcels of the last two days are left out because their window has not closed (the young-cohort trap of 'From a business question to a schema'); the evening level is never summed over days; revenue comes from the charges, at the grain of the money, not from the parcel rows. And the bonus question the model now answers: "how often was a locker full when a courier came?" is `count(*) FILTER (WHERE result = 'no_free_compartment') / count(*)` over `fact_deposit_attempt`.

*Size, if there is time:* 150,000 parcels a day is about 55 million parcel rows a year (150,000 × 365 = 54,750,000), slightly more attempts, about one or two charge lines per parcel; the snapshot at locker × size × day is 2,000 × 3 × 365 = 2,190,000 rows a year, against 120,000 × 365 = 43,800,000 per compartment and day. Partition the big fact tables by month of the deposit or the booking; the accumulating snapshot changes only for a few days per parcel, so only the newest partitions are ever updated.

**8:00 to 10:00, the twist: 72 hours for premium shops.**

- The deadline is already a column of `fact_parcel`, copied at the deposit: a premium parcel gets deposit + 72 hours, the others deposit + 48. "Picked up in time" compares each parcel with its own deadline, so the old rows do not change.
- The shop's plan becomes a type 2 attribute of the sender (premium from 1 March), and the plan at the moment is also copied onto the parcel row, so that a report can split by plan without a point-in-time join.
- Keep a second flag, "picked up within 48 hours", so that the trend before and after 1 March stays comparable; otherwise the in-time share jumps on 1 March for a reason that is not better service.
- Nothing else changes: the attempts, the snapshot and the charges (except a new price line, if premium costs more, as rows with their own dates).

**What scores full points even if it differs from this answer:** a different set of fact tables with stated reasons (for example one transaction row per parcel event instead of the accumulating snapshot, with the in-time share computed from events), as long as the three questions can be answered, what did not happen has rows, the level is not summed, and the prices and deadlines of the moment are kept.

---

<!-- nav:start -->
**Previous:** [139 · Drill: intervals and stacks in Python](139-drill-intervals-and-stacks-in-python.md) · **Next:** [141 · A decision tree: the best question](../phase-13-trees-and-boosting/141-a-decision-tree-the-best-question.md) · [Phase 12: Tables built for questions](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 23 iterations)
<!-- nav:end -->
