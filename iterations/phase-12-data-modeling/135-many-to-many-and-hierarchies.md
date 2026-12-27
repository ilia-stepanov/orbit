# 135 · Many-to-many and hierarchies

`DE` · `Build` · [Phase 12: Tables built for questions](README.md) · 30 minutes

**Goal:** model two shapes that a plain star cannot hold without counting something twice. First, many-to-many: one order can use several discount codes and one code is used by many orders (the codes are made up for this page), and one order can be paid partly by card and partly by voucher (real). Build a bridge table with a weighting factor for each, see a plain join inflate revenue, and write the two reports that are right. Second, a hierarchy: the made-up category tree of 'CTEs, subqueries and views', stored three ways (flattened levels, a parent-child table walked by a recursive query, a closure table). Ask "revenue of everything under home" of each, time them, and move a category to see what each one must rewrite.

**You will learn:** what a many-to-many relationship is and why a fact table at one grain cannot hold it directly; what a bridge table is and the two places it can hang (on a group key or on the order); why a plain join through a bridge counts an order once per partner, measured; what a weighting factor is, how to make the shares of each order add up to exactly 1, and when an unweighted "impact" report is the right one; how the shop's junk dimension already hides a many-to-many, and what a bridge adds; three ways to store a hierarchy and what each costs in simplicity, speed and space; what happens to each when the tree changes; and what ragged and unbalanced hierarchies are.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **The star schema:** the shop's analytical model in the schema `star` of the PostgreSQL database: one **fact table**, `fact_order_items` (one row per order item, 112,650 rows, with price and freight), and **dimension tables** around it that describe the items (`dim_customer`, `dim_product`, `dim_seller`, `dim_date`, `dim_order_profile`) ('A star schema for the shop'). Since 'Keys', every dimension has a **surrogate key** (our own number for a row, such as `product_key`) handed out by a **key map** (`star.key_map`), and an **unknown** row with key -1.
- **Grain:** what one row of a table stands for. The fact table's grain is one order item ('Grain, facts and dimensions').
- **Fan-out:** a join in which one row meets several partners and appears once for each, so a sum over the result counts it several times ('Joins and their traps').
- **Recursive CTE:** `WITH RECURSIVE`: a query step that repeats on the rows it found last, until it finds nothing new; it walks trees ('CTEs, subqueries and views').
- **The made-up category tree:** the table `category_tree` of 'CTEs, subqueries and views': 97 categories, each with its parent; the 71 leaves are the shop's real categories, the 6 departments and 19 groups above them are invented.

> **From Maya, head of data:** Marketing wants revenue per discount code, and their first dashboard shows the codes adding up to more money than the shop ever made. Priya wants revenue for a department, a group or a single category, whatever she clicks in her tree. Before anyone builds more dashboards, please put both shapes into the star so that a plain query cannot count an order twice, and tell us which way of storing the tree we should keep.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Build the bridges and the tree tables, see the double count, ask the tree three ways, move a category | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what this page builds on: the star and its flat dimensions ('A star schema for the shop'), the keys ('Keys'), the grain ('Grain, facts and dimensions'), fan-out ('Joins and their traps') and the recursive walk of the category tree ('CTEs, subqueries and views'); two go further back, to 'Generators, decorators and context managers' and 'Row store or column store?'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 135` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **table** holds rows (records) and columns (kinds of values); a **query** is a question written in SQL, the language of databases; a **join** puts the rows of two tables side by side where a key matches.

**1.** *(review: 'A star schema for the shop')* A **snowflake schema** splits a dimension into a chain of tables (product, then category, then the category tree). Why does a star keep the dimension flat instead?

- A. Because PostgreSQL cannot join more than two tables in one query
- B. Because a snowflake needs more disk space than a star in every case
- C. Shorter queries with one join per dimension, fewer ways to lose or repeat rows, and the walk up a tree of uneven depth done once in the build instead of inside every query; the price is repeated names and rewriting rows when a category moves
- D. Because a flat dimension never has to be rebuilt

**Your answer:**

**2.** *(review: 'CTEs, subqueries and views')* A recursive walk of a tree uses `UNION` instead of `UNION ALL` between its start and its step. When does that stop a walk that goes round a loop in bad data?

- A. Only when the rows repeat exactly: `UNION` throws away rows already found, but a row that carries a growing number, such as the depth, is never an exact repeat
- B. Always: `UNION` forbids every loop
- C. Never: `UNION` and `UNION ALL` give the same rows in a recursive CTE
- D. Only when the table has a primary key

**Your answer:**

**3.** *(review: 'Joins and their traps')* Joining payments to the items of their orders with an INNER JOIN gave a payment total of 15,846,280.17, while all payments add up to 16,008,872.12. Nothing repeated this time. What happened?

- A. The join rounded every payment to whole reais
- B. Fan-out: some payments were counted twice
- C. PostgreSQL skips rows with a NULL price
- D. The INNER JOIN dropped the rows without a partner: 775 orders have payments but no items, so their payments disappeared; an INNER JOIN changes totals silently in both directions

**Your answer:**

**4.** *(review: 'Joins and their traps')* How many rows does an INNER JOIN return?

- A. As many as the bigger table
- B. As many as the smaller table
- C. The sum over every key value k of L(k) × R(k): the rows with k on the left times the rows with k on the right; an order with 2 items and 2 payments gives 2 × 2 = 4 rows
- D. The rows of the left table times the rows of the right table

**Your answer:**

**5.** *(review: 'Grain, facts and dimensions')* What does **allocation** mean, as that page used the word?

- A. Reserving disk space for a table before loading it
- B. Giving every order the average payment of the shop
- C. Copying an order's payment onto each of its item rows
- D. Dividing an order-level number between the order's rows by a written rule, so that the shares add up to the original number

**Your answer:**

**6.** *(review: 'A star schema for the shop')* How does the star record that an order was paid partly by credit card and partly by voucher?

- A. Two rows in the fact table, one per payment type
- B. One row of the junk dimension `dim_order_profile` whose payment types are the text `credit_card+voucher`; the fact row carries that row's key
- C. A column `voucher_paid` in the fact table
- D. It does not: only the first payment type is kept

**Your answer:**

**7.** *(review: 'Keys')* A fact row arrives whose seller is missing from the seller dimension. Why does the star point it to the row with key -1 instead of storing NULL?

- A. Because -1 is smaller and saves space
- B. A plain JOIN never matches NULL, so the row and its money would silently drop out of every report; the unknown row (-1, labeled `unknown`) keeps it in the totals and shows it as a group
- C. Because PostgreSQL forbids NULL in integer columns
- D. Because -1 tells the database to look the seller up again later

**Your answer:**

**8.** *(review: 'Keys')* The key map meets three business keys it has never seen. Which numbers do they get?

- A. Random numbers, so that nobody can guess them
- B. The numbers 1, 2 and 3, and every other key moves up by three
- C. The md5 of each business key
- D. The highest number so far plus 1, 2 and 3, in the order of the day each id first appears in the facts (ties: in the order of the ids); every known id keeps its number

**Your answer:**

**9.** *(review: 'Generators, decorators and context managers')* The shop's code opens the database with `with connect() as conn:`. What does psycopg's connection do when the block ends?

- A. Nothing; you must always call `conn.close()` yourself
- B. It commits the transaction whether the block ended well or raised an error
- C. It saves the transaction when the block ends well, undoes it when the block raises an error, and closes the connection
- D. It keeps the connection open for the next `with` block

**Your answer:**

**10.** *(review: 'Row store or column store?')* What is the difference between **OLTP** and **OLAP** work?

- A. OLTP: many small questions and changes, each about a few rows found by their key, such as a checkout; OLAP: few large questions over most of the rows but few columns, such as revenue per month
- B. OLTP runs at night, OLAP during the day
- C. OLTP is for text, OLAP for numbers
- D. They are two names for the same work in different databases

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a many-to-many relationship does to a star, the bridge table that holds it, the double count and the two right reports, a real case in the shop, then three ways to store a tree and what each does when the tree changes. Every new word is explained the first time it appears. Every number comes from our copy of the shop on this server, from the commands of the practice. Two things on this page are **made up**, and are labeled wherever they appear: the discount codes (the Olist data has none) and the category tree above the 71 real categories.

### 1. Many-to-many: one row cannot hold it

A **many-to-many relationship** links two kinds of things so that each thing on one side can have many partners on the other side, and the other way round. One order can use several discount codes, and one code is used by many orders. Other everyday examples: a song with several artists, a bank account with two owners, a patient with several diagnoses on one visit, an article with several tags.

A star expects the opposite. Each dimension attached to the fact table has **one** value per fact row: an item has one product, one seller, one purchase day. That is what lets every query say "join the fact table to the dimension, group, add up". A code does not fit: an order with three codes would need three code keys on one row, or three copies of the row. Kimball's group calls such a dimension **multivalued**: it is legitimately several values at the grain of the fact table.

**The made-up codes.** The new script [`src/orbit/data/discounts.py`](../../src/orbit/data/discounts.py) invents nine codes (free shipping `FRETEGRATIS`, `WELCOME10` on a person's first order, `APP5`, `PARCEIRO7`, and five seasonal campaigns such as `BLACKFRIDAY17` and `COPA18` for the 2018 World Cup) and lets real orders use them, with a fixed random seed (the starting number of the random generator, so everyone gets the same "random" table). The orders, their days and their prices stay real; only the codes on them are invented. The result, table `order_discount_codes` (one row per use of a code):

| Orders with items | Used a code | One code | Two codes | Three codes | Uses of a code |
|---|---|---|---|---|---|
| 98,666 | 13,694 (13.9%) | 10,998 | 2,187 | 509 | 16,899 |

`order_discount_codes` is how a source system keeps a many-to-many: a table of pairs. The question is how to bring it into the star.

### 2. The bridge table

A **bridge table** sits between a fact table and a dimension and holds the pairs of a many-to-many relationship, one row per pair. Think of a cloakroom with shared tickets: the ticket (the order) and the coats (the codes) are linked by a list of "ticket 7: coat A, coat B". Our module [`src/orbit/star/bridges.py`](../../src/orbit/star/bridges.py) builds two tables for the codes:

- **`dim_discount`**, the dimension: one row per code, with a surrogate key from the key map of 'Keys', handed out by that module's own functions (codes are numbered in the order they were first used: `FRETEGRATIS` 1, `APP5` 2, `WELCOME10` 3, ... `COPA18` 9). It also has the unknown row (-1) and one new special row, **-3 "no code"**. Why another special key? "The order used no code" is not unknown: we know there was none. Kimball calls this case **not applicable**, and gives it its own row so that reports can tell it apart from a broken feed.
- **`bridge_order_discount`**, the bridge: `(order_id, discount_key, weighting_factor)`, one row per order and code. **Every** order of the fact table gets rows: an order without a code gets one row pointing to -3. So a plain join from the fact table through the bridge never loses an item. 16,899 code rows plus 84,972 "no code" rows: **101,871 rows**.

**Where the bridge hangs.** The fact table needs a column that the bridge can join on. Two designs:

1. **On the order.** Our fact table already holds `order_id` (a **degenerate dimension**: a key with no table of its own, 'A star schema for the shop'), so the bridge is keyed by it and the fact table needs no change. One bridge row per order and code.
2. **On a group key.** Kimball's textbook design: list the different **combinations** of codes that occur (`FRETEGRATIS`; `FRETEGRATIS + APP5`; ...), give each combination a **group key**, put that key on every fact row, and let the bridge hold one row per combination and code. Our data have only **68 combinations** (counting "no code"), so that bridge would have about a hundred rows instead of 101,871. The price: a new key column on the fact table, and a step that finds or creates the combination of every new order (Kimball's Design Tip #142 walks through it).

We chose the first: the fact table belongs to the modules of 'A star schema for the shop' and 'Keys', and the order key is already there. With billions of fact rows and few combinations, the group key wins on size. Notice that the junk dimension `dim_order_profile` already uses the group idea for payments: `credit_card+voucher` is one combination with one key (part 5).

### 3. The double count

Join the items to the bridge and the bridge to the codes, group by code, add up the prices. Each item of an order with three codes meets three bridge rows, so it appears three times: fan-out, by the rule of 'Joins and their traps', rows = Σ L(k) × R(k), here items of the order × codes of the order. Every code gets the order's whole revenue:

| | Revenue |
|---|---|
| All codes and "no code" added up, plain join | **14,024,857.59** |
| The shop's real revenue (sum of all item prices) | **13,591,643.70** |
| Orders that used a code, plain join | 2,280,891.91 |
| Orders that used a code, each counted once | 1,847,678.02 |

The plain join invents **433,213.89 reais**: 3.2% of the shop, but 23.4% of the revenue of the orders with codes. This is marketing's dashboard from the ticket. The query is not "wrong SQL"; it answers a question nobody asked. There are two questions worth asking, and each has its own right report.

### 4. The weighting factor, and the two right reports

**Report 1: money per code, adding up to the shop.** Give each bridge row a **weighting factor**: a number between 0 and 1, the share of the order that this partner stands for, chosen so that the shares of one order add up to exactly 1. Multiply each item's price by the factor before adding up. As a formula:

```
revenue(code c) = Σ over every item i of an order that used c  of  price(i) × w(order of i, c)
```

Read it out loud: "the revenue of code c is the sum, over every item of every order that used c, of the item's price times the weight of c in that order". We split each order equally between its codes, so w = 1/n for an order with n codes. Worked example: order `020aec76...` has one item of 27.90 reais and three codes. Its weights are 0.333333, 0.333333 and **0.333334**, and the codes get 9.2999907 + 9.2999907 + 9.3000186 = **27.90**, the whole order once. Why is the last weight different? Rounded to six decimals, three times 0.333333 is 0.999999, and the order would lose a millionth in every report; so every row but the last gets its rounded share, and the last gets what is left: 1 − 0.333333 − 0.333333 = 0.333334. This is the allocation of 'Grain, facts and dimensions' (shares that add up to the original), and the same trick as its leftover cents. The module checks that every one of the 98,666 orders has weights adding up to exactly 1, and the weighted revenue of all rows is **13,591,643.70**, the shop's revenue to the cent.

| Code (made up) | Weighted revenue | Revenue of the orders that used it ("impact") | Orders |
|---|---|---|---|
| FRETEGRATIS | 645,938.12 | 781,776.55 | 5,665 |
| WELCOME10 | 457,895.32 | 565,595.34 | 4,245 |
| APP5 | 329,596.76 | 415,420.67 | 3,060 |
| PARCEIRO7 | 154,053.43 | 201,483.64 | 1,506 |
| COPA18 | 79,945.55 | 96,839.90 | 765 |
| ... 4 more codes | | | |
| **no code** | 11,743,965.68 | 11,743,965.68 | 84,972 |
| **all rows added up** | **13,591,643.70** | 14,024,857.59 (meaningless) | |

How to choose the weights is a business decision, written down: equally (our choice, because the made-up source does not say how much each code saved); in proportion to each code's saving (better, when the data have it); or by importance (a hospital could give a patient's primary diagnosis a larger share than the others). Whatever the rule, it must make each order add up to 1.

**Report 2: how far each code reached, not weighted.** "How many orders used `FRETEGRATIS`, and how much did those orders spend?" is also a fair question: 5,665 orders and 781,776.55 reais. Each line is true. But an order with two codes appears in two lines, so **the lines may never be added up**, and a report of this kind must say so on its face. Kimball's books call the two the **weighted report** and the **impact report**. Note that counting orders per code is an impact number too: the 9 codes' order counts add up to 16,899, while 13,694 orders used a code.

| Question | Report | Adds up across codes? |
|---|---|---|
| How much money does each code stand for? | weighted: price × weighting factor | yes, to the shop's revenue |
| How many orders, and how much of their money, did each code touch? | impact: plain sum, `count(DISTINCT order_id)` | no: say so on the report |

### 5. A real many-to-many in the shop: payment types

The Olist data have one by nature: **2,227 orders** were paid with two payment types, 2,226 of them partly by credit card and partly by voucher, and one by credit and debit card. The module builds `bridge_order_payment_type` (one row per order and payment type, 100,893 rows), and here the weighting factor is not a choice: it is the **share of the order's money paid that way**. Order `0016dfed...` paid 52.63 by card and 17.92 by voucher, 70.55 in all, so its weights are 52.63 ÷ 70.55 = 0.745996 and 0.254004. (The one order with items but no payment row gets the type `none` with weight 1.)

| Payment type | Plain join | Weighted by the money paid |
|---|---|---|
| credit_card | 10,883,802.26 | 10,723,819.43 |
| boleto | 2,391,525.66 | 2,391,525.66 |
| voucher | 416,938.30 | **292,500.07** |
| debit_card | 183,730.84 | 183,663.56 |
| all | 13,876,132.03 | **13,591,643.70** |

Boleto (a Brazilian payment slip) is never mixed, so its line is the same both ways; the voucher line shrinks by 30%. Compare the junk dimension of 'A star schema for the shop': it stores the **combination** (`credit_card+voucher`: 2,226 orders, 284,388.34 reais) as one row. That never counts twice, and it is enough for "how many orders mix card and voucher?". But "how much revenue came in by voucher?" has no single row there (voucher sits in `voucher` and in `credit_card+voucher`), and splitting the mixed orders needs the weights. So the bridge adds something real: per-type answers that add up. We kept `payment_type` as a short text in the bridge instead of a dimension of its own: it has five fixed labels, and the payment process belongs to 'Kinds of fact table', which builds a fact table of payments.

### 6. Hierarchies: three ways to store a tree

A **hierarchy** is things inside things: a category inside a group inside a department, an employee under a manager, a city inside a state inside a country. Each level sits inside exactly one item of the level above, so it is a **tree** (a **parent** is the item one sits in directly, the **root** the top item, a **leaf** an item with nothing inside it). Ours is the **made-up** tree of 'CTEs, subqueries and views': root `all`, 6 departments, 19 groups, and the 71 real categories as leaves. Three ways to store it:

- **Parent-child table**: one row per item with the name of its parent. That is `category_tree` itself: 97 rows. Small, and a change is one row; but "everything under home" needs a recursive walk in every query.
- **Flattened levels** (Kimball: a **fixed-depth positional hierarchy**): each level is a column next to the item: department, group, subgroup. Ours, `star.category_levels`, has one row per category of `dim_product` (74: the 71 tree categories, the two without an English name, and `unknown`). "Under home" is one filter, `department = 'home'`. In Kimball's star these columns live in the product dimension itself; we put them in a small table keyed by the category name, because `dim_product` is remade by the modules of 'A star schema for the shop' and 'Keys', and joined it with one more join to a 74-row table.
- **Closure table**: one row for every pair (ancestor, descendant), with the number of steps between them, the pair of each item with itself included. Ours, `star.category_closure`. `small_appliances` has 5 rows: (all, 4), (home, 3), (kitchen, 2), (appliances, 1), (small_appliances, 0). "Under home" is one join and `ancestor = 'home'`, at any level, with no walk. Kimball's books call this a **hierarchy bridge table**.

How many rows does a closure table have? One per item and each of its ancestors, itself included, so Σ over the items of (depth + 1). Read it: "for every item, count the steps from the root down to it, plus one, and add up". Our walk found 1, 6, 23, 62 and 5 items at depths 0 to 4: 1×1 + 6×2 + 23×3 + 62×4 + 5×5 = 1 + 12 + 69 + 248 + 25 = **355 rows**, against 97 in the parent-child table. The module builds it from the walk of 'CTEs, subqueries and views': each item's path from the root (`all > home > kitchen > appliances > small_appliances`) gives one row per name on the path.

### 7. One question, three ways

"Revenue of everything under home", from [`hierarchy.sql`](../../sql/135-many-to-many-and-hierarchies/hierarchy.sql):

```sql
-- flattened levels: one filter, but you must know that home is a department
JOIN star.category_levels AS l ON l.category = p.category WHERE l.department = 'home'
-- parent-child: walk down from home, then join
WITH RECURSIVE below AS (SELECT category FROM category_tree WHERE category = 'home'
    UNION SELECT c.category FROM category_tree AS c JOIN below AS b ON c.parent = b.category)
... WHERE p.category IN (SELECT category FROM below)
-- closure: one join, the same at every level
JOIN star.category_closure AS c ON c.descendant = p.category WHERE c.ancestor = 'home'
```

All three give **4,197,974.71**, the revenue of "home" in the materialized view of 'CTEs, subqueries and views'. What differs:

- **Simplicity.** The closure query is the same for a department, a group or a leaf. The flattened query needs the right **column**: "under kitchen" is `category_group = 'kitchen'` (1,120,912.17, the same as the closure), while `category_subgroup = 'kitchen'` gives **634,303.65** and silently misses the five categories of `appliances`. The walk is the longest to write and the easiest to get wrong (a loop in bad data).
- **Speed on the shop.** Medians of 15 runs, five runs of the script: the whole question took **20.0 to 22.4 ms** in all three ways. The hierarchy part alone ("which categories are under home?", medians of 201 runs) took 0.21 to 0.29 ms flattened, 0.22 to 0.31 ms with the closure and 0.28 to 0.43 ms with the walk. Joining 112,650 items is a hundred times more work than any tree of 97 rows, so on the shop **speed does not decide**.
- **Speed and space on a big tree.** A made-up tree in temporary tables: 168,421 nodes, five levels, 20 children each. Its closure table has **833,241 rows, 56.0 MB** against 11.4 MB for the parent-child table (with indexes). "Everything under node 2" (8,421 nodes) took **7.5 to 8.0 ms** as a walk and **2.1 to 2.2 ms** from the closure (medians of 31 runs). The closure buys speed with space, and the trade gets better the deeper and the more often read the tree is.

### 8. When the tree changes

Priya moves the group `appliances` (with its 5 categories) from `kitchen`, in home, to the department `tech` (a made-up change, inside a transaction that [`compare.py`](../../sql/135-many-to-many-and-hierarchies/compare.py) rolls back):

| Shape | What must change | Rows |
|---|---|---|
| Parent-child | `parent` of `appliances` | **1** updated |
| Closure | every pair that links the moved part (6 items) to an ancestor outside it (kitchen, home, all): delete; every pair with the new ancestors (tech, all): insert | **18** deleted, **12** inserted |
| Flattened levels | the levels of the 5 moved categories, from the walk again | **5** of 74 rows |

The closure changed step by step was identical to one built again from the moved tree. After the move all three agree again: home **4,197,974.71 → 3,711,366.19**, tech **1,743,565.09 → 2,230,173.61**. Two lessons. First, the flattened table can change **meaning**, not only values: `air_conditioning` went from (home, kitchen, appliances) to (tech, appliances, appliances), so `appliances` moved from the subgroup column to the group column, and a saved report "by subgroup" now groups differently. Second, all three structures describe the tree **of now**: last year's revenue "under home" changed too. If old reports must keep the old tree, the hierarchy itself needs versions with valid-from and valid-to dates, which is the subject of 'History: slowly changing dimensions'. Our module rebuilds both tables from `category_tree` in every run, so the simple rule is: change the parent-child table, run the module.

### 9. Ragged and unbalanced hierarchies

An **unbalanced** hierarchy has leaves at different depths (an organization chart: some people report to the chief executive directly, others through four managers); a **ragged** one skips a level in some branches (a city that sits directly in a country with no state). People often use the words loosely for both, and Kimball's group writes "ragged/variable depth". Our tree is both: of the 71 tree categories in `dim_product`, 5 sit 2 steps below the root (`auto` sits directly in a department, with no group), 61 sit 3 steps below, and 5 sit 4 steps below (inside `appliances`). A fixed-depth table must then fill the missing levels by a written rule; ours repeats the level above (`auto`: business, business, business), Kimball's advice for "slightly ragged" trees, whose depth varies only a little. When the depth varies a lot or is unknown, use the closure table (or the walk), or a **path string** column such as `all > home > kitchen` that queries can match by its beginning (PostgreSQL has a type for it, `ltree`).

| You need | Choose |
|---|---|
| a few named levels that every report uses (department, group) | flattened levels, in the dimension |
| a tree that changes often, read rarely | parent-child table and a recursive walk |
| "everything under X" at any level, often, on a deep or big tree | closure table (kept in step with the parent-child table) |
| a many-to-many that must add up | a bridge with a weighting factor; an impact report only with a warning |

### Key terms

| Term | Meaning |
|---|---|
| **Many-to-many relationship** | Each thing on one side can have many partners on the other, and the other way round: orders and discount codes |
| **Multivalued dimension** | A dimension that legitimately has several values at the grain of the fact table, such as several codes on one order |
| **Bridge table** | A table between a fact table and a dimension that holds the pairs of a many-to-many relationship, one row per pair |
| **Group key** | A key for one combination of partners (such as two codes together), put on the fact row so that a bridge can hang on it |
| **Weighting factor** | A number between 0 and 1 on each bridge row, the partner's share of the fact; the shares of one fact add up to exactly 1 |
| **Weighted report** | A report that multiplies each measure by the weighting factor, so the lines add up to the real total |
| **Impact report** | A report that gives each partner the whole fact, such as revenue of the orders that used a code; true per line, never to be added up |
| **Not-applicable row** | A special dimension row for "there is none" (our -3, "no code"), kept apart from "unknown" (-1) |
| **Hierarchy** | Things inside things, each inside exactly one item of the level above: category, group, department |
| **Parent-child table** | A hierarchy stored as one row per item with the name of its parent; queries walk it with a recursive CTE |
| **Fixed-depth (flattened) hierarchy** | A hierarchy stored as one column per level next to each item, such as department, group, subgroup |
| **Closure table** | A hierarchy stored as every (ancestor, descendant, depth) pair, each item with itself included; also called a hierarchy bridge table |
| **Ragged / unbalanced hierarchy** | A hierarchy that skips a level in some branches / whose leaves sit at different depths |
| **Path string** | A column with an item's whole path from the root, such as all > home > kitchen, matched by its beginning |

### Common mistakes

- Joining a fact table through a bridge and adding up without weights: every partner gets the whole fact (433,213.89 invented reais on the made-up codes).
- Adding up an impact report across partners. It is true line by line and wrong as a total; print the warning on the report.
- Weights that add up to 0.999999: three shares of 0.333333 lose a millionth of every order. Give the last row what is left.
- A bridge that only covers the facts that have a partner: a plain join then drops the others (84,972 orders without a code). Give them a "no code" row.
- Using "unknown" for "there is none". The source did not say (-1) and there was no code (-3) are different facts.
- Treating a combination (the junk dimension's `credit_card+voucher`) as the answer to "per type" questions: voucher sits in two rows.
- Querying a flattened hierarchy on the wrong level column: `category_subgroup = 'kitchen'` misses the categories of `appliances` (634,303.65 instead of 1,120,912.17).
- Changing the parent-child table and forgetting the closure table (or the flattened one): two answers to the same question. Rebuild both from the parent-child table in one run.
- Moving a category and expecting last year's reports to stay the same: the tree tables describe the tree of now.
- A recursive walk with no protection against loops; real trees get bad links sooner or later.

### Read more

- Kimball Group, [*Multivalued Dimensions and Bridge Tables*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/multivalued-dimension-bridge-table/): the group key, the patient with several diagnoses, and the bank account with several owners whose bridge needs dates.
- Kimball Group, [*Design Tip #142: Building Bridges*](https://www.kimballgroup.com/2012/02/design-tip-142-building-bridges/): how to find the combinations (groups) and load a group bridge step by step.
- Kimball Group, [*Fixed Depth Positional Hierarchies*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/fixed-depth-hierarchy/), [*Slightly Ragged/Variable Depth Hierarchies*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/slightly-ragged-variable-depth-hierarchy/) and [*Ragged/Variable Depth Hierarchies*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/ragged-variable-depth-hierarchy/): when to flatten, how to force-fit a slightly ragged tree, and the hierarchy bridge table and path string for the rest.
- PostgreSQL docs, [*WITH Queries*](https://www.postgresql.org/docs/current/queries-with.html) (recursion and `CYCLE`) and [*ltree*](https://www.postgresql.org/docs/current/ltree.html) (a type for path strings).
- The book of this phase: Ralph Kimball and Margy Ross, *The Data Warehouse Toolkit* (third edition, Wiley, 2013): chapter 2 lists multivalued dimensions and the hierarchy techniques among its design techniques; the later case-study chapters use weighting factors for accounts with several owners and for several diagnoses.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. The shop's database must be running: `docker compose -f infra/docker-compose.yml ps` should show `orbit-postgres` as `healthy`.

What stays after this practice: the two made-up tables `discount_codes` and `order_discount_codes` (in the shop's schema `public`, marked as made up in their comments), nine rows of the dimension `discount` in the key map, and five tables in the schema `star`: `dim_discount`, `bridge_order_discount`, `bridge_order_payment_type`, `category_levels`, `category_closure`. Steps 4 and 5 add nothing that stays. **To undo everything this page adds:**

```bash
docker exec -it orbit-postgres psql -U orbit -d orbit -c "
DROP TABLE star.bridge_order_discount, star.bridge_order_payment_type, star.dim_discount,
           star.category_levels, star.category_closure;
DELETE FROM star.key_map WHERE dimension = 'discount';
DROP TABLE order_discount_codes, discount_codes;"
```

Words again, briefly: a **bridge table** holds one row per pair of a many-to-many relationship (an order and a code); its **weighting factor** is the share of the order each row stands for; a **closure table** holds every (ancestor, descendant, depth) pair of a tree; **flattened levels** are the levels of a tree as columns.

### 1. Make the inputs, then build (2 min)

Everything this page needs, from an empty `star` schema:

```bash
uv run python -m orbit.data.discounts     # MADE-UP discount codes (seed 135)
uv run python -m orbit.star.build         # the star ('A star schema for the shop')
uv run python -m orbit.star.keys          # its surrogate keys ('Keys')
uv run python -m orbit.star.bridges       # this page: bridges and tree tables
```

It also needs the made-up tree `category_tree` of 'CTEs, subqueries and views'. If you planted it there, it is still in the database. If it is missing (the last command says so), plant it first. Running that file again deletes the views of `shop_views.sql` with the old table (CASCADE), so run `shop_views.sql` afterwards if you use them:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit -v ON_ERROR_STOP=1 -1 \
    < sql/017-ctes-subqueries-and-views/category_tree.sql
```

The first command prints what it made up: 13,694 of 98,666 orders used at least one code, 16,899 uses, `FRETEGRATIS` the most used (5,665). The last one runs [`src/orbit/star/bridges.py`](../../src/orbit/star/bridges.py): open it while it runs; the text at the top lists its seven steps, and each step's SQL sits next to a comment. What our server printed (shortened):

```
Bridges and hierarchies for the star (one transaction):
  dim_discount: key map                          0.24 s
  bridge_order_discount                          0.86 s
  bridge_order_payment_type                      1.04 s
  ...
  check bridge_order_discount: orders whose weights are not 1          0  ok
  check bridge_order_discount: weighted revenue                13,591,643.70  ok
  check bridge_order_payment_type: weighted revenue            13,591,643.70  ok
  check category_closure: pairs (each category x its ancestors and itself)  355  ok
  check revenue under home: closure = walk of the tree          4,197,974.71  ok
Committed in 2.9 s. Rows and size on disk:
  star.category_levels                    74 rows    0.07 MB
  star.category_closure                  355 rows    0.11 MB
  star.dim_discount                       11 rows    0.05 MB
  star.bridge_order_payment_type     100,893 rows   15.89 MB
  star.bridge_order_discount         101,871 rows   14.60 MB
```

2.9 to 3.2 s over four runs. Run it again: it deletes and remakes its five tables, and the codes keep their numbers (the key map knows them). After a new build and keys, run it again too.

### 2. See the double count, then the two right reports (3 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit \
    < sql/135-many-to-many-and-hierarchies/look.sql | less
```

(`docker exec -i orbit-postgres psql ...` runs psql, PostgreSQL's own tool for typing SQL, inside the container; `< file` feeds it [`look.sql`](../../sql/135-many-to-many-and-hierarchies/look.sql), which only reads; `| less` shows the output one screen at a time: space for the next, `q` to quit.) What to look at:

- **Part 2:** order `020aec76...` and its three bridge rows, weights 0.333333, 0.333333, 0.333334.
- **Part 3:** the plain join: the bottom row (the `ROLLUP` total, an extra row that adds up all groups) says **14,024,857.59**, and the next query says the shop made 13,591,643.70 and the orders with codes 1,847,678.02.
- **Part 4:** the weighted report: the same codes, smaller numbers, and a total of exactly **13,591,643.70**.
- **Part 5:** the impact report: orders per code and the revenue of those orders. Each line is true; do not add them up.

### 3. The real many-to-many: payment types (1 min)

Further down the same output:

- **Part 6:** payment types, plain and weighted: voucher 416,938.30 against **292,500.07**; the totals 13,876,132.03 against 13,591,643.70.
- The junk dimension of 'A star schema for the shop' below it: one row per combination, `credit_card+voucher` with 2,226 orders. Nothing counted twice, but no single answer to "how much came in by voucher?".
- **Part 7:** the **68 combinations** of codes: a group bridge would need about a hundred rows instead of 101,871.

### 4. Ask the tree three ways (2 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit \
    < sql/135-many-to-many-and-hierarchies/hierarchy.sql
```

[`hierarchy.sql`](../../sql/135-many-to-many-and-hierarchies/hierarchy.sql) shows `small_appliances` in the three shapes (1 parent row, 1 row of levels, 5 closure rows), then asks "revenue under home" three ways (**4,197,974.71** three times), then "under kitchen": the closure and `category_group` give 1,120,912.17, the wrong column `category_subgroup` gives **634,303.65**. Part 4 gives revenue per department from the flattened levels (with `unknown` for the 3 categories outside the tree, 185,049.76); part 5 gives revenue under every node of the tree at once from the closure (`all` has 13,406,593.94: everything but `unknown`); part 6 shows how ragged the tree is: 5, 61 and 5 categories at depths 2, 3 and 4.

### 5. Speed, and a change of the tree (1 min)

```bash
uv run python sql/135-many-to-many-and-hierarchies/compare.py
```

[`compare.py`](../../sql/135-many-to-many-and-hierarchies/compare.py) times the three ways on the shop, moves `appliances` to `tech` inside a transaction that it rolls back, and builds a big made-up tree in temporary tables (about 5 seconds). Ours:

```
1. Revenue of everything under 'home', three ways
  whole question, flattened levels                   20.60 ms (median of 15)
  whole question, parent-child + recursive walk      20.48 ms (median of 15)
  whole question, closure table                      21.00 ms (median of 15)
  tree part only, flattened levels                   0.237 ms (median of 201)
  tree part only, parent-child + recursive walk      0.347 ms (median of 201)
  tree part only, closure table                      0.250 ms (median of 201)
2. MADE UP: 'appliances' moves from 'kitchen' (in home) to 'tech'
  parent-child table: 1 row updated
  closure table: 18 rows deleted, 12 rows inserted
  closure changed step by step = closure built again: True
  flattened levels: 5 of 74 rows changed, for example
    before ('air_conditioning', 'home', 'kitchen', 'appliances')
    after  ('air_conditioning', 'tech', 'appliances', 'appliances')
  revenue under home, the same in all three ways: 4,197,974.71 -> 3,711,366.19
  revenue under tech, the same in all three ways: 1,743,565.09 -> 2,230,173.61
3. MADE UP: a big tree of 168,421 nodes (5 levels, 20 children each)
  big_tree       168,421 rows   11.4 MB (with indexes)
  big_closure    833,241 rows   56.0 MB (with indexes)
  everything under node 2, parent-child + recursive walk       7.47 ms (median of 31)
  everything under node 2, closure table                       2.16 ms (median of 31)
```

Over five runs: the whole question 20.0 to 22.4 ms in every way; the big tree 7.5 to 8.0 ms against 2.1 to 2.2 ms. Yours will differ a little: other programs use the same server.

### 6. The tests (1 min)

```bash
uv run pytest tests/test_star_bridges.py
```

[`tests/test_star_bridges.py`](../../tests/test_star_bridges.py): thirteen tests need no database. They check on small examples in Python that equal weights add up to exactly 1, that a weighted report adds up and a plain one does not, that the closure of the made-up tree has 355 rows and that moving `appliances` step by step (18 out, 12 in) equals building it again, that the flattened levels fill a missing level from above, that the module deletes only its own tables and takes its keys from the key map, and that the made-up codes are always the same. The fourteenth needs the database (skipped when PostgreSQL cannot be reached): it builds everything inside one transaction, checks the numbers of this page, runs the module twice, and rolls everything back. About 15 s on our server.

### What you built

- [`src/orbit/data/discounts.py`](../../src/orbit/data/discounts.py), `uv run python -m orbit.data.discounts`: nine MADE-UP discount codes and 16,899 uses on real orders, seeded
- [`src/orbit/star/bridges.py`](../../src/orbit/star/bridges.py), `uv run python -m orbit.star.bridges`, run after the build and the keys: `dim_discount` (keys from the key map, -1 unknown, -3 no code), `bridge_order_discount` and `bridge_order_payment_type` with weighting factors that add up to 1 per order, `category_levels` (flattened) and `category_closure`; one transaction, checked to the cent, safe to run again
- The queries and the comparison: [`sql/135-many-to-many-and-hierarchies/`](../../sql/135-many-to-many-and-hierarchies/) (`look.sql`, `hierarchy.sql`, `compare.py`)
- Tests: [`tests/test_star_bridges.py`](../../tests/test_star_bridges.py)

**For the assistant:** revenue per discount code or per payment type comes from the fact table joined through `star.bridge_order_discount` or `star.bridge_order_payment_type` on `order_id`, with `sum(price * weighting_factor)`; a plain `sum(price)` through a bridge is an impact number and must never be added up across codes or types. The discount codes are made up. "Everything under a category" comes from `star.category_closure` (`ancestor = '...'`, joined on `descendant = dim_product.category`); departments and groups come from `star.category_levels`; both describe the made-up tree of today.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **bridge table** holds one row per pair of a many-to-many relationship (an order and a code); a **weighting factor** is the share of the order each bridge row stands for; a **closure table** holds every (ancestor, descendant, depth) pair of a tree; **flattened levels** are a tree's levels as columns.

**1.** Revenue per discount code with a plain join through the bridge added up to 14,024,857.59, while the shop made 13,591,643.70. Why?

- A. Each item of an order with two or three codes meets two or three bridge rows, so it is counted once per code (fan-out): the orders with codes were counted 2,280,891.91 instead of 1,847,678.02
- B. The bridge holds made-up prices
- C. The plain join also added the freight
- D. Some orders appear in the fact table twice

**Your answer:**

**2.** Order `020aec76...` used three codes. Its weighting factors are 0.333333, 0.333333 and 0.333334. Why is the last one different?

- A. The third code is worth more to the business
- B. PostgreSQL cannot store the same number three times in one order
- C. The codes are weighted by their discount percentages
- D. Every row but the last gets its share rounded to six decimals, and the last gets what is left, so the three add up to exactly 1 and the order's 27.90 is counted exactly once

**Your answer:**

**3.** The impact report says 5,665 orders used `FRETEGRATIS` and those orders spent 781,776.55 reais. What is true about this report?

- A. It is wrong: only the weighted report is ever right
- B. Each line is true, but an order with several codes appears in several lines, so the lines must never be added up: the report must say so
- C. Its lines add up to the shop's revenue
- D. It counts only the orders that used exactly one code

**Your answer:**

**4.** Why does every order of the fact table have at least one row in `bridge_order_discount`, even the 84,972 orders without a code?

- A. So that a plain join from the fact table through the bridge keeps every item: those orders point to the row -3, "no code", with weight 1, and the weighted report adds up to 13,591,643.70
- B. Because PostgreSQL requires a row for every order in any table that has `order_id`
- C. To make the bridge bigger, so that its indexes are used
- D. Because those orders really used a hidden code

**Your answer:**

**5.** In `bridge_order_payment_type`, order `0016dfed...` has the weights 0.745996 for credit card and 0.254004 for voucher. Where do they come from?

- A. From the money paid: 52.63 of the order's 70.55 reais by card, 17.92 by voucher; here the weight is a fact of the data, not a choice
- B. From the number of payment types: two types, so 0.5 each, then rounded
- C. From the shop's average share of vouchers
- D. From the order of the payments: the first payment gets the larger weight

**Your answer:**

**6.** The junk dimension stores `credit_card+voucher` as one combination (2,226 orders, 284,388.34 reais). What does the payment bridge add?

- A. Nothing: the junk dimension already answers every question about payment types
- B. Speed: the bridge is faster to join than the junk dimension
- C. Per-type answers that add up: "how much came in by voucher" has no single row in the junk dimension, because voucher sits in two combinations; the bridge splits the mixed orders by their weights (voucher 292,500.07)
- D. It removes the need for the fact table

**Your answer:**

**7.** The closure table of the made-up tree has 355 rows, and `small_appliances` has 5 of them. Why 5?

- A. Because `small_appliances` has 5 products
- B. Because the closure stores only the leaves and their departments
- C. One row for each name on its path from the root, itself included: (all, 4), (home, 3), (kitchen, 2), (appliances, 1), (small_appliances, 0)
- D. Because the tree has five departments

**Your answer:**

**8.** Inside a rolled-back transaction, `appliances` (with its 5 categories) moved from `kitchen` to `tech`. What did each shape have to change?

- A. All three changed one row
- B. The flattened levels changed nothing, because they store names, not parents
- C. The closure table changed one row, the parent-child table 30
- D. The parent-child table 1 row; the closure table 18 rows deleted and 12 inserted; the flattened levels 5 rows, with `appliances` moving from the subgroup column to the group column

**Your answer:**

**9.** On the shop, "revenue under home" took 20.0 to 22.4 ms in all three ways; on a made-up tree of 168,421 nodes, the walk took 7.5 to 8.0 ms and the closure 2.1 to 2.2 ms. What follows?

- A. The closure table is always three times faster, so it should replace the parent-child table everywhere
- B. The flattened levels are useless, because they were not faster
- C. The recursive walk is too slow to use
- D. On a small tree the join with 112,650 items dominates and speed does not decide: choose for simplicity and for how the tree changes; the closure pays off on big, deep trees read often, at the cost of space (833,241 rows, 56.0 MB against 11.4 MB)

**Your answer:**

**10.** "Under kitchen" gave 1,120,912.17 with the closure and with `category_group = 'kitchen'`, but 634,303.65 with `category_subgroup = 'kitchen'`. Why?

- A. The closure table counts some items twice
- B. In a flattened table you must know on which level an item sits: kitchen is a group; its subgroup column says `kitchen` only for categories with no subgroup (filled from above), while the five categories inside `appliances` have the subgroup `appliances`
- C. `category_subgroup` is empty for most categories
- D. The flattened table was built before the closure table

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Fact table, dimension table:** the table of events with numbers to add up (one row per order item) / a table that describes them (products, customers, dates).
- **Many-to-many relationship:** each thing on one side can have many partners on the other, such as orders and discount codes.
- **Bridge table, weighting factor:** a table of pairs between a fact table and a dimension / each pair's share of the fact, adding up to 1.
- **Hierarchy:** things inside things, such as a category inside a department.

### Data engineering

**1. How do you model a many-to-many relationship in a star schema?**

*Think of why a fact row cannot hold it, where the bridge hangs (a group key or the order), what a plain join does to a sum, and the two reports.*

**2. How do you store a category hierarchy in a warehouse, and how do you query "everything under one category"?**

*Think of the parent-child table and a recursive query, fixed level columns, and a table of all ancestor-descendant pairs: what each makes easy, and what happens when a category moves.*

**3. A dashboard shows revenue per tag, and the tags add up to more than the total revenue. What happened, and what do you do?**

*Think of fan-out through a bridge, weighting factors, and whether the business wanted shares or reach.*

**4. What is a ragged hierarchy, and how do you handle it?**

*Think of leaves at different depths, filling levels by a rule, and structures that do not care about depth.*

**5. How do you choose the weighting factors of a bridge table?**

*Think of equal shares, shares from the data (amounts), business rules, and the rule that each fact adds up to 1.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 81 | Many-to-many relationships in a star schema: what is a bridge table? | [Interview questions 1, 3 and 5](#answers-interview-questions), [Theory, parts 1 to 5](#1-many-to-many-one-row-cannot-hold-it) and [Practice, steps 2 and 3](#2-see-the-double-count-then-the-two-right-reports-3-min) |
| DE 102 | How do you model category hierarchies? | [Interview questions 2 and 4](#answers-interview-questions), [Theory, parts 6 to 9](#6-hierarchies-three-ways-to-store-a-tree) and [Practice, steps 4 and 5](#4-ask-the-tree-three-ways-2-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 135 | [Many-to-many and hierarchies](phase-12-data-modeling/135-many-to-many-and-hierarchies.md) | Build | 6/10 | 9/10 | 2027-04-18 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from practice steps 1 and 5 (put the next free number in the first column):

```
| N | 135 · Many-to-many and hierarchies | Bridge tables with weighting factors (made-up discount codes, real payment types) and a category hierarchy stored three ways; medians of 15 / 201 / 31 runs, 5 runs of the script | weighted reports add up to 13,591,643.70 exactly; closure lookup on a 168,421-node tree 2.1-2.2 ms (833,241 rows, 56.0 MB) | plain join through the bridge 14,024,857.59 (+433,213.89); recursive walk 7.5-8.0 ms (11.4 MB); on the shop all three 20.0-22.4 ms | `uv run python -m orbit.star.bridges`; `uv run python sql/135-many-to-many-and-hierarchies/compare.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git status` first: nothing under `data/` and no `.env` may be in the list (they are in `.gitignore`):

```bash
git status
git add -A
git commit -m "Iteration 135: Many-to-many and hierarchies"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'A star schema for the shop', theory part 6. A star puts the outer tables' columns into the dimension (flattening, denormalization on purpose), so a question is "fact table plus one join per dimension", and the walk up a tree of uneven depth happens once, in the build. That page also named the price: the department written on every product row, rewritten when a category moves. This page measures that price: 5 rows of the flattened levels for one move.
*Why not the others:* A: PostgreSQL joins many tables in one query; the snowflake on that page did. B: space is not the reason; the snowflake is often smaller. D: the build rebuilds the flat dimension every time.

**2. A.** Taught in 'CTEs, subqueries and views', theory part 4. `UNION` removes rows it has already found, which ends a loop only if a row comes back exactly the same. The walks on this page carry no depth in the step, so `UNION` there also keeps a category from being listed twice; the module's walk uses `CYCLE` as well.
*Why not the others:* B: a row with a growing counter is new every round, so `UNION` lets it through. C: `UNION ALL` keeps repeats, `UNION` drops them; in a loop that can matter. D: a primary key does not stop a walk.

**3. D.** Taught in 'Joins and their traps', theory part 5. Fan-out adds, missing partners subtract: 775 orders with payments and no items (830 payments, 162,591.95 reais) fell out of the INNER JOIN. This page's bridges avoid the second accident on purpose: every order of the fact table gets a bridge row, "no code" included.
*Why not the others:* A: PostgreSQL does not round money in a join. B: the question says nothing repeated; fan-out would make the total larger. C: prices are never NULL in the shop, and NULL prices would not explain a payment total.

**4. C.** Taught in 'Joins and their traps', theory part 4. Rows = Σ over key values of L(k) × R(k). Here it explains the double count: an order with 1 item and 3 codes gives 1 × 3 = 3 rows after joining the bridge, and `sum(price)` adds the item three times.
*Why not the others:* A and B: those are bounds for special cases (one-to-many, one-to-one), not the rule. D: that is a cross join, every row with every row, with no key at all.

**5. D.** Taught in 'Grain, facts and dimensions', theory part 3. Allocation splits an order's number between its rows so the shares add up to the original, by a written rule (that page: in proportion to price plus delivery). A weighting factor is an allocation written into a bridge, and the same leftover trick makes every order add up exactly.
*Why not the others:* A: that is storage, not modeling. B: an average would not add up to each order's own number. C: copying is the mixed-grain mistake that allocation cures (20,308,134.71 instead of 15,846,280.17).

**6. B.** Taught in 'A star schema for the shop', theory part 5. The junk dimension keeps the combinations that occur (49 of 128 possible); payment types are one text, glued with `+` in alphabetical order. That is the group-key idea from this page, applied to payments: one key per combination. This page adds a bridge for questions per type.
*Why not the others:* A: the fact table has one row per item, not per payment type. C: no such column exists. D: all types are kept, glued into one text.

**7. B.** Taught in 'Keys', theory part 5. `NULL = anything` is never true, so an inner join drops a row with a NULL key and the totals shrink silently. The unknown member keeps the row. This page adds a third special row, -3, for "no code": not unknown, but not applicable.
*Why not the others:* A: the size is the same; the reason is the join. C: integer columns can hold NULL; the fact table forbids it on purpose. D: -1 does nothing by itself; a later load moves such rows to the real row.

**8. D.** Taught in 'Keys', theory part 4. A known id keeps its number; new ids get the highest number plus one, two, three, ordered by first purchase day and then id. This page calls that very function for the discount codes, which is why `FRETEGRATIS`, the code first used, is 1, and why the codes keep their numbers when the module runs again.
*Why not the others:* A: random numbers would differ in every build. B: moving every key is what the key map prevents. C: md5 would be a hash key, which that page measured and did not choose.

**9. C.** Taught in 'Generators, decorators and context managers', theory part 8 (the list of context managers in the shop's code). `with connect() as conn:` commits when the block ends well, rolls back when it raises, and closes the connection. The module of this page raises an error when a check fails, so its five tables are never half-built.
*Why not the others:* A: the context manager closes it. B: committing after an error would save a broken build. D: the block closes the connection; the next `with` opens a new one.

**10. A.** Taught in 'Row store or column store?', theory part 1. The shop's checkout is OLTP; the star and its bridges are built for OLAP questions ("revenue per code", "revenue under home"), which read most rows of a few columns.
*Why not the others:* B: the time of day is not the difference. C: both handle text and numbers. D: they are two different kinds of work that want opposite things from a database.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** Fan-out through the bridge: rows = items of the order × codes of the order, and `sum(price)` adds every copy. The extra is 2,280,891.91 − 1,847,678.02 = 433,213.89 reais, all in the 2,696 orders with two or three codes.
*Why not the others:* B: the prices are the shop's real prices; only the codes are made up. C: the query adds `price` only. D: the fact table has one row per item; the module's checks compare it with the shop.

**2. D.** Three shares of 0.333333 add up to 0.999999. The module rounds every share but the last and gives the last row 1 minus the others, so the weights add up to exactly 1, and 27.90 × the three weights = 9.2999907 + 9.2999907 + 9.3000186 = 27.90.
*Why not the others:* A: the codes are split equally; the difference is one millionth, from rounding. B: the same value may appear in many rows. C: equal shares are this page's choice; percentages would be another written rule.

**3. B.** An impact report answers "how far did each code reach?": true per line, but it gives each code the whole order, so adding the lines counts orders with several codes again. Kimball's books call it an impact report, next to the weighted report.
*Why not the others:* A: both reports are right for their own question. C: its lines add up to 2,280,891.91 for the codes, more than the 1,847,678.02 of those orders. D: it counts every order that used the code, with or without others.

**4. A.** A bridge that covered only orders with codes would make a plain join drop 84,972 orders and 11,743,965.68 reais. With the "no code" row (-3, a not-applicable row, not unknown), the weighted report reconciles with the shop's 13,591,643.70.
*Why not the others:* B: PostgreSQL has no such rule. C: size has nothing to do with it. D: those orders used no code; that is exactly what -3 says.

**5. A.** The weighting factor of the payment bridge is each type's share of the money the order paid: 52.63 ÷ 70.55 = 0.745996 and the rest, 0.254004, for the voucher. When the data carry the shares, use them instead of an equal split.
*Why not the others:* B: an equal split would give 0.5 each. C: a shop-wide average would not make each order add up to its own payments. D: the order of payments plays no part in the weights.

**6. C.** A combination never counts twice, but it cannot answer per-type questions: voucher money sits in `voucher` (1,540 orders) and in `credit_card+voucher` (2,226). The bridge gives each type its weighted share, and the types add up to the shop's revenue.
*Why not the others:* A: per-type totals need the split. B: speed was not the point; the bridge is a larger table. D: the bridge hangs on the fact table; it does not replace it.

**7. C.** A closure table has one row per item and each of its ancestors, itself included; `small_appliances` is 4 steps below the root, so it has 4 + 1 = 5 rows. Over the tree: 1×1 + 6×2 + 23×3 + 62×4 + 5×5 = 355.
*Why not the others:* A: products are not in the closure table. B: it stores every node, groups and departments too, with all their ancestors. D: the tree has six departments, and the count is about the path, not the departments.

**8. D.** The parent-child table stores each link once; the closure table stores every ancestor pair, so the 6 moved items lose their 3 outside ancestors (18 rows) and gain 2 (12 rows); the flattened levels of the 5 categories are rebuilt, and the meaning of the columns shifts for them.
*Why not the others:* A: only the parent-child table changes one row. B: the levels are copies of the tree; they must follow it. C: the other way round, and the closure numbers are 18 and 12.

**9. D.** On the shop, the tree part takes well under half a millisecond in every way, and the join with 112,650 items takes the other 20 ms. On the big tree the closure is 3 to 4 times faster than the walk but holds 5 times as many rows. Choose by simplicity, by how often the tree changes, and by its size.
*Why not the others:* A: on the shop all three were equally fast, and the closure must be kept in step with the parent-child table. B: flattened levels are the simplest for named levels. C: 7.5 ms is fast for most uses.

**10. B.** A flattened table puts each level in its own column, so a query must name the level. Kitchen is a level-2 group; housewares and la_cuisine repeat `kitchen` in the subgroup column (filled from above), but the five categories inside `appliances` have the subgroup `appliances`, so the wrong column misses them. The closure table needs no level.
*Why not the others:* A: the closure and the group column agree to the cent. C: every column is filled; that is the point of the fill rule. D: both are built in the same transaction from the same walk.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. How do you model a many-to-many relationship in a star schema?

- **The problem:** a dimension must have one value per fact row at the declared grain; a **multivalued dimension** (codes per order, diagnoses per visit, owners per account, tags per article) has several.
- **The bridge table:** a table of pairs between the fact table and the dimension. Two designs: hang it on a **group key** (one key per combination of partners, stored on the fact row; the bridge has one row per combination and partner: small when few combinations occur, 68 in our case), or on a key the fact table already has, such as the order id (a degenerate dimension; one row per order and partner; no change to the fact table).
- **Weighting factor** on each bridge row, the partner's share of the fact; the shares of each fact add up to exactly 1 (round all but the last, give the last the remainder). **Weighted report:** `sum(measure * weighting_factor)` adds up to the real total. **Impact report:** `sum(measure)` per partner, true per line, never added up; label it.
- **Every fact must find a bridge row:** a "none" or not-applicable row for facts without partners, so inner joins keep them.
- **Alternatives:** a junk dimension of combinations (no double count, but no per-partner answers); an array column in warehouses that support nested data (no bridge, but per-partner questions need unnesting); for a few fixed partners, separate columns (primary code, secondary code).
- **Time:** if the pairs change (account owners), the bridge needs valid-from and valid-to dates, and queries pick the pairs valid at the moment asked.
- **Our numbers:** a plain join counted 14,024,857.59 against the shop's 13,591,643.70; the weighted report hit 13,591,643.70 to the cent.

#### 2. How do you store a category hierarchy in a warehouse, and how do you query "everything under one category"?

- **Parent-child (adjacency list):** one row per category with its parent. Smallest, one row per change; "everything under X" needs a **recursive CTE** (protect it against loops with `CYCLE` or a depth limit).
- **Flattened levels (fixed-depth positional hierarchy):** department, group, subgroup as columns of the product dimension. Simplest and fastest for named levels; the query must name the level (`category_group = 'kitchen'`, not `category_subgroup`), the depth is fixed, and a move rewrites the rows below.
- **Closure table (hierarchy bridge):** every (ancestor, descendant, depth) pair. "Everything under X" at any level is one join (`ancestor = X`), "the path above Y" is `descendant = Y`. Costs space (Σ (depth + 1) rows: 355 for our 97 nodes, 833,241 for a 168,421-node tree) and a move deletes and inserts the pairs that cross the moved part (18 and 12 for ours).
- **Path string / ltree:** the whole path as one column, matched by prefix; easy to read, but a move relabels the whole branch.
- **My default:** keep the parent-child table as the source of truth, derive the flattened levels and the closure table from it in the same build, so they never disagree. Flattened levels for dashboards with named levels; closure table for "anything under anything".
- **Measured:** on the shop all three took 20 to 22 ms (the fact join dominates); on a big tree the closure answered in 2.1 to 2.2 ms against 7.5 to 8.0 ms for the walk.
- **History:** if old reports must keep the old tree, version the hierarchy (valid-from, valid-to), as a slowly changing dimension.

#### 3. A dashboard shows revenue per tag, and the tags add up to more than the total revenue. What happened, and what do you do?

- **Diagnosis:** fan-out through a many-to-many: each sale with several tags appears once per tag. Check: count rows before and after the join; compare the sum of the tags with the trusted total.
- **Ask what the business wants:** shares of revenue (then a weighted report, adding up to the total) or reach ("revenue of sales that carried the tag", then an impact report that must say it does not add up, and no grand total on it).
- **Fix the model, not one query:** a bridge with a weighting factor per pair, weights adding up to 1 per sale, a "no tag" row, and a test that the weighted total equals the source total.
- **Our case:** 14,024,857.59 against 13,591,643.70; 433,213.89 invented, 23.4% of the revenue of orders with codes.

#### 4. What is a ragged hierarchy, and how do you handle it?

- **Unbalanced:** leaves at different depths (an organization chart); **ragged:** some branches skip a level (a city directly in a country with no state). Often used loosely for both ("variable depth").
- **Slightly ragged** (depth varies a little): force it into fixed columns for the deepest case and fill the gaps by a business rule, such as repeating the level above (our `auto`: business, business, business), or the item's own name.
- **Very ragged or unknown depth:** a recursive walk over the parent-child table, a closure (hierarchy bridge) table, or a path string column; none of them cares about depth.
- **Watch for:** reports by a level column that change meaning when an item moves (our `appliances` moved from the subgroup column to the group column).

#### 5. How do you choose the weighting factors of a bridge table?

- **The rule that never changes:** the weights of one fact add up to exactly 1, so that weighted totals reconcile with the source; store them with enough decimals and give the rounding remainder to one row.
- **From the data when you can:** each partner's amount (payment types: the share of the money paid by each, 0.745996 and 0.254004 in our example); each code's saving; each owner's share of an account.
- **Equal shares** when the data say nothing (our made-up codes: 1/n each).
- **Business rules:** a primary diagnosis or the first touch in marketing attribution gets more.
- **Write the rule down** next to the bridge, because the weighted report is only as meaningful as the rule; and offer the impact report beside it for "reach" questions.

---

<!-- nav:start -->
**Previous:** [134 · Kinds of fact table](134-kinds-of-fact-table.md) · **Next:** [136 · From a business question to a schema](136-from-a-business-question-to-a-schema.md) · [Phase 12: Tables built for questions](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 28 iterations)
<!-- nav:end -->
