# 137 · Drill: model five businesses

`DE` · `Drill` · [Phase 12: Tables built for questions](README.md) · 30 minutes

**Goal:** sit the opening of a data modeling interview round five times, on paper and against the clock. The interviewer names a business you know as a user and says "design the data model". You get two minutes for each: taxi rides (Orbit's own), a social network, subscriptions, a rental marketplace and food delivery. In those two minutes you say your questions and assumptions out loud, name the business processes, give the grain of each fact table in one sentence, draw the main tables with how they connect, and name the one tricky point the interviewer will push on. Then you compare with five model answers and score yourself.

**You will learn:** what the modeling round scores, and why the first two minutes decide the other twenty-eight; the words for a whiteboard: entity, attribute, relationship, cardinality, and how to draw them with crow's feet in a Mermaid diagram; the four steps of Kimball and Ross squeezed into a two-minute script, worked on the shop you know; the questions worth asking first, and how to say an assumption so that it helps; eight patterns that come back in every business (events and states, the price at the moment, things valid for a stretch of time, links between rows of the same table, one person in two roles, one order split across several parties, what did not happen, one table in two roles); how a plan change in the middle of a month is billed, why a back-to-back booking is not a double booking, and why "follows" and "friendships" need different tables; and a checklist to score each attempt.

**Words you need first:**

- **Table, row, column, primary key, foreign key:** a table holds data in rows (records) and columns (kinds of values). A **primary key** is the column (or columns) whose value names exactly one row; a **foreign key** is a column whose values must exist as the key of another table, such as `order_items.order_id` pointing to `orders` ('Keys and normal forms').
- **One-to-one, one-to-many, many-to-many:** how two tables relate through a key: at most one row on each side; one row on one side and several on the other (one order, many items); several on both sides ('Joins and their traps').
- **Grain:** what one row of a table stands for: "one order item", "one payment". A number may only be added up at its own grain ('Joins and their traps', 'Grain, facts and dimensions').
- **Fact table, dimension table, measure:** a fact table has one row per event or measurement, with numbers to add up (**measures**, such as a price); a dimension table describes the who, what, where and when (a customer, a product, a date) that you filter and group by ('Grain, facts and dimensions'). A **star schema** is one fact table in the middle with its dimension tables around it ('A star schema for the shop').
- **Kinds of fact table:** a **transaction fact** has one row per event; a **periodic snapshot** has one row per thing per period (per product per day); an **accumulating snapshot** has one row per process (one order) with a date for each step, filled in as the process moves on ('Kinds of fact table').
- **Type 2 history, bridge table:** a **type 2 slowly changing dimension** keeps every version of a row with the dates it was valid ('History: slowly changing dimensions'); a **bridge table** sits between two tables that are many-to-many ('Many-to-many and hierarchies').
- **OLTP and OLAP:** a database for many small changes all day, like the shop's checkout, against one for large questions over many rows, like reports ('Row store or column store?').
- **Interval, overlap:** a stretch of time with a start and an end; two intervals overlap when they share a moment ('Sessions, streaks and overlaps').

> **From Maya, head of data:** I am hiring two data engineers, and our modeling round starts with "design the data model for a business you use every day". The last candidate spent fifteen minutes listing the columns of a users table and never said what one row of his rides table meant, so we never got to the interesting part. Please sit the first two minutes of that round yourself, five times, starting with our own rides, and give us a one-page sheet our interviewers can follow and score.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered. This drill is done **on paper** (or on a whiteboard): there is no code to run and no `gym/` folder. The theory gives you the method and the patterns; the drill is to use them under the clock on businesses you have not modeled before. The page takes about 35 minutes instead of 30, because a drill teaches something only at the pace of a real interview.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | The round, the words for a whiteboard, the two-minute script, the questions to ask, eight patterns, the checklist | 5 min |
| [Practice](#practice) | Five businesses, two minutes each, out loud on paper; then compare with the model answers | 15 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Score your attempts, write down your scores, save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Two come from 'Keys and normal forms' (why tables are split, and when copies are fine), one from 'Joins and their traps', one each from 'Funnels and pivots', 'Sessions, streaks and overlaps', 'Product metrics: active users, retention, churn' and 'Time, dates and missing days': the ideas that come back inside every model of this drill. Three come from further back: the first question of a design answer, the taxi file that stands in for Orbit's rides, and what "safe to run twice" means. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 137` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **table** holds data in rows and columns; a **key** is the column whose value names one row; a **join** puts the rows of two tables side by side, following a condition on a key; **3NF** (third normal form) is the state of tables split until every fact is stored once.

**1.** *(review: 'Keys and normal forms')* In "the sheet" (one wide row per order item, with the seller's city written on each row), 509 sellers appear on exactly one row. What happens when that one sale is deleted as a mistake?

- A. Nothing: the seller stays in the sheet with an empty sale
- B. The shop forgets the seller exists, and where: a **deletion anomaly** (deleting one fact deletes another with it)
- C. The database refuses the delete, because the seller's city depends on it
- D. The seller's city is copied to another seller's row

**Your answer:**

**2.** *(review: 'Keys and normal forms')* Reports want wide tables with copies in them, the shop wants 3NF. How does that page say to **denormalize** (put copies back on purpose, for fast reading) safely?

- A. Store the copies in the shop's own tables, and update them in the same transaction
- B. Never denormalize: reports must join the 3NF tables every time
- C. Let analysts fix the copies by hand when they notice a difference
- D. Keep one source of truth (the normalized tables), build the wide copy from it, rebuild it rather than edit it, and test that the rules still hold in the copy

**Your answer:**

**3.** *(review: 'Joins and their traps')* In the Olist data, how do `orders` and `customers` relate through `customer_id`, and why?

- A. One-to-many: one customer places many orders
- B. One-to-one: Olist gives every order its own `customer_id`, so each key value has at most one row on each side; the person behind it is `customer_unique_id`
- C. Many-to-many: several customers can share one order
- D. They do not relate: `customers` has no key

**Your answer:**

**4.** *(review: 'Funnels and pivots')* A famous interview task asks, from a taxi company's trips table, "for each day, the share of trips canceled, leaving out trips whose rider or driver is banned". Which way of leaving out the banned users did that page recommend, and why?

- A. `NOT IN (SELECT user_id FROM banned)`, because it is the shortest
- B. An INNER JOIN to the banned users, which keeps only their trips
- C. Deleting the banned users' trips from the table first
- D. `NOT EXISTS` (a test that a row has **no** partner in the banned list), which is safer than `NOT IN` when the list can hold a NULL (a missing value)

**Your answer:**

**5.** *(review: 'Sessions, streaks and overlaps')* Sessions there were **closed** intervals: open at their first and at their last click. Which condition says that session a (from a.start to a.end) and session b overlap?

- A. `a.start = b.start`
- B. `a.end <= b.start OR b.end <= a.start`
- C. `a.start <= b.end AND b.start <= a.end`: each one starts before the other one ends
- D. `a.start >= b.start AND a.end <= b.end`

**Your answer:**

**6.** *(review: 'Product metrics: active users, retention, churn')* Why is churn (customers who stopped) harder to define for the shop than for a subscription product such as a streaming service?

- A. The shop has fewer customers
- B. The shop's customers never come back
- C. A subscription product has no active users
- D. A subscription has a cancel button with a clear date; a shop has none, so churn is "not active for some time", and that time (a month, 90 or 180 days) must be chosen and said

**Your answer:**

**7.** *(review: 'Time, dates and missing days')* What does an **as-of join** find?

- A. For each row of one table, the **latest** row of another table at or before that row's time, like the price on the label at the moment you paid, or the exchange rate valid at the moment of a payment
- B. Every pair of rows whose times are within ten minutes of each other
- C. The newest row of the other table, whatever the time of the first row
- D. The average of the other table's rows over the day

**Your answer:**

**8.** *(review: 'From a business goal to an ML task')* Noor's wish was "fewer angry customers". Of the five questions that turn a wish into a task, which comes first?

- A. What decision or action will change: somebody must do something differently because of the answer, or the work is worthless however good it is
- B. Which model to train
- C. How many rows the data has
- D. Which database to store the answers in

**Your answer:**

**9.** *(review: 'Files bigger than memory')* Each trip of the city's taxi file (which stands in for Orbit's rides) names where it began and ended as `PULocationID` and `DOLocationID`, such as 237. Where does a name such as "Upper East Side South" come from?

- A. From a map position (latitude and longitude) in each trip
- B. From the street address typed by the rider
- C. From a separate file, `taxi_zone_lookup.csv`, of 265 rows: the 263 taxi zones of the city, plus 264 "Unknown" and 265 "Outside of NYC"
- D. From the taximeter company named in `VendorID`

**Your answer:**

**10.** *(review: 'Idempotency: safe to run twice')* A job is **idempotent** when running it again leaves exactly what one run leaves: f(f(x)) = f(x). Which change is idempotent?

- A. "Add 1 to the number of deliveries"
- B. "Add these 347 rows to the end of the file"
- C. "Set the status of order A1 to delivered"
- D. A plain `INSERT` of today's rows

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What the round is, the words to draw with, the two-minute script worked on the shop, the questions worth asking, eight patterns that come back in every business, and how to score yourself. Every new word is explained the first time it appears. This page measures nothing: the only numbers are facts about the shop's data and the taxi file from earlier pages, each with the page it comes from.

### 1. The round, and why the first two minutes decide it

A **data modeling round** is an interview of thirty to forty-five minutes in which you design the tables of a business. The interviewer usually picks a business you know as a user, because then nobody needs to explain what it does: "design the data model for a ride-sharing app", "for a social network", "for food delivery". You draw on a **whiteboard** (or a shared document), and you talk while you draw. Such an exercise, a design drawn and explained live, is called a **whiteboard design**.

What the interviewer scores, roughly in the order the round goes:

1. **Clarifying:** do you ask what the model is for before drawing boxes?
2. **Business processes and grain:** do you find the events of the business, and say what one row of each fact table means?
3. **Tables and links:** sensible tables, keys, and the right cardinality on each link.
4. **The tricky point:** every business has one (surge prices, plan changes, double bookings). Do you see it, and does your model survive it?
5. **Checking:** do you test the model against real questions ("how would you compute the cancel rate per zone?")?
6. **Trade-offs:** history, size, what goes where.

**Why the first two minutes matter most.** Everything later hangs on the grain. Maya's candidate started with the columns of a users table, so he spent fifteen minutes on a table that every model has, and never reached point 2. A wrong grain is worse: "one row per completed trip" cannot answer "how many requests did nobody take?", and you find out at minute 25, when the interviewer asks. Like building a house: measure the plot and decide how many floors before you draw the kitchen.

**Two kinds of model, and the question that separates them.** The same business has two models. The **app's model** (the tables the app writes while it works: OLTP, kept in third normal form, that is, split until every fact is stored once, about **entities**, the things the business keeps track of) and the **analytical model** (the tables people ask questions of: OLAP, a star schema, about **facts and dimensions**). Interviewers often mix the two. Ask which one they want; if they say "both", sketch the entities first (they are the same nouns) and then say which fact tables you build from them. That is the order this page uses.

### 2. Words for the board: entity, relationship, cardinality

- An **entity** is a kind of thing the business keeps track of, and becomes a table: rider, driver, ride, zone. A good test: it has its own identity (an id) and its own life (it is created, changes, may end).
- An **attribute** is one property of an entity, and becomes a column: the rider's sign-up date, the zone's name.
- A **relationship** says how two entities are linked, best said with a verb: "a rider **requests** rides", "a driver **drives** trips".
- The **cardinality** of a relationship says how many of one can go with one of the other, at both ends: **one-to-one** (a trip has one rating at most), **one-to-many** (a rider has many requests; each request has one rider), **many-to-many** (a user follows many users, and is followed by many). Each end also says whether the link is **optional** (zero is allowed) or **mandatory** (at least one).

A many-to-many relationship always needs a **table in the middle** whose rows are the pairs: in the shop, `order_items` is the table between `orders` and `products` (an order has many products, a product is in many orders). In the analytical model the same kind of table is called a bridge table ('Many-to-many and hierarchies').

**Drawing it: crow's feet.** The usual drawing of entities and relationships is an **entity-relationship diagram** (ER diagram, 'Keys and normal forms'). On a whiteboard, the ends of each line show the cardinality with small marks: a bar for "one", a circle for "zero", a three-pronged fork that looks like a bird's foot, the **crow's foot**, for "many". The tool **Mermaid** (a language that turns a few lines of text into a diagram; GitHub draws it inside Markdown pages) writes the same marks with characters. From its documentation:

```
|o  or  o|    zero or one
||  or  ||    exactly one
}o  or  o{    zero or more
}|  or  |{    one or more
```

The mark on each side belongs to the entity on that side. Read this line out loud:

```
CUSTOMER ||--o{ ORDER : places
```

"Each order is placed by **exactly one** customer (the `||` next to CUSTOMER); a customer places **zero or more** orders (the `o{` next to ORDER)." Read each end from the far entity: start at ORDER, look at the mark next to CUSTOMER. Two dashes `--` draw a solid line; two dots `..` a dashed one, for a link that is not part of the child's identity. On paper, draw the bars, circles and feet; nobody needs Mermaid in an interview. This page uses it so that the diagrams are drawn for you on GitHub.

**A cardinality is a claim about the business. Check it against the data.** The shop's diagram says that an order has items, so you would draw `ORDER ||--|{ ORDER_ITEM` (one or more). The data disagrees: **775 orders have payments but no items** ('Joins and their traps'). Draw what the business promises, then say which data breaks it, and decide what the model does with those rows.

### 3. The four steps, in two minutes

Ralph Kimball and Margy Ross (*The Data Warehouse Toolkit*, third edition, 2013, chapter 3) design every star schema in four steps: **select the business process, declare the grain, identify the dimensions, identify the facts**. A **business process** is an activity of the business that leaves a record each time it happens, best named with a verb: take an order, pay, ship, review. The four steps fit into two minutes like this:

| Time | What you do | What you say (the shop) |
|---|---|---|
| 0:00 to 0:30 | **Questions and assumptions**, out loud | "Is this for reports or for the app? I'll assume reports. The questions: revenue by category, seller and month, and delivery times. One currency, reais." |
| 0:30 to 0:50 | **Business processes**, in one line, and the one you start with | "Customers place orders, pay, sometimes in parts, sellers ship, customers review. I start with the sale, because it brings the money." |
| 0:50 to 1:20 | **The grain of each fact table**, one sentence each | "Sales: one row per order item, because the price and the seller live on the item. Payments: one row per payment. Reviews: one row per review." |
| 1:20 to 1:50 | **The main tables and their links**, drawn | Customer (the person), product, seller, date around the sales; the order as a number on the item row |
| 1:50 to 2:00 | **The tricky point**, named | "Payments belong to the order, not to its items: I never join items to payments directly. An order with 2 items and 2 payments would give 4 rows." |

```mermaid
erDiagram
    CUSTOMER ||--|{ ORDER : places
    ORDER ||--o{ ORDER_ITEM : contains
    PRODUCT ||--o{ ORDER_ITEM : "is sold as"
    SELLER ||--o{ ORDER_ITEM : sells
    ORDER ||--o{ PAYMENT : "is paid by"
    ORDER ||--o{ REVIEW : gets
```

Three things to notice. **The customer is the person**: Olist's `customer_id` is new for every order, and the person is `customer_unique_id` (96,096 people for 99,441 orders, 'Meet the data: load the shop into Postgres'), so the link is `||--|{`: a person in the data has at least one order. **The order has `o{` items and payments**, the 775 orders without items being the data's exception. **Reviews are `o{` too**: 547 orders have two or three reviews ('Joins and their traps'). That is the whole two minutes. The columns, keys and history come after, in the other twenty-eight; this page stops at the two minutes, and 'Review: the data modeling round' runs a full mock.

### 4. The questions to ask first, and how to say an assumption

Ask few questions, and only ones whose answer changes the model. Four kinds cover almost every business:

| Kind of question | Example | What it changes |
|---|---|---|
| **Who uses it, for which questions?** | "Which three numbers must this answer first?" | Which business process you model first, and the grain |
| **What counts as ...?** | "Is a ride a request, or only a trip that happened?" | The grain, and which rows exist at all |
| **What changes and must be remembered?** | "Do plan prices change? Do we report on the old price?" | Type 2 history, or copying a value into the fact |
| **How much, how fast?** | "How many rides a day? Daily reports or live?" | Snapshots against events, what stays raw, partitions |

An **assumption** is a guess you say out loud, with its reason, so that the interviewer can correct it. A good one has three parts: what you assume, why, and what would change if you are wrong.

> "I'll assume one currency for now, because the app runs in one city. If it runs in several countries, every money column gets a currency next to it, and I add a table of exchange rates."

The interviewer may answer "fine" (go on) or "no, three countries" (you have saved yourself from a wrong model). Both are good outcomes. What loses points: asking ten questions before drawing anything (it looks like stalling), or asking none (it looks like you would build the wrong thing). Three or four questions in thirty seconds, then assumptions for the rest.

### 5. Eight patterns that come back in every business

Each of the five businesses of the practice has its own tricky point, but they are built from the same eight patterns. Learn the patterns, and the tricky points become questions you have already answered.

**a. Events and states.** An **event** happens at a moment (a ride is requested, a payment goes through) and becomes one row of a transaction fact. A **state** is true for a while (a driver is online, a subscription is on the premium plan, a listing is free on 3 May) and is either stored as a stretch of time (pattern c) or counted in a periodic snapshot (one row per thing per day). A process that moves through steps (requested, accepted, picked up, dropped off) can also become an accumulating snapshot: one row per ride, with one time column per step. The shop's `orders` table already has this shape: five dates, from bought to delivered.

**b. The price at the moment.** A price, a surge multiplier, an exchange rate or a discount must be **copied into the fact row when the event happens**, not looked up later in a dimension that shows today's value. 'Keys and normal forms' made the point on the shop: `order_items.price` is the price **at the moment of the sale**, a different fact from the product's price today. In a ride-sharing app the **surge multiplier** (the factor, say 1.8, by which prices rise in a zone when riders outnumber drivers) changes every few minutes: the request row keeps the multiplier and the price the rider was shown. A separate table of surge periods (one row per zone and stretch of time) answers "how often was there surge?", and an **as-of join** (for each row, the latest row of another table at or before its time, 'Time, dates and missing days') finds the multiplier valid at any moment.

**c. Things valid for a stretch of time.** A plan, a price, a booking, a driver's shift: each has a `valid_from` and a `valid_to`. Store them as **half-open** intervals, written `[from, to)`: the start belongs to the interval, the end does not. A stay from 3 to 5 May covers the nights of 3 and 4 May, and the next guest can arrive on 5 May. PostgreSQL's date ranges are half-open by default (its documentation: `daterange('2010-01-01', '2010-01-05')` covers 1 to 4 January). For half-open intervals, two overlap when

```
a.from < b.to  AND  b.from < a.to
```

Read it as "each one starts strictly before the other one ends". Worked: a stay [3 May, 5 May) and a stay [5 May, 7 May): is 3 May < 7 May? yes; is 5 May < 5 May? no: **no overlap**, a back-to-back stay. With the closed condition of 'Sessions, streaks and overlaps' (`<=` instead of `<`), 5 May ≤ 5 May would say "overlap" and flag every changeover day as a double booking. Choose the kind of interval, and use the condition that belongs to it.

A change in the middle of a stretch splits it. A subscription that moves from a 10-dollar plan to a 20-dollar plan halfway through a month becomes two rows of history: [1 May, 16 May) on the 10-dollar plan and [16 May, 1 June) on the 20-dollar plan. The money follows the same split, called **proration** (charging for the part of a period actually used). The billing service Stripe documents its default with exactly this example: a credit of 5 dollars for the unused half of the old plan (−10 × ½), and a charge of 10 dollars for the remaining half of the new plan (+20 × ½), so the customer pays **5 dollars more**, shown as two lines on the invoice. Its rule, read out loud: "credit the unused share of the old price, charge the remaining share of the new price". The model needs one invoice line per charge or credit, each with the period it covers.

**d. Links between rows of the same table.** Sometimes both ends of a relationship are the same entity: a user follows a user, a category sits inside a category (the made-up category tree of 'CTEs, subqueries and views'). This is a **self-referencing relationship**, and when it is many-to-many it needs a table of pairs. Say first whether the link has a direction:

- **Directed** (one-way): "A follows B" does not mean "B follows A". One row per direction: (follower A, followed B). Two people who follow each other have two independent rows, and either may be deleted alone.
- **Symmetric** (both ways): "A and B are friends" is one fact. Stored as one row, it needs a rule so that the same pair is never stored twice as (A, B) and (B, A): for example, the smaller id always goes first, checked by the database. Stored as two rows, one per direction, "friends of A" is an easy query, but every friendship is counted twice and both rows must be written in one transaction, or half a friendship exists. Either works; choose and say why.

**e. One person, several roles.** A driver can also take rides; a host can also travel as a guest; a courier can order dinner. Do not make "rider" and "driver" two unrelated tables of people: the same person would get two ids, and "how many of our drivers also ride?" becomes impossible. Keep one **user** (the person: sign-up, country) and a table per **role** with what only that role has (a driver's license and vehicle, a host's payout account), each pointing to the user.

**f. One thing split across several parties.** The customer checks out once, but the order goes to two restaurants; a trip booking holds three flights. Model a **header** (what the customer did once: the checkout, one payment) and **parts** (one per party: one restaurant's share, one flight), and the lines inside each part. Amounts that belong to the header (a delivery fee, a discount) must be **allocated** (divided among the parts by a rule said out loud, for example in proportion to each part's price), and the parts must add up to the header to the cent. Olist already does this: its delivery cost is stored per item (`order_items.freight_value`), not per order.

**g. What did not happen leaves no row.** A table of completed trips cannot say how many requests nobody accepted. A table of bookings cannot say how many nights stood empty. When a question needs a **denominator** (the bottom of a share: requests, available nights, eligible days), the model needs rows for what did not happen too: one row per request, whatever became of it; or a periodic snapshot with one row per listing per night, booked or not. The **occupancy rate** of a rental listing is booked nights ÷ available nights: with only bookings, the bottom is missing.

**h. One table in two roles.** A ride starts in one zone and ends in another; an order has a purchase date and a delivery date. Do not copy the zone table twice: the fact gets two foreign keys to the same dimension, `pickup_zone_id` and `dropoff_zone_id`. A dimension used this way is called a **role-playing dimension**. The taxi file does exactly that: `PULocationID` and `DOLocationID` both point to the 265 rows of `taxi_zone_lookup.csv` ('Files bigger than memory').

### 6. Score your attempt

Score each business out of 6, one point each, the same way for all five:

| # | In your two minutes | |
|---|---|---|
| 1 | Asked two to four questions that change the model, and said at least one assumption with its reason | |
| 2 | Named the business processes as verbs, and said which one you start with | |
| 3 | Gave the grain of every fact table as a sentence "one row per ..." | |
| 4 | Drew five to eight main tables, with the cardinality on every link | |
| 5 | Named the tricky point of this business before the interviewer did, and said how the model handles it | |
| 6 | Kept a row for what did not happen where a share needs it, and put the price at the moment into the fact | |

Out of 30 for the five. Most first attempts lose point 3 (a grain said as "rides" instead of "one row per ride request") and point 5. Redo the drill after one day, three days and a week, in a different order of businesses.

### Key terms

| Term | Meaning |
|---|---|
| **Data modeling round** | An interview of thirty to forty-five minutes in which you design the tables of a business, usually one you know as a user, out loud |
| **Whiteboard design** | A design drawn and explained live, on a whiteboard or a shared document, while the interviewer asks questions |
| **Entity** | A kind of thing the business keeps track of, with its own identity and life; it becomes a table (rider, ride, zone) |
| **Attribute** | One property of an entity; it becomes a column (a zone's name) |
| **Relationship** | How two entities are linked, said with a verb: a rider requests rides |
| **Cardinality** | How many of one entity can go with one of the other at each end of a relationship: one-to-one, one-to-many, many-to-many, each end optional or mandatory |
| **Crow's foot notation** | The way an ER diagram marks cardinality at the ends of a line: a bar for one, a circle for zero, a three-pronged fork for many |
| **Assumption** | A guess said out loud with its reason and what would change if it is wrong, so that the interviewer can correct it |
| **Business process** | An activity of the business that leaves a record each time it happens, named with a verb: request a ride, pay, review |
| **Half-open interval** | A stretch of time `[from, to)` that includes its start and not its end; two of them overlap when a.from < b.to and b.from < a.to |
| **Proration** | Charging for the part of a period actually used: credit the unused share of the old price, charge the remaining share of the new one |
| **Self-referencing relationship** | A relationship whose two ends are the same entity: a user follows a user, a category inside a category |
| **Role-playing dimension** | One dimension used by a fact in several roles, through several foreign keys: pickup zone and drop-off zone |
| **Allocation** | Dividing an amount that belongs to a whole (a delivery fee of an order) among its parts by a stated rule, so that the parts add up to the whole |

### Common mistakes

- Starting with the columns of a users table instead of the business processes and the grain.
- Saying the grain as a noun ("rides") instead of a sentence ("one row per ride request").
- Modeling only what happened: a table of completed trips has no canceled requests, and a table of bookings has no empty nights.
- Looking up a price in today's dimension instead of copying the price at the moment into the fact row.
- Using the closed overlap condition (`<=`) on half-open stays, which flags every changeover day as a double booking.
- Storing a friendship as (A, B) and (B, A) without saying so, and counting every friendship twice.
- Two unrelated tables of people for two roles (riders and drivers), so that one person gets two ids.
- Leaving a delivery fee on the order and summing revenue per restaurant from the items, so the restaurants do not add up to the orders.
- Asking ten questions before drawing anything, or none at all.

### Read more

- Ralph Kimball and Margy Ross, [*The Data Warehouse Toolkit: The Definitive Guide to Dimensional Modeling*](https://www.wiley.com/en-us/The+Data+Warehouse+Toolkit%3A+The+Definitive+Guide+to+Dimensional+Modeling%2C+3rd+Edition-p-9781118530801), third edition, Wiley, 2013: chapter 3 (the four steps), and the later chapters, each a business (orders, inventory, subscriptions, insurance ...) modeled step by step.
- The Kimball Group, [*Four-Step Dimensional Design Process*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/four-4-step-design-process/): the four steps on one page.
- Mermaid documentation, [*Entity Relationship Diagrams*](https://mermaid.js.org/syntax/entityRelationshipDiagram.html): the crow's foot marks, and how to add columns and keys to the boxes.
- PostgreSQL documentation, [*Range Types*](https://www.postgresql.org/docs/current/rangetypes.html), section "Constraints on Ranges": the exclusion constraint that refuses two overlapping bookings of the same room.
- Stripe documentation, [*Prorations*](https://docs.stripe.com/billing/subscriptions/prorations): how a real billing service charges a plan change in the middle of a period.
- PostgreSQL documentation, [*Row Security Policies*](https://www.postgresql.org/docs/current/ddl-rowsecurity.html): one way to keep the rows of different customers apart in one table (the multi-tenant question of the interview part).

## Practice

This is a **drill on paper**: no terminal, no code, no `gym/` folder. You need five sheets of paper (or a whiteboard, or the worksheet [`interview/designs/data-model-template.md`](../../interview/designs/data-model-template.md), parts 0 to 4), a pen, a timer, and if you can, the voice recorder of your phone. The model answers are in [Answers: practice](#answers-practice), never above it.

### 1. Before the clock (1 min)

1. On each sheet write five headings, the steps of theory part 3: **Questions and assumptions**, **Processes**, **Grain** (one line per fact table, "one row per ..."), **Tables and links** (boxes, lines, crow's feet), **Tricky point**.
2. **The interviewer.** Nobody is there to answer your questions, so: say them out loud, then read only the answers to the questions you asked, in the table *The interviewer's answers* at the start of each business in *Answers: practice*. For anything you did not ask, say your own assumption and go on.
3. Close this page for each round once you have read its prompt. Two minutes per business, out loud, writing as you talk. Stop when the timer rings, even mid-word.

### 2. Taxi rides: Orbit's own (2 min)

> "Orbit runs a ride-hailing service in a city: riders request a ride in the app, a driver accepts, picks them up and drops them off, the rider pays. Design the data model."

What you already know: the city's taxi file that stands in for Orbit's rides ('Files bigger than memory') has one row per finished trip, 7,696,617 trips in January 2019, and 19 columns. If you downloaded it there, this command lists them (`uv` runs Python with the project's libraries; **pyarrow** is the library that reads Parquet files, a file format that stores a table column by column; here it reads only the file's footer, where the column names are kept):

```bash
uv run python -c "import pyarrow.parquet as pq; f = pq.ParquetFile('data/raw/taxi/yellow_tripdata_2019-01.parquet'); print(f.metadata.num_rows, f.schema_arrow.names)"
```

It printed on our server: `7696617`, and the 19 names from `VendorID`, `tpep_pickup_datetime` and `tpep_dropoff_datetime` to `PULocationID`, `DOLocationID`, `fare_amount`, `tip_amount`, `total_amount` and `airport_fee`. **None of the 19 names a rider or a driver.** Orbit's own app will know both; your model is for the app's data, not only for this file. Start the timer.

### 3. A social network (2 min)

> "Orbit's app has a feed of short videos. People sign up, post videos, follow other people, like and comment, and the feed shows them videos. Design the data model."

Start the timer.

### 4. Subscriptions (2 min)

> "A music streaming service sells monthly and yearly plans: Free, Standard and Family. People start with a trial, pay every month or year, change plans, and cancel. Design the data model."

Start the timer.

### 5. A rental marketplace (2 min)

> "A website where people rent out their flat for a few nights: hosts list places, guests search, book a range of nights, pay, stay and review each other. Design the data model."

Start the timer.

### 6. Food delivery (2 min)

> "An app where customers order food from restaurants, and couriers on bikes bring it. Design the data model."

Start the timer.

### 7. Compare and score (2 min)

Open [Answers: practice](#answers-practice). For each business, read the model answer next to your sheet and score yourself with the checklist of theory part 6, out of 6. Mark in red what you missed: a missing grain, a missing "what did not happen" table, a tricky point you did not see. A model answer is one good answer, not the only one: a different grain is fine if you said it and it answers the questions the interviewer gave.

### What you built

- Five two-minute models on paper: taxi rides, a social network, subscriptions, a rental marketplace and food delivery, each scored out of 6.
- A one-page worksheet for the modeling round that Maya's interviewers can follow and score, and that you copy for every new business: [`interview/designs/data-model-template.md`](../../interview/designs/data-model-template.md). Its parts 0 to 4 are the two minutes; parts 5 to 9 (keys, history, checking with queries, size, follow-up questions) are the rest of the round.
- An answer for Maya: the candidate should have said the grain in the first minute ("one row per ride request, so canceled requests are in it"), and the sheet's checklist (theory part 6) is what to score.

**For the product:** nothing new. The shop's star schema stays the one built in 'A star schema for the shop' and the pages after it.

## Quiz after

These questions are about what you did and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: the **grain** of a table is what one row stands for; a **fact table** has one row per event, a **dimension table** describes who, what, where and when; **cardinality** says how many of one thing go with one of the other; a **half-open interval** `[from, to)` includes its start and not its end.

**1.** In which order do the first two minutes of a modeling round go?

- A. The columns of the users table, then the keys, then the business processes
- B. Questions and assumptions; the business processes and the one you start with; the grain of each fact table; the main tables and their links; the tricky point
- C. The tricky point first, then everything else
- D. The full diagram with every column, then the questions

**Your answer:**

**2.** For Orbit's rides, why is "one row per ride request" a better grain for the main fact table than "one row per completed trip"?

- A. Requests are fewer than trips
- B. Completed trips have no price
- C. A request nobody accepted, or that was canceled, has no trip: with one row per trip, the cancel rate, the share of unmatched requests and the waiting time cannot be computed, because their bottom (all requests) is missing
- D. The taxi file has one row per request

**Your answer:**

**3.** Where does the surge multiplier of a ride belong?

- A. Copied into the request row at the moment of the request, with the price the rider was shown; a separate table of surge periods per zone (with valid-from and valid-to) answers how often and where surge happened
- B. In the zone dimension, overwritten every few minutes
- C. Nowhere: it can be computed later from the fare and the distance
- D. In the rider dimension, because riders see it

**Your answer:**

**4.** On a social network, how do "follows" and "friendships" differ in the model?

- A. They are the same table, because both link two users
- B. A follow needs no table: a column `followed_by` in the user table is enough
- C. Friendships need a table, follows do not
- D. A follow is directed: one row per (follower, followed), and A→B and B→A are independent rows; a friendship is symmetric: one row per pair with a rule such as "smaller id first", or two rows written together and counted once

**Your answer:**

**5.** A customer moves from a 10-dollar to a 30-dollar monthly plan with 20 days left of a 30-day period. Using the rule "credit the unused share of the old price, charge the remaining share of the new price", what does the change add to the bill?

- A. A credit of 6.67 (10 × 20/30) and a charge of 20.00 (30 × 20/30): 13.33 more, as two invoice lines, and two rows of plan history split on the day of the change
- B. 20.00: the difference between the plans
- C. 30.00: the new plan's full price
- D. Nothing until the next period

**Your answer:**

**6.** On a rental marketplace, stay A runs from 3 May to 5 May and stay B from 5 May to 7 May on the same flat, stored as half-open intervals `[check_in, check_out)`. Is it a double booking, and how do you prevent real ones?

- A. Yes: both include 5 May
- B. Yes, but only if the guests are different people
- C. No double booking is possible if the app checks the calendar before saving
- D. No: with half-open intervals they overlap only when a.check_in < b.check_out and b.check_in < a.check_out, and 5 May < 5 May is false; real double bookings are refused in the app's database by a constraint that forbids overlapping ranges for the same listing (PostgreSQL's exclusion constraint)

**Your answer:**

**7.** A food delivery customer orders from two restaurants in one checkout and pays once, with one delivery fee. How does the model handle it?

- A. Two separate orders, each with its own payment
- B. One order row per item, and the fee on every row
- C. A header for the checkout (one payment, the fee), one part per restaurant with its own status and times, the items inside each part, and the fee allocated to the parts by a stated rule so that they add up to the checkout
- D. Forbid orders from two restaurants

**Your answer:**

**8.** How do you read the Mermaid line `RIDER ||--o{ RIDE_REQUEST : makes`?

- A. Each rider makes exactly one request
- B. Each request is made by exactly one rider; a rider makes zero or more requests
- C. A request can have many riders
- D. Riders and requests are many-to-many

**Your answer:**

**9.** Some of Orbit's drivers also take rides as riders. How do you model the people?

- A. Two unrelated tables, riders and drivers, each with its own ids
- B. One user table for the person, and a role table per role (driver: license, vehicle) pointing to the user
- C. One table of drivers, with riders as a column
- D. Copy the driver's row into the riders table when they ride

**Your answer:**

**10.** Why does the rental marketplace need a table with one row per listing per night, when every booking is already stored?

- A. The occupancy rate is booked nights ÷ available nights, and empty nights leave no booking row: the snapshot gives the bottom of the share (and the price asked for each night)
- B. To save space
- C. Because bookings cannot have dates
- D. To store the reviews

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page. In a real round, draw while you talk.

A few words appear in almost every question:

- **Grain:** what one row of a table stands for, said as "one row per ...".
- **Fact table, dimension table:** one row per event with numbers to add up; the who, what, where and when around it.
- **Cardinality:** how many of one entity go with one of the other: one-to-one, one-to-many, many-to-many.

### Data modeling round

**1. Design the data model for a ride-sharing app.**

*Requests, offers, trips, payments, driver hours; one row per request; zones in two roles; surge copied at the moment.*

**2. Design the data model for a social network.**

*Users, follows, posts, reactions, views; follows directed, friendships symmetric; a daily snapshot per user.*

**3. Model subscriptions where customers change plans in the middle of a month.**

*Plan history as half-open periods, invoice lines with proration, a daily snapshot with recurring revenue.*

**4. Model a rental marketplace: hosts, listings, bookings.**

*One user in two roles, bookings and booked nights, a listing-night snapshot, double bookings refused at the source.*

**5. Model food delivery: orders, restaurants, couriers.**

*Checkout, one part per restaurant, items, delivery tasks with stops; allocation of the fee.*

**6. Model flight and hotel bookings.**

*A booking with passengers and flight segments; one row per passenger per segment; hotel room-nights.*

**7. How would you model a multi-tenant software product, sold to companies?**

*A tenant key on every row, the tenant as a dimension, isolation of the tenants' data, seats on the subscription.*

**8. What do you do in the first two minutes of a data modeling round?**

*Questions and assumptions, processes, grain, tables and links, the tricky point.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The plan gives this iteration these:

| Bank | Question | Where the answer is |
|---|---|---|
| DE 80 | Design the data model for a ride-sharing app | [Interview question 1](#answers-interview-questions), [Answers: practice, taxi rides](#taxi-rides-orbits-own), [Theory, parts 3 and 5](#5-eight-patterns-that-come-back-in-every-business) |
| DE 88 | Design the data model for a social network | [Interview question 2](#answers-interview-questions), [Answers: practice, a social network](#a-social-network), [Theory, part 5 d](#5-eight-patterns-that-come-back-in-every-business) |
| DE 92 | Model subscriptions with plan changes | [Interview question 3](#answers-interview-questions), [Answers: practice, subscriptions](#subscriptions), [Theory, part 5 c](#5-eight-patterns-that-come-back-in-every-business) |
| DE 93 | Model a marketplace: hosts, listings, bookings | [Interview question 4](#answers-interview-questions), [Answers: practice, a rental marketplace](#a-rental-marketplace), [Theory, parts 5 c, e and g](#5-eight-patterns-that-come-back-in-every-business) |
| DE 100 | Model food delivery: orders and couriers | [Interview question 5](#answers-interview-questions), [Answers: practice, food delivery](#food-delivery), [Theory, part 5 f](#5-eight-patterns-that-come-back-in-every-business) |
| DE 106 | Model flight and hotel bookings | [Interview question 6](#answers-interview-questions) |
| DE 122 | Model a multi-tenant software product (SaaS) | [Interview question 7](#answers-interview-questions) |

## Finish

1. Score your five attempts with the checklist of theory part 6 (out of 30). Then add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 137 | [Drill: model five businesses](phase-12-data-modeling/137-drill-model-five-businesses.md) | Drill | 7/10 | 8/10 | 2027-05-03 |
```

2. Nothing was measured on this page, so there is no row for the [scoreboard](../../docs/scoreboard.md). Write your drill score (out of 30) in your notes instead, with the business you scored lowest on: start with that one next time.

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Optionally, copy the worksheet for the business you found hardest and fill it in properly, all ten parts, in about fifteen minutes: `cp interview/designs/data-model-template.md interview/designs/data-model-rides.md` (`cp` copies a file). Then save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 137: drill, model five businesses"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'Keys and normal forms', theory part 1: "509 sellers appear on exactly one row. Delete that one sale (a mistaken order) and the shop forgets the seller exists, and where." That is why a seller is an entity with its own table: it exists before and after any sale. In this page's words, a dimension row lives on its own, whether or not facts point to it.
*Why not the others:* A: a row of the sheet needs an order and an item, so there is no "empty sale" to keep. C: nothing in the sheet protects the seller; that was the problem. D: no database copies values between rows by itself.

**2. D.** Taught in 'Keys and normal forms', theory part 9: "keep one source of truth (the normalized tables), build the wide copy from it (a view stored as a table, a nightly job), rebuild it rather than edit it, and test that the rules still hold in the copy". The analytical model of this phase is such a copy: built from the shop's tables, never edited by hand.
*Why not the others:* A: copies inside the shop's own tables bring back the update anomalies. B: the page says the opposite: wide, denormalized tables are normal for OLAP. C: copies fixed by hand drift apart.

**3. B.** Taught in 'Joins and their traps', theory part 4: one-to-one, "`orders` and `customers` in Olist, because each order got its own customer id". The person is `customer_unique_id` (96,096 people for 99,441 orders). This page's shop diagram therefore draws the customer as the person, with `||--|{` to orders.
*Why not the others:* A: true for the person (`customer_unique_id`), not for `customer_id`. C: an order has one customer. D: `customer_id` is the key of `customers`.

**4. D.** Taught in 'Funnels and pivots', theory part 9: leaving rows out "with a safe anti-join (a test that a row has no partner, written `NOT EXISTS`, which 'NULL: the value that is not there' showed is safer than `NOT IN`)". The same page lists what to say: which statuses count as canceled, which users are excluded and why, and that a day with zero trips has no row. In a model of rides, it also needs the rows of canceled requests at all: this page's taxi model keeps one row per request.
*Why not the others:* A: `NOT IN` returns nothing as soon as the list holds a NULL. B: an INNER JOIN keeps only the banned users' trips, the opposite. C: deleting data to answer one question destroys it for every other question.

**5. C.** Taught in 'Sessions, streaks and overlaps', theory part 5: "a and b overlap <=> a.start <= b.end AND b.start <= a.end. Read it as 'each one starts before the other one ends'." Those sessions were closed (open at both clicks). This page's stays are half-open, and their condition uses `<` instead (theory part 5 c).
*Why not the others:* A: two intervals can overlap with different starts. B: that is the condition for **not** overlapping. D: that says a lies inside b, one kind of overlap among several.

**6. D.** Taught in 'Product metrics: active users, retention, churn', theory part 5: a subscription product (a streaming service, a newspaper) defines churn as a canceled subscription, which has a clear date; "a shop has no cancel button, so churn is always 'not active for some time', and the time must be chosen". This page's subscription model stores the cancellation as an event with its date.
*Why not the others:* A: the number of customers has nothing to do with the definition. B: many shop customers do come back; that page counted the resurrected ones. C: subscription products have active users too.

**7. A.** Taught in 'Time, dates and missing days', theory part 5: "An as-of join finds, for each row of one table, the latest row of another table at or before that row's time. Like the price on the label when you paid." It is how a table of surge periods finds the multiplier valid at the moment of a request.
*Why not the others:* B: that is a range join. C: the newest row ignores the time of the first row, the mistake the as-of join avoids. D: no average is involved.

**8. A.** Taught in 'From a business goal to an ML task', theory part 1: "What decision or action will change? Somebody must do something differently because of the prediction. If nobody acts on it, a model is worthless, however good its score." The modeling round starts the same way: "who uses these tables, for which questions?" (this page's theory part 4).
*Why not the others:* B, C, D: the model, the rows and the storage come after the goal is clear.

**9. C.** Taught in 'Files bigger than memory', theory, "The data": "`taxi_zone_lookup.csv`: 12,331 bytes, 265 rows: the 263 taxi zones of the city (areas with a number, such as zone 237, 'Upper East Side South' in Manhattan), plus 264 'Unknown' and 265 'Outside of NYC'". The trips carry the numbers; the names live once, in the zone file. In this page's words, the zone file is a dimension used in two roles (pickup and drop-off).
*Why not the others:* A: the trips name zones, not points on a map. B: there is no address in the file. D: `VendorID` names the taximeter company, not a place.

**10. C.** Taught in 'Idempotency: safe to run twice', theory part 1: in the table of that part, "set the status of order A1 to delivered" is idempotent, while "add 1 to the number of deliveries", "add these 347 rows to the end of the file" and a plain `INSERT` are not. A model with clear keys and grains is what makes such "set" operations possible.
*Why not the others:* A: run twice, it adds 2. B: run twice, the rows are there twice. D: a plain INSERT run twice inserts twice.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. B.** Theory part 3, the two-minute script: questions and assumptions (0:00 to 0:30), the business processes and the one you start with (to 0:50), the grain of each fact table (to 1:20), the main tables and their links (to 1:50), the tricky point (to 2:00). It follows the four steps of Kimball and Ross: process, grain, dimensions, facts.
*Why not the others:* A: that was Maya's candidate: fifteen minutes on a users table, no grain. C: the tricky point makes sense only once the grain is known. D: every column first leaves no time, and the questions come too late to change anything.

**2. C.** Theory part 5 g, "what did not happen leaves no row", and the taxi model answer: the cancel rate is canceled requests ÷ all requests, and the share of unmatched requests and the waiting time need the requests too. A trip exists only when a request succeeded. The city's taxi file is exactly the weaker grain: one row per finished trip, with no rider, no driver and no request.
*Why not the others:* A: there are at least as many requests as trips. B: trips have prices. D: the taxi file has one row per finished trip.

**3. A.** Theory part 5 b, "the price at the moment": the multiplier changes every few minutes, so the request row keeps the multiplier and the quoted price as they were when the rider saw them. The surge periods (zone, valid from, valid to, multiplier) are a table of their own, for questions about surge itself, and an as-of join finds the multiplier valid at any moment.
*Why not the others:* B: overwriting the zone's multiplier loses every past value, so last week's rides would show today's surge. C: the fare depends on distance, time, tolls and surge together; the multiplier cannot be recovered reliably. D: surge belongs to a zone and a moment, not to a rider.

**4. D.** Theory part 5 d, links between rows of the same table: a follow has a direction, so one row per direction; a friendship is one fact about a pair, stored once with a rule such as "the smaller id goes first", or as two rows written in one transaction and counted once. Say which you chose: "friends of A" is easier with two rows, the count of friendships easier with one.
*Why not the others:* A: one table for both mixes a one-way link with a two-way one. B: a user has many followers, so one column cannot hold them; many-to-many needs a table of pairs. C: follows are many-to-many too, and need their own table.

**5. A.** Theory part 5 c, proration: credit for the unused share of the old plan, 10 × 20/30 = 6.67; charge for the remaining share of the new plan, 30 × 20/30 = 20.00; together 13.33 more. Check: the customer pays 10 + 13.33 = 23.33 for the month, which equals 10 days of the old plan (10 × 10/30 = 3.33) plus 20 days of the new one (20.00). In the model: two invoice lines, each with the period it covers, and the plan history split into two half-open rows on the day of the change.
*Why not the others:* B: the difference of the full prices ignores that only two thirds of the period are left. C: charging the full new price for two thirds of a month overcharges. D: that is a possible business rule (a change at the end of the period, common for downgrades), but not what the rule given in the question does.

**6. D.** Theory part 5 c: half-open stays overlap when a.check_in < b.check_out and b.check_in < a.check_out; here 3 May < 7 May is true but 5 May < 5 May is false, so no overlap: a normal changeover day. The app's database refuses real double bookings with a constraint: PostgreSQL's documentation shows an exclusion constraint that rejects two overlapping ranges for the same room.
*Why not the others:* A: that would be true of closed intervals; a half-open stay does not include its check-out day. B: the guests do not matter; the flat cannot hold both. C: two guests can check the calendar at the same moment, both see the night free, and both save; only a constraint in the database stops the second.

**7. C.** Theory part 5 f, one thing split across several parties: a header (the checkout, one payment, the fee), one part per restaurant (its own status, preparation time and pickup), the items inside each part. The fee is allocated to the parts by a stated rule, for example in proportion to each part's food price, so that revenue per restaurant adds up to the checkout to the cent.
*Why not the others:* A: the customer paid once; two payments would not match the bank. B: the fee on every item row is counted once per item. D: the business allows it; the model must too.

**8. B.** Theory part 2: the mark next to an entity belongs to that entity. `||` next to RIDER: each request has exactly one rider; `o{` next to RIDE_REQUEST: a rider makes zero or more requests (a new rider has made none).
*Why not the others:* A: reads `||` on both ends. C: reverses the marks. D: many-to-many would need a fork on both ends, and a table in the middle.

**9. B.** Theory part 5 e, one person, several roles: one user per person, and a role table per role with what only that role has, pointing to the user. Then "how many drivers also ride?" is one join on the user id.
*Why not the others:* A: the same person gets two ids, and nothing links them. C: a column cannot hold a rider's many rides. D: a copy drifts from the original as soon as either changes.

**10. A.** Theory part 5 g: a booking table has rows only for booked nights; the occupancy rate needs available nights at the bottom of the share. A periodic snapshot with one row per listing per night (available, booked or blocked by the host, and the price asked) gives both. The same idea gives the bottom of the cancel rate in the taxi model.
*Why not the others:* B: the snapshot adds rows. C: bookings have check-in and check-out dates. D: reviews have their own table.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying. The full model for each of the first five businesses, with its diagram, is in [Answers: practice](#answers-practice).

#### 1. Design the data model for a ride-sharing app.

- **Clarify:** reports or the app? Which questions first (cancel rate, waiting time, driver earnings, demand per zone and hour)? One city and currency? Is surge pricing in scope?
- **Processes:** request a ride, offer it to drivers (**dispatch**), the trip, payment (with tips and refunds), rating, drivers going online.
- **Facts and grain:** `fact_ride_request`, one row per request, an **accumulating snapshot** with a time per step (requested, accepted, picked up, dropped off, canceled) and the quoted price and surge multiplier copied at the moment; `fact_dispatch_offer`, one row per offer of a request to a driver (accepted, declined, expired); `fact_payment`, one row per money movement (charge, tip, refund); `fact_driver_hour`, a **periodic snapshot**, one row per driver per hour online (minutes online, minutes with a rider).
- **Dimensions:** rider and driver (both roles of one user), vehicle, zone used twice (**role-playing**: pickup and drop-off), date, hour, product (standard, large car), payment method.
- **Tricky points:** surge copied into the request, surge periods in their own table; requests that never became trips stay in the main fact; location pings every few seconds stay raw in the lake and are aggregated.
- **The data we have:** the city's taxi file is a `fact_trip` only, finished trips with zones, without riders, drivers or requests: it cannot give the cancel rate.

#### 2. Design the data model for a social network.

- **Clarify:** follows (one-way) or friendships (two-way), or both? Which questions first (daily active users, posts per user, engagement per post, growth of followers)? Do we need who followed whom **when**, or only now?
- **Processes:** sign up, follow and unfollow, post, view, react, comment, share.
- **Facts and grain:** `fact_follow_event`, one row per follow or unfollow; the current edges as a table of pairs (follower, followed, since); `fact_post`, one row per post; `fact_engagement`, one row per user action on a post (view, like, comment, share), the largest table; `fact_user_day`, a daily snapshot per user (active or not, posts, followers at the end of the day: a **semi-additive** number, summed across users but never across days).
- **Dimensions:** user (with history of country and account type), post (also a dimension of engagement), date, device.
- **Tricky points:** follows directed, friendships symmetric (one row with "smaller id first", or two rows); comments that reply to comments (a self-reference); one celebrity with millions of followers makes a skewed join, so pre-aggregate follower counts.

#### 3. Model subscriptions where customers change plans in the middle of a month.

- **Clarify:** monthly and yearly plans? Trials? Upgrades at once and downgrades at the period end? Do plan prices change for existing customers? The question decides between **billed** money (what was invoiced) and **recurring revenue**.
- **Tables:** customer, plan, plan price (with its own history), subscription (one per customer per product), **subscription period** (one row per subscription per plan per half-open stretch of time `[valid_from, valid_to)`, never overlapping), invoice and invoice line (one row per charge or credit, with the period it covers and a proration flag), payment attempt (one row per try, success or failure).
- **Facts:** `fact_invoice_line`; `fact_subscription_event` (start, upgrade, downgrade, cancel, reactivate, with the recurring revenue before and after); `fact_subscription_day`, one row per subscription per day with plan and **MRR** (monthly recurring revenue: a yearly plan of 120 counts 10 a month). MRR adds up across subscriptions for one day, never across days.
- **The mid-month change:** the period splits into two rows; proration credits the unused share of the old price and charges the remaining share of the new one (Stripe's example: 10 to 20 dollars halfway, −5 and +10). Keep the date the change was asked for apart from the date it takes effect.
- **What it answers:** MRR movements (new, expansion, contraction, churn, reactivation), the same split as growth accounting in 'Product metrics: active users, retention, churn'.

#### 4. Model a rental marketplace: hosts, listings, bookings.

- **Clarify:** instant booking or host approval? Can hosts block nights? Prices per night? Two-way reviews? Which questions (occupancy, revenue per night, cancellations, search to booking)?
- **Tables:** user (one person, guest and host), host profile, listing (belongs to one host; a host has many), calendar (one row per listing per night: free, booked, blocked, price asked), booking (one guest, one listing, `[check_in, check_out)`, status), booked night, payment from the guest, payout to the host, review (per booking, with its direction).
- **Facts:** `fact_booking`, one row per booking (an accumulating snapshot: requested, confirmed, canceled, check-in, check-out; nights, value, fees); `fact_booking_night`, one row per booked night with its price; `fact_listing_night`, one row per listing per night, the snapshot that gives **occupancy** = booked ÷ available nights; `fact_search`, one row per search.
- **Dimensions:** listing (type 2 history: price level, rooms), host, guest, date in three roles (booked on, check-in, night stayed), market (city).
- **Tricky point:** double bookings, prevented in the app's database by an exclusion constraint on (listing, date range) with the half-open overlap rule; detected in the warehouse by a self-join with a.check_in < b.check_out and b.check_in < a.check_out. Also: revenue by booking date and by stay date are different numbers; say which.

#### 5. Model food delivery: orders, restaurants, couriers.

- **Clarify:** several restaurants in one checkout? One courier carrying several orders (**batching**)? Which questions (delivery time against the promise, restaurant preparation time, courier use, revenue per restaurant)?
- **Tables:** customer, address, restaurant, menu item (with price history), checkout (one payment, delivery fee, discount, tip), restaurant order (one per restaurant in the checkout), order item, courier, delivery task (one courier's trip) with stops (pickups and drop-offs), courier shift.
- **Facts:** `fact_order_item`, one row per item line with the price at the moment; `fact_restaurant_order`, one row per restaurant part (accepted, ready, picked up: preparation time); `fact_checkout`, one row per checkout (an accumulating snapshot: placed, delivered, promised time, so "late" is computable); `fact_delivery_stop`, one row per stop of a task; `fact_courier_hour`, a snapshot of online and busy minutes.
- **Tricky points:** one checkout across several restaurants (header and parts, the fee allocated to the parts); one courier with several orders (tasks and stops are many-to-many with orders); a refund of one item is a new negative row, not an edit.

#### 6. Model flight and hotel bookings.

- **Clarify:** one traveler or several in one booking? Flights only, or flights and hotels in one trip? Changes and cancellations? Which questions (seats sold per flight, revenue per route, nights sold per hotel, cancellation rate)?
- **Flights:** a **booking** (the record of one purchase, which airlines call a PNR, passenger name record) holds several **passengers** and several **flight segments** (one takeoff and one landing: a trip from Lisbon to Tokyo via Paris is two segments). Every passenger flies every segment, so the natural grain is **one row per passenger per segment** (one seat on one flight), the fact that answers "seats sold per flight". Dimensions: passenger, flight (flight number and date), airport in two roles (departure, arrival), fare class, booking channel, date in roles (booked, departed).
- **Money across segments:** a fare is paid per booking or per ticket, not per segment: allocate it to the segments by a stated rule (by distance, for example) so that revenue per route adds up to the bookings.
- **Hotels:** a hotel booking holds rooms for a range of nights, half-open `[check_in, check_out)`: the grain is **one row per room per night**, with the price of that night; a snapshot per hotel per night gives occupancy, as in the rental marketplace.
- **Time:** each airport has its own time zone; store moments in UTC and show local times through the airport's time zone ('Time, dates and missing days').
- **Changes:** a changed flight or a cancellation is a new event row (and a negative money row), never an edit of the old one, so that last month's numbers do not move.

#### 7. How would you model a multi-tenant software product, sold to companies?

- **What multi-tenant means:** one copy of the software serves many customer companies (**tenants**), whose data must never mix. Each tenant has many users and buys a number of **seats** (user licenses).
- **In the app's tables:** a `tenant_id` on every row of every table, part of every key and every index that starts a query, so that one tenant's query never reads another's rows. Three ways to keep tenants apart: one shared table with `tenant_id` (cheapest; PostgreSQL's **row security policies** can make the database itself filter by tenant), one schema per tenant, or one database per tenant (strongest isolation, hardest to run for thousands of tenants). Say which, and why.
- **In the analytical model:** a tenant dimension (company, size, plan, region; type 2 history for plan changes), and the tenant key on every fact: `fact_event` (one row per user action), `fact_user_day` (active users per tenant per day), the subscription facts of question 3 with **seats** as the quantity (a change from 10 to 15 seats in the middle of a month is prorated like a plan change).
- **Tricky points:** a user who belongs to two tenants (an accountant serving several companies: a user–tenant membership table, many-to-many); a large tenant that is a hundred times bigger than the median (skew); deleting one tenant's data on request, which the tenant key makes possible.

#### 8. What do you do in the first two minutes of a data modeling round?

- **0:00 to 0:30:** two to four questions that change the model (who uses it, for which questions; what counts as the main thing; what changes over time; how much, how fast), and assumptions for the rest, each with its reason.
- **0:30 to 0:50:** the business processes as verbs, and which one I start with (usually the one that brings the money).
- **0:50 to 1:20:** the grain of each fact table as a sentence: "one row per ride request".
- **1:20 to 1:50:** five to eight tables with the cardinality on each link.
- **1:50 to 2:00:** the tricky point of this business, named before the interviewer asks.
- **Why:** the grain decides everything after it; a wrong one is found at minute 25. This is the four-step process of Kimball and Ross (process, grain, dimensions, facts), said out loud.

### Answers: practice

For each business: the interviewer's answers (read only those you asked for), then the model answer as you could say it in two minutes, the fact tables with their grain, the diagram, and the tricky point in more detail. Diagrams show the app's entities with their cardinality; the fact tables are built from them.

#### Taxi rides: Orbit's own

**The interviewer's answers**

| Your question | The interviewer's answer |
|---|---|
| Reports or the app? | Both; start with what analysts need. |
| Which questions first? | Cancel rate and waiting time per zone and hour, driver earnings, demand per zone. |
| One city, one currency? | One city for now. |
| Is there surge pricing? | Yes, per zone, changing every few minutes. |
| Can drivers also ride? | Yes, with the same account. |

**In two minutes**

> "Questions: who uses it? Analysts, for cancel rate, waiting time and earnings. One city, one currency, I assume. Processes: a rider requests, the request is offered to drivers, one accepts, the trip happens, the rider pays and rates. Drivers go online and offline. I start with the request. Grain: one row per ride request, whatever became of it, with a time for each step and the quoted price and surge copied in; one row per offer to a driver; one row per payment; one row per driver per online hour. Tables: user, with rider and driver as roles; vehicle; zone, used twice, pickup and drop-off; date and hour. Tricky point: surge changes every few minutes, so the request keeps the multiplier it was quoted, and surge periods get their own table."

**Fact tables**

| Fact | One row per | Measures |
|---|---|---|
| `fact_ride_request` | ride request (accumulating: requested, accepted, picked up, dropped off, canceled, canceled by whom) | quoted price, surge multiplier, final price, distance, waiting time |
| `fact_dispatch_offer` | offer of a request to one driver | seconds to answer, accepted or not, distance to the rider |
| `fact_payment` | money movement (charge, tip, refund) | amount, fee kept by Orbit |
| `fact_driver_hour` | driver per hour online (periodic snapshot) | minutes online, minutes with a rider |

```mermaid
erDiagram
    USER ||--o| DRIVER : "can be"
    USER ||--o{ RIDE_REQUEST : "requests (as rider)"
    RIDE_REQUEST ||--o{ DISPATCH_OFFER : "is offered as"
    DRIVER ||--o{ DISPATCH_OFFER : receives
    RIDE_REQUEST ||--o| TRIP : "becomes, if matched"
    DRIVER ||--o{ TRIP : drives
    VEHICLE ||--o{ TRIP : "is used for"
    ZONE ||--o{ RIDE_REQUEST : "pickup zone"
    ZONE ||--o{ RIDE_REQUEST : "drop-off zone"
    ZONE ||--o{ SURGE_PERIOD : has
    TRIP ||--o{ PAYMENT : "is paid by"
    TRIP ||--o| RATING : gets
```

**The tricky point: surge pricing.** The surge multiplier is a state of a zone that changes every few minutes (pattern c), and it decides the price of an event (pattern b). Keep both: `surge_period` (zone, valid from, valid to, multiplier) for "how much of the evening had surge in the airport zone?", and the multiplier and quoted price copied into the request for "how much did surge add to revenue?". A rider who saw 1.8 and canceled is a row too: surge's effect on cancellations is one of the first questions asked.

**Also worth saying:** `RIDE_REQUEST ||--o| TRIP` (zero or one trip per request) is where the canceled requests live; the city's taxi file is only the TRIP box, with zones and money and no rider or driver; location pings (one every few seconds per driver) stay raw in the lake, partitioned by day, and feed `fact_driver_hour`.

#### A social network

**The interviewer's answers**

| Your question | The interviewer's answer |
|---|---|
| Follows or friendships? | Follows, like most video apps. Then: what if we add friends? |
| Which questions first? | Daily active users, engagement per video, follower growth. |
| Do we need follow history? | Yes: "how many followers did she have on 1 March?" |
| Are views tracked? | Yes, every video shown, with seconds watched. |

**In two minutes**

> "Questions: follows only, or friendships too? Follows. Do we need history of follows? Yes, so unfollows are events. Processes: sign up, follow and unfollow, post, view, like, comment. I start with engagement, because the feed lives on it. Grain: one row per user action on a post: view, like, comment, share; one row per post; one row per follow or unfollow; and one row per user per day for active users and follower counts. Tables: user, post, follow as a table of pairs, comment, date, device. Tricky point: a follow is one-way, one row per direction; a friendship would be one row per pair."

**Fact tables**

| Fact | One row per | Measures |
|---|---|---|
| `fact_engagement` | user action on a post (view, like, comment, share) | seconds watched, 1 per action |
| `fact_post` | post | length, 1 per post |
| `fact_follow_event` | follow or unfollow | +1 or −1 |
| `fact_user_day` | user per day (periodic snapshot) | active or not, posts, followers at the end of the day (semi-additive: not summed across days) |

```mermaid
erDiagram
    USER ||--o{ FOLLOW : "follows (follower)"
    USER ||--o{ FOLLOW : "is followed (followed)"
    USER ||--o{ POST : creates
    POST ||--o{ REACTION : receives
    USER ||--o{ REACTION : gives
    POST ||--o{ COMMENT : has
    COMMENT |o--o{ COMMENT : "replies to"
    USER ||--o{ VIEW : watches
    POST ||--o{ VIEW : "is shown in"
```

**The tricky point: follows against friendships.** `FOLLOW` is a self-referencing many-to-many on `USER` (pattern d): one row (follower, followed, since), with a rule that a pair appears once (a primary key on the two ids) and that nobody follows themselves. If friends are added: a `FRIENDSHIP` table with one row per pair, `user_low < user_high` checked by the database, who asked, and when it was accepted; "friends of A" is `WHERE user_low = A OR user_high = A`. Or two rows per friendship, if "friends of A" must be fast, written in one transaction and halved when counted. "Followers on 1 March" comes from the follow events (a running sum of +1 and −1) or from the daily snapshot.

**Also worth saying:** a like is unique per (user, post); `fact_engagement` is by far the largest table, partitioned by day; a celebrity with millions of followers skews any join on followers, so keep pre-computed counts per user per day.

#### Subscriptions

**The interviewer's answers**

| Your question | The interviewer's answer |
|---|---|
| Which questions first? | Monthly recurring revenue and its changes, churn, trial conversion. |
| Upgrades and downgrades: when do they take effect? | Upgrades at once, prorated; downgrades at the end of the period. |
| Do plan prices change? | Yes, once a year; existing customers keep their old price for six months. |
| Can a payment fail? | Yes; we retry for 14 days, then cancel. |
| Is Family one account? | One payer, up to six members. |

**In two minutes**

> "Questions: what counts as a subscriber: are trials and Free in? I'll assume paying plans only, with trials counted apart. When do changes take effect? Upgrades at once, downgrades at the period end. Processes: start a trial, subscribe, change plan, get invoiced, pay or fail, cancel. I start with the subscription's life, because recurring revenue comes from it. Grain: one row per subscription per plan per stretch of time, half-open, never overlapping; one row per invoice line; one row per subscription event; one row per subscription per day with its MRR. Tables: customer, plan, plan price with history, subscription, period, invoice, invoice line, payment attempt. Tricky point: a change mid-month splits the period and is prorated: credit the unused old price, charge the remaining new price."

**Fact tables**

| Fact | One row per | Measures |
|---|---|---|
| `fact_subscription_event` | start, trial end, upgrade, downgrade, cancel, reactivate | MRR before, MRR after, the change |
| `fact_invoice_line` | charge or credit on an invoice (proration lines included) | amount, period covered, proration or not |
| `fact_payment_attempt` | try to collect an invoice | amount, success, reason of failure |
| `fact_subscription_day` | subscription per day (periodic snapshot) | plan, MRR (summed across subscriptions, never across days), status |

```mermaid
erDiagram
    CUSTOMER ||--o{ SUBSCRIPTION : holds
    SUBSCRIPTION ||--|{ SUBSCRIPTION_PERIOD : "is split into"
    PLAN_PRICE ||--o{ SUBSCRIPTION_PERIOD : "is charged in"
    PLAN ||--|{ PLAN_PRICE : "has prices over time"
    SUBSCRIPTION ||--o{ INVOICE : "is billed by"
    INVOICE ||--|{ INVOICE_LINE : contains
    SUBSCRIPTION_PERIOD ||--o{ INVOICE_LINE : "is charged on"
    INVOICE ||--o{ PAYMENT_ATTEMPT : "is collected by"
    CUSTOMER ||--o{ FAMILY_MEMBER : invites
```

**The tricky point: a plan change in the middle of a month.** On 16 May a customer upgrades from 10 to 20 dollars a month. The period [1 May, 1 June) becomes two rows, [1 May, 16 May) on the old price and [16 May, 1 June) on the new one (pattern c). The invoice gets a credit line for the unused half of the old price (−5) and a charge line for the remaining half of the new one (+10), each with its period: Stripe's documented example. A downgrade asked for on 16 May takes effect on 1 June: the event has a date asked and a date effective, and the plan history changes only on the second. MRR moves from 10 to 20 on 16 May: an **expansion** of 10 in the MRR movements (new, expansion, contraction, churn, reactivation).

**Also worth saying:** link a period to the plan **price** row, not to the plan, so that the old-price customers stay correct (pattern b again); a failed payment is not a cancellation until the 14 days are over: two different events; Family is one subscription with members, not six subscriptions.

#### A rental marketplace

**The interviewer's answers**

| Your question | The interviewer's answer |
|---|---|
| Instant booking or host approval? | Both exist, per listing. |
| Can hosts block nights or change prices per night? | Yes, both. |
| Which questions first? | Occupancy, revenue per night, cancellations, search to booking. |
| Can a host also be a guest? | Yes, one account. |
| Reviews? | Both ways, after the stay. |

**In two minutes**

> "Questions: instant booking or approval? Both. Prices per night? Yes. Processes: a host lists and sets the calendar, guests search, book, pay, stay, and review each other; the host gets paid. I start with bookings. Grain: one row per booking, with a time per step; one row per booked night with its price; one row per listing per night, booked or not, for occupancy; one row per search. Tables: user, with host and guest as roles; listing, one host has many; calendar; booking; review; payment and payout. Tricky point: double bookings. Stays are half-open, check-out not included, so a back-to-back stay is fine, and the database refuses overlapping ranges for one listing."

**Fact tables**

| Fact | One row per | Measures |
|---|---|---|
| `fact_booking` | booking (accumulating: requested, confirmed, canceled, check-in, check-out) | nights, guests, booking value, fees |
| `fact_booking_night` | booked night | price of that night |
| `fact_listing_night` | listing per night (periodic snapshot: free, booked, blocked) | price asked, 1 if available, 1 if booked |
| `fact_search` | search | nights asked, guests, results shown |

```mermaid
erDiagram
    USER ||--o| HOST : "can be"
    HOST ||--o{ LISTING : owns
    LISTING ||--o{ CALENDAR_NIGHT : "has one per night"
    USER ||--o{ BOOKING : "books (as guest)"
    LISTING ||--o{ BOOKING : "is booked by"
    BOOKING ||--|{ BOOKED_NIGHT : covers
    BOOKING ||--o{ PAYMENT : "is paid by"
    HOST ||--o{ PAYOUT : receives
    BOOKING ||--o{ REVIEW : "gets (both ways)"
```

**The tricky point: double bookings.** Two guests open the calendar at the same second, both see 3 and 4 May free, both press "book". A check in the app's code does not stop it; a constraint in the database does: PostgreSQL's documentation shows an exclusion constraint that refuses two rows with the same room and overlapping ranges (`EXCLUDE USING GIST (room WITH =, during WITH &&)`, with the `btree_gist` extension for the plain column), and the second insert fails. In the warehouse, check that it never happened: a self-join of confirmed bookings of the same listing with `a.check_in < b.check_out AND b.check_in < a.check_out` must return nothing. Half-open stays make [3 May, 5 May) and [5 May, 7 May) legal (pattern c).

**Also worth saying:** occupancy = booked nights ÷ available nights, from the listing-night snapshot (pattern g); revenue by booking date and by stay date are different numbers, so the date dimension plays three roles (pattern h); a listing's price level and rooms change, so the listing dimension keeps type 2 history.

#### Food delivery

**The interviewer's answers**

| Your question | The interviewer's answer |
|---|---|
| Can one order hold several restaurants? | Yes, in one checkout, with one delivery fee. |
| Can a courier carry several orders? | Yes, up to three at once. |
| Which questions first? | Delivery time against the promise, preparation time, revenue per restaurant, courier use. |
| Refunds? | Per item, when something is missing. |

**In two minutes**

> "Questions: several restaurants per order? Yes. Several orders per courier? Yes. Processes: the customer checks out, each restaurant accepts and prepares, a courier is assigned, picks up, delivers; payment; refunds. I start with the order. Grain: one row per item; one row per restaurant part of an order, with its preparation times; one row per checkout, with the promised and actual delivery time; one row per stop of a courier's task. Tables: customer, address, restaurant, menu item, checkout, restaurant order, order item, courier, delivery task, stop. Tricky point: a checkout with two restaurants is one payment and two kitchens, so a header with one part per restaurant, and the delivery fee allocated to the parts."

**Fact tables**

| Fact | One row per | Measures |
|---|---|---|
| `fact_order_item` | item line | quantity, price at the moment, refunded amount (a later negative row) |
| `fact_restaurant_order` | restaurant part of a checkout (accumulating: accepted, ready, picked up) | food value, allocated fee, preparation minutes |
| `fact_checkout` | checkout (accumulating: placed, delivered) | total paid, fee, discount, tip, minutes late against the promise |
| `fact_delivery_stop` | stop of a delivery task (pickup or drop-off) | arrival time, minutes waited |
| `fact_courier_hour` | courier per hour online (periodic snapshot) | minutes online, minutes carrying food |

```mermaid
erDiagram
    CUSTOMER ||--o{ CHECKOUT : places
    CHECKOUT ||--|{ RESTAURANT_ORDER : "is split into"
    RESTAURANT ||--o{ RESTAURANT_ORDER : prepares
    RESTAURANT_ORDER ||--|{ ORDER_ITEM : contains
    MENU_ITEM ||--o{ ORDER_ITEM : "is ordered as"
    RESTAURANT ||--o{ MENU_ITEM : offers
    COURIER ||--o{ DELIVERY_TASK : does
    DELIVERY_TASK ||--|{ STOP : "has in order"
    RESTAURANT_ORDER ||--o{ STOP : "is picked up at"
    CHECKOUT ||--o{ STOP : "is dropped off at"
```

**The tricky point: one order, several restaurants.** The customer sees one order and pays once; the business sees two kitchens, two preparation times, maybe two pickups (pattern f). The header `CHECKOUT` holds what happened once (payment, fee, discount, tip, address, promised time); `RESTAURANT_ORDER` holds each kitchen's part; the items belong to a part. The 4-dollar fee of a checkout with 30 dollars of food from A and 10 from B is allocated in proportion: 3 to A, 1 to B, and the parts add up to the checkout. The checkout is delivered when its last part is dropped off.

**Also worth saying:** a courier carrying three orders makes tasks and orders many-to-many, so the task's stops are the table in the middle; the price of a menu item is copied into the item row (pattern b); a missing-item refund is a new negative row with its own date, never an edit of the item.

---

<!-- nav:start -->
**Previous:** [136 · From a business question to a schema](136-from-a-business-question-to-a-schema.md) · **Next:** [138 · Kimball, Inmon and Data Vault](138-kimball-inmon-and-data-vault.md) · [Phase 12: Tables built for questions](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 26 iterations)
<!-- nav:end -->
