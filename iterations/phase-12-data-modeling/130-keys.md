# 130 · Keys

`DE` · `Build` · [Phase 12: Tables built for questions](README.md) · 30 minutes

**Goal:** give every row of the shop's star schema a key that we control. Replace the source's 32-character ids in the fact table with small whole numbers that the warehouse hands out and remembers in a key map, so that the same customer keeps the same number in every build; give every dimension an "unknown" row, so that a fact row whose partner is missing is kept instead of lost; and check that every key of the fact table finds its row. Measure what the four kinds of key cost on the shop (text, hash, 64-bit hash, integer), show how a counter leaves holes, and watch the keys stay put when a new customer arrives, when the source renames a seller and when a seller goes missing.

**You will learn:** what natural, business, surrogate and hash keys are, and which one each table of a warehouse uses; three oddities of the real Olist ids that show why a warehouse does not trust them; what the width of a key costs in a fact table and its indexes, measured; how to hand out surrogate keys so that they never move (a key map, and why not a sequence); what an unknown member is and why a fact table should have no NULL keys; why the calendar keeps its "smart" YYYYMMDD key; how to check referential integrity with foreign keys and with a query; and why the next page needs one surrogate key per version of a customer while the business key stays.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **uv:** the tool that installs Python and the libraries the project needs; `uv run ...` runs a command with them ('Setup and first LLM call').
- **The star schema:** the shop's analytical model in the schema `star` of the PostgreSQL database: one **fact table**, `fact_order_items` (one row per order item, 112,650 rows, with price and freight), and **dimension tables** around it that describe the items (`dim_customer`, `dim_product`, `dim_seller`, `dim_date`, `dim_order_profile`). `uv run python -m orbit.star.build` builds it ('A star schema for the shop').
- **Primary key, foreign key:** the column(s) whose value names exactly one row of a table; a column whose values must exist as the primary key of another table ('Keys and normal forms').
- **NULL:** the database's mark for "no value here". `NULL = anything` is never true, so a row with NULL in a join column finds no partner ('NULL: the value that is not there').
- **Hash function, md5:** a function that turns any text into a fixed-length code, always the same for the same text; md5 gives 128 bits, written as 32 characters ('Duplicates and upserts').

> **From Kenji, head of the machine learning platform:** My team saves features for every customer under the star's customer number, and next month we start keeping a year of them. Today that number is Olist's 32-character id, and the shop has already given one person a new id for every order. Please give every customer, product and seller a number that we own and that never changes when the star is rebuilt, and make sure that an order whose customer we cannot find is still counted, not silently dropped.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Give the star its keys, look at them, test their stability, measure | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what this page builds on: the star itself ('A star schema for the shop'), keys ('Keys and normal forms'), upserts ('Duplicates and upserts'), NULL in joins ('NULL: the value that is not there') and the grain ('Grain, facts and dimensions'); three go further back, to 'Inside a Parquet file', 'Idempotency: safe to run twice' and 'Drill: count things with Python'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 130` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **table** holds rows (records) and columns (kinds of values); a **key** is a column whose value names one row; a **query** is a question written in SQL, the language of databases.

**1.** *(review: 'A star schema for the shop')* In the first build of the star, what does `delivered_date_key` (the fact table's key to the calendar for the day of delivery) hold for an item whose order never arrived?

- A. NULL (no value): 2,454 items of 2,190 orders have no delivery date key
- B. 0, the build's mark for "no date"
- C. The promised delivery date instead
- D. 99991231, a date far in the future

**Your answer:**

**2.** *(review: 'A star schema for the shop')* How did the build give the 49 rows of the junk dimension `dim_order_profile` (one row for each combination of status, payment types and installments that occurs) their keys 1 to 49?

- A. With `row_number()` in the alphabetical order of the combinations, so a new combination next month would renumber the rows after it
- B. It copied Olist's own numbers for the combinations
- C. It took the md5 of each combination
- D. It drew random numbers, again in every build

**Your answer:**

**3.** *(review: 'Keys and normal forms')* How did that page tell a **natural key** from a **surrogate key**?

- A. A natural key is always a number, a surrogate key always text
- B. A natural key exists in the real world (a country code, a passport number); a surrogate key is made up only to name rows, such as Olist's long `order_id` values; surrogate keys never change and are short to join on, natural keys mean something but can change
- C. They are two names for the same thing
- D. A natural key is the primary key of a table, a surrogate key is a foreign key

**Your answer:**

**4.** *(review: 'Duplicates and upserts')* A job stores incoming messages with `INSERT ... ON CONFLICT (order_id, version) DO NOTHING`. One message arrives a second time. What happens?

- A. The insert fails with `duplicate key value violates unique constraint`, and the job stops
- B. The second copy replaces the first one
- C. The row that is already there stays; the copy is skipped quietly, nothing is inserted, and there is no error
- D. Both copies are stored, and a later job must remove one

**Your answer:**

**5.** *(review: 'Inside a Parquet file')* How does **dictionary encoding** shrink a column of a Parquet file (a file format that stores data column by column)?

- A. It sorts the column and deletes the repeated values
- B. It compresses every value on its own with gzip
- C. A dictionary page lists each different value once, and the data pages hold, for every row, a small whole number: its code, the value's position in the dictionary
- D. It keeps only the first row of each page

**Your answer:**

**6.** *(review: 'A star schema for the shop')* When PostgreSQL joins two tables on `=` and no index helps, the plan often shows a **hash join**. What does a hash join do?

- A. It sorts both tables by the join column and walks through them side by side
- B. It compares every row of one table with every row of the other
- C. It reads the primary key index of both tables
- D. It builds a lookup table in memory (a hash table) from one side of the join, then looks up every row of the other side in it

**Your answer:**

**7.** *(review: 'Idempotency: safe to run twice')* A job is **idempotent** when running it again leaves exactly what one run leaves. How did that page prove that its job was idempotent?

- A. It ran the job once and checked that there was no error
- B. It read the code carefully
- C. It started two runs at the same moment
- D. It ran the job, took fingerprints (checksums) of everything it wrote, ran it again, ten more times, and compared: the fingerprints were the same

**Your answer:**

**8.** *(review: 'Grain, facts and dimensions')* What did that page decide for the shop's central fact table, and hand on to the star?

- A. One row per order, with the payments on it
- B. The grain "one order item", and only measures that are true at that grain (price, freight); what an order paid belongs to the order, not to its items
- C. One row per day, with the day's totals
- D. One row per payment

**Your answer:**

**9.** *(review: 'Drill: count things with Python')* Why does a Python dictionary find a key in about the same time with 10 keys or 10 million?

- A. It keeps its keys sorted and searches them by halving
- B. It computes a hash of the key, which says in which slot the key lives (the hash modulo the number of slots), and then compares one or two keys there
- C. It remembers the keys asked for most recently
- D. It reads all its keys at once, in parallel

**Your answer:**

**10.** *(review: 'NULL: the value that is not there')* `JOIN star.dim_date AS d ON d.date_key = f.delivered_date_key` (an inner join) meets a fact row whose `delivered_date_key` is NULL. What happens to that row?

- A. It joins to every row of the calendar
- B. It joins to the first row of the calendar
- C. The query stops with an error
- D. `NULL = anything` gives "unknown", never true, so the row finds no partner and the inner join drops it; a LEFT JOIN would keep it

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

The four kinds of key, why the source's ids are not good enough, what a key costs, how to hand out keys that never move, the "unknown" row, the one smart key we keep, how to check that every key finds its row, and what changed in the star. Every new word is explained the first time it appears. Every number comes from our copy of the shop on this server, from the commands of the practice.

### 1. Four kinds of key

A **key** is a column (or a few columns) whose value names exactly one row. A warehouse meets four kinds, and an interviewer expects you to keep them apart:

- A **natural key** comes from outside the warehouse: from the real world (a country code, a passport number) or from the system the data comes from (Olist's `product_id`). Inside Olist, the 32-character ids are made up by Olist's own software; for our warehouse they arrive from outside, so for us they are natural keys. People also call them **source keys**.
- A **business key** is the id by which the business itself knows a thing, the one people type, print and talk about: an order number on a receipt, a product code on a shelf. It is the id that stays the same when a row is copied, corrected or versioned. In our star the business keys are the natural keys the build already chose: `customer_unique_id` for a person, `product_id`, `seller_id`. (Not Olist's `customer_id`: that one is new for every order, so it names an order's copy of a customer, not a customer.)
- A **surrogate key** is a number the warehouse makes up only to name a row: `customer_key` 1, 2, 3 ... It means nothing, it is short (an `integer` is 4 bytes), the warehouse alone hands it out, and it is never reused. Think of the number on a coat-check ticket: it says nothing about the coat, but it finds it, and two coats never get the same number on the same evening.
- A **hash key** is computed from the business key by a hash function: `md5(customer_unique_id)`. The same id always gives the same hash, in every system and every run, without asking anyone. Data Vault 2.0 uses hash keys for this reason ('Kimball, Inmon and Data Vault' builds a small vault with them).

The rule of thumb that Kimball's group writes down (see Read more): **every dimension gets an integer surrogate key as its primary key; the business key stays in the dimension as an ordinary column; the fact table holds only the surrogate keys.** The one exception is the calendar (part 6). The first build of our star broke that rule on purpose to stay short: its dimensions were keyed by the source's ids, and so was the fact table. This page repairs it.

### 2. Why the source's ids are not good enough

A source system makes its ids for its own needs, not ours. The shop's own data shows three ways that goes wrong (all real; the queries are in `look.sql`, practice step 2):

- **A new id for the same thing.** Olist gives a person a new `customer_id` for every order: **99,441 ids for 96,096 people**. A warehouse keyed by `customer_id` would count 99,441 customers.
- **One id for several things.** `order_reviews` has 99,224 rows but only 98,410 different `review_id` values: **789 review ids** sit on two or three orders each (1,603 rows). In every case it is one person, one score and one text, copied onto orders placed seconds apart (review `00130cbe...` is on two orders bought at 18:01:08 and 18:01:10 on 2 February 2018). A table of reviews keyed by `review_id` would refuse those rows or merge two orders' reviews.
- **Probably the same thing under several ids.** **431 groups of products** (1,025 product ids) have the same category, name length, description length, number of photos, weight and size, and **429** of those groups are sold by a single seller: most likely one item listed again, or in several colors. Olist publishes no product names, so we cannot prove it, and that is the point: the warehouse cannot know when the source will start or stop treating two ids as one thing.

Other systems add more: ids that are **reused** after a thing is deleted (an employee number given to a new person), ids that **change** when the company moves to new software, two source systems that both have a customer "1001" who are two different people. Whatever the source does, a surrogate key gives the warehouse one number per thing that it alone controls. When the source changes its mind, the warehouse changes one row of a lookup table, not every fact.

And the width. A 32-character text takes **33 bytes** in PostgreSQL (32 for the characters and 1 for its length); an `integer` takes 4. The fact table repeats three such ids on every one of its 112,650 rows.

### 3. What a key costs, measured

`measure.py` (practice step 5) copied the fact table and three dimensions four times, each with another kind of key in the three key columns, and gave every copy the same indexes: its primary key and one index on each key column. (An **index** is a sorted copy of a column with pointers to the rows, 'Indexes and query plans'.)

| Key in the three key columns | Fact table | Bytes per row | Its 3 key indexes | All its indexes | 3 dimensions |
|---|---|---|---|---|---|
| text: the source's id (natural key) | 22.5 MB | 200 | 9.6 MB | 16.2 MB | 17.6 to 18.0 MB |
| uuid: md5 of the id, in 16 bytes (hash key) | 16.8 MB | 149 | 5.9 MB | 12.6 MB | 11.9 MB |
| bigint: a 64-bit hash of the id, 8 bytes | 14.7 MB | 130 | 4.7 MB | 11.4 MB | 10.1 MB |
| integer: our surrogate key, 4 bytes | **12.6 MB** | **112** | **4.7 MB** | **11.4 MB** | **8.9 MB** |

**Reading the numbers.** The rows shrink exactly by the bytes the keys save. Text to integer: each key goes from 33 to 4 bytes, so a row saves 3 × (33 − 4) = 3 × 29 = 87 bytes; measured, 200 − 112 = 88. Text to uuid: 3 × (33 − 16) = 51; measured, 200 − 149 = 51. The indexes of `integer` and `bigint` are the same size: an entry of a PostgreSQL index is padded to a multiple of 8 bytes, so a 4-byte key takes as much room as an 8-byte one there.

**Speed.** The same three joins, timed in turns on all four copies (medians of 9 runs, four runs of the script):

| Query | text | uuid | bigint | integer |
|---|---|---|---|---|
| Three joins, a count and a sum | 97 to 107 ms | 80 to 87 ms | 80 to 88 ms | **75 to 83 ms** |
| Three joins and a GROUP BY over 4,700 groups | 268 to 278 ms | 250 to 261 ms | 248 to 254 ms | **243 to 252 ms** |

Integer keys made the joins about 20 to 25% faster than text keys; in a real report, where grouping and adding up take most of the time, the gain shrank to about 10%. All four copies gave identical answers.

**On the real star.** After this page's step, `fact_order_items` takes **19.0 MB instead of 31.4 MB**, 40% less. But the whole schema grew, from 52.6 MB to 65.0 MB: the key map (part 4) takes 22.1 MB, and each dimension now keeps both the source's id (with an index that keeps it unique) and the new number (with the primary key index), so `dim_customer` grew from 14.0 to 16.4 MB. Where is the break-even? Each fact row saves (31.4 − 19.0) MB / 112,650 rows ≈ **110 bytes**; the extra tables cost 22.1 + 2.4 + 0.3 = 24.8 MB. Read it out loud: "break-even rows = extra megabytes divided by bytes saved per row": 24,800,000 / 110 ≈ **225,000 fact rows**, twice the shop's items. Our shop is small and its dimensions are almost as long as its fact table (96,096 people for 112,650 items); a real warehouse has many fact rows per customer, and several fact tables that point to the same dimensions, so the saving wins there by far. **Size is the smaller reason for surrogate keys; control is the bigger one.**

### 4. Handing out keys that never move

A surrogate key is only useful if a thing keeps its number. Kenji's saved features, a dashboard bookmark, a fact table that is loaded a little every night instead of rebuilt: all of them point at numbers. If a rebuild hands out new numbers, they all point at the wrong rows, silently.

**The obvious way, a counter, leaves holes.** PostgreSQL's counter is a **sequence**: `nextval()` gives 1, 2, 3 ...; an **identity column** (`GENERATED ALWAYS AS IDENTITY`) uses one to number new rows. Its documentation warns that a number it handed out is never given back, even when the transaction that took it is rolled back, so that two transactions never wait for each other. We measured what that means (practice step 5):

- Load the 96,096 people: keys 1 to 96,096. Send the same people again, as a nightly job would, with `INSERT ... ON CONFLICT DO NOTHING`: 0 rows inserted, but the next new person gets key **192,193**, not 96,097. The insert took a number for every row it tried, also the rows it then skipped.
- A load of 1,000 rows that fails and is rolled back: the next new person gets **193,194**. The 1,000 numbers are gone.

Holes are harmless in themselves, but they make keys depend on history: the same data built in two databases, or once after a failed night, gets different keys.

**Our way: a key map.** The new module [`src/orbit/star/keys.py`](../../src/orbit/star/keys.py) keeps a table `star.key_map` with one row per business key it has ever seen: `(dimension, business_key, surrogate_key)`, such as `('customer', 'b7d76e11...', 1)`. The build never deletes it (it deletes only its own six tables). Each run of `orbit.star.keys`:

1. Finds the business keys of each dimension that the map does not know yet (`WHERE NOT EXISTS`, an **anti-join**: keep the rows that have no partner).
2. Numbers them after the highest number so far: `highest + row_number()`, in the order in which the ids first appear in the facts (the first purchase day), and for ties in the order of the ids themselves. So customer 1 is the person behind the shop's first order in our data, on 4 September 2016, from Boa Vista (RR).
3. Gives every dimension row the number the map holds for its id, and every fact row the numbers of its dimension rows.

The rule, in one line: **a known id keeps its number; a new id gets the highest number plus one.** Worked example: the map knows 96,096 people; tomorrow two new people arrive, one first seen on 1 September, one on 2 September: they get 96,097 and 96,098, even if their ids sort before everybody else's. The map is locked while a run hands out numbers, so two runs at the same time cannot give out the same number.

What we checked (practice step 4):

- **Built again on the same data:** the key map and the fact table were identical (fingerprints `9bc1db7a...` and `11ade31e...`, where a **fingerprint** is an md5 of all the rows; one changed value changes it completely).
- **Built from nothing:** after `DROP SCHEMA star CASCADE` (which deletes the key map too), the build and the keys gave the same fingerprints again, because the order "first day, then id" depends only on the data. With a sequence, a failed run in between would have shifted every number.
- **Made up: a new person orders**, with the id `00000000...` (it sorts before every real id) and a combination the shop never had (status `approved`, paid by `boleto`, not in installments). Key map: **0 of 132,191 keys moved**; the person got 96,097 and the combination 50. Two ways without memory did much worse: the build's own numbering of the order profiles (alphabetical) gave **all 49** profiles another number, and numbering people in the order of their ids moved **all 96,096** people. In both cases every one of the 112,650 fact rows would have pointed elsewhere.
- **Made up: the source renames a seller** (seller `3504c0cb...`, 53 items, gets a new id, as after a move to new software). Built without telling the map, the new id is a new business key and gets a new number, **3,096** instead of **1,023**: one seller, two numbers in history. Told first, with `register_alias()`, the new id is written into the map with the old number, and the seller keeps **1,023**. Two business keys may point to one surrogate key on purpose; that is why the map has no rule against it.

Two honest costs. The map is the memory of the keys: lose it, and the numbers are rebuilt from the data (the same numbers if the data are the same, other numbers if old ids have disappeared from the source in between). And it takes room (22.1 MB here). In a warehouse whose dimensions are never dropped, the dimension table itself is the memory; our build rebuilds every dimension from scratch, so the memory needs a table of its own.

### 5. The unknown member: no NULL keys in a fact table

What should a fact row hold when its partner is missing? An order whose customer has not arrived yet, an item whose product is not in tonight's product file. NULL is the wrong answer: a plain JOIN to the dimension drops the row (NULL never equals anything), and the totals quietly shrink.

The answer is an **unknown member**: one extra row in every dimension, with key **-1** and the label `unknown` in its text columns. The fact row points there. A plain JOIN keeps it, a report shows a group called "unknown", and the totals stay complete. Kimball's group says it in one line: nulls must be avoided in the fact table's foreign keys; the dimension needs a default row for the unknown or not-applicable case.

The real data have one such case. **2,454 items** (of 2,190 orders that were canceled or never arrived) have no delivery date; the first build stored NULL. "Revenue per month of delivery" with a plain JOIN to the calendar dropped them: **370,748.59 reais**. Now `delivered_date_key` is **-2**, a calendar row labeled `not yet`, and the same report ends with a row `not yet | 2454 | 370748.59` and adds up to the shop's **13,591,643.70**. We use two special rows in the calendar because the reasons differ: "the source did not say" (-1, unknown) is a data problem; "it has not happened yet" (-2) is normal for an order on its way. A report may want to show them apart.

Customers, products and sellers are never missing in the real data: the shop's own foreign keys forbid it. So practice step 4 makes a case up, labeled: back on the real data, seller `3504c0cb...` is deleted from the seller dimension, as if tonight's seller file were late. Its **53 items (2,349.94 reais)** then point to seller -1, the revenue through a plain JOIN to `dim_seller` is still 13,591,643.70, and no key is left without a row. With NULL instead, that JOIN would have lost all 53 items. (When the seller arrives later, its items should move to its real row: 'The right version at the right time' handles such late arrivals.)

Why negative numbers? Real surrogate keys start at 1 and real date keys are eight-digit dates, so -1 and -2 can never collide with them, and a filter such as `purchase_date_key BETWEEN 20170101 AND 20171231` never picks them up. Some teams use 0 for "unknown"; any value works if it is fixed, documented and outside the range of real keys.

The unknown row has a label wherever it can (`city = 'unknown'`) and NULL only where no label fits: the source id itself (there is none), numbers such as the product's weight, and a true-or-false column such as "paid in installments".

### 6. The one smart key we keep: the calendar

A **smart key** is a key whose value means something, such as the date key 20171124 for 24 November 2017. Smart keys are usually a bad idea: a meaning can change, and then the key must change. The calendar is the exception, and Kimball's group names it: the date dimension "is exempt from the surrogate key rule". Our decision: **`dim_date` keeps its YYYYMMDD keys.** Why:

- **A day never changes and no source renames it.** The calendar is made by the build itself from a formula, so there is no outside id to protect against.
- **It is readable and sorts in time order**, and a fact row can be read without a join: `purchase_date_key = 20171124` is Black Friday.
- **It is the same number in every build and every warehouse**, so no key map is needed for it.
- **It allows splitting a big fact table by ranges of days** (partitions, 'Indexes and query plans'), because the order of the keys is the order of the days. Kimball's group gives this reason.

One warning comes with it, from the same source: filter and group by the calendar's columns (`d.year_month`, `d.is_holiday`), not by arithmetic on the key. `purchase_date_key / 100` gives the month only for real days; for the special rows -1 and -2 it gives nonsense.

### 7. Referential integrity: every key finds its row

**Referential integrity** means that every key in the fact table names a row that exists in its dimension. An **orphan** is a fact row whose key has no such row; in a report it either disappears (inner join) or shows up blank (left join). We check it two ways:

- **Foreign keys.** The new fact table has a foreign key on each of its seven key columns, so PostgreSQL refuses an orphan at the door. As in the first build, they are added after the insert.
- **A check query**, one per key column, which the module runs before it commits:

```sql
SELECT count(*)
FROM star.fact_order_items AS f
LEFT JOIN star.dim_seller AS d ON d.seller_key = f.seller_key
WHERE d.seller_key IS NULL;   -- fact rows without a seller row: must be 0
```

Read it: "keep every fact row; where the seller is missing, the seller's columns are NULL; count those rows". Why both? Many warehouses that store data by column (BigQuery, Snowflake, Redshift, 'Row store or column store?') accept foreign keys as documentation but do not enforce them. There, the query is the only guard, and it becomes a data test that runs after every load. The module also checks that every dimension's key equals its number in the key map, and repeats the reconciliation of the first build: the same 112,650 items, the same revenue and freight to the cent, the same 96,096 people, 32,951 products and 3,095 sellers (not counting the unknown rows). If any check fails, everything is rolled back.

### 8. What changed in the star, and what comes next

The keys come from a module of their own, run after the build:

```bash
uv run python -m orbit.star.build   # the star with the source's ids, as before (unchanged)
uv run python -m orbit.star.keys    # the same star with our keys
```

In one transaction, `orbit.star.keys` fills the key map, looks up the keys of every fact row (in a staging table), makes each dimension again with its surrogate key as the first column and an unknown row, adds the special rows to the calendar, makes the fact table again with only our keys, adds the foreign keys and runs the checks. Replacing the source's ids in incoming fact rows by lookups like this is what Kimball calls the **surrogate key pipeline**. A second run finds the keys there and does nothing; after every new build it must run again (the build deletes and remakes its tables). The build itself did not change, so 'A star schema for the shop' still works as written; but its practice queries join on the source's ids, so after the keys they need our keys: [`questions.sql`](../../sql/130-keys/questions.sql) has two of them rewritten, and the tests prove that the answers are identical.

| | First build | With our keys |
|---|---|---|
| Fact table's keys | 3 texts of 32 characters, a junk-dimension number 1 to 49, 3 date keys | 4 integers from the key map, 3 date keys |
| `delivered_date_key` of an order on its way | NULL | -2, "not yet" |
| Dimension primary keys | the source's ids | `customer_key`, `product_key`, `seller_key`, `order_profile_key`; the source's id stays, unique |
| Extra rows | none | one unknown row (-1) per dimension; -1 and -2 in the calendar |
| A new combination of status and payment | renumbers the profiles | gets the next number; nothing else moves |
| `fact_order_items` | 31.4 MB | 19.0 MB |

**Thinking ahead: one key per version.** The next page, 'History: slowly changing dimensions', keeps every address a person had, each with the dates it was valid: person `d44ccec1...` will have three rows, for SP, SC and CE. Then the business key `customer_unique_id` repeats on three rows and can no longer be the primary key. Each **version** needs its own surrogate key, and an order points to the version that was true on its day. That is exactly why the business key is an ordinary column now and the primary key is a number that means "this row": today one row per person, tomorrow one row per version of a person, with the same column names. The key map is ready for it: a version can be registered under a business key that names the version (the person and the day the version starts) and gets the next number like any new id. Kimball also suggests a **durable key** for that case: one number per person that never changes across versions; the person's first number in our map can play that role.

### Key terms

| Term | Meaning |
|---|---|
| **Natural key** | A key that comes from outside the warehouse: the real world or the source system, such as Olist's product_id |
| **Business key** | The id by which the business knows a thing, the one that stays when a row is copied or versioned, such as customer_unique_id |
| **Surrogate key** | A number the warehouse makes up only to name a row, short, never reused, such as customer_key 22806 |
| **Hash key** | A key computed from the business key with a hash function, such as md5(customer_unique_id); the same everywhere without a lookup |
| **Smart key** | A key whose value means something, such as the date key 20171124; kept only for the calendar |
| **Key map** | A table that remembers which surrogate key was given to which business key, so that a thing keeps its number in every build |
| **Durable key** | One number per real thing (a person) that never changes, even when the thing gets several versions with their own surrogate keys |
| **Sequence** | PostgreSQL's counter behind identity columns; a number it hands out is never given back, so it leaves holes |
| **Unknown member** | One extra row in a dimension, key -1, labeled unknown, where fact rows whose partner is missing point instead of NULL |
| **Referential integrity** | Every key in the fact table names a row that exists in its dimension |
| **Orphan** | A fact row whose key finds no row in its dimension |
| **Surrogate key pipeline** | The loading step that replaces the source's ids in fact rows by the dimensions' surrogate keys, through lookups |

### Common mistakes

- Using the source's ids as the warehouse's keys "because they are already unique": the source decides when they change, repeat or split (99,441 customer ids for 96,096 people; 789 review ids on several orders).
- Numbering a dimension with `row_number()` over all its rows in every build: one new id that sorts early moves every number (all 96,096 people in our test), and every saved reference points at the wrong row.
- Expecting an identity column to give 1, 2, 3 without holes: `ON CONFLICT DO NOTHING` took 96,096 numbers for nothing, and a rolled-back load kept its 1,000.
- Deleting the key map with the tables it serves. It is the memory of the keys; the build never touches ours.
- NULL in a fact table's key columns: a plain JOIN drops the rows (2,454 items and 370,748.59 reais in the delivery-month report).
- One "unknown" for every reason: "the source did not say" and "it has not happened yet" are different, and reports may want them apart.
- Giving the unknown row a key that a real row can get (such as 1), or a date key that falls inside a date range.
- Filtering by arithmetic on a smart date key (`purchase_date_key / 100`) instead of the calendar's columns: it breaks on the special rows.
- Throwing away the business key once the surrogate key exists: without it, nobody can find a source row's dimension row, and the next build cannot give it its old number.
- Trusting foreign keys alone: many column-store warehouses do not enforce them. Keep an orphan check that runs after every load.
- Choosing hash keys for size or speed: they are 4 times wider than an integer here, and their random order spreads inserts all over an index. Choose them when several systems must agree on keys without sharing a lookup table.

### Read more

- Kimball Group, [*Dimension surrogate keys*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/dimension-surrogate-key/): the rule, its reasons (versions over time, several sources) and the exception for the date dimension, in one paragraph.
- Kimball Group, [*Natural, durable, and supernatural keys*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/natural-durable-supernatural-key/): the rehired employee whose number changes, and the durable key.
- Kimball Group, [*Nulls in fact tables*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/fact-table-null/) and [*Calendar date dimensions*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/calendar-date-dimension/): the default row instead of a NULL key, and the YYYYMMDD key with its special row.
- Ralph Kimball, [*Surrogate keys*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/surrogate-key/) (1998): the original argument, including the lookups that replace every incoming natural key.
- PostgreSQL docs, [*Sequence manipulation functions*](https://www.postgresql.org/docs/current/functions-sequence.html): the caution box on why `nextval` never gives numbers back, also with `ON CONFLICT`.
- Wikipedia, [*Surrogate key*](https://en.wikipedia.org/wiki/Surrogate_key) and [*Natural key*](https://en.wikipedia.org/wiki/Natural_key): the definitions and the usual arguments on both sides.
- The book of this phase: Ralph Kimball and Margy Ross, *The Data Warehouse Toolkit* (third edition, Wiley, 2013), chapter 3, where the retail sales star gets its surrogate keys and the date dimension its smart key.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. The shop's database must be running: `docker compose -f infra/docker-compose.yml ps` should show `orbit-postgres` as `healthy`.

What stays after this practice: in the schema `star`, the key map `star.key_map` and the star with our keys. Steps 4 and 5 add nothing that stays (step 4 rolls everything back; step 5 deletes its own schema `lab130` at the end). **To undo everything:** `docker exec -it orbit-postgres psql -U orbit -d orbit -c "DROP SCHEMA star CASCADE;"` (deletes the star and the key map; the build and the keys make them again, with the same numbers). The shop's own tables are never changed.

Everything this page needs, built from an empty `star` schema, is two commands (step 1).

Words again, briefly: a **surrogate key** is our own number for a dimension row (`customer_key`); the **business key** is the source's id that stays in the dimension (`customer_unique_id`); the **key map** remembers which number each business key got; the **unknown member** is the dimension row with key -1, where a fact row with a missing partner points; an **orphan** is a fact row whose key finds no dimension row.

### 1. Build the star, then give it our keys (2 min)

```bash
uv run python -m orbit.star.build
uv run python -m orbit.star.keys
```

The first command is the build of 'A star schema for the shop', unchanged. The second runs [`src/orbit/star/keys.py`](../../src/orbit/star/keys.py): open it while it runs; the text at the top lists its six steps, and each step's SQL sits next to a comment. What our server printed (the checks of orphans and of the key map are left out here; all were 0):

```
Surrogate keys for the star (one transaction):
  key map: made if missing, locked                 0.00 s
  key map: new customer ids                        0.80 s
  key map: new product ids                         0.28 s
  key map: new seller ids                          0.08 s
  key map: new order_profile ids                   0.05 s
  fact rows: look up our keys                      0.41 s
  dim_customer: surrogate key, unknown row         0.32 s
  dim_product: surrogate key, unknown row          0.14 s
  dim_seller: surrogate key, unknown row           0.01 s
  dim_order_profile: surrogate key, unknown row    0.00 s
  dim_date: rows -1 unknown, -2 not yet            0.00 s
  fact_order_items with our keys                   0.50 s
  fact_order_items: foreign keys                   0.11 s
  statistics                                       0.42 s
  check items                                    star        112,650  expected        112,650  ok
  check revenue (sum of price)                   star  13,591,643.70  expected  13,591,643.70  ok
  ...
Committed in 3.8 s.
Key map (business keys known, highest surrogate key):
  customer         96,096 ids  up to   96,096
  order_profile        49 ids  up to       49
  product          32,951 ids  up to   32,951
  seller            3,095 ids  up to    3,095
Fact rows that point to a special row (-1 unknown, -2 not yet):
  ...
  delivered_date_key              2,454
Size on disk, with indexes:
  star.dim_customer             16.4 MB
  ...
  star.fact_order_items         19.0 MB
  star.key_map                  22.1 MB
```

- **3.8 s** the first time, when every id is new; **2.9 to 3.0 s** after a new build, when the map already knows every id (handing out customer numbers drops from 0.80 to 0.17 s).
- The only special keys in use are the 2,454 deliveries that have not happened. No customer, product or seller is missing in the real data.
- **Run the second command again** without a new build: it prints `the star already has its keys: nothing to do`. Run both commands again: the same numbers come back (step 4 proves it).

### 2. Look at the keys and at the source's ids (2 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/130-keys/look.sql
```

(`docker exec -i orbit-postgres psql ...` runs psql, PostgreSQL's own tool for typing SQL, inside the container; `< file` feeds it [`look.sql`](../../sql/130-keys/look.sql), which only reads.) What to look at:

- **Part 1:** the first order of the Olist files is now `customer_key 22806`, `product_key 8555`, `seller_key 1023`, `order_profile_key 14`, with the same date keys as before (`20171002`, ...), and the joins by our keys find São Paulo, `housewares` and Mauá, as the first build did.
- **Part 2:** customer 1 is `b7d76e11...` from Boa Vista: the person of the first order in the data. Each dimension is numbered from 1 with no hole.
- **Part 3:** the unknown rows (`-1 | | unknown | unknown | unknown`), the calendar's `-1 unknown` and `-2 not yet`, and the 2,454 items on their way (370,748.59 reais).
- **Part 4:** the orphan check by hand: 0 for every key.
- **Part 5:** the three oddities of theory part 2: 99,441 customer ids for 96,096 people; 789 review ids on 1,603 rows, with review `00130cbe...` on two orders of one person two seconds apart; 431 groups of look-alike products (1,025 ids), 429 of them from one seller.

### 3. The same answers on our keys (1 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/130-keys/questions.sql | less
```

(`| less` shows the output one screen at a time: space for the next screen, `q` to quit.) [`questions.sql`](../../sql/130-keys/questions.sql) asks two questions of 'A star schema for the shop' again, now joining on `product_key` and `customer_key`; the tests check that every row equals the old answer. Its third question is revenue per month of delivery: the last row is `not yet | 2454 | 370748.59`, and the total under it equals the shop's 13,591,643.70. With NULL keys, that row would be missing from a plain JOIN.

### 4. Do the keys stay put? (2 min)

```bash
uv run python sql/130-keys/stability.py
```

[`stability.py`](../../sql/130-keys/stability.py) plays four scenes inside one transaction and rolls everything back at the end, also the made-up rows it adds to the shop's tables (about a minute). Ours:

```
Scene 1: the same data, built twice
  key map identical: True (132,191 business keys)
  fact table identical: True (fingerprint 11ade31e...)

Scene 2 (made up): a new person orders, with a new status-and-payment mix
  key map: 0 of 132,191 old keys moved; new: {('customer', '00000000000000000000000000000000'): 96097, ('order_profile', 'approved|boleto|f'): 50}
  the build's numbers 1 to 49: 49 of 49 profiles got another number; their fact rows: 112,650
  people numbered by the order of their ids, no memory: 96,096 of 96,096 people got another number; their fact rows: 112,650

Scene 3 (made up): the source gives seller 3504c0cb... a new id
  key before: 1023; built without telling the key map: 3096
  told first with register_alias(): 1023 (shared key 1023)

Scene 4 (made up): that seller is missing from tonight's seller dimension
  its items: 53 (2349.94 reais)
  fact rows pointing to the unknown seller (-1): 53 (2349.94 reais)
  revenue through a plain JOIN to dim_seller: 13,591,643.70; shop: 13,591,643.70
  orphans (keys without a dimension row): 0
  with NULL instead of -1, that JOIN would have lost 53 items, 2349.94 reais
```

Scene 2 is the one to remember: a single new customer whose id sorts first moved nothing in the key map, and would have moved every fact row's customer under a numbering without memory. (`approved|boleto|f` is how the map writes a business key of three columns: the values glued with `|`, `f` meaning false.)

### 5. Measure what a key costs (2 min)

```bash
uv run python sql/130-keys/measure.py
```

[`measure.py`](../../sql/130-keys/measure.py) copies the fact table and three dimensions four times into a schema of its own, `lab130`, with text, uuid, bigint and integer keys, prints their sizes, times two queries on each in turns (median of 9 runs), checks the hash keys for collisions and shows a sequence's holes; then it deletes `lab130` (about a minute). The tables of theory part 3 come from four runs. Two lines to find in the output: `identical answers in all four: True`, and under "hash collisions" the same count three times per dimension (96,096 ids, 96,096 md5 values, 96,096 64-bit hashes: no two ids share a hash).

### 6. The tests (1 min)

```bash
uv run pytest tests/test_star_keys.py tests/test_star_build.py
```

[`tests/test_star_keys.py`](../../tests/test_star_keys.py): ten tests need no database. They check the rule for new keys on a small example (in `assign_keys`, the Python twin of the SQL), that the build never deletes the key map, that new keys come from the map and not from a sequence, that the new fact table holds only our keys and none of them may be NULL, that every key column has a foreign key and an orphan check, that the special keys can never be real keys, and that a dimension is made again with its key first. The eleventh needs the database (skipped when PostgreSQL cannot be reached): it builds the star, asks two questions, adds the keys, asks them again on the keys, builds and keys again, compares every key, and rolls everything back. With the build's own tests: 21 tests, about 25 s on our server.

### What you built

- [`src/orbit/star/keys.py`](../../src/orbit/star/keys.py), `uv run python -m orbit.star.keys`, run after the build: the key map `star.key_map` (kept between builds), surrogate keys for customers, products, sellers and order profiles, an unknown row (-1) in every dimension, "unknown" (-1) and "not yet" (-2) in the calendar, a fact table with only our keys and no NULL key, foreign keys and orphan checks, one transaction, safe to run again
- The star with our keys: `fact_order_items` 19.0 MB instead of 31.4 MB; the same items, money and answers
- The queries and scripts: [`sql/130-keys/`](../../sql/130-keys/) (`look.sql`, `questions.sql`, `stability.py`, `measure.py`)
- Tests: [`tests/test_star_keys.py`](../../tests/test_star_keys.py)

**For the assistant:** after `uv run python -m orbit.star.build` and `uv run python -m orbit.star.keys`, the star's fact table joins its dimensions on surrogate keys (`customer_key`, `product_key`, `seller_key`, `order_profile_key`) and the calendar on YYYYMMDD date keys; the source's ids live only in the dimensions. Rows with key -1 mean "unknown", date key -2 means "not happened yet"; exclude or label them, never treat them as real customers or days.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **surrogate key** is a number the warehouse makes up to name a row; a **business key** is the id the business itself uses, which stays in the dimension; the **key map** (`star.key_map`) remembers which number each business key got; an **unknown member** is the dimension row with key -1 where a fact row with a missing partner points.

**1.** Which sentence names the kinds of key in our star correctly?

- A. `customer_key` is the business key, and `customer_unique_id` is the surrogate key
- B. `customer_unique_id` is a hash key, because it is 32 hexadecimal characters
- C. `customer_unique_id` is the business key (a natural key for us: it comes from Olist), `customer_key` is the surrogate key (our number, 1 to 96,096), and `md5(customer_unique_id)` would be a hash key
- D. All three are names for the same column

**Your answer:**

**2.** `fact_order_items` went from 31.4 MB to 19.0 MB. Why?

- A. The keys step deleted the orders that were not delivered
- B. Each of the three source ids takes 33 bytes (32 characters and a length byte) and our key 4, so each row is 3 × 29 = 87 bytes shorter; the lab measured 200 against 112 bytes per row
- C. PostgreSQL compresses integers and not text
- D. The price and freight columns were moved to a dimension

**Your answer:**

**3.** Why does the key map hand out new numbers as "highest so far plus `row_number()`" instead of using an identity column?

- A. A sequence never gives a number back: sending the 96,096 people again with `ON CONFLICT DO NOTHING` used up 96,096 numbers (the next new person got 192,193), and a rolled-back load of 1,000 rows used up 1,000; the map's rule leaves no holes, so the same data give the same keys anywhere
- B. Identity columns are slower to read in a join
- C. Identity columns cannot be used as primary keys
- D. PostgreSQL 19 no longer has sequences

**Your answer:**

**4.** You run `orbit.star.build` and then `orbit.star.keys` again on the same data. What happens to the keys, and how did you check?

- A. Every row gets a new number, but the order stays the same
- B. The keys step refuses to run, because the key map already exists
- C. The numbers change, but the answers to the questions stay the same
- D. The build deletes and remakes its six tables but never the key map; every id finds its number there and gets the same one; the key map and the fact table had the same fingerprints (`9bc1db7a...`, `11ade31e...`) after each run

**Your answer:**

**5.** What does the star with our keys do with the 2,454 items whose order has not arrived?

- A. It leaves them out of the fact table
- B. It gives them the promised delivery date
- C. Their `delivered_date_key` is -2, a calendar row labeled "not yet", so a plain JOIN keeps them (370,748.59 reais) and the delivery-month report adds up to the shop's 13,591,643.70
- D. Their `delivered_date_key` stays NULL, and reports must use a LEFT JOIN

**Your answer:**

**6.** Why does `dim_date` keep its YYYYMMDD keys while every other dimension got a surrogate key?

- A. A day never changes and no source renames it; the key is readable, sorts in time order, is the same in every build without a key map, and lets a fact table be split by ranges of days (Kimball exempts the date dimension); reports should still filter by the calendar's columns
- B. Because integers cannot be surrogate keys
- C. Because the calendar has too few rows to need a key
- D. By mistake: the page says it should get one too

**Your answer:**

**7.** In the made-up scene, a new person with the id `00000000...` places an order. What did `stability.py` find?

- A. The key map gave the new person key 1 and moved everyone else up by one
- B. The key map moved 0 of its 132,191 keys and gave the person 96,097; numbering people by the order of their ids, without memory, would have moved all 96,096 people
- C. The build failed, because the id sorts before all others
- D. Both ways gave the same keys

**Your answer:**

**8.** In the made-up scene, the source gives seller `3504c0cb...` (key 1,023) a new id. What happens?

- A. The seller keeps 1,023 automatically, because the key map compares sellers by their city
- B. The keys step stops with an error
- C. The seller's items point to the unknown row
- D. Built without telling the key map, the new id is a new business key and gets a new number, 3,096; after `register_alias()` writes the new id into the map with the old number, the seller keeps 1,023

**Your answer:**

**9.** What do hash keys (such as `md5(customer_unique_id)`) buy, and what do they cost?

- A. They are computed from the business key alone, so loaders running in parallel and different systems get the same key without sharing a lookup table; but they are wider (as uuid: a 16.8 MB fact table against 12.6 MB with integers), in random order, and need the version in the hashed text to name a version
- B. They are the smallest and fastest keys, so every warehouse should use them
- C. They can never collide, so they are safer than surrogate keys
- D. They change in every build, which keeps the data private

**Your answer:**

**10.** How does the keys step make sure every key of the fact table finds its row?

- A. It trusts the build, which already checked it
- B. It deletes the fact rows whose key has no partner
- C. It replaces such keys by NULL
- D. A foreign key on each of the seven key columns, and before the commit a check query per column (LEFT JOIN to the dimension, count the rows where the dimension's key IS NULL), which must give 0; the query also works in warehouses that do not enforce foreign keys

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Surrogate key:** a number the warehouse makes up only to name a row, such as customer_key 22806.
- **Natural key, business key:** the id that comes from the source system / the id the business uses for a thing, such as a customer number.
- **Fact table, dimension table:** the table of events with numbers to add up / a table that describes them (customers, products, dates).
- **Unknown member:** a dimension row with a fixed key such as -1, where facts with a missing partner point.

### Data engineering

**1. Surrogate key or natural key: which do you use, and why?**

*Think of what the source can do to its ids, of history (several versions of one customer), of several sources, of width, and of the one dimension that keeps a meaningful key.*

**2. A fact row arrives whose customer you have never seen. What do you do?**

*Think of what NULL does to a join, of a dimension row that stands for "unknown", and of fixing the row later.*

**3. How do you hand out surrogate keys, and how do they stay the same when the warehouse is reloaded?**

*Think of a counter and its holes, of a table that remembers which id got which number, and of the order in which new ids are numbered.*

**4. When would you use hash keys instead of integer surrogate keys?**

*Think of parallel loaders, several systems, Data Vault, and what the width and the random order cost.*

**5. Should the date dimension have a surrogate key too?**

*Think of what can change about a day, partitions, and the special rows for unknown dates.*

**6. The source system reuses an id, or changes it. How does your warehouse cope?**

*Think of the key map, of telling it about a rename, and of an id that suddenly means another thing.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the question below. Ask it yourself. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 78 | Surrogate key or natural key: which do you use, and why? | [Interview question 1](#answers-interview-questions), [Theory, parts 1 to 4](#1-four-kinds-of-key) and [Practice, steps 4 and 5](#4-do-the-keys-stay-put-2-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 130 | [Keys](phase-12-data-modeling/130-keys.md) | Build | 6/10 | 9/10 | 2027-04-13 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from practice steps 1, 4 and 5 (put the next free number in the first column):

```
| N | 130 · Keys | Surrogate keys from a key map for the star (fact table 112,650 rows), unknown members, foreign keys and orphan checks; four kinds of key compared, medians of 9 runs, 4 runs of the script | integer keys: fact 12.6 MB, 112 bytes/row, 3 joins 75-83 ms; star fact 19.0 MB; 0 of 132,191 keys moved by a rebuild or a new customer | text keys: 22.5 MB, 200 bytes/row, 97-107 ms; star fact 31.4 MB; uuid hash 16.8 MB, 80-87 ms | `uv run python -m orbit.star.keys`; `uv run python sql/130-keys/measure.py`; `uv run python sql/130-keys/stability.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git status` first: nothing under `data/` and no `.env` may be in the list (they are in `.gitignore`):

```bash
git status
git add -A
git commit -m "Iteration 130: Keys"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'A star schema for the shop', theory part 4. The arrival date is empty (NULL) for the 2,454 items of the 2,190 orders that were never delivered; that page left "what to do with a key that points to nothing" to this one. Here it becomes -2, "not yet".
*Why not the others:* B: the first build had no special keys at all; 0 is not in the calendar. C: the promised date has its own key, `estimated_delivery_date_key`; copying it would invent deliveries. D: no such row exists in the calendar of 2016 to 2018, so the foreign key would refuse it.

**2. A.** Taught in 'A star schema for the shop', theory part 5. `row_number() OVER (ORDER BY order_status, payment_types, paid_in_installments)` numbered the 49 combinations alphabetically, and that page warned that a new combination would renumber the rows after it. This page measured it: one made-up combination that sorts second gave all 49 profiles another number.
*Why not the others:* B: Olist has no such numbers; the junk dimension is made by the build. C: the build did not hash anything. D: nothing in the build depends on chance; its fingerprint was the same after every run.

**3. B.** Taught in 'Keys and normal forms', theory part 3. A natural key exists in the real world; a surrogate key is made up only to name rows; that page gave Olist's long `order_id` values as an example of a surrogate key, and said surrogate keys never change and are short to join on, while natural keys mean something but can change (people change their email address). This page adds the warehouse's view: Olist's surrogate keys arrive from outside, so for us they are natural keys.
*Why not the others:* A: the type says nothing; a country code is text and natural, a running number is a number and surrogate. C: they differ in where they come from and who controls them. D: any key can be primary, and a foreign key can point to either kind.

**4. C.** Taught in 'Duplicates and upserts', theory part 3. `ON CONFLICT ... DO NOTHING` means "insert, and where a row with the same unique values is there already, skip it quietly": that page sent 1,000 messages again and got `INSERT 0 0`, no error. This page shows its hidden cost with a counter: the skipped rows still took numbers from the sequence.
*Why not the others:* A: that is a plain `INSERT` without `ON CONFLICT`. B: replacing is `DO UPDATE`. D: the unique constraint forbids a second copy.

**5. C.** Taught in 'Inside a Parquet file', theory part 4. Each different value is written once in the dictionary page, and every row stores only its small code. A surrogate key is the same idea one level up: the long id is written once, in the dimension, and every fact row carries a small number instead.
*Why not the others:* A: deleting repeats would lose rows; every row keeps its code. B: compression (such as snappy or gzip) works on whole pages, after the encoding. D: every row is kept.

**6. D.** Taught in 'A star schema for the shop', theory part 8 (the plan of question 1). PostgreSQL builds a hash table (a lookup table in memory) from one side of the join, then looks up every row of the other side in it. Narrower keys make that table smaller and each lookup cheaper, which is part of why integer keys joined faster here.
*Why not the others:* A: that is a merge join. B: that is a nested loop without an index, the slowest way. C: a hash join reads no index at all.

**7. D.** Taught in 'Idempotency: safe to run twice', theory part 7. "It should be idempotent" is a claim; a fingerprint is a proof: after 1 run and after 11 runs, the same checksums and the same fingerprint. This page proves the stability of the keys the same way: build twice, compare the fingerprints of the key map and the fact table.
*Why not the others:* A: no error says nothing about a second run. B: reading helps, but only the comparison proves it. C: two runs at the same moment test something else (two writers at once).

**8. B.** Taught in 'Grain, facts and dimensions', theory parts 1 and 3. The atomic grain, one order item, answers the most questions, and a number may only live in a fact table at its own grain: price and freight do, an order's payment does not. The star's fact table follows that decision; this page changes only its keys, never its grain.
*Why not the others:* A: one row per order cannot say which products sold, and payments on item rows would be counted twice. C: one row per day loses the items. D: payments are another business process with their own grain.

**9. B.** Taught in 'Drill: count things with Python', theory part 2. The hash of the key picks the slot, so a lookup is a few steps at any size. A hash key uses the same trick: the key is computed from the id, so no table needs to be searched to find it.
*Why not the others:* A: that is binary search, which takes more steps as the list grows. C: a dictionary has no such memory. D: it reads one slot, not all keys.

**10. D.** Taught in 'NULL: the value that is not there', theory parts 2 and 5. A comparison with NULL gives "unknown", and a join keeps only pairs where the condition is true, so the row has no partner and an inner join drops it. That is the reason for the unknown member and the "not yet" row on this page: with -2 instead of NULL, the 2,454 items keep their partner.
*Why not the others:* A: that would be a cross join. B: SQL never joins to "the first row" by itself. C: comparing with NULL is allowed; it only never succeeds.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. C.** The business key is the id the business uses and the one that stays in the dimension: `customer_unique_id`. It comes from Olist, so for us it is also a natural key. The surrogate key is our number, `customer_key`, 1 to 96,096 (plus -1 for unknown). A hash key would be computed from the business key, such as its md5.
*Why not the others:* A: the other way round: the surrogate key is ours, the business key Olist's. B: looking like a hash does not make it our hash key; it is the source's id. D: they are three different columns with three different jobs.

**2. B.** The fact table repeats three ids per row; as text each is 33 bytes, as an integer 4. 3 × (33 − 4) = 87 bytes per row; the lab measured 200 − 112 = 88. Over 112,650 rows and with the primary key index, that is 31.4 MB against 19.0 MB.
*Why not the others:* A: all 112,650 rows are still there; the checks compare them with the shop. C: PostgreSQL stores both uncompressed at this size; the difference is the width. D: price and freight are measures and stay in the fact table.

**3. A.** PostgreSQL's documentation says it: a number taken by `nextval` is not given back if the transaction aborts, and `ON CONFLICT` takes its numbers before it notices the conflict. We measured both holes (192,193 and 193,194 instead of 96,097). The map's rule, highest number plus `row_number()` over the new ids in a fixed order, gives 96,097 every time, and the same data give the same keys in any database.
*Why not the others:* B: reading an identity column is as fast as reading any integer. C: identity columns are often primary keys. D: PostgreSQL 19 has sequences; the page measured one.

**4. D.** The build owns six tables and the key map is not one of them. The keys step looks every id up in the map, so known ids get their old numbers and only new ids get new ones. Both fingerprints (md5 of all rows) were identical after each run, and even after deleting the whole schema, because new ids are numbered in a fixed order (first purchase day, then id).
*Why not the others:* A: that would break every saved reference. B: the key map is meant to exist; it is made once and kept. C: the numbers do not change; the test checks it.

**5. C.** The calendar has two special rows: -1 "unknown" and -2 "not yet". An order on its way has not been delivered yet, so its delivery date key is -2. A plain JOIN finds that row, so the report "revenue per month of delivery" ends with `not yet | 2454 | 370748.59` and adds up to the shop's total.
*Why not the others:* A: deleting them would break the reconciliation (112,650 items). B: that would invent deliveries. D: that was the first build; with NULL, a plain JOIN dropped 370,748.59 reais.

**6. A.** The reasons for surrogate keys (the source changes ids, several versions, several sources) do not apply to a calendar made by our own formula, and the smart key brings readability, a stable value and ranges for partitions. Kimball's group exempts the date dimension and asks for a special row for unknown dates, which we added.
*Why not the others:* B: surrogate keys are integers. C: size is not the reason; the calendar has 1,096 rows and could have a surrogate key. D: the page decides to keep it, on purpose.

**7. B.** The key map knows all 132,191 old ids, so none moves; the new person gets the highest number plus one, 96,097, and the new combination of status and payment 50. Numbering by the order of the ids, without memory, gives the new id `00000000...` number 1 and pushes all 96,096 people up by one, so every fact row would point elsewhere.
*Why not the others:* A: that is what the numbering without memory does, not the key map. C: the build accepted the new order; its checks passed. D: the two ways differ completely: 0 against 96,096 moved.

**8. D.** The key map knows ids, not sellers: a new id is a new business key and gets a new number. Without telling the map, the seller's history would be split between 1,023 and 3,096. `register_alias(conn, 'seller', old_id, new_id)` writes the new id with the old number before the next build sees it, so the seller stays 1,023.
*Why not the others:* A: the map compares ids, not cities; two sellers can share a city. B: the run succeeds; it only hands out a new number. C: the seller exists in the dimension under its new id, so its items find it.

**9. A.** A hash key needs no lookup: any loader, in any system, computes the same key from the same business key, which is why Data Vault 2.0 uses them for parallel loading. The costs: md5 in 16 bytes made the fact table 16.8 MB instead of 12.6 MB and the joins slightly slower (80 to 87 ms against 75 to 83 ms); the values are in random order; one id always gives one hash, so a version needs the version in the hashed text; collisions are possible in principle (none among our 132,142 ids).
*Why not the others:* B: integers were smaller and faster in our measurement. C: a hash can collide in principle, however unlikely. D: the same input always gives the same hash; that is their whole point.

**10. D.** Foreign keys refuse an orphan at the door; the check query proves after the load that there is none: keep every fact row with a LEFT JOIN, count those whose dimension key came back NULL. All seven counts were 0. The module also checks the reconciliation with the shop and that every dimension key equals its number in the key map, and rolls back if anything differs.
*Why not the others:* A: the keys step makes new keys; they must be checked again. B: deleting rows would lose money; a missing partner points to the unknown row instead. C: NULL keys are what the page removes.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Surrogate key or natural key: which do you use, and why?

**Surrogate keys for dimensions, joined from the fact table; the natural (business) key kept as an ordinary column of the dimension.** Reasons, strongest first:

- **History.** A **type 2 slowly changing dimension** keeps several versions of one customer; the business key repeats, so each version needs its own key. A surrogate key names a version; the business key names the thing.
- **Control.** The source can change, reuse or split ids, and two sources can use the same id for different things. In Olist: a new `customer_id` for every order (99,441 ids for 96,096 people), 789 `review_id` values on several orders. With surrogate keys, a source change touches one row of the key map, not the facts.
- **Unknown and special rows:** -1 "unknown", -2 "not yet" fit only in a key we control.
- **Size and speed:** a 4-byte integer instead of a 33-byte text: our fact table went from 31.4 MB to 19.0 MB, and three joins from 97 to 107 ms to 75 to 83 ms.
- **The exception:** the **date dimension** keeps a smart YYYYMMDD key (stable, readable, good for partitions).
- **Costs to mention:** a lookup on every load (the **surrogate key pipeline**), a key map to keep safe, and keys that mean nothing, so debugging needs a join to the dimension. On a tiny warehouse with one source that never changes and no history, natural keys can be fine; say when you would accept that.

#### 2. A fact row arrives whose customer you have never seen. What do you do?

- **Never NULL in a fact table's key:** an inner join would drop the row and the totals would shrink silently.
- **Point it to the unknown member**, a dimension row with a fixed key (-1) and labels such as "unknown", so the row is counted and reports show it as a group. On our shop: a made-up missing seller's 53 items (2,349.94 reais) stayed in every total.
- **Or create a placeholder** ("inferred member"): a dimension row for the new business key with only the key filled in, updated when the real record arrives. Better when the business key is known and the dimension is only late.
- **Monitor it:** count the facts on -1 after every load; a growing number means a broken feed.
- **Fix later:** when the customer arrives, move the facts from -1 (or the placeholder) to the real row: a **late-arriving dimension**.
- Use separate special rows for different reasons (unknown, not applicable, not yet), as the calendar's -1 and -2.

#### 3. How do you hand out surrogate keys, and how do they stay the same when the warehouse is reloaded?

- **Keep the mapping:** a **key map** (or the dimension table itself, if it is never dropped) with business key → surrogate key. A reload looks ids up there, so known ids keep their numbers; only new ids get new ones. Back it up like a source table.
- **New numbers:** either a **sequence** / identity column (fine with many concurrent loaders, but it leaves holes: `ON CONFLICT DO NOTHING` burned 96,096 numbers in our test, a rolled-back load 1,000), or, with one loader at a time, **highest + row_number()** in a fixed order (first seen, then business key), which is gap-free and gives the same keys for the same data in any database.
- **Never renumber** with `row_number()` over all rows in each build: one new id moved all 96,096 people in our test.
- **Prove it:** rebuild and compare fingerprints of the key map and the facts; test that a new business key changes nothing else.
- **Handle renames:** register the new business key with the old surrogate key before the next load.

#### 4. When would you use hash keys instead of integer surrogate keys?

- **Hash key:** `md5(cleaned business key)` (Data Vault 2.0), or a 64-bit hash. Same key in every system and run, **computed without a lookup**.
- **Use them when** many loaders run in parallel or in several systems (a lake and a warehouse, two regions) and must agree on keys without a shared counter or key map; when loading order must not matter; when facts and dimensions are loaded at the same time.
- **Costs:** wider (16 bytes as binary, 32 characters as text: our fact table 16.8 MB with uuid against 12.6 MB with integers), random order (inserts land all over an index, poor locality), not meaningful, a tiny collision risk (check for it: none in our 132,142 ids), and one id gives one hash, so versions need the version (or a load date) in the hashed text.
- **Integer surrogates** win on size and speed in a single warehouse with one loading process: the classic Kimball star.

#### 5. Should the date dimension have a surrogate key too?

- **Usually no:** an integer **YYYYMMDD smart key** (20171124). A day never changes, there is no source to protect against, the key is readable and the same in every build, and its order is time order, which makes **range partitions** of the fact table easy. Kimball's group exempts the date dimension from the surrogate key rule.
- **Add special rows:** for unknown and not-yet dates (ours: -1 and -2), so the fact table has no NULL date keys.
- **Filter by the dimension's columns**, not by arithmetic on the key, so special rows never break a report.
- A **time of day** goes into a separate time dimension or stays a timestamp column on the fact.

#### 6. The source system reuses an id, or changes it. How does your warehouse cope?

- **Changed id (rename):** the warehouse's surrogate key must stay. Register the new business key with the old surrogate key in the key map before the next load (ours: seller `3504c0cb...` kept 1,023 instead of getting 3,096); if it is too late, merge the two keys and repoint the facts.
- **Reused id (a new thing under an old id):** the business key alone no longer identifies the thing. Detect it (attributes that change completely, a creation date that jumps), and extend the business key (id plus source, or id plus a valid-from date), so the new thing gets a new surrogate key.
- **One id on several things** (Olist's 789 review ids on several orders): choose the grain consciously (one review per order, or one review with a bridge to its orders), and key it by the combination.
- **Several sources:** put the source's name into the business key (`crm:1001`, `shop:1001`), or map both to one surrogate key when they are the same thing.
- **Watch for it:** counts of new business keys per load, duplicate checks on the business key, and alerts when a known id comes back with very different attributes.

---

<!-- nav:start -->
**Previous:** [129 · A star schema for the shop](129-a-star-schema-for-the-shop.md) · **Next:** [131 · One big table or a star?](131-one-big-table-or-a-star.md) · [Phase 12: Tables built for questions](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 33 iterations)
<!-- nav:end -->
