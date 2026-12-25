# 021 · Look before you model

`ML` · `Lab` · [Phase 02: One model, end to end](README.md) · 30 minutes

**Goal:** look at the 96,470 delivered orders the way a model will see them, before any model is trained: how many rows and columns, what each column means and which ones a model may use, where values are missing, how many orders were late, and how lateness changes from month to month. Then set the newest orders aside as the exam: the orders bought from 1 June 2018 on (18,603 orders, 3.61% late) become the test set, and the 77,867 older ones (7.53% late) the training set. See, with a measurement, why splitting the orders at random would let the future leak into training.

**You will learn:** what a dataset, a row, a column, a feature and a target are; how to look at a table with pandas and its DataFrame in a few lines; what missing values are, where ours come from, and why "fill them all with 0" is a trap; what class balance is and what a rare class changes; why lateness is not the same in every month, and what that means for testing a model; what a training set and a test set are, and why a model must never see its exam; how to split by time, and why a random split is wrong for orders that happen one after another.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **The shop's database:** the orders of Olist, a Brazilian marketplace, loaded into PostgreSQL ("Postgres") in 'Meet the data: load the shop into Postgres'. Its tables are `orders`, `order_items` (one row per item of an order), `products`, `customers`, `sellers` and `geolocation` (map positions of zip code areas), among others.
- **`load_orders()` and the label `late`:** from 'The first prediction'. The function in `src/orbit/models/delivery/data.py` that returns the delivered orders whose delivery date is known, one row per order, oldest purchase first, with a column `late`: 1 if the order arrived on a later day than the day the shop promised, 0 if not. 6,534 of the 96,470 orders are late (6.77%).
- **Baseline and accuracy:** also from 'The first prediction'. The baseline is the simplest sensible prediction, here "every order arrives on time"; accuracy is right predictions divided by all predictions. On all orders the baseline scores 93.23% and catches no late order.
- **Join, fan-out, grain:** from 'Joins and their traps'. A join puts rows of two tables side by side where a key matches; fan-out is a join returning more rows than you expected because the key repeats; the grain of a table is what one row stands for (one order, one item).
- **NULL:** the database's mark for "no value here" ('NULL: the value that is not there').

> **From Kenji, head of the machine learning platform:** Before anyone trains the late-delivery model, I want two things on paper. First, a look at the data: what is in it, what is missing, and how often orders are really late. Second, one exam that every model of the team is scored on, made of orders that no model has seen while learning. If each person picks their own exam, I cannot compare two models, and a model that has secretly seen the answers will look great until it meets real customers.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Run the lab, look at the orders in pandas, split them, see the leak | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Four are about 'The first prediction', whose loader and label this page uses; four are about the shop's data from phase 01 (joins, NULL, indexes, counting with a dictionary); two come from further back, about exams for language models ('Prompting techniques', 'Thinking models and choosing a model'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 021` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **label** is the right answer of an example (here: was the order late?); a **baseline** is the simplest sensible prediction; **accuracy** is right predictions divided by all predictions; a **query** is a question to the database, written in **SQL** (the language of databases); **NULL** is the database's mark for "no value here".

**1.** *(review: 'The first prediction')* A colleague says that their model is right on 93.5% of the 96,470 delivered orders (its accuracy). What must you look at before you call the model good?

- A. Nothing: 93.5% is above 90%, which is a good score for any task
- B. Only how long the model took to train
- C. Whether it was trained with pandas or with scikit-learn
- D. The score next to the baseline "every order arrives on time" (93.23% on the same orders), and how many of the 6,534 late orders the model catches

**Your answer:**

**2.** *(review: 'The first prediction')* Why is `order_delivered_customer_date` (the moment the customer received the parcel) never an input of the late-delivery model?

- A. It has too many missing values
- B. The prediction is made on the day of the purchase, when this date does not exist yet; it is used only to make the label
- C. A date can never be an input of a model
- D. It is stored as text, which a model cannot read

**Your answer:**

**3.** *(review: 'The first prediction')* The label `late` was counted twice: once by `add_late_label()` in Python, and once by a separate SQL query in psql (PostgreSQL's tool for typing SQL). Both gave 6,534. Why count it twice?

- A. SQL is faster, so the Python count is only a backup
- B. Because pandas cannot count rows
- C. Two ways written separately that agree make a mistake in the definition of the label much less likely: a label that matters deserves an independent check
- D. Because the tests of the project fail without a second count

**Your answer:**

**4.** *(review: 'The first prediction')* A random guess says "late" for the same share p of orders as are really late. Its expected accuracy is p × p + (1 − p) × (1 − p). In a shop where half of the orders are late (p = 0.5), what accuracy does it expect?

- A. 50%
- B. 75%
- C. 87.4%
- D. 100%

**Your answer:**

**5.** *(review: 'Joins and their traps')* You want one map position for each customer from `geolocation`, which has 1,000,163 positions for 19,015 zip code areas (most areas appear many times). What do you do before joining it to `customers` on the zip code?

- A. Nothing: the database removes the repeated rows by itself
- B. Bring it to the grain of the join first: one row per zip code area, for example the average latitude and longitude per area with `GROUP BY`; then each customer meets exactly one row
- C. Use a CROSS JOIN instead, which never repeats rows
- D. Join first, then divide every sum by 152, the average number of copies

**Your answer:**

**6.** *(review: 'NULL: the value that is not there')* An order has three items, and one of them has no weight in `products` (NULL). What does `sum(product_weight_g)` over the three items give?

- A. NULL, because one NULL makes the whole sum NULL
- B. An error, because NULL cannot be added
- C. The sum of all three, with the missing weight counted as 1 kg
- D. The sum of the two known weights: `sum` skips NULLs, so the parcel looks lighter than it is

**Your answer:**

**7.** *(review: 'Indexes and query plans')* There is an index (a separate sorted structure that finds rows by a column's value without reading the whole table) on `order_purchase_timestamp`. For which filter is the planner (the part of PostgreSQL that chooses how to run a query) most likely to use it?

- A. The orders bought after 1 January 2017: almost all the rows
- B. All the orders, with no filter at all
- C. The orders bought before 1 August 2018: most of the rows
- D. The orders bought in one particular hour: a tiny share of the rows

**Your answer:**

**8.** *(review: 'Prompting techniques')* The three solved examples of the few-shot prompt (a prompt that shows solved examples before the real question) were kept apart from the 20 test cases, and a test checks that. Why?

- A. A model tested on a case it was shown gets a free right answer, and the score lies: that is leakage
- B. The model can read only three examples at a time
- C. Examples taken from the test cases would make the prompt too long
- D. The license of the test cases forbids copying them

**Your answer:**

**9.** *(review: 'Thinking models and choosing a model')* Public benchmarks (fixed sets of tasks with known answers, scored the same way for every model) suffer from contamination. What is it?

- A. Some answers of the benchmark are wrong
- B. The best models all score close to 100%, so the benchmark no longer tells them apart
- C. The questions and their answers are on the internet, which is the models' training text, so a model may have seen the exam beforehand
- D. The benchmark is written in only one language

**Your answer:**

**10.** *(review: 'Drill: count things with Python')* Without pandas, you want the number of late orders per month from a long list of (month, late) pairs, where late is 1 or 0. Which way is right and fast?

- A. For every month, walk through the whole list again and count (a loop inside a loop)
- B. One pass with a dictionary: `counts[month] = counts.get(month, 0) + late`
- C. Sort the list and take its first element
- D. `len(set(pairs))`

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a model eats, how to look at it, and how to set an exam that the model cannot cheat on. Every new word is explained the first time it appears.

### 1. A dataset is the food of a model

A model learns only from what it is given. Bad food makes a bad model, however clever the model is: if the data hides a mistake, the model learns the mistake. So before training anything, you look at the data, the way a cook looks at what is in the fridge before planning a meal.

The words for what you look at:

- A **dataset** is a collection of examples, all described the same way. Ours: the **96,470 delivered orders** that `load_orders()` returns.
- A **row** is one example: here one order. A **column** is one kind of value that every row has: for example the moment of the purchase. Our dataset has **9 columns**.
- The **target** is the column the model must predict: here `late`. "Target" and "label" mean the same thing; people say *target* for the column and *label* for one row's value in it.
- A **feature** is a column the model may use as an input to make its prediction, for example the distance from the seller to the customer.

The 9 columns, and whether each one could be a feature:

| Column | What it means | Known when the customer buys? | Use |
|---|---|---|---|
| `order_id` | the name of the order, a code of 32 characters | yes | names the row; not a feature (a random code says nothing about delivery) |
| `customer_id` | the name of the customer record; in Olist every order has its own | yes | names the row, and leads to the customer's zip code |
| `order_status` | `delivered` in every row, because the loader keeps only those | yes | not a feature: it is the same everywhere |
| `order_purchase_timestamp` | when the customer bought | yes | the moment of the prediction; the month or day of the week could be features |
| `order_approved_at` | when the payment was approved | not always: it comes after the purchase | better left out: at the moment of the prediction it may not exist yet |
| `order_delivered_carrier_date` | when the seller gave the parcel to the carrier (the delivery company) | **no**, days later | never a feature |
| `order_delivered_customer_date` | when the customer received the parcel | **no**, it is the outcome | used to make the label, never a feature |
| `order_estimated_delivery_date` | the day the shop promised, shown at the purchase | yes | a feature (how many days were promised) |
| `late` | 1 = arrived on a later day than promised, 0 = on time | **no** | the target |

The column "known when the customer buys?" is the most important one. The model makes its prediction at the purchase ('The first prediction'), so a feature may only hold what is known at that moment. A column that is filled in later, such as the day the carrier took the parcel, would be like a student who reads the answer sheet during the exam: perfect in practice, useless in real life.

Our 9 columns hold few features. The interesting ones live in other tables (part 6): where the seller and the customer are, what the parcel weighs, what it costs.

### 2. pandas and the DataFrame: looking in a few lines

**pandas** is the Python library for tables of data in memory. Its table is the **DataFrame**: named columns, one row per example, like one sheet of a spreadsheet inside Python. One column of a DataFrame is a **Series**. `load_orders()` gives a DataFrame, and a few lines answer the first questions about it:

```python
from orbit.models.delivery.data import load_orders

orders = load_orders()  # a DataFrame: 96,470 rows, 9 columns
orders.shape  # (rows, columns): (96470, 9)
orders.dtypes  # the type of each column: str, datetime64[us] or int64
orders.head()  # the first 5 rows
orders.isna().sum()  # missing values per column (part 3)
orders["late"].value_counts()  # how often each value appears: 0 -> 89,936, 1 -> 6,534
orders["late"].mean()  # 0.0677
```

What each line does:

- `shape` gives the number of rows and of columns.
- `dtypes` gives the **type** of each column, the kind of value it holds: `str` for text, `datetime64[us]` for a date and time (to the microsecond, a millionth of a second), `int64` for whole numbers.
- `head()` shows the first rows, to see real values with your own eyes.
- `isna()` gives True for every empty cell and False for every filled one; `.sum()` counts the Trues of each column, because True counts as 1.
- `value_counts()` counts how often each value of one column appears.
- `mean()` of a column of 0s and 1s is the **share of 1s**. Four orders with the labels 1, 0, 0, 0 have a mean of (1 + 0 + 0 + 0) ÷ 4 = 0.25: one in four is late. For our orders: 6,534 ÷ 96,470 = 0.0677.

One more tool groups rows: `orders.groupby(month)["late"].mean()` puts the orders of each month together and gives each month's late share (part 5). It is SQL's `GROUP BY` in pandas.

Checks that take one line each and catch real problems: is `order_id` unique, so that one row is one order (`orders["order_id"].is_unique` printed True)? Do the dates have the type of dates, not text? Are there values that cannot be right, such as a delivery before the purchase?

### 3. Missing values

A **missing value** is a cell with no value. In the database it is NULL; in pandas it is **NaN** ("not a number") in a column of numbers and **NaT** ("not a time") in a column of dates. Among our 9 columns, two have holes:

| Column | Missing | Share | Why (as far as we know) |
|---|---|---|---|
| `order_approved_at` | 14 | 0.015% | delivered orders whose approval was never recorded: the "unknown" kind of blank |
| `order_delivered_carrier_date` | 1 | 0.001% | one delivered order without a carrier date |
| all other columns | 0 | 0% | the loader kept only orders with a delivery date |

The four inputs from other tables (part 6) have more:

| Input | Missing | Why |
|---|---|---|
| distance from seller to customer | 476 orders (0.49%) | the zip code area of the customer (278 customers) or of the seller (7 sellers) appears nowhere in `geolocation`, so there is no map position |
| weight of the parcel | 16 orders (0.02%) | 2 products have no weight in `products` |
| price, delivery fee | 0 | every item has both |

What to do with a missing value? Three common answers, each with a cost:

1. **Leave the row out.** Easy and honest when the holes are few and random. Here 476 of 96,470 is half a percent. The danger: if the rows with holes are different (all from one region, say), leaving them out hides that region from the model. Our 398 training orders without a distance were late 9.3% of the time, against 7.5% for the others, so they are a little different.
2. **Fill the hole** with a typical value, such as the **median** (the middle value after sorting) of that column, computed on the training data only (part 7 explains why).
3. **Fill it and add a flag**, a new column "distance was missing" (1 or 0), so that the model can learn whether a hole itself means something.

Whatever you choose, decide it on the training set, and apply the same rule, with the same fill values, to the test set and later to every new order.

The trap is filling every hole with 0. A weight of 0 says "a parcel that weighs nothing", which is a false fact, not a blank. The same trap hides inside sums: `sum` in SQL, and `.sum()` in pandas, skip missing values. An order of three items, one without a weight, would get the weight of the two others and look lighter than it is. The lab therefore marks the total weight of such an order as missing, instead of adding up what is there.

Missing values are counted on this page; 'Gaps and wild values' treats them properly later in the course.

### 4. Class balance

The **classes** are the possible answers of the target: here 0 (on time) and 1 (late). The **class balance** is how the examples are shared out between them:

```
on time: 89,936   late: 6,534   late share: 6,534 ÷ 96,470 = 0.0677, or 6.77%
```

Read it as "about 13.8 on-time orders for every late order" (89,936 ÷ 6,534 = 13.8). When one class is much rarer than the other, the data is called **imbalanced**, and the rare class is usually the one you care about. An everyday picture: a smoke alarm hears "no fire" thousands of times for every real fire.

What imbalance changes:

- **Accuracy misleads.** Doing nothing ("always on time") is right 93.23% of the time, as 'The first prediction' showed. A model's score must always be read next to the baseline on the same orders, and next to the late orders it catches.
- **The exam needs enough rare cases.** To measure how well a model catches late orders, the test set must hold enough of them. Ours holds 672 (part 8): enough to measure, and a reason not to make the test set much smaller.
- **Training may need help.** Some models pay too little attention to a rare class. Ways to help them come later, in 'Rare classes'.

### 5. Lateness changes over time

Is one order in fifteen late in every month? The lab grouped the orders by the month of purchase. A part of its table:

| Month of purchase | Orders | Late | Late share |
|---|---|---|---|
| 2017-08 | 4,193 | 122 | 2.91% |
| 2017-10 | 4,478 | 187 | 4.18% |
| 2017-11 | 7,288 | 904 | **12.40%** |
| 2017-12 | 5,513 | 411 | 7.46% |
| 2018-01 | 7,069 | 403 | 5.70% |
| 2018-02 | 6,555 | 926 | **14.13%** |
| 2018-03 | 7,003 | 1,328 | **18.96%** |
| 2018-04 | 6,798 | 306 | 4.50% |
| 2018-05 | 6,749 | 443 | 6.56% |
| 2018-06 | 6,096 | 71 | **1.16%** |
| 2018-07 | 6,156 | 208 | 3.38% |
| 2018-08 | 6,351 | 393 | 6.19% |

The late share jumps around: from 1.16% to 18.96%, sixteen times more. The lab also grouped the orders by week (Monday to Sunday) and listed the worst weeks with at least 100 orders. Two bad periods stand out:

| Week of purchase | Orders | Late share |
|---|---|---|
| 20 to 26 Nov 2017 | 2,915 | 17.3% |
| 27 Nov to 3 Dec 2017 | 2,046 | 14.6% |
| 12 to 18 Feb 2018 | 1,595 | 12.9% |
| 19 to 25 Feb 2018 | 1,713 | 19.0% |
| 26 Feb to 4 Mar 2018 | 1,849 | **26.3%** |
| 5 to 11 Mar 2018 | 1,598 | 24.8% |
| 12 to 18 Mar 2018 | 1,541 | 21.1% |

The first period is the week of Black Friday (24 November 2017, a day of big sales), the busiest week of the data, and the week after it: probably more parcels than the carriers could move in time. The second is five weeks in a row from mid-February to mid-March 2018, with up to one order in four late; the data does not say why. The first months of the data are tiny (one order in September 2016, 265 in October, one in December), so their shares mean little.

This matters for testing. A model is trained on the past and used on the future, and **the future does not always look like the past**. The months after our data could be calm like June 2018 or stormy like March 2018. An honest exam must show how a model does on a period it has never seen (part 8). When the world changes under a model in use, it is called drift; 'The world moved: drift by hand' measures it, later in the course.

### 6. Inputs from other tables

The useful features need four more tables. For each order, the lab finds:

- the **distance** from the seller to the customer: the zip code of each comes from `sellers` and `customers`, the map position of each zip code area from `geolocation`, and a formula turns two positions into kilometres (the **haversine formula**, which follows the curve of the Earth; 'Features from time and place' explains it, and 'The first model, end to end' gives Orbit a helper for it);
- the **weight** of the parcel, from `products`, added up over the items;
- the **price** and the **delivery fee** (in Olist, `freight_value`), from `order_items`, added up over the items.

Two traps from 'Joins and their traps' wait on the way:

- **`geolocation` has many rows per zip code area**: 1,000,163 rows for 19,015 areas. Joined directly, every item would be repeated once per map point. So the positions are first averaged per area (one row per area), and then joined.
- **An order can have several items**: 9,635 orders have more than one, and 1,275 have more than one seller. The query returns one row per item (110,189 rows), and pandas brings them back to the grain "one order" with `groupby("order_id")`: the sum of the prices, the sum of the fees, the sum of the weights, and the distance to the **farthest** seller (the parcel that travels farthest decides when the order is complete).

Then, on the training set only (part 7 says why), the lab cut the orders into four groups of equal size by each input: the **quartiles** (the lowest quarter of the values, the second, the third, the highest). For each quarter, the late share:

| Input | Lowest quarter | 2nd | 3rd | Highest quarter |
|---|---|---|---|---|
| distance (km) | 0 to 209: **4.08%** | 209 to 444: 7.39% | 444 to 806: 8.30% | 806 to 5,339: **10.30%** |
| delivery fee (reais) | 0 to 13.8: **4.00%** | 13.8 to 16.8: 7.50% | 16.8 to 23.7: 9.35% | 23.7 to 1,002: **9.27%** |
| price (reais) | 0.85 to 45.9: 6.47% | 45.9 to 86.9: 7.43% | 86.9 to 149.9: 7.66% | 149.9 to 13,440: 8.57% |
| weight (kg) | 0 to 0.3: 6.88% | 0.3 to 0.8: 7.48% | 0.8 to 2.15: 7.67% | 2.15 to 184.4: 8.11% |

Read the first row: an order whose seller is farther than 806 km was late 10.30% of the time, two and a half times as often as one within 209 km (4.08%). The distance and the fee (which itself grows with the distance) carry a clear signal; the price and the weight a weak one. This is a hint for 'The first model, end to end', not a proof: two inputs can each look useful and say the same thing twice.

Looking also shows odd values. 4 orders have a distance above 4,000 km, more than the width of Brazil: a few map points in `geolocation` are wrong. The smallest weight is 0 g, which no real parcel has. Such values are noted now and treated later ('Gaps and wild values').

### 7. Training set and test set

A model learns from examples, and then we need to know how well it will do on examples it has never seen. Scoring it on the examples it learned from says little: a student who memorized last year's exam with its answers scores 100% on that exam and may know nothing.

So the examples are split in two parts:

- The **training set**: the examples the model learns from.
- The **test set**: examples kept aside, never shown to the model while it learns, and used **once, at the end**, to measure how good it is. It is the exam.

Three rules keep the exam honest:

1. **The model never trains on a test example.** That is the whole point.
2. **You do not tune by the exam.** If you try ten models, check each on the test set and keep the best, the test set has helped choose the model, and its score is too optimistic. Choosing between models needs a third part, the validation set, which 'An honest exam: validation' adds later.
3. **You do not explore with the exam either.** If you look at the test orders to decide which features to use, the exam shapes the model through you. This is why part 6 measured the late share by distance on the training set only.

When the answer slips into what the model learns, it is called **leakage**: the model "knows" something it could not know in real use, and its score lies. Few-shot examples taken from the test questions ('Prompting techniques') and benchmarks whose answers are on the internet ('Thinking models and choosing a model') are the same problem.

### 8. Split by time

How do you choose the test orders? Our orders happen one after another, and the model will be used on **future** orders. So the honest exam is the latest period: train on the past, test on what came after. This is a **split by time**: one **cut date**; every order bought before it goes into the training set, every order bought at or after it into the test set.

Our cut: **1 June 2018, 00:00**. It leaves about four fifths of the orders for training and the last three whole months (June, July, August 2018) for the exam:

| Part | Orders bought | Orders | Late | Late share | Baseline "always on time" |
|---|---|---|---|---|---|
| training set | 15 Sep 2016 to 31 May 2018 | 77,867 | 5,862 | 7.53% | 92.47% |
| test set | 1 Jun 2018 to 29 Aug 2018 | 18,603 | 672 | 3.61% | **96.39%** |
| all | | 96,470 | 6,534 | 6.77% | 93.23% |

The test set is 18,603 ÷ 96,470 = 19.3% of the orders. Three things to notice:

- **The exam is calmer than the past.** 3.61% late in the test set, 7.53% in the training set: June 2018 was the calmest month of all (part 5). A model trained on stormier months will meet a calmer world. That is real life, and the exam shows it instead of hiding it.
- **The bar moves.** On the test set, "always on time" scores 96.39%, not 93.23%. A model of the next page is compared with the baseline **on the same test set**: 96.39% accuracy and 0 of 672 late orders caught.
- **The newest months are not missing their late orders.** A worry: if the data was taken while some parcels of August 2018 were still on the way, the late ones would be missing (they arrive last), and August would look better than it was. We counted the orders of 2018 that are still `shipped` (on the way, no delivery date) by month of purchase: 74, 57, 133, 99, 54, 43, 60, 47 from January to August. No pile-up at the end, so the test set is not quietly missing its late orders.

One subtle point, kept on purpose. 2,438 training orders were bought before the cut but **delivered after it**, and 20.3% of them were late, almost three times the usual share: of course, because late parcels are the ones still travelling. On the morning of 1 June 2018, nobody knew their labels yet. Our split keeps them in training anyway: what is "from the future" there is only the outcome of those orders, not any order of the test period. A stricter split leaves a **gap** of a few weeks between the two parts; 'Leakage: when the answer hides in the data' and 'Labels that arrive late' come back to this.

### 9. Why a random split leaks the future here

The usual way to split, in most tutorials, is at random: shuffle the rows and cut off a fifth. scikit-learn (the standard Python library of ready-made models, added in 'The first prediction') does it with `train_test_split`, which shuffles by default (`shuffle=True`). For our orders, that is wrong, and the lab measures why.

It split the same 96,470 orders at random, with a test set of the same size (18,603 orders), and with a **seed** of 21 (the starting number of the random number generator, so that every run picks the same orders):

- **Half of what the model learns from lies in the future.** For a typical test order, 50.0% of the training orders were bought *after* it. With the split by time: 0.0%.
- **The future is hidden.** The random test set has 6.83% late orders, almost the share of all orders, because it mixes all months. It cannot show that the newest months behave differently (3.61%).
- **A cheating rule looks useful.** The lab tried a rule that no one could use in real life: "call an order late if, among the training orders bought in the same week (Monday to Sunday), at least 20% were late". After a random split, every test order has neighbours from its own week in the training set, whose outcomes tell whether that week was a storm:

| Split | Accuracy | Late orders caught | Orders called late |
|---|---|---|---|
| random | 90.51% | **231 of 1,270** | 957 |
| by time | 96.39% | **0 of 672** | 0 |

After the random split, the rule catches 231 late orders, and 24% of the orders it calls late really are late (231 ÷ 957), more than three times the share of all orders. It looks like a real signal. After the split by time, the test weeks have no training orders at all (except 1 to 3 June, whose week began in May), so the rule knows nothing and never says "late". The second line is the truth: on the day of a real purchase, the other orders of that week have not arrived yet, so nobody knows whether the week is a storm. The random split let that knowledge **leak** from the future into training.

The rule here is deliberately crude, but a real model does the same thing more quietly: any feature that differs from week to week (the month, a seller's recent orders, the weather) lets it recognize "a storm week" from its neighbours. Its score after a random split would be too good, and the first weeks in real use would disappoint.

When is a random split fine? When the examples do not depend on time or on each other, and the model will meet new examples of the same kind: photos of cats and dogs, for instance. For anything that happens in time (orders, rides, prices, clicks), split by time.

### 10. The split in Orbit's code

The split lives in the product, so that every model of the late-delivery problem is scored on the same exam: [`src/orbit/models/delivery/split.py`](../../src/orbit/models/delivery/split.py).

```python
from orbit.models.delivery.data import load_orders
from orbit.models.delivery.split import CUT_DATE, split_by_time

train, test = split_by_time(load_orders())  # cut at CUT_DATE = 2018-06-01 00:00
```

- **`split_by_time(orders, cut=CUT_DATE)`** returns two DataFrames, `(train, test)`: the rows bought before the cut, and the rows bought at or after it. Both keep all the columns of `orders` and the original order of the rows; every row lands in exactly one part, and keeps its **index** (pandas' label for each row), so it can be found again in `orders`.
- It refuses, with an error, a row without a purchase time (it would fit in neither part and vanish silently) and a cut that leaves one part empty.
- The cut is a constant in the code, `CUT_DATE`, not a share. A share ("the newest 20%") would move the cut each time new orders arrive, and two models trained a month apart would be scored on different exams.
- `uv run python -m orbit.models.delivery.split` prints both parts.

The lab itself, which prints every number of this page, is [`labs/021-look-before-you-model/look.py`](../../labs/021-look-before-you-model/look.py), with its output in [`results.md`](../../labs/021-look-before-you-model/results.md). The whole run took **2.1 s** inside the script (median of five runs, 2.0 to 2.3 s), and about 3.5 s with starting Python and importing the libraries.

### Key terms

| Term | Meaning |
|---|---|
| **Dataset** | A collection of examples, all described the same way; here the 96,470 delivered orders |
| **Row** | One example in a table; here one order |
| **Column** | One kind of value that every row has, such as the purchase time |
| **Feature** | A column the model may use as an input; it must be known at the moment of the prediction |
| **Target** | The column the model must predict; here `late` (its value in one row is the label) |
| **pandas** | The Python library for tables of data in memory |
| **DataFrame** | pandas' table: named columns, one row per example |
| **Series** | One column of a DataFrame |
| **Missing value** | A cell with no value: NULL in the database, NaN or NaT in pandas |
| **NaN, NaT** | pandas' marks for a missing number ("not a number") and a missing date ("not a time") |
| **Class balance** | How the examples are shared out between the answers; 6.77% late, 93.23% on time |
| **Imbalanced data** | Data where one class is much rarer than the other; here about 13.8 on-time orders per late one |
| **Quartile** | One of four groups of equal size made by sorting values; the lowest quarter, the second, the third, the highest |
| **Training set** | The examples a model learns from |
| **Test set** | Examples kept aside, never seen while training, used once at the end to measure the model: the exam |
| **Split by time** | Training set = examples before a cut date, test set = examples from the cut date on |
| **Cut date** | The moment that separates the training set from the test set; ours is 1 June 2018, 00:00 |
| **Random split** | Shuffling the examples and cutting off a share as the test set; wrong for examples that happen in time |
| **Leakage** | Information the model could not have in real use slipping into training, which makes its score lie |

### Common mistakes

- Training before looking. A column that is filled in after the purchase, a label with a wrong definition or a join with fan-out goes straight into the model.
- Using a column that is not known at the moment of the prediction, such as the carrier date, as a feature.
- Filling every missing value with 0: a weight of 0 is a false fact, not a blank. And letting a sum skip the missing items, so that a parcel looks lighter than it is.
- Splitting orders at random. Half of the training orders then lie in a test order's future, and a rule that cannot work in real life looked useful (231 late orders caught, instead of 0).
- Comparing a model on the test set with the baseline's score on all orders (93.23%) instead of on the same test set (96.39%).
- Looking at the test set to choose features, or checking many models on it and keeping the best: the exam then shapes the model, and its score is too optimistic.
- Defining the test set as a share ("the newest 20%") that moves when new data arrives, so that two models are scored on different exams.
- Joining `geolocation` without averaging it per zip code area first, or counting orders after joining their items.

### Read more

- pandas docs, [*10 minutes to pandas*](https://pandas.pydata.org/docs/user_guide/10min.html) (the DataFrame, selecting, grouping) and [*Working with missing data*](https://pandas.pydata.org/docs/user_guide/missing_data.html) (NaN, NaT, `isna`, how sums skip them).
- scikit-learn docs, [*train_test_split*](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.train_test_split.html) (look at `shuffle=True`, the default) and [*Cross-validation*](https://scikit-learn.org/stable/modules/cross_validation.html), section "Time Series Split", for splits that respect time.
- Google's Machine Learning Crash Course, [*Dividing the original dataset*](https://developers.google.com/machine-learning/crash-course/overfitting/dividing-datasets): training, validation and test sets in plain words.
- Pedro Domingos, [*A Few Useful Things to Know About Machine Learning*](https://homes.cs.washington.edu/~pedrod/papers/cacm12.pdf) (2012), the paper of this phase: the section "It's generalization that counts" is about why the test set must stay unseen.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. The shop's **database** (PostgreSQL, in the container `orbit-postgres`) must be running with the shop loaded, as after 'Meet the data: load the shop into Postgres'. Nothing on this page changes the database: every query only reads.

### 1. Run the lab, and read the script while it runs (2 min)

```bash
uv run python labs/021-look-before-you-model/look.py
```

`uv run` runs the script with the project's libraries. It takes about 4 seconds and prints seven parts: rows and columns, missing values, class balance, the months, the split by time, the random split, and the inputs from other tables. Open [`labs/021-look-before-you-model/look.py`](../../labs/021-look-before-you-model/look.py): the text at the top lists the seven steps and explains every word, and each function says what goes in and what comes out. Compare the first parts with ours:

```
=== Part 1: rows and columns ===
shape: 96,470 rows, 9 columns
...
order_id unique (one row per order): True

=== Part 2: missing values ===
                               missing  share
...
order_approved_at                   14 0.015%
order_delivered_carrier_date         1 0.001%
...

=== Part 3: class balance ===
on time (0): 89,936  late (1): 6,534
late share (mean of the 0/1 column): 0.0677
on-time orders per late order: 13.8
```

The full output of our run is in [`results.md`](../../labs/021-look-before-you-model/results.md). Your numbers must be the same: nothing in the lab is random except the random split, and that one has a fixed seed.

### 2. Look at the orders yourself, in pandas (3 min)

A **DataFrame** (pandas' table) answers questions in one line each. Start Python with the project's libraries:

```bash
uv run python
```

and type, line by line:

```python
from orbit.models.delivery.data import load_orders

orders = load_orders()  # the delivered orders, one row per order, with the label `late`
orders.shape  # (rows, columns)
orders.iloc[0]  # the first row, one value per line (iloc: a row by its position)
orders.isna().sum()  # how many cells are empty in each column
orders["late"].mean()  # the late share: the mean of a 0/1 column

# The late share per day of the week of the purchase (0 = Monday, 6 = Sunday):
day = orders["order_purchase_timestamp"].dt.dayofweek  # .dt reaches into the dates
orders.groupby(day)["late"].mean().round(4)

# The promised number of days: from the day of the purchase to the promised day.
promised = (
    orders["order_estimated_delivery_date"] - orders["order_purchase_timestamp"].dt.normalize()
)
promised.dt.days.describe()  # count, mean, spread, smallest, quartiles, largest
```

- `.dt` gives the date parts of a column of dates: `.dt.dayofweek` the day of the week, `.dt.normalize()` the date at midnight.
- `groupby(day)["late"].mean()` is SQL's `GROUP BY` with `avg(late)`: one late share per day of the week.
- `describe()` gives the count, the mean, the **standard deviation** (how far the values typically are from the mean), the smallest value, the three quartile edges and the largest value.

Are some days of the week worse than others? Is the shop's promise always the same number of days? Look, and write one sentence about what you see. Then compare with our server: the late share went from 7.44% for orders bought on a Monday to 6.22% on a Sunday, a small difference; the promise went from 3 to 156 days, with a median (the middle value) of 24 days and a mean of 24.4. So the promise differs from order to order, and since it is known at the purchase, it could be a feature. Leave Python with `exit()`.

### 3. The split, and the bar it sets (2 min)

```bash
uv run python -m orbit.models.delivery.split
```

`python -m orbit.models.delivery.split` runs [`split.py`](../../src/orbit/models/delivery/split.py) as a program. What our server printed:

```
cut date: 2018-06-01 00:00:00  (bought before it: training; at or after it: test)
training set: 77,867 orders, 2016-09-15 to 2018-05-31, 5,862 late (7.53%)
test set:     18,603 orders, 2018-06-01 to 2018-08-29, 672 late (3.61%)
test share of all orders: 19.3%
```

Now find Part 4 and Part 5 in the lab's output. Part 4 is the month table of theory part 5: find November 2017, March 2018 and June 2018. Part 5 adds the baseline on each part and the check of the newest months:

```
baseline 'always on time' on the training set: accuracy 92.47%
baseline 'always on time' on the test set: accuracy 96.39%
training orders delivered on or after the cut (label unknown on the cut day): 2,438, of them late: 20.3%
orders still 'shipped' (no delivery yet), by month of purchase in 2018:
  2018-01: 74  2018-02: 57  2018-03: 133  2018-04: 99  2018-05: 54  2018-06: 43  2018-07: 60  2018-08: 47
```

The second line is the bar for 'The first model, end to end': 96.39%, with 0 of 672 late orders caught.

### 4. See the leak, and move it (2 min)

Find Part 6 in the output:

```
=== Part 6: a random split lets the future leak in ===
random   test late share 6.83%; on average 50.0% of the training orders are newer than a test order
by time  test late share 3.61%; on average 0.0% of the training orders are newer than a test order
rule: 'late if the training late share of the order's week >= 0.2'
random   accuracy 90.51%, caught 231 of 1,270 late orders, called 957 orders late
by time  accuracy 96.39%, caught 0 of 672 late orders, called 0 orders late
```

The function behind the rule is `week_rule()` in the lab: it computes the late share of each week on the training orders, and looks up each test order's week. Change how bad a week must be, and the seed of the random split:

```bash
uv run python labs/021-look-before-you-model/look.py --threshold 0.15
uv run python labs/021-look-before-you-model/look.py --threshold 0.25
uv run python labs/021-look-before-you-model/look.py --seed 7
```

What our runs gave for the random split (the split by time catches 0 every time):

| Run | Late orders caught | Orders called late | Accuracy |
|---|---|---|---|
| threshold 0.15 | 395 of 1,270 | 1,854 | 87.45% |
| threshold 0.20 (default) | 231 of 1,270 | 957 | 90.51% |
| threshold 0.25 | 82 of 1,270 | 346 | 92.19% |
| seed 7, threshold 0.20 | 226 of 1,253 | 948 | 90.60% |

Whatever the setting, the random split makes the cheating rule look useful, and the split by time shows it is worth nothing. A lower threshold calls more orders late, catches more, and loses accuracy: the trade-off from 'The first prediction' again.

### 5. The tests (1 min)

```bash
uv run pytest tests/test_delivery_split.py tests/test_lab_021_look.py
```

**pytest** (the tool that runs the project's tests) runs two files. [`tests/test_delivery_split.py`](../../tests/test_delivery_split.py) builds six made-up orders around the cut (one second before it, exactly on it, one second after it) and checks that the cut itself belongs to the test set, that every row lands in exactly one part with its index, that every training order is older than every test order, and that a missing time or a cut outside the data is refused. Its last test splits the real shop and expects 77,867 and 18,603 orders; it is skipped when PostgreSQL cannot be reached. [`tests/test_lab_021_look.py`](../../tests/test_lab_021_look.py) checks the lab's small functions on made-up rows: the missing values, the months, the "newer" share, the week rule, the distance (São Paulo to Rio de Janeiro, about 360 km), and the return to one row per order. On our server: 18 passed in 1.7 s.

### What you built

- A look at the dataset in a script that anyone can run again: [`labs/021-look-before-you-model/look.py`](../../labs/021-look-before-you-model/look.py), with its output in [`results.md`](../../labs/021-look-before-you-model/results.md)
- The facts every later model of the problem starts from: 96,470 orders, 9 columns, 15 missing values in the order columns, 6.77% late, the late share from 1.16% to 18.96% by month, and four inputs from other tables, of which the distance and the delivery fee carry the clearest signal
- The exam of the late-delivery model, shared by every model: [`split_by_time()`](../../src/orbit/models/delivery/split.py), cut at 1 June 2018; training set 77,867 orders (7.53% late), test set 18,603 orders (3.61% late), baseline on the test set 96.39%
- A measurement of why a random split is wrong here: half of the training orders in a test order's future, and a cheating rule that caught 231 late orders instead of 0
- Tests that need no database: [`tests/test_delivery_split.py`](../../tests/test_delivery_split.py) and [`tests/test_lab_021_look.py`](../../tests/test_lab_021_look.py)

**For the assistant:** every later model of late deliveries trains on `train` and is scored on `test` from `train, test = split_by_time(load_orders())` (`from orbit.models.delivery.split import split_by_time`). The cut is `CUT_DATE = 2018-06-01 00:00:00` on `order_purchase_timestamp`: training 77,867 orders (5,862 late, 7.53%), test 18,603 orders (672 late, 3.61%), baseline "always on time" on the test set 96.39% with 0 late orders caught. Do not change the cut, and do not split a second way.

## Quiz after

These questions are about what you did and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **feature** is a column the model may use as an input; the **target** is the column it must predict (`late`); the **training set** is what the model learns from, and the **test set** is the exam it never sees while learning; a **split by time** puts the older orders into training and the newer ones into the test.

**1.** `orders["late"].mean()` printed 0.0677. What is that number?

- A. The average delay of an order, in days
- B. The share of rows whose label is missing
- C. The late share: the mean of a column of 0s and 1s is the share of 1s, here 6,534 ÷ 96,470
- D. The accuracy of a model on the orders

**Your answer:**

**2.** What does `split_by_time(orders)` return on the full shop?

- A. Two DataFrames (pandas tables), `(train, test)`: 77,867 orders bought before 1 June 2018 (7.53% late) and 18,603 bought from 1 June 2018 on (3.61% late), every row in exactly one part
- B. A random 80% of the orders for training and the other 20% for the test
- C. Three parts: training, validation and test
- D. Only the test set, sorted newest first

**Your answer:**

**3.** Why does a random split leak the future for our orders?

- A. A random split loses some rows on the way
- B. Orders of the same weeks land in both parts: on average 50% of the training orders were bought after a test order, so a model can learn "this week was bad" from orders whose outcome nobody knows on the day of a real purchase; the week rule caught 231 late orders after the random split and 0 after the split by time
- C. A random split puts all the late orders into the test set
- D. `train_test_split` has a bug with dates

**Your answer:**

**4.** There are 89,936 on-time orders and 6,534 late ones. What does that say about the class balance, and what follows from it?

- A. The classes are balanced, because there are exactly two of them
- B. The data is imbalanced, about 13.8 on-time orders per late one: accuracy must be read next to the baseline, and the test set must still hold enough late orders (672) to measure how many a model catches
- C. Most late orders should be deleted, so that the two classes are equal
- D. A model trained on it will call half of the orders late

**Your answer:**

**5.** The look found 14 orders without an approval time, 476 without a distance (their zip code area is not in `geolocation`) and 16 without a weight. What is the right way to treat such missing values?

- A. Delete every row that has any hole, without counting them
- B. Fill every hole with 0, so that the model gets numbers everywhere
- C. Nothing: pandas handles missing values by itself
- D. Count them, find out why they are missing, and choose per column: leave the rows out, fill with a typical value computed on the training set, or fill and add a "was missing" flag; then apply the same rule to the test set

**Your answer:**

**6.** The baseline "always on time" scores 93.23% on all orders and 96.39% on the test set. Which score must 'The first model, end to end' beat?

- A. 93.23%, the famous number from 'The first prediction'
- B. 92.47%, the baseline on the training set
- C. 100%, or the model is useless
- D. 96.39%: a model is compared with the baseline on the same test set, and the newest orders were late less often (3.61%), so doing nothing scores higher there

**Your answer:**

**7.** Why did the lab measure the late share by quarter of the distance, weight, price and fee on the training set only?

- A. The test orders have no distance
- B. It is faster on fewer rows
- C. Choosing features after looking at the exam lets the exam shape the model, and its final score would be too optimistic: the test set stays unseen until the end
- D. pandas cannot group the test set

**Your answer:**

**8.** Which of these could be a feature of the late-delivery model?

- A. The distance between the seller and the customer, which is known when the customer buys
- B. `order_delivered_customer_date`, the moment the parcel arrived
- C. `order_delivered_carrier_date`, the moment the carrier took the parcel
- D. `late`, the column to predict

**Your answer:**

**9.** The late share was 18.96% for the orders bought in March 2018 and 1.16% in June 2018. What does that mean for testing a model?

- A. The future can look different from the past: a test on a later period shows how the model does on months it has never seen, as in real use, while a random split mixes all months and hides it (its test set had 6.83% late)
- B. Those months are errors in the data and must be deleted
- C. A model cannot be tested on the orders of 2018
- D. Nothing: the late share is the same in every month, apart from chance

**Your answer:**

**10.** 2,438 training orders were bought before 1 June 2018 but delivered after it, and 20.3% of them were late. What does that show?

- A. The split loses these orders
- B. These orders are in the test set
- C. The split by time is wrong, and a random split would be better
- D. On 1 June 2018 their labels were not known yet, and the late ones are exactly those still on the way; the split keeps them on purpose, and a stricter split would leave a gap of a few weeks between the two parts

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Feature:** a column a model uses as an input. **Target** (or label): the column it predicts.
- **Training set:** the examples a model learns from. **Test set:** examples kept aside as the exam, never seen while learning.
- **Missing value:** a cell with no value (NULL in a database, NaN in pandas).
- **Class balance:** how the examples are shared out between the answers, such as 6.77% late and 93.23% on time.

### Machine learning

**1. What do you look at first when you get a new dataset?**

*Think of the grain (what one row is), the target and how it was made, which columns are known at the moment of the prediction, missing values, class balance, and how things change over time.*

**2. How do you split data into a training set and a test set, and when is a random split wrong?**

*Think of orders that happen one after another, a model used on the future, and the cheating week rule: 231 late orders caught after a random split, 0 after a split by time.*

**3. How do you handle missing values?**

*Think of why a value is missing, the three ways (leave out, fill, fill and flag), why 0 is a trap, and on which part of the data the fill value is computed.*

**4. What is class imbalance, and what does it change in your work?**

*Think of 13.8 on-time orders per late one, the 93.23% of doing nothing, and how many late orders the exam needs.*

**5. Why must the test set stay unseen, and what counts as "seeing" it?**

*Think of training on it, but also of choosing features, models or settings by looking at it.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The plan gives this iteration no question from the banks: splitting, leakage and missing values come back in the bank questions of later iterations, such as 'An honest exam: validation', 'Leakage: when the answer hides in the data' and 'Gaps and wild values'.

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 021 | [Look before you model](phase-02-first-model/021-look-before-you-model.md) | Lab | 7/10 | 9/10 | 2027-01-16 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md) (put the next free number in the first column). This row fixes the exam and its bar for every later model of late deliveries:

```
| N | 021 · Look before you model | Late-delivery exam: split by time at 2018-06-01, test set 18,603 orders (672 late, 3.61%), training set 77,867 (5,862 late, 7.53%) | baseline "always on time" on the test set: accuracy 96.39%, 0 of 672 caught | a random split instead: a week-lookup rule caught 231 of 1,270 late orders (leak), 0 with the split by time | `uv run python labs/021-look-before-you-model/look.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 021: look before you model"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'The first prediction', theory parts 3 to 5. Doing nothing ("every order arrives on time") already scores 93.23% on the same orders and catches 0 late orders. A model at 93.5% is barely above that bar; what matters is how many of the 6,534 late orders it finds, and at what cost in false alarms.
*Why not the others:* A: 90% is excellent for some tasks and below doing nothing for ours. B: training time says nothing about how good the predictions are. C: the library does not change what the score means.

**2. B.** Taught in 'The first prediction', theory part 2. The model predicts at the purchase, and the delivery date is only known when the parcel arrives. It is the raw material of the label, so using it as an input would hand the model the answer. This page calls such a column "not known when the customer buys".
*Why not the others:* A: it is filled in for all 96,470 orders that the loader keeps. C: dates known at the purchase, such as the promised day, can be inputs. D: it is a pandas date (datetime64), not text.

**3. C.** Taught in 'The first prediction', theory part 7 and practice step 3. The Python label compares days with `.dt.normalize()`; the SQL count compares `::date`. Written separately, they could disagree if one of them had a mistake; both gave 6,534, so the definition is computed as intended.
*Why not the others:* A: speed is not the point; the counts check each other. B: pandas counts easily (`orders["late"].sum()`). D: the tests check the label on made-up orders; the second count is a check on the real data.

**4. A.** Taught in 'The first prediction', theory part 5. With p = 0.5: 0.5 × 0.5 + 0.5 × 0.5 = 0.25 + 0.25 = 0.5, or 50%. When the classes are equal, a guess in the same proportions is a coin toss. With our p = 0.0677 the same formula gives about 87.4%, because most guesses say "on time" and most orders are on time.
*Why not the others:* B: 75% would need more right guesses than chance allows. C: 87.4% is the expected accuracy for p = 0.0677, our shop. D: no guess that ignores the order can be right every time.

**5. B.** Taught in 'Joins and their traps', theory parts 4 and 5. `geolocation` is not at the grain "one zip code area": joined directly, each customer is repeated once per map point (15,083,455 rows for 99,441 customers). Averaging per area first makes the zip code unique on that side, so the join cannot repeat anyone. The lab of this page does exactly this, in its `zip_position` step.
*Why not the others:* A: the database returns every matching pair; it removes nothing by itself. C: a CROSS JOIN pairs every row with every row, the most repetition there is. D: the number of copies differs from area to area (one area has 1,146 points), so no single divisor repairs the sums.

**6. D.** Taught in 'NULL: the value that is not there', theory part 3. `sum`, `avg`, `min` and `max` skip NULLs, so the sum covers the two known weights only. For a total weight that is a quiet error: the parcel looks lighter than it is. The lab of this page marks such an order's weight as missing instead.
*Why not the others:* A: plain arithmetic (`NULL + 1`) gives NULL, but aggregate functions skip NULLs. B: no error; NULL is skipped. C: SQL never invents a value for NULL.

**7. D.** Taught in 'Indexes and query plans', theory part 7. An index pays off when a filter keeps a small share of the rows (selectivity); for most of a table, reading everything in order is cheaper than jumping from the index to each row. One hour of purchases is a tiny share, so the index wins there.
*Why not the others:* A and C: almost all or most of the rows: the planner reads the whole table. B: with no filter, every row is needed, and the index does not help.

**8. A.** Taught in 'Prompting techniques', theory part 3. If a test case is also a solved example in the prompt, the model gets that case right for free, and the score says nothing about new cases. The name for it is leakage. This page meets the same problem with orders: a test order must never help the model learn.
*Why not the others:* B: models read far more than three examples. C: three examples are short either way; the reason is the honesty of the score. D: the cases were written for the course.

**9. C.** Taught in 'Thinking models and choosing a model', theory part 5. Contamination is a model having seen the benchmark's answers during training, like a student who saw the exam beforehand. Its score then measures memory, not skill. A test set that leaks into training is the same problem.
*Why not the others:* A: wrong answers in a benchmark are a different flaw. B: that is saturation. D: the language is not what contamination means.

**10. B.** Taught in 'Drill: count things with Python', theory part 3. One pass through the list, and a dictionary finds each month's counter in about the same short time however many months there are. `get(month, 0)` gives 0 for a month seen for the first time.
*Why not the others:* A: a loop inside a loop walks the whole list once per month; it works, but slowly. C: sorting puts the pairs in order and counts nothing. D: that counts the different pairs, at most 2 per month.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. C.** The mean adds up the values and divides by their number. In a column of 0s and 1s, the sum is the number of 1s, so the mean is the share of 1s: 6,534 ÷ 96,470 = 0.0677, or 6.77% late.
*Why not the others:* A: `late` is 1 or 0, not a number of days. B: `late` has no missing value (`isna().sum()` gave 0). D: no model made a prediction here; the late share is a fact about the data.

**2. A.** `split_by_time` puts every order bought before `CUT_DATE` (1 June 2018, 00:00) into the training set and every order bought at or after it into the test set: 77,867 and 18,603 orders, every row in exactly one part, with its index kept.
*Why not the others:* B: that is a random split, the one this page warns against. C: a validation set comes later, in 'An honest exam: validation'. D: it returns both parts, in their original order (oldest first).

**3. B.** After a random split, every week has orders on both sides, so the outcomes of a test order's neighbours, which on the day of a real purchase are still unknown, are in the training set. The crude week rule turned that into 231 late orders caught; after the split by time, with no training order from the test weeks, it caught 0.
*Why not the others:* A: every row lands in one part either way. C: the random test set had 1,270 late orders of 6,534, about its fair share. D: `train_test_split` works as documented; it shuffles by default (`shuffle=True`), which is the problem for data in time.

**4. B.** 89,936 ÷ 6,534 = 13.8 on-time orders per late one. With such imbalance, doing nothing scores 93.23%, so accuracy must be read next to the baseline and next to the late orders caught; and the exam must keep enough late orders (672) for that count to mean something.
*Why not the others:* A: balance is about how many examples each class has, not how many classes there are. C: deleting real examples throws away information; ways to help a model with a rare class come in 'Rare classes'. D: a model trained on imbalanced data tends to call too few orders late, not half.

**5. D.** A missing value has a reason, and the reason decides the treatment: the 476 distances are missing because some zip code areas have no map position, the 16 weights because 2 products have none. Leaving out, filling (with a value computed on the training set) and flagging each have a cost; whatever you choose, the test set gets the same rule.
*Why not the others:* A: deleting without counting can hide a whole group of different orders (ours were late 9.3% of the time, not 7.5%). B: 0 is a false fact, a parcel that weighs nothing. C: pandas marks holes (NaN, NaT) and skips them in sums, which is exactly the quiet error of the weight.

**6. D.** A model and its baseline must be scored on the same examples. The test set is calmer (3.61% late), so "always on time" scores 96.39% there, with 0 of 672 late orders caught. That is the bar for the next page, and the late orders caught matter more than the accuracy.
*Why not the others:* A: 93.23% is the baseline on all orders, a different set. B: the model is not scored on the training set. C: no model is perfect; it must beat doing nothing, on the same exam.

**7. C.** The test set is the exam. If you choose features because they look good on the test orders, the test orders have helped build the model, and their score is no longer the score of an unseen exam. So exploring the relation between inputs and the label happens on the training set.
*Why not the others:* A: test orders have distances like the others. B: the time is tiny either way (the whole lab takes about 2 seconds). D: pandas groups any DataFrame.

**8. A.** The seller's and the customer's zip codes are known at the purchase, so the distance between them is too: a valid feature, and the one with the clearest signal (4.08% late in the nearest quarter, 10.30% in the farthest).
*Why not the others:* B: it is the outcome, used to make the label. C: the carrier takes the parcel days after the purchase. D: the target cannot be its own input.

**9. A.** The late share moves a lot from month to month, so the months after the training data may be calmer or stormier than any month in it. A test on the latest period shows that honestly (3.61% late in our test set); a random split mixes all months (6.83%) and hides it.
*Why not the others:* B: the orders are real; a bad month is a fact to learn from, not an error. C: the test set is exactly June to August 2018. D: 1.16% against 18.96% is far more than chance with thousands of orders per month.

**10. D.** On the cut day, those parcels were still travelling, so their labels were not known yet; late parcels are the ones that travel longest, which is why 20.3% of them were late. The split keeps them on purpose, because only their outcome comes from after the cut. A stricter split leaves a gap ('Leakage: when the answer hides in the data', 'Labels that arrive late').
*Why not the others:* A: every order lands in one part; these are in training. B: they were bought before the cut, so they are training orders. C: a random split leaks much more: half of the training orders would be bought after the test order.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#answers-interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. What do you look at first when you get a new dataset?

- **Grain and size:** what one row is, and whether the key is unique (`order_id` unique: one row per order); how many rows and columns (96,470 × 9); the **types** of the columns (dates as dates, not text).
- **The target:** how the **label** was made and whether it is trustworthy. Ours: delivered on a later day than promised, counted two ways (pandas and SQL), and only for orders whose outcome is known.
- **What is known when:** for each column, is it available at **prediction time**? The carrier and delivery dates are not; using them would be **leakage**.
- **Missing values:** how many, where, and why (476 distances missing because some zip codes have no map position). Missing **not at random** (the holes themselves follow a pattern) matters more than the count.
- **Class balance:** 6.77% positive, about 1 to 13.8. It decides the metrics (not accuracy alone) and how large the test set must be.
- **Change over time:** the target per month (1.16% to 18.96% late). It decides the split (by time) and warns about **drift** (the world changing under a model).
- **Odd values and joins:** distances above 4,000 km, weights of 0 g; fan-out when joining items or map positions.
- And the relation of candidate **features** to the target, **on the training set only** (late share by distance quartile: 4.08% to 10.30%).

#### 2. How do you split data into a training set and a test set, and when is a random split wrong?

- The test set must look like the situation the model will face. For data that happens in time (orders, transactions, clicks, rides), the model will predict the **future**, so the honest split is **by time**: train on everything before a **cut date**, test on what comes after. Ours: cut at 2018-06-01, 77,867 training and 18,603 test orders.
- A **random split** is wrong when examples depend on time or on each other. It puts neighbours from the same week on both sides; on average half of the training orders were newer than a test order. A crude rule ("late if the order's week was bad in training") caught 231 late orders after a random split and 0 after a time split: the model would learn facts it cannot know in production. Random splits also hide **drift**: the random test set had 6.83% late, the real future 3.61%.
- Related cases: **group splits** when several rows belong to one customer or one seller (keep each group on one side), and a **gap** (embargo) between train and test when labels arrive late; 2,438 of our training orders were delivered after the cut.
- Fix the split in code (a constant cut date, not a moving share), and score every model and the baseline on the same test set. For tuning, use a separate **validation** set or time-based cross-validation (scikit-learn's `TimeSeriesSplit`), never the test set.

#### 3. How do you handle missing values?

- **Find out why first.** Missing **completely at random** (a logging glitch), missing for a reason linked to other columns, or missing because of the value itself. Our 476 missing distances come from zip codes with no map position, and those orders were late more often (9.3% against 7.5%): not random.
- **Options:** drop the rows (fine if few and random); **impute** (fill in) with the median or the most common value; impute and add a **missing indicator** (a 0/1 column); or use a model that handles missing values natively (many tree models do).
- **Avoid:** filling with 0 when 0 is a real value (a weight of 0 g is a false fact); aggregates that silently skip missing parts (a sum of item weights without one item).
- **Fit on training data only:** compute the median on the training set and apply the same value to the test set and to production; computing it on all data leaks test information.
- Write the rule in code, in one place, so that training and serving fill the same way.

#### 4. What is class imbalance, and what does it change in your work?

- **Class imbalance**: one class is much rarer than the other; here 6.77% late, about 13.8 on-time orders per late one. Fraud, failures and churn are usually far more extreme.
- **Metrics:** accuracy is dominated by the common class ("always on time" = 93.23%, 96.39% on our test set). Use the **confusion matrix** (the table of predicted against true answers), **precision** (of the orders called late, the share that were late) and **recall** (of the late orders, the share found) of the rare class, or precision-recall curves, always next to the baseline.
- **Data:** the test set needs enough positives (examples of the rare class) to measure recall with confidence (672 late orders in ours); with a time split, the positive share can differ between train and test (7.53% against 3.61%).
- **Training:** options include **class weights** (mistakes on the rare class cost more), **resampling** (showing the rare examples more often, or the common ones less often), and choosing the **decision threshold** on a validation set by business cost. Keep the test set at its natural balance.

#### 5. Why must the test set stay unseen, and what counts as "seeing" it?

- The test score is meant to estimate performance on **new data**. It is only unbiased if the test set had no influence on the model.
- **Seeing** it includes more than training on it: choosing features by looking at test data; tuning settings or choosing among models by test score (the test set becomes a validation set, and the best of many tries is optimistic by luck); computing fill values or scaling on all data; a random split for time-ordered data, where the training set contains the test period's neighbours.
- The cure: a fixed test set defined in code (our `split_by_time`, cut at 2018-06-01), explore and tune on training and validation data only, and look at the test score **once**, at the end. If you peek repeatedly, the test set is spent; take a fresher period as a new exam.

---

<!-- nav:start -->
**Previous:** [020 · The first prediction](020-the-first-prediction.md) · **Next:** [022 · The first model, end to end](022-the-first-model-end-to-end.md) · [Phase 02: One model, end to end](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first model predicts which orders will arrive late.* (The first model, end to end, the next iteration)
<!-- nav:end -->
