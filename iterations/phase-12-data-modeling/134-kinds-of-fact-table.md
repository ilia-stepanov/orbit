# 134 · Kinds of fact table

`DE` · `Build` · [Phase 12: Tables built for questions](README.md) · 30 minutes

**Goal:** give the shop's star three more fact tables, each of a different kind, and two habits that keep money right. A table of payments with one row per payment (a transaction fact table); a table of stock with one row per product per day (a periodic snapshot); a table of orders with one row per order that is updated as the order moves from bought to approved, to the carrier, to the buyer (an accumulating snapshot, shown being updated month by month); and a table with no numbers at all (a factless fact table). Then refunds stored as new negative rows instead of changes, and a second currency stored next to the first, so that every total still adds up to the shop to the cent.

**You will learn:** the three kinds of fact table, how each one is written (once, every period, or again and again), and which questions each one answers; why the payments table must not be joined to the order-items table, and how to put the two side by side through a shared dimension (drilling across); why stock is never added up over days; what milestones and lags are, and why a lag may be empty but a key never; what a factless fact table records and how it answers "what did not happen"; why a refund is a new row and never an UPDATE; how to store an amount in two currencies, and which totals stay right; and how to check each fact table against its source.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **uv:** the tool that installs Python and the libraries the project needs; `uv run ...` runs a command with them ('Setup and first LLM call').
- **The star schema:** the shop's analytical model in the schema `star` of the PostgreSQL database (a schema is a named group of tables). In the middle, the **fact table** `fact_order_items`: one row per order item (112,650 rows) with its price and freight, the **measures** (numbers you add up). Around it the **dimension tables** that describe the items: who bought, what, from whom, when ('A star schema for the shop').
- **Grain:** what one row of a table stands for, said in business words, such as "one item of one order" ('Grain, facts and dimensions').
- **Additive, semi-additive:** a measure is additive when its sum makes sense in every direction (prices); semi-additive when it may be added across some dimensions but not over time (a level, such as a bank balance) ('Grain, facts and dimensions').
- **Surrogate key, unknown and "not yet" rows:** our own number for a dimension row (`customer_key`), from the key map; every dimension has a row -1 "unknown", and the calendar a row -2 "not yet", so that no key in a fact table is ever empty ('Keys').
- **Upsert:** `INSERT ... ON CONFLICT ... DO UPDATE`: insert a row, or update it if a row with the same key is already there ('Duplicates and upserts').

> **From Sam, finance:** I close the books every month, and I need three things from the star. Every payment, including the 775 orders that were paid but have no items, without counting anything twice. Refunds that do not change a month I have already reported. And next year we start taking euros, so I need totals that stay right in reais. The warehouse team also asks for stock per day, and support wants to see where each order is stuck.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Build the new fact tables, ask them questions, watch one being updated | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what this page builds on: the grain and the kinds of measure ('Grain, facts and dimensions'), the star ('A star schema for the shop'), its keys ('Keys'), the fan-out of a join ('Joins and their traps'), running totals ('Window functions: running totals') and upserts ('Duplicates and upserts'); two go further back, to 'Test the pipeline' and 'Idempotency: safe to run twice'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 134` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **table** holds rows (records) and columns (kinds of values); a **query** is a question written in SQL, the language of databases; a **measure** is a number in a fact table that you compute with.

**1.** *(review: 'Grain, facts and dimensions')* Which of these measures of the shop is **semi-additive** (its sum makes sense across some dimensions, but not over time)?

- A. The number of orders on their way at midnight, read each day
- B. The price of an item
- C. The average review score of a month
- D. The number of different sellers who sold in a month

**Your answer:**

**2.** *(review: 'Grain, facts and dimensions')* That page measured four candidate grains for the shop's sales. What did it say about the grain "one payment" (103,886 rows)?

- A. It is the same as "one order item", only with other names
- B. It has fewer rows than "one order"
- C. It answers payment type and installments (monthly parts), but nothing about products: a payment belongs to an order, not to an item, and 2,246 orders were paid in more than one way
- D. It is the best grain for revenue by category

**Your answer:**

**3.** *(review: 'A star schema for the shop')* `order_id` sits in the star's fact table and has no table of its own. What is such a column called, and what is it good for?

- A. A junk dimension: it holds the leftover flags of the order
- B. A surrogate key: the warehouse made it up
- C. A measure: it is added up per month
- D. A degenerate dimension: a dimension key without a dimension table; `count(DISTINCT order_id)` counts orders, and it groups items into their orders

**Your answer:**

**4.** *(review: 'Keys')* Why does the keyed calendar `dim_date` have two special rows, -1 and -2, instead of one?

- A. One for each of the two years of data
- B. -1 "unknown" means the source did not say (a data problem); -2 "not yet" means it has not happened yet, which is normal for an order on its way; a report may want to show them apart
- C. PostgreSQL needs two rows to accept a foreign key
- D. -2 is a copy of -1, kept for safety

**Your answer:**

**5.** *(review: 'Keys')* How does a fact row of the keyed star get its `customer_key`?

- A. It takes the md5 of Olist's `customer_id` again in every build
- B. It numbers the people with `row_number()` in every build
- C. It copies Olist's `customer_id` of the order
- D. The person's business key (`customer_unique_id`) is looked up in the key map, through the customer dimension; the fact table keeps only our number, and a row whose person is missing gets -1

**Your answer:**

**6.** *(review: 'Window functions: running totals')* A table has one row per account per day, with the money moved that day. What does `sum(amount) OVER (PARTITION BY account ORDER BY day)` give on each row?

- A. The account's total over all its days, the same on every row of the account
- B. The account's running total: its amounts from its first day up to this day, starting again from zero for each account
- C. The total of all accounts on that day
- D. The amount of the day before

**Your answer:**

**7.** *(review: 'Joins and their traps')* An order has 2 items (prices 10 and 20) and 3 payment rows. `SELECT sum(i.price) FROM order_items AS i JOIN order_payments AS p ON p.order_id = i.order_id` for that order gives:

- A. 30
- B. 60
- C. 90
- D. 180

**Your answer:**

**8.** *(review: 'Duplicates and upserts')* In `INSERT ... ON CONFLICT (order_id) DO UPDATE SET status = EXCLUDED.status`, what is `EXCLUDED`?

- A. The row already in the table
- B. The row that was proposed for insertion and refused because of the conflict: the new values
- C. The rows the statement deleted
- D. A table on disk where refused rows are kept

**Your answer:**

**9.** *(review: 'Test the pipeline')* What can a **data test** (a rule about the stored data, run after every load) catch that the unit tests (small tests of the code on made-up inputs) cannot?

- A. A spelling mistake in a function name
- B. Code that is too slow
- C. A second run on the same day's files that stores every row twice: each unit test starts in a new empty folder and passes, while the check of the stored rows reported `duplicate_key=347`
- D. Missing type hints

**Your answer:**

**10.** *(review: 'Idempotency: safe to run twice')* That page lists random ids as a reason a job is not idempotent (not safe to run twice), yet its `make_drop()` places rows at random. Why is that fine?

- A. It uses a seed (a fixed starting number for the random generator) per day, so making the drop twice gives the same file: the randomness never makes two runs differ
- B. Random numbers in Python are never really different
- C. Because `make_drop()` runs only in the tests
- D. Because the job runs once a year

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

The three kinds of fact table, each built for the shop, a fact table without numbers, refunds that do not rewrite history, and a second currency. Every new word is explained the first time it appears. The payments, orders and sales are real. **The stock deliveries, the refunds, the euros and the home page are made up** by a small script with a fixed seed, because Olist's data have none of them; the page says so next to every number that comes from there.

### 1. Three shapes of row

A **fact table** stores measurements of a business process, one row per measurement at its grain. Kimball and Ross (the book of this phase) name three kinds, by **when a row is written** and **whether it is ever changed**. Think of three papers you know:

- **A bank statement:** one line per payment, written when it happens, never changed. That is a **transaction fact table**.
- **A monthly balance sheet:** one line per account per month, written at the end of every month, also for a month in which nothing happened. That is a **periodic snapshot fact table**.
- **A parcel tracking page:** one line per parcel, with a box for each step (sent, in the depot, out for delivery, delivered), filled in as the parcel moves. That is an **accumulating snapshot fact table**.

| | Transaction | Periodic snapshot | Accumulating snapshot |
|---|---|---|---|
| One row is | one event | one thing per period | one run of a process with fixed steps |
| Ours | `fact_payments`: one payment (also `fact_order_items`: one item) | `fact_stock_daily`: one product per day | `fact_order_fulfillment`: one order |
| Rows | 103,886 payments + 1,696 refunds (made up) | 60,800 = 100 products × 608 days | 99,441 orders |
| Row written | when the event happens | at the end of every period | when the process starts |
| Changed later? | never | never | **yes**, at every milestone |
| Dense or sparse | sparse: no event, no row | dense: a row even when nothing happened | one row per process, however long it runs |
| Typical measures | the amount of the event (additive) | levels (semi-additive) and flows of the period | dates of each step, and the time between them |
| Answers | how much, by anything, at any grain | how much was there, at the end of each period | where is each order, how long does each step take |

The Kimball Group calls the updating of rows "unique among the three types of fact tables" (see Read more). The rest of this page builds one of each, from [`src/orbit/star/facts.py`](../../src/orbit/star/facts.py), run after the build and the keys.

### 2. The transaction fact table: one row per payment

**Grain:** one row per payment of the shop, `(order_id, payment_sequential)`, 103,886 rows; plus, later in part 6, one row per refund. **Dimensions:** the person (`customer_key`), the day the money moved (`date_key`; Olist records no time of payment, so a payment takes its order's purchase day), the payment type (`payment_type_key`), the currency (`currency_key`). `order_id` and `payment_sequential` stay as degenerate dimensions (keys with no table of their own). **Measures:** `amount`, additive. `installments` (how many monthly parts the payment is split into) is a number but not a measure: adding up installments means nothing, so it describes the payment, as the weight describes a product.

`dim_payment_type` and `dim_currency` are two small new dimensions. Their rows (5 payment types, 2 currencies) are written by us in the module, like the calendar, so their keys are fixed in the code (boleto 1, credit card 2, debit card 3, not defined 4, voucher 5; reais 1, euros 2) and need no key map; each has the unknown row -1. (A **boleto** is a Brazilian payment slip, paid at a bank or online.)

The person is the **current** row of `dim_customer` (one row per person, with the address of the latest order). 'History: slowly changing dimensions' keeps every version of a person, and 'The right version at the right time' joins each fact to the version valid on its day.

**Why payments need their own fact table.** Payments are a different business process from selling items, with a different grain. The first order of the Olist files shows it: **one item** (29.99 + 8.72 freight = 38.71), paid in **three parts**: 18.12 by card and two vouchers of 18.59 and 2.00. No row of the item table can hold three payments, and no payment row can say which product it paid for.

**Never join the two fact tables directly.** Joined on `order_id`, every item row meets every payment row of its order (a **fan-out**, 'Joins and their traps'): that order becomes 3 rows, and its item is counted three times. Over the shop:

| | Each table on its own | The two joined on `order_id` |
|---|---|---|
| Items + freight | 15,843,553.24 | 16,566,543.85 |
| Paid | 16,008,872.12 | 20,308,134.71 |
| Rows | 112,650 items, 103,886 payments | 117,601 |

Both sums are wrong after the join, and by different amounts.

**Drill across instead.** To put two fact tables side by side, sum each one **on its own** by a dimension they share, then join the small results on that dimension's values. Kimball calls it **drilling across**. Both tables point to the same calendar, so "per year of purchase":

| Year | Items + freight | Paid | Difference |
|---|---|---|---|
| 2016 | 57,183.21 | 59,362.34 | 2,179.13 |
| 2017 | 7,142,672.43 | 7,249,746.73 | 107,074.30 |
| 2018 | 8,643,697.60 | 8,699,763.05 | 56,065.45 |

Each column adds up to its own table's total, and the difference can be explained to the cent: 165,318.88 = **162,591.95** paid for the **775 orders without items** (Sam's orders: the item table cannot have them; the payment table has them), plus 2,870.39 from 576 orders whose payments differ from their items (367 paid more, for example interest on installments, 209 less), minus 143.46 for the one order with items and no payment. The dimension must mean the same thing in both tables, here "the day of purchase"; such a shared dimension is called a **conformed dimension**, and 'Kimball, Inmon and Data Vault' plans a whole warehouse around them.

### 3. The periodic snapshot: stock per product per day

The warehouse team asks "how many units of each product did we have each evening?". No event answers that; it is a **level**, like the water in a bathtub. A **periodic snapshot** stores the level at the end of every period, one row per thing per period. **Grain:** one row per product per day.

**What is made up, and what is real.** Olist sells for many small sellers and has no warehouse, so the script [`fact_sources.py`](../../src/orbit/star/fact_sources.py) invents one: Orbit keeps the **100 best sellers** of 1 January 2017 to 31 August 2018 (608 days) in its own warehouse. The **deliveries** into it are made up: one batch on the first day; a new batch ordered when the stock falls to a reorder point, arriving after a lead time of 2 to 6 days; an emergency batch the same morning if a day's sales would empty the shelf. The **sales are real**: every one of the 14,304 items of those products sold in the period takes one unit out.

| Column | Kind | What it is |
|---|---|---|
| `units_received` | flow, additive | units delivered that day (made up) |
| `units_sold` | flow, additive | items of the shop sold that day (real) |
| `units_on_hand` | **level, semi-additive** (adds up across products, never over days) | units left at the end of the day |

`units_on_hand` is computed from the flows with a running total ('Window functions: running totals'):

```
units on hand at the end of day d = sum over all days up to d of (units received − units sold)
```

Read it: "everything that came in so far, minus everything that went out so far". The most-sold product (`furniture_decor`, key 8183) in the first week of March 2018: 18 on hand on 1 March; on 2 March 23 arrive and 4 are sold, so 18 + 23 − 4 = **37**; on 3 March 2 are sold: 35.

**Dense on purpose.** The table has a row for every product on every day, **60,800 rows**, also on the 51,378 product-days with no sale and no delivery. A transaction table has no row when nothing happens; a snapshot must, because a missing row would look like "no stock" when the shelf was full. The Kimball Group writes that these tables are "uniformly dense in their foreign keys".

**Never add up a level over days.** All 100 products in March 2018:

| Question | Answer | Right? |
|---|---|---|
| Units sold in March (a flow): sum over the days | 1,286 | right |
| Units received in March (a flow): sum over the days | 1,289 | right |
| Units on hand, summed over the 31 days | **28,097** | **wrong**: there were never 28,097 units |
| Units on hand on 31 March (the level at the end) | **899** | right |
| Average units on hand per day | **906.4** | right |

So a monthly report takes the **last** value of the month (or the average, or the highest), never the sum. Across products, on **one** day, levels do add up: on 31 March 2018, `computers_accessories` had 136 units on hand, `garden_tools` 128, and all 100 products 899. And 218 product-days ended with an empty shelf (74 products), a question only the snapshot can answer.

**Checks.** The module checks that the units sold equal the shop's items of those products in the period (14,304, a real source), that the units received equal the made-up deliveries (15,362), that every row's level equals yesterday's level plus what came in minus what went out, and that no level is below zero.

### 4. The accumulating snapshot: one row per order, updated at each milestone

Support asks "where is each order stuck, and which step is slow?". An order goes through fixed steps, the **milestones**: bought, approved (the payment accepted), handed to the carrier, delivered to the buyer. An **accumulating snapshot** has one row per order, with **a date key for each milestone**, and the row is **updated** each time the order reaches the next one. **Grain:** one row per order (99,441, also the 775 without items).

| Column | What it holds |
|---|---|
| `purchase_date_key`, `approved_date_key`, `carrier_date_key`, `delivered_date_key` | the day of each milestone, or **-2 "not yet"** |
| `estimated_delivery_date_key` | the day promised to the buyer, known from the start |
| `stage` | the furthest milestone reached: purchased, approved, with carrier, delivered |
| `items`, `order_value` | the order's items and their price + freight (from `fact_order_items`) |
| `hours_to_approve`, `days_approved_to_carrier`, `days_carrier_to_customer`, `days_to_deliver` | **lags**: the time between two milestones |
| `days_late` | delivery day minus promised day (negative: early) |

A **lag** (also called a duration) is a measure that says how long a step took. Stored as numbers on the row, the questions become one `GROUP BY` with an average, instead of joining events to events. The first order of the files, as its row stood **one second after each milestone** (from the practice):

| Moment | stage | approved | carrier | delivered | hours to approve | days to carrier | days with carrier | days to deliver | days late |
|---|---|---|---|---|---|---|---|---|---|
| bought, 2 Oct 2017 10:56:33 | purchased | -2 | -2 | -2 | | | | | |
| approved, 11:07:15 | approved | 20171002 | -2 | -2 | 0.18 | | | | |
| to carrier, 4 Oct 19:55:00 | with carrier | 20171002 | 20171004 | -2 | 0.18 | 2.37 | | | |
| delivered, 10 Oct 21:25:13 | delivered | 20171002 | 20171004 | 20171010 | 0.18 | 2.37 | 6.06 | 8.44 | -8 |

**Empty measure, never an empty key.** A milestone that has not happened gets the key **-2**, so a plain join to the calendar keeps the row ('Keys'). A lag that cannot be measured yet stays **NULL** (empty): an average skips NULLs, so the open orders do not pull the average delivery time down, which a 0 would do.

**How it is loaded, and shown being updated.** One SQL statement computes every order's row **as it stood at a moment** (the cutoff): a timestamp at or after the cutoff has not happened yet. A load picks the orders that were bought or reached a milestone since the previous load, and **upserts** them: a new order is inserted, an order already in the table gets its row rewritten (`ON CONFLICT (order_id) DO UPDATE`). `replay.py` (practice step 3) runs it as a monthly job would, from October 2016 to November 2018, in time order (the arrows are notes, not output):

```
load at       inserted   updated  rows now
2017-12-01       7,544     1,560    39,757    <- November 2017: Black Friday
2018-01-01       5,673     4,019    45,430    <- December's orders, and November's deliveries
...
all 26 loads: 99,441 inserts, 37,172 updates
Rows that differ from the table loaded in one go: 0
```

Every order is inserted once, in the month it was bought; 37,172 times a load came back to a row it had already written. After the last load the table is **identical** to the one the module loads in one go: replaying the milestones in time order ends where loading everything at once does. To count inserts and updates, the statement ends with `RETURNING (old.order_id IS NULL) AS inserted`: since PostgreSQL 18, `RETURNING` can show the row as it was before the change (`old`), which is empty for an inserted row.

**What it answers.** Over all orders: approval takes **10.4 hours** on average, the seller needs **2.8 days** to hand the parcel over, the carrier **9.3 days**, and an order takes **12.6 days** from purchase to delivery; **6,535 of 96,476** delivered orders (6.8%) came late. Per month of purchase in 2018, late deliveries jumped to **14.1%** in February and **19.0%** in March, then fell to 1.2% in June: one `GROUP BY` on the snapshot.

**Real oddities.** The source does not always keep the steps in order: **1,334** orders were handed to the carrier more than 7 minutes before their approval time, enough to show as a negative lag (25 more by less, which rounds to 0.00 days), and **23** were delivered before they were handed to the carrier. A load never "fixes" them; the negative lag is the evidence, and a data test can count it. And the shop has no date of cancellation: a canceled order's row stops at its last milestone (of the 625 canceled orders, 141 stay "purchased", 409 "approved" and 69 "with carrier"; 6 were delivered), and so do 609 orders marked unavailable; a real design adds a "canceled" milestone.

The Kimball Group suggests a variant for long processes: store each milestone's lag **from the start**, so that the lag between any two steps is one subtraction. With four steps, step-to-step lags are easier to read; both are common.

### 5. The factless fact table: the row is the fact

Some events have no number at all. A **factless fact table** has keys and no measures; each row says "these things came together". The Kimball Group's example: a student attending a class on a day. In Orbit it could be a customer viewing a product.

The most useful kind records what **could** happen, so that you can find what **did not**. Ours (made up): each day the shop's home page shows **3 of the 100 products**, picked at random. `fact_home_page_features` has one row per product shown per day: 608 × 3 = **1,824 rows**, two keys and nothing else. The question it answers, together with the stock snapshot: "which products were shown on the home page and sold nothing that day?".

```sql
SELECT count(*) AS featured_product_days,
       count(*) FILTER (WHERE COALESCE(s.units_sold, 0) = 0) AS featured_and_sold_nothing
FROM star.fact_home_page_features AS h
LEFT JOIN star.fact_stock_daily AS s
  ON s.product_key = h.product_key AND s.date_key = h.date_key;
```

Answer: **1,572 of 1,824** featured product-days sold nothing. The sales alone cannot answer it (a day without a sale has no sales row), and neither can the offers alone. Kimball calls the table of possibilities a **coverage table**; what happened is taken away from it, and what is left is what did not happen. Featured product-days sold 0.232 units on average, the others 0.235: the picks were random and made up, so they could not have caused anything, and the numbers agree.

### 6. Refunds: a new negative row, never an UPDATE

Money comes back: an order is canceled, an item is returned. The tempting way is to change the payment's row (`UPDATE ... SET amount = amount - 25`). The right way is an **adjustment row**: a new row for the correction, here with a **negative** amount, dated on the day the money moved back, and the original row is never touched.

In `fact_payments`, the key is `(order_id, payment_sequential, adjustment_number)`: the payment itself is adjustment 0, its first refund adjustment 1, a second refund would be 2. The column `movement` says `payment` or `refund`. Made up for this page: **every canceled order is refunded in full**, 2 to 10 days after the purchase (661 refunds, 143,242.92 reais), and **1% of the payments of delivered orders** get back a quarter, half or all of the payment 1 to 30 days after the delivery (1,035 refunds, 84,590.56 reais). The module checks that no payment is refunded more than it paid.

Why not UPDATE? Sam reported March 2018 on 1 April. Refunds of March payments kept coming in April and May:

| March 2018 | On 1 April 2018 | Today |
|---|---|---|
| With adjustment rows (every movement in the month it happened) | 1,148,494.96 | **1,148,494.96** |
| If refunds had been written over the payments (UPDATE) | 1,155,294.03 | **1,150,343.42** |

With an UPDATE, the closed month changed by 4,950.61 after it was reported, and nobody can say any more what was paid and what came back. With adjustment rows the history is all there: the gross payments (still the shop's 16,008,872.12, to the cent), the refunds (227,833.48 reais), and the net. Each month shows what happened in it, and a month can even be negative: September 2018 had 4,439.54 paid and 10,044.58 refunded, because the data end in August but refunds go on. The same idea is how accounts are kept everywhere: a wrong line in a ledger (an accounting book) is never erased, a correcting line is added.

### 7. A second currency without breaking the totals

Made up for this page: from 1 January 2018 the shop accepts euro cards, and **2,087** of the 41,969 card payments since then (5%) were made in euros. The shop still received reais: on each payment day, the buyer's card was charged the reais divided by that day's exchange rate (an **exchange rate** is the price of one unit of a currency in another, here reais per euro). The rates are made up too: a random walk that starts at 3.60 reais per euro and moves about half a percent a day (between 3.17 and 4.25); they are **not** the real rates of those years.

The Kimball Group's rule, which the table follows: store **a pair of columns for every money fact**, the amount in the **true currency of the transaction** and the same amount in **one standard currency** (the **reporting currency**, here reais), plus a currency dimension. So every row of `fact_payments` has `amount` (in its currency), `brl_per_unit` (the rate of its day) and `amount_brl`. The daily rates are a small fact table of their own, `fact_exchange_rates`, one row per currency per day (itself a periodic snapshot). **Currency conversion** happens once, when the row is loaded, at that day's rate:

```
amount in reais = amount in the currency × reais per unit on the day of the movement
```

A worked example with the made-up rate of 1 March 2018, 3.7720: a payment of 50.00 euros is worth 50.00 × 3.7720 = 188.60 reais.

| Total of all euro payments | Gives | Right? |
|---|---|---|
| `sum(amount_brl)`: each payment at its own day's rate, stored | **344,249.26** reais | right (and part of the shop's 16,008,872.12) |
| each currency on its own: `sum(amount)` of euro rows | 92,354.94 euros | right, in euros |
| `sum(amount)` over all rows, reais and euros together | 15,531,986.70 | **wrong**: adds reais to euros |
| the euro total at the **last** day's rate (3.3451) | 308,936.51 reais | **wrong** for history: 35,312.75 too little |
| `amount × brl_per_unit` recomputed row by row | 344,249.94 reais | **off by 0.68**: 1,498 rows are a cent or two off |

The last line shows why the reais are **stored**, not recomputed: the euros were rounded to the cent, so multiplying back does not give the booked reais exactly. One more effect, real in every shop that sells in two currencies: a euro refund gives the buyer back the same **euros**, but they cost the shop the **refund day's** reais. The 37 made-up euro refunds gave back 1,056.44 euros, worth 3,947.25 reais on the payment days and 3,898.82 on the refund days: **48.43 reais** of exchange difference, which finance books as a gain. In euros the fully refunded payments net to zero; in reais they do not.

### 8. What the module builds, and how it is checked

[`src/orbit/star/facts.py`](../../src/orbit/star/facts.py), run after the build and the keys, in one transaction:

1. deletes its own seven tables (never the build's tables, never the key map);
2. makes up the five missing sources with [`fact_sources.py`](../../src/orbit/star/fact_sources.py) (seeded: every run makes the same rows; they live in temporary tables until the commit);
3. builds `dim_payment_type`, `dim_currency`, `fact_exchange_rates`, `fact_payments` (payments, then refunds as new rows), `fact_order_fulfillment`, `fact_stock_daily`, `fact_home_page_features`;
4. adds a foreign key on every key column (none may be empty) and checks **20 numbers**: each fact against the shop where it has a real source (103,886 payments and 16,008,872.12 reais; 99,441 orders, 99,281 approved, 97,658 handed over, 96,476 delivered, 112,650 items and 15,843,553.24 of price and freight; 14,304 units sold), and against the made-up source where it has none. If one number differs, everything is rolled back.

It takes **7.1 to 8.1 s** (median 7.3 s of 5 runs; 2.5 s of it makes up the sources in Python). Running it twice leaves the same tables: the test compares fingerprints (an md5 of all the rows) of all seven tables after two runs.

### Key terms

| Term | Meaning |
|---|---|
| **Transaction fact table** | One row per event (a payment, an item sold), written when it happens and never changed; no event, no row |
| **Periodic snapshot fact table** | One row per thing per period (a product per day), written at the end of each period, also when nothing happened |
| **Accumulating snapshot fact table** | One row per run of a process with fixed steps (an order), updated each time the process reaches its next step |
| **Milestone** | A fixed step of a process, such as "handed to the carrier"; it gets a date key in an accumulating snapshot |
| **Lag** | A measure of the time between two milestones, such as days from the carrier to the buyer |
| **Factless fact table** | A fact table with keys and no measures: the row itself is the fact, such as "this product was on the home page that day" |
| **Coverage table** | A factless table of everything that could happen; minus what did happen, it gives what did not |
| **Drilling across** | Combining two fact tables by summing each on its own by a shared dimension, then joining the small results |
| **Adjustment row** | A correction stored as a new row (a refund as a negative amount), instead of changing the original row |
| **Exchange rate** | The price of one unit of a currency in another, such as 3.7720 reais per euro on one day |
| **Reporting currency** | The one currency in which all totals are shown; here reais (BRL) |
| **Currency conversion** | Turning an amount into the reporting currency at the rate of its day, once, when the row is loaded |

### Common mistakes

- Joining two fact tables on their shared order id: it fans out (paid 20,308,134.71 instead of 16,008,872.12). Sum each on its own by a shared dimension, then join the results.
- Putting payments on the order-item rows because "it is the same order": one order had one item and three payments.
- Adding up a level over time: 28,097 "units on hand in March" never existed; take the last value or the average.
- Leaving out the rows of a periodic snapshot on days when nothing happened, so that a missing row looks like an empty shelf.
- An empty (NULL) key for a milestone that has not happened: a plain join drops the order. Use the "not yet" row (-2); leave the lag NULL.
- Storing 0 for an unknown lag: the average delivery time drops for no reason.
- Forgetting that an accumulating snapshot is updated: loading it with plain `INSERT` gives one row per milestone instead of one per order.
- Changing a payment's row for a refund: a reported month changes (March 2018 by 4,950.61) and the history is gone.
- Adding amounts in different currencies, or converting history at today's rate (35,312.75 reais too little here).
- Recomputing the reporting-currency amount instead of storing it: rounding makes it drift (0.68 here).
- Showing made-up data without saying so: every made-up number on this page says it is made up.

### Read more

- Kimball Group, [*Transaction fact tables*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/transaction-fact-table/), [*Periodic snapshot fact tables*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/periodic-snapshot-fact-table/) and [*Accumulating snapshot fact tables*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/accumulating-snapshot-fact-table/): the three kinds, a paragraph each.
- Kimball Group, [*Factless fact tables*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/factless-fact-table/): the student in a class, and the coverage table for "what did not happen".
- Kimball Group, [*Lag/duration facts*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/lag-duration-fact/) and [*Drilling across*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/drilling-across/).
- Kimball Group, [*Multiple currency facts*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/multiple-currencies/): the pair of columns and the currency dimension.
- PostgreSQL docs, [*Returning data from modified rows*](https://www.postgresql.org/docs/current/dml-returning.html): `old` and `new` in `RETURNING`, also with `ON CONFLICT`.
- The book of this phase: Ralph Kimball and Margy Ross, *The Data Warehouse Toolkit* (third edition, Wiley, 2013): chapter 1 introduces the fact table, and the chapters on inventory and order management build a periodic snapshot of stock and an accumulating snapshot of order fulfillment.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. The shop's database must be running: `docker compose -f infra/docker-compose.yml ps` should show `orbit-postgres` as `healthy`.

What stays after this practice: seven new tables in the schema `star` (listed in step 1). Steps 2 to 4 only read, or roll back what they did. **To undo this page:** `docker exec -it orbit-postgres psql -U orbit -d orbit -c "DROP TABLE star.fact_payments, star.fact_order_fulfillment, star.fact_stock_daily, star.fact_home_page_features, star.fact_exchange_rates, star.dim_payment_type, star.dim_currency;"` (the build's tables and the key map stay). The shop's own tables are never changed.

Words again, briefly: a **transaction fact table** has one row per event, never changed; a **periodic snapshot** one row per thing per period; an **accumulating snapshot** one row per order, updated at each **milestone** (a fixed step); a **factless** fact table has keys and no numbers; an **adjustment row** is a correction stored as a new row.

### 1. Build everything this page needs (2 min)

From an empty `star` schema, three commands:

```bash
uv run python -m orbit.star.build
uv run python -m orbit.star.keys
uv run python -m orbit.star.facts
```

The first two are the build of 'A star schema for the shop' and the keys of 'Keys', unchanged (if you have run them, you can skip them). The third runs [`src/orbit/star/facts.py`](../../src/orbit/star/facts.py): open it while it runs; the text at the top lists its nine steps. What our server printed (shortened):

```
Kinds of fact table (one transaction):
  made up: rates, euros, refunds, stock, home page     2.53 s
  fact_payments: payments                              1.99 s
  fact_order_fulfillment: load                         1.52 s
  ...
  check payments: rows                             star        103,886  expected        103,886  ok
  check payments: reais, to the cent               star  16,008,872.12  expected  16,008,872.12  ok
  check refunds: rows (made up)                    star          1,696  expected          1,696  ok
  check fulfillment: delivered                     star         96,476  expected         96,476  ok
  check fulfillment: price + freight, to the cent  star  15,843,553.24  expected  15,843,553.24  ok
  check stock: units sold (real)                   star         14,304  expected         14,304  ok
  check stock: level = yesterday + in - out        star              0  expected              0  ok
  ...
Committed in 7.6 s. Rows and size on disk:
  star.fact_payments                105,582 rows    20.60 MB
  star.fact_order_fulfillment        99,441 rows    21.52 MB
  star.fact_stock_daily              60,800 rows     4.85 MB
  star.fact_home_page_features        1,824 rows     0.16 MB
  star.fact_exchange_rates            2,192 rows     0.22 MB
  star.dim_payment_type                   6 rows     0.05 MB
  star.dim_currency                       3 rows     0.05 MB
```

- **7.1 to 8.1 s** over five runs on our server (median 7.3 s). Run it again: the same rows come back, because every made-up number comes from a fixed seed.
- `(made up)` marks every check whose expected number comes from the made-up sources; the others are compared with the shop's own tables.
- After a new run of the build and the keys, run `orbit.star.facts` again: the build deletes and remakes the dimensions, and with them the foreign keys of these tables.

### 2. Ask the new tables their questions (3 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/134-kinds-of-fact-table/questions.sql | less
```

(`docker exec -i orbit-postgres psql ...` runs psql, PostgreSQL's own tool for typing SQL, inside the container; `< file` feeds it [`questions.sql`](../../sql/134-kinds-of-fact-table/questions.sql), which only reads; `| less` shows the output one screen at a time: space for the next screen, `q` to quit.) Seven parts; what to look at:

- **Part 1:** the first order of the files in three tables: one item row, three payment rows (a card and two vouchers), one fulfillment row with its four milestone days.
- **Part 2:** drilling across by year (2016: 57,183.21 against 59,362.34, ...), then the direct join with 117,601 rows and 20,308,134.71 paid, then the 775 orders paid without items (162,591.95).
- **Part 3:** where the orders are (96,476 delivered, 1,636 still at approved, ...), the average lags (10.4 hours, 2.8, 9.3 and 12.6 days, 6.8% late), the months of 2018 with February and March late, and the 1,334 and 23 negative lags.
- **Part 4:** March 2018: `on_hand_summed_over_days_wrong 28097`, against 899 at the end and 906.4 on average; levels by category on one day; one product's week; 218 sold-out product-days.
- **Part 5:** 1,824 featured product-days, 1,572 with no sale; 0.232 against 0.235 units per product-day.
- **Part 6:** paid, refunded and net per month of 2018 (September negative), and March 2018 three ways: 1,148,494.96, 1,155,294.03, 1,150,343.42.
- **Part 7:** the totals of the two currencies: right, wrong, and a cent or two off; the 48.43 reais of exchange difference.

### 3. Watch the accumulating snapshot move (2 min)

```bash
uv run python sql/134-kinds-of-fact-table/replay.py
```

[`replay.py`](../../sql/134-kinds-of-fact-table/replay.py) makes an empty temporary copy of `fact_order_fulfillment` and loads it 26 times, at the start of every month from October 2016 to November 2018, each time with the orders bought or moved since the load before; it prints inserts and updates per load, compares the result with the table loaded in one go, shows the first order after each of its milestones, and rolls everything back (about 20 s: the loads run three times for a median, **5.0 to 5.2 s** for all 26 on our server). Look for three things:

- the month of a big sale (November 2017, loaded on 1 December: 7,544 inserted) is followed by a month with many **updates** (1 January 2018: 4,019), when those orders were delivered;
- `all 26 loads: 99,441 inserts, 37,172 updates` and `Rows that differ from the table loaded in one go: 0`;
- the first order: `None` at the moment of the click (the **cutoff** is the moment of a load, and it is exclusive: what happens exactly at the cutoff is not in yet), then `purchased`, `approved`, `with carrier`, `delivered`, each line with one more date key and one more lag.

### 4. Read the made-up rules (1 min)

Open [`src/orbit/star/fact_sources.py`](../../src/orbit/star/fact_sources.py). The top says in capitals that it is made up. Find the five rules in the constants and functions: `EURO_FROM` and `EURO_SHARE` (euro cards from 2018, 5%), `refunds()` (canceled orders in full, 1% of delivered orders in part), `simulate_stock()` (the warehouse's three rules), `features()` (3 products a day), `exchange_rates()` (the random walk). `row_rng()` gives every row a random generator of its own, seeded by the row's id, so a new payment in the source changes nobody else's made-up values.

### 5. The tests (2 min)

```bash
uv run pytest tests/test_star_facts.py
```

[`tests/test_star_facts.py`](../../tests/test_star_facts.py): eleven tests need no database. They check the made-up sources on small examples (same seed, same rows; refunds never above the payment; stock never below zero; three different products a day), that no step ever UPDATEs `fact_payments` and refunds are negative rows with the next adjustment number, that the upsert of the snapshot rewrites every column except the order, that every key column is NOT NULL with a foreign key, that a milestone not reached is -2 while its lag stays empty, and that this module never deletes the build's tables or the key map. The twelfth needs the database (skipped when PostgreSQL cannot be reached): it builds the star, the keys and the facts, checks them, builds the facts again and compares the fingerprints (an md5 of all the rows) of all seven tables, replays the snapshot month by month and compares, and rolls everything back. About 30 s on our server.

### What you built

- [`src/orbit/star/facts.py`](../../src/orbit/star/facts.py), `uv run python -m orbit.star.facts`, run after the build and the keys: `fact_payments` (transaction fact; refunds as negative adjustment rows; every amount in its currency and in reais), `fact_order_fulfillment` (accumulating snapshot, with `replay()` and `order_as_of()`), `fact_stock_daily` (periodic snapshot), `fact_home_page_features` (factless), `fact_exchange_rates`, `dim_payment_type`, `dim_currency`; one transaction, 20 checks, safe to run again
- [`src/orbit/star/fact_sources.py`](../../src/orbit/star/fact_sources.py): the made-up sources (euro rates and payments, refunds, warehouse deliveries, home page), seeded
- The queries and the replay: [`sql/134-kinds-of-fact-table/`](../../sql/134-kinds-of-fact-table/) (`questions.sql`, `replay.py`)
- Tests: [`tests/test_star_facts.py`](../../tests/test_star_facts.py)

**For the assistant:** after `orbit.star.build`, `orbit.star.keys` and `orbit.star.facts`, payments are in `star.fact_payments` (one row per payment, `adjustment_number` 0, plus negative refund rows; sum `amount_brl` for money in reais, never `amount` across currencies); where an order stands and how long its steps took is in `star.fact_order_fulfillment` (milestone keys -2 = not yet, lags NULL until known); stock per product per day is in `star.fact_stock_daily` (take the last day of a period for `units_on_hand`, never its sum). Never join two fact tables on `order_id`: sum each by a shared dimension first. Refunds, euros, stock deliveries and home-page features are made up.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **transaction fact table** has one row per event, never changed; a **periodic snapshot** one row per thing per period; an **accumulating snapshot** one row per order, updated at each milestone (a fixed step such as "delivered"); a **factless fact table** has keys and no measures; an **adjustment row** is a correction stored as a new row.

**1.** Which kind of fact table is `fact_order_fulfillment`, and why?

- A. A transaction fact table: one row per payment
- B. A periodic snapshot: one row per order per day
- C. A factless fact table: it has no numbers
- D. An accumulating snapshot: one row per order with a date key for each milestone, revisited and updated each time the order reaches the next one

**Your answer:**

**2.** `fact_order_items` and `fact_payments` joined on `order_id` gave 20,308,134.71 paid instead of 16,008,872.12. How do you put items and payments side by side per year?

- A. Join them on `order_id` and divide by the number of items
- B. Use `sum(DISTINCT amount_brl)` after the join
- C. Put the payments on the item rows in the build
- D. Drill across: sum each table on its own by the shared calendar, then join the two small results on the year (2017: 7,142,672.43 against 7,249,746.73)

**Your answer:**

**3.** In March 2018, `units_on_hand` added up over the 31 days gives 28,097. What should a monthly stock report show?

- A. 28,097, because a month is the sum of its days
- B. 28,097 divided by 100 products
- C. The level at the end of the month (899 on 31 March) or the average per day (906.4), never the sum; the units sold (1,286) and received (1,289) may be added up over the days
- D. The units sold, because stock cannot be reported

**Your answer:**

**4.** Why does `fact_stock_daily` have 60,800 rows, including the many product-days on which nothing was sold or delivered?

- A. By mistake: those rows should be deleted to save room
- B. Because every sale of the shop needs a row
- C. Because the made-up script adds random rows
- D. A periodic snapshot is dense: one row per product per day (100 × 608), so a missing row is never mistaken for an empty shelf

**Your answer:**

**5.** A buyer returns an item and 25.00 reais of a payment come back. How does `fact_payments` record it?

- A. The payment's row gets `amount = amount - 25.00`
- B. A new row with the same `order_id` and `payment_sequential`, the next `adjustment_number`, `movement = 'refund'`, amount -25.00, dated on the day the money went back; the payment's own row stays as it was
- C. The payment's row is deleted and written again
- D. The refund goes into a separate database that finance keeps

**Your answer:**

**6.** Why not write refunds over the original payments with an UPDATE?

- A. PostgreSQL cannot update numeric columns
- B. An UPDATE is slower than an INSERT
- C. A month already reported would change: March 2018 was 1,155,294.03 on 1 April and would be 1,150,343.42 today, and nobody could see what was paid and what came back; with adjustment rows March stays 1,148,494.96
- D. Because refunds are made up

**Your answer:**

**7.** Which total of the (made-up) euro payments, in reais, is right?

- A. `sum(amount_brl)`, each payment converted at its own day's rate when it was loaded: 344,249.26; the euro total at the last day's rate gives 308,936.51, and `sum(amount)` over all rows adds reais to euros
- B. The euro total times the last day's rate: 308,936.51
- C. `sum(amount)` over all rows: 15,531,986.70
- D. `amount × brl_per_unit` recomputed in every report: 344,249.94

**Your answer:**

**8.** What does the factless table `fact_home_page_features` answer that the sales alone cannot?

- A. Which products were shown on the home page and sold nothing that day: 1,572 of the 1,824 featured product-days (offers minus sales; a day without a sale has no sales row)
- B. How much money the home page made
- C. The price of each featured product
- D. Nothing: a table without measures cannot answer questions

**Your answer:**

**9.** `replay.py` loaded the accumulating snapshot 26 times, month by month, in time order. What came out?

- A. 26 copies of every order
- B. 99,441 inserts and 37,172 updates, and a table with exactly the same rows as the one loaded in one go (0 differing rows)
- C. More rows than orders, because each milestone added a row
- D. An error, because an order cannot be updated

**Your answer:**

**10.** For an order on its way, why is `delivered_date_key` -2 while `days_to_deliver` is empty (NULL)?

- A. Both should be 0
- B. Both should be NULL
- C. A key is never empty, so -2 "not yet" keeps the row in a plain join to the calendar; a measure may be empty, so averages skip open orders, which a 0 would pull down
- D. -2 days means the order is two days late

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Fact table, dimension table:** the table of events with numbers to add up / a table that describes them (customers, products, dates).
- **Grain:** what one row of a table stands for, such as "one payment".
- **Snapshot:** a picture of a state at a moment, such as the stock on the evening of one day.
- **Measure:** a number in a fact table; **additive** if its sum makes sense in every direction, **semi-additive** if not over time.

### Data engineering

**1. What are the three kinds of fact table, and when do you use each?**

*Think of a bank statement, a monthly balance and a parcel tracking page: when is a row written, and is it ever changed?*

**2. What is a factless fact table? Give an example.**

*Think of a row that says only "these things came together", and of asking what did not happen.*

**3. How do you handle refunds and corrections in a fact table?**

*Think of a month that has already been reported, and of how an accountant corrects a ledger.*

**4. Design a table for daily stock levels. Why can you not add up stock over days?**

*Think of the grain, of days with no movement, and of a bathtub's water level.*

**5. Your shop sells in several currencies. How do you store the amounts?**

*Think of two columns per amount, the rate of which day, and which totals stay right.*

**6. You need order items and payments in one report. How do you combine the two fact tables?**

*Think of an order with one item and three payments, and of a dimension both tables share.*

**7. How do you load an accumulating snapshot, and what can go wrong?**

*Think of insert-or-update, of steps that arrive out of order, and of milestones that never happen.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask them yourself. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 83 | Transaction, periodic snapshot and accumulating snapshot fact tables: what are they and when do you use each? | [Interview question 1](#answers-interview-questions), [Theory, parts 1 to 4](#1-three-shapes-of-row) and [Practice, step 3](#3-watch-the-accumulating-snapshot-move-2-min) |
| DE 91 | What is a factless fact table? | [Interview question 2](#answers-interview-questions) and [Theory, part 5](#5-the-factless-fact-table-the-row-is-the-fact) |
| DE 94 | How do you model refunds and corrections? | [Interview question 3](#answers-interview-questions) and [Theory, part 6](#6-refunds-a-new-negative-row-never-an-update) |
| DE 108 | How do you model a snapshot of warehouse stock? | [Interview question 4](#answers-interview-questions) and [Theory, part 3](#3-the-periodic-snapshot-stock-per-product-per-day) |
| DE 109 | How do you store facts in several currencies? | [Interview question 5](#answers-interview-questions) and [Theory, part 7](#7-a-second-currency-without-breaking-the-totals) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 134 | [Kinds of fact table](phase-12-data-modeling/134-kinds-of-fact-table.md) | Build | 6/10 | 9/10 | 2027-04-20 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from practice steps 1 and 3 (put the next free number in the first column):

```
| N | 134 · Kinds of fact table | Transaction (payments + made-up refunds), periodic snapshot (made-up stock, 100 products × 608 days), accumulating snapshot (99,441 orders) and factless tables for the star, checked against the shop; build 5 runs, replay 3 runs | build 7.3 s median (7.1-8.1); payments 16,008,872.12 and price + freight 15,843,553.24 to the cent; 26 monthly loads 5.0-5.2 s, 37,172 updates, 0 rows differ from the one-go load | joining the two facts on order_id: paid 20,308,134.71; stock summed over March's days 28,097 vs 899 at month end; euros at the last rate 308,936.51 vs 344,249.26 booked | `uv run python -m orbit.star.facts`; `uv run python sql/134-kinds-of-fact-table/replay.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git status` first: nothing under `data/` and no `.env` may be in the list (they are in `.gitignore`):

```bash
git status
git add -A
git commit -m "Iteration 134: Kinds of fact table"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'Grain, facts and dimensions', theory part 5. The orders on their way at midnight are a level: for one day they add up across states (the 27 states gave 3,852 on 31 March 2018), but the 31 days of March added up to 121,785, a number of orders that never existed. This page meets the same kind of measure as stock on hand.
*Why not the others:* B: a price is additive; the 27 states' prices add up to the shop's 13,591,643.70. C: an average is non-additive: it cannot be added in any direction. D: a distinct count is non-additive: the 12 months of 2017 gave 7,428 for 1,784 sellers.

**2. C.** Taught in 'Grain, facts and dimensions', theory part 2. Paying is another business process than selling: one payment belongs to one order, and 2,246 orders were paid in more than one way, so a payment does not fit on an item row, and an item does not fit on a payment row. That page left the payments to this one: here they get their own transaction fact table.
*Why not the others:* A: the two grains have different rows and different numbers (103,886 against 112,650). B: there are more payments (103,886) than orders (99,441), because some orders were paid in parts. D: a payment says nothing about products.

**3. D.** Taught in 'A star schema for the shop', theory part 5. After the customer, the dates and the status went into their dimensions, nothing about the order was left to describe, so `order_id` stayed in the fact table with no table of its own. On this page `order_id` is a degenerate dimension again, in the payments and in the fulfillment table, and the reason the two fact tables could be (wrongly) joined.
*Why not the others:* A: the junk dimension is `dim_order_profile`, the leftover flags of status and payment. B: `order_id` comes from Olist; our surrogate keys are the numbers of the key map. C: an id is never added up.

**4. B.** Taught in 'Keys', theory part 5. The two reasons differ: "the source did not say" is a problem to fix, "it has not happened yet" is normal for an order on its way. The accumulating snapshot of this page uses -2 for every milestone an order has not reached yet.
*Why not the others:* A: the special rows have no date at all. C: a foreign key needs no special row. D: the two rows have different labels and different meanings.

**5. D.** Taught in 'Keys', theory parts 4 and 8. The keys step looks the person's id up in the key map, the fact table keeps only the number, and a missing partner points to the unknown row -1. The new fact tables of this page find their `customer_key` through `dim_customer` the same way, and a check counts the unknown ones (0).
*Why not the others:* A: md5 would make hash keys, not the integer surrogate keys of the star. B: numbering in every build is what the key map exists to avoid (one new id moved all 96,096 people). C: Olist's `customer_id` is new for every order; the star's customer is the person.

**6. B.** Taught in 'Window functions: running totals', theory parts 1 and 2. `PARTITION BY account` starts a separate total for each account; `ORDER BY day` with the default frame adds the rows from the account's first day up to the current one. The stock snapshot of this page computes `units_on_hand` exactly so: a running total of received minus sold, per product, by day.
*Why not the others:* A: that is `sum(amount) OVER (PARTITION BY account)`, without `ORDER BY`. C: that would be `PARTITION BY day`. D: that is `lag(amount)`.

**7. C.** Taught in 'Joins and their traps', theory part 4. Each of the 2 item rows meets each of the 3 payment rows: 6 rows, and every price appears 3 times: (10 + 20) × 3 = 90. That fan-out is why this page never joins `fact_order_items` to `fact_payments` directly.
*Why not the others:* A: 30 is the right sum, without the join. B: 60 would mean each price twice. D: 180 would need 6 copies of every price.

**8. B.** Taught in 'Duplicates and upserts', theory part 4. `EXCLUDED` holds the new values that could not be inserted because a row with the same key was there. The accumulating snapshot of this page is loaded with exactly this: `ON CONFLICT (order_id) DO UPDATE SET stage = EXCLUDED.stage, ...`.
*Why not the others:* A: the row already in the table is the table's own name (or its alias). C: an upsert deletes nothing. D: `EXCLUDED` exists only inside the statement.

**9. C.** Taught in 'Test the pipeline', theory part 6. Unit tests check the code on fresh inputs; a data test checks what is stored after a real run. That page ran the pipeline twice on the same drop: every unit test passed, and the check of the stored rows found 347 duplicate keys. The 20 checks of this page's module are data tests of the same kind, run before the commit.
*Why not the others:* A: a spelling mistake fails a unit test at once. B: speed is measured, not tested by data rules. D: type hints are notes that a type checker reads.

**10. A.** Taught in 'Idempotency: safe to run twice', theory part 6. Randomness is harmful only when it makes two runs write different data; with a seed per day, the same day always gives the same drop. The made-up sources of this page work the same way: seeded by the row's id, they give the same rows in every run, which the test proves with fingerprints.
*Why not the others:* B: without a seed, Python's random numbers differ from run to run. C: `make_drop()` makes the real drops of that page. D: how often a job runs does not make it idempotent.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** One row per order, inserted when the order is bought and rewritten when it is approved, handed to the carrier and delivered; a date key for each milestone and the lags between them. The replay showed it: 37,172 times a load came back to a row it had already written. Updating rows is what sets this kind apart.
*Why not the others:* A: that is `fact_payments`. B: a periodic snapshot would have one row per order per day, most of them repeating the day before; ours has one row per order. C: it has measures: items, order value and five lags.

**2. D.** Sum the items (and freight) by year of purchase on their own, sum the payments by year on their own, and join the two results of three rows each on the year. Both tables point to the same calendar, so "year" means the same thing in both. The differences can then be explained: 162,591.95 of them are the 775 orders paid without items.
*Why not the others:* A: dividing by the number of items does not undo the fan-out of the payments, which repeat once per item. B: `DISTINCT` would also merge two different payments that happen to have the same amount. C: putting payments on item rows is the mixed grain that 'Grain, facts and dimensions' warned against.

**3. C.** Units on hand is a level (semi-additive): it adds up across products on one day, but not over days. A month shows its last level (899), its average (906.4) or its highest. The flows of the same table, units sold and received, are additive and may be summed over the days.
*Why not the others:* A: no shelf ever held 28,097 units. B: dividing by the products still adds 31 levels together. D: stock can be reported; that is what the table is for.

**4. D.** The grain is "one product per day", and every product has a row on every day of the period: 100 × 608 = 60,800. A row with 0 received and 0 sold still carries the level, so a report never has to guess whether a missing row means "nothing happened" or "nothing left".
*Why not the others:* A: deleting them would make the level disappear on quiet days. B: the sales are in `fact_order_items`; here a day's sales are one number. C: the made-up script makes up deliveries; the rows come from the calendar.

**5. B.** An adjustment row: the payment keeps adjustment 0, the refund is adjustment 1 with a negative amount on its own day, so the payment's month keeps its gross and the refund lands in the month it happened. The checks prove that no payment is refunded more than it paid.
*Why not the others:* A: that is the UPDATE this page avoids. C: deleting and rewriting loses the history in the same way. D: one fact table holds both, so the net is one `sum()`.

**6. C.** An UPDATE moves money back into a month that is already closed and reported, and erases what was paid. Adjustment rows keep every movement in the month it happened: March 2018 is 1,148,494.96 on 1 April and today. A ledger is corrected the same way: by a new line, never by erasing.
*Why not the others:* A: PostgreSQL updates numeric columns without trouble. B: speed is not the reason; history is. D: real refunds need the same care; the made-up ones only show it.

**7. A.** Each payment was converted once, when it was loaded, at the rate of its own day, and the reais are stored: 344,249.26, part of the shop's 16,008,872.12. A different rate (the last day's) rewrites history; adding `amount` mixes two currencies; recomputing from rounded euros drifts by cents.
*Why not the others:* B: the last day's rate (3.3451) is not the rate at which the money was received: 35,312.75 reais too little. C: 15,531,986.70 adds reais and euros as if they were one money. D: 1,498 rows come back a cent or two off, 0.68 reais in all.

**8. A.** The factless table records what was offered (a coverage table); the stock snapshot records what sold. A LEFT JOIN from the offers keeps the product-days with no sale: 1,572 of 1,824. Neither table alone can say it.
*Why not the others:* B: the table has no money; the sales do. C: prices live in the item facts. D: the rows themselves are the facts; counting them answers questions.

**9. B.** Each order is inserted once, in the month it was bought, and its row is rewritten whenever a later load finds a new milestone. After the last load, the replayed table and the one-go table have the same 99,441 rows: replaying the milestones in time order ends where loading everything at once does.
*Why not the others:* A: the primary key (`order_id`) allows one row per order. C: milestones update the row; they never add one. D: updating is the point of an accumulating snapshot.

**10. C.** -2 is the calendar's "not yet" row: the key is never NULL, so a plain join keeps the order. The lag cannot be measured yet, so it stays NULL, and `avg(days_to_deliver)` skips it; a 0 would claim the order arrived instantly and pull the average (12.6 days) down.
*Why not the others:* A: 0 days to deliver is a false measurement. B: a NULL key drops the row from a plain join ('Keys'). D: -2 is a key, not a number of days.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. What are the three kinds of fact table, and when do you use each?

- **Transaction fact table:** one row per event at the moment it happens, never updated; sparse (no event, no row); additive measures. The default and the most flexible: sales lines, payments, clicks. Ours: `fact_payments` (103,886 payments) and `fact_order_items`.
- **Periodic snapshot:** one row per entity per period (day, month), written at the end of each period, dense (a row even with no activity); levels (**semi-additive**: never sum over time) plus the period's flows. Use it for states: stock, balances, open tickets, subscribers. Ours: stock of 100 products × 608 days; March's levels summed to 28,097 against 899 at month end.
- **Accumulating snapshot:** one row per instance of a process with a defined start, standard steps and an end; a **date key per milestone**, **lag** measures, rows **updated** as milestones happen. Use it for pipelines: order fulfillment, claims, hiring. Ours: 99,441 orders; 26 monthly upserts made 37,172 updates and ended identical to a one-go load.
- **How to choose:** start from the question. "How much, by anything?" → transaction. "How much was there at the end of each period?" → periodic. "Where is each case and how long does each step take?" → accumulating. They often coexist on the same process, sharing conformed dimensions.
- Plus the **factless** variant (keys only) for events without numbers and coverage.

#### 2. What is a factless fact table? Give an example.

- A fact table with **foreign keys and no measures**: the row itself records that the dimensions met. You count rows.
- **Event kind:** a student attends a class on a day; a customer views a product; an employee badges into a building.
- **Coverage kind:** everything that could happen: products on promotion each day, products shown on the home page, students enrolled in a class. Combined with an activity table it answers **what did not happen**: coverage minus activity. Ours (made up): 1,824 featured product-days, of which 1,572 sold nothing, found with a LEFT JOIN from the coverage table to the sales.
- Why not a flag on the sales table: a day without a sale has no sales row, so "featured and not sold" cannot be found there.

#### 3. How do you handle refunds and corrections in a fact table?

- **Never UPDATE or DELETE a posted fact.** Insert an **adjustment row**: the same keys as the original, a negative amount (or a reversal of the whole row plus a corrected row), dated on the day of the correction, with a type such as `refund` and an adjustment number in the key.
- **Why:** reported periods stay closed (our March 2018 would have changed by 4,950.61 after it was reported); the history of gross, refunds and net stays visible; loads stay append-only and replayable; reconciliation with the source keeps working (our gross is still the shop's 16,008,872.12).
- **Report both ways:** by the date of the movement (net per month, which can go negative: our September 2018) and, when needed, refunds joined back to their original payment (by the original's keys) for "refund rate of March's sales".
- **Guard rails:** a check that no payment is refunded beyond what it paid; a reason (a dimension) for each adjustment.
- Exception: an accumulating snapshot is updated by design; a correction there is a re-run of its load.

#### 4. Design a table for daily stock levels. Why can you not add up stock over days?

- **Grain:** one row per product (per warehouse) per day: a **periodic snapshot**. Keys: product, warehouse, date. Measures: units on hand at the end of the day (level), units received, units sold or shipped (flows), maybe the value at cost.
- **Dense:** a row for every product every day, also with no movement, so a missing row is never read as "empty" (ours: 60,800 rows = 100 × 608).
- **Semi-additive:** units on hand add up across products and warehouses on one day, never across days; for a month take the last day, the average or the maximum. Ours: 28,097 summed over March against 899 on 31 March and 906.4 on average. Flows are additive.
- **How to build it:** take the level from the stock system each night, or compute it as a running total of the movements (ours: received − sold by day), and check the identity "today = yesterday + in − out" on every row.
- **Size:** products × days grows fast; keep daily rows for a while and monthly rows (last day) for older periods, or only for the products a warehouse holds.

#### 5. Your shop sells in several currencies. How do you store the amounts?

- **Two columns per money measure:** the amount in the **transaction currency** and in one **reporting currency**, plus a **currency dimension** and the rate used (Kimball's rule). Ours: `amount`, `currency_key`, `brl_per_unit`, `amount_brl`.
- **Convert once, at load,** at an agreed rate: usually the rate of the transaction's day, from a daily rate table (ours: `fact_exchange_rates`). Store the result; do not recompute in reports: rounding drifted 0.68 reais over 2,087 payments when we multiplied back.
- **Totals:** sum the reporting column for everything (ours: 344,249.26 reais of euro payments); sum the transaction column only within one currency; never add amounts across currencies, and never convert history at today's rate (ours: 35,312.75 too little).
- **Refunds in a foreign currency** give back the same foreign amount at the refund day's rate: an exchange gain or loss (ours: 48.43 reais) that finance books.
- If several reporting currencies are needed, add a column per reporting currency, or a conversion table joined at query time with the transaction date.

#### 6. You need order items and payments in one report. How do you combine the two fact tables?

- **Not by joining them on the order id:** an order with 1 item and 3 payments gives 3 rows; over the shop, paid became 20,308,134.71 instead of 16,008,872.12 (fan-out).
- **Drill across:** aggregate each fact table separately to the same grain of a **conformed dimension** (year, month, customer state), then join the small results on that dimension's values. Ours: per year 2017, items and freight 7,142,672.43, paid 7,249,746.73.
- **Explain the differences:** they are real (orders paid without items: 775, 162,591.95; interest on installments), not join errors.
- If one number must live at the other's grain (revenue by category as paid), **allocate** it by a written rule and round so each order still adds up.

#### 7. How do you load an accumulating snapshot, and what can go wrong?

- **Load:** each run selects the processes that started or reached a milestone since the last run and **upserts** them by the process key (`INSERT ... ON CONFLICT DO UPDATE`, or `MERGE`): new rows inserted, existing rows rewritten with their new milestone keys and lags.
- **Prove it:** a replay in time order must end identical to a one-go rebuild (ours: 26 monthly loads, 0 rows differing).
- **Not-yet milestones:** a "not yet" date key (-2), never NULL; lags NULL until both ends exist.
- **What goes wrong:** steps out of order in the source (ours: 1,334 handed to the carrier before approval, 23 delivered before the carrier): keep them, flag them, count them in a data test; processes that never finish (canceled orders have no cancel date in Olist): add an end milestone or a status; late corrections of a milestone: the upsert rewrites it; a growing table of open rows: archive finished ones if needed.
- It is the one fact table that is updated, so it costs more to load and cannot be appended blindly.

---

<!-- nav:start -->
**Previous:** [133 · The right version at the right time](133-the-right-version-at-the-right-time.md) · **Next:** [135 · Many-to-many and hierarchies](135-many-to-many-and-hierarchies.md) · [Phase 12: Tables built for questions](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 29 iterations)
<!-- nav:end -->
