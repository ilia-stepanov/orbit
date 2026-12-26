# 081 · A small pipeline: read, check, write

`DE` · `Build` · [Phase 08: The first pipeline](README.md) · 30 minutes

**Goal:** write Orbit's first pipeline in plain Python. Every day a file of the day's orders arrives in a folder. The pipeline reads it, checks every row against a list of rules, puts the rows that break a rule aside with the reason, writes the good rows into Orbit's data lake, and writes down in a log what it did. One bad row must not stop the run; a missing file must. Every later iteration of this phase makes this same pipeline better.

**You will learn:** what a data pipeline is; what extract, transform and load mean, and the difference between ETL and ELT; how to check data with rules on each row and rules on the whole file, and what to do with a row that fails (reject it, repair it, or stop everything); how Python's exceptions work (`raise`, `try`, `except`, `else`) and when to catch one; how to log with Python's `logging` module: levels, a log file, and what a good log line says; and where a pipeline should write its results so that later steps can grow.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **uv:** the tool that installs Python and the libraries the project needs; `uv run python ...` runs a Python file with them ('Setup and first LLM call').
- **CSV:** a text file that holds a table, one row per line, the values separated by commas, the first line (the **header**) naming the columns ('Meet the data: load the shop into Postgres').
- **The shop's data:** about 100,000 real orders of Olist, a Brazilian online marketplace, kept as nine CSV files in `data/raw/olist/` and loaded into PostgreSQL, the shop's database ('Meet the data: load the shop into Postgres'). An order has one or more **items** (one product each, with a price and a delivery cost, the **freight**).
- **Dictionary:** a Python container of key and value pairs, `{"price": "58.90"}`; `Counter` is a dictionary made for counting ('Drill: count things with Python').
- **pytest:** the tool that runs **tests**, small functions that check that code gives the right answers.

> **From Maya, head of data:** From tomorrow, the order system will not write into our reports directly any more: every night it leaves one file with the day's orders in a folder for us, and we load it ourselves. The last test file had a price of minus 189 reais and two orders without a purchase date, and one wrong row like that is enough to make a revenue report lie. Please write the program that picks up the file, keeps the bad rows out of our data without losing them, stores the good ones, and tells me in the morning what it did: how many rows came in, how many went out, and why the others were refused.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Make the day's file, run the pipeline, read its log, break it on purpose, run the tests | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what a pipeline needs: CSV files and why data is split into tables ('Meet the data: load the shop into Postgres', 'Keys and normal forms'), missing values ('NULL: the value that is not there'), duplicates and untidy data ('Duplicates and upserts', 'Messy data in SQL'), errors that a program meets and how it gives up ('A client that survives errors'), and counting with Python ('Drill: count things with Python'). Two come from further away: the exit status of a program ('The eval harness and the gate') and the seed of random numbers ('Randomness you can repeat'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 081` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **CSV** file holds a table as text, one row per line, values separated by commas; **NULL** is the database's mark for "no value here"; a **client** is a program that sends requests to a **server**, a program that answers them.

**1.** *(review: 'Meet the data: load the shop into Postgres')* A line of a CSV file reads `7,"Rua das Flores, 12",SP`. How many values does Python's `csv` module (the part of Python that reads CSV files) find in it?

- A. Four, because there are three commas
- B. Two, because a value in quotes swallows the rest of the line
- C. Three: a value in quotes may hold commas (and even line breaks), and the reader keeps it as one value, `Rua das Flores, 12`
- D. It refuses the line, because a comma inside a value is not allowed

**Your answer:**

**2.** *(review: 'Keys and normal forms')* The sales team kept one big sheet with a row per order item and the seller's city on every row. The busiest seller moved, and someone updated the city on the 2018 rows only. What did 'Keys and normal forms' call this problem?

- A. An **update anomaly**: one fact is stored on many rows, so a change must touch all of them, and a partial change makes the sheet contradict itself (1,083 rows said one city and 950 another)
- B. A foreign key error: the database refuses the update
- C. A duplicate key: two rows have the same primary key
- D. A NULL problem: the old city becomes NULL

**Your answer:**

**3.** *(review: 'NULL: the value that is not there')* A report writes `COALESCE(order_delivered_customer_date, order_estimated_delivery_date)` (COALESCE gives the first value that is not NULL) so that "the delivery date has no holes". What does 'NULL: the value that is not there' say about such a fill?

- A. It is always right, because a report must never show a NULL
- B. It makes the query faster, which is its purpose
- C. It changes nothing, because COALESCE only works on numbers
- D. Filling a hole changes the question: the report now treats orders that never arrived as delivered on their promised date. Fill only when the hole really means that value, or for display

**Your answer:**

**4.** *(review: 'A client that survives errors')* Our model server answers `429 Too Many Requests` with the header `Retry-After: 1` (a note in the answer). What does `ModelClient`, the client of that page, do?

- A. It gives up at once, because 429 is a permanent failure
- B. It retries at once, without waiting
- C. It ignores the header and waits its own backoff only
- D. It waits for the longer of its own backoff (a wait that doubles with every retry) and the server's wish, so it never comes back sooner than the server asked

**Your answer:**

**5.** *(review: 'A client that survives errors')* `ModelClient` has used up its attempts and the server still fails. How does it end?

- A. It returns an empty answer, so the program can go on as if nothing happened
- B. It keeps retrying until the server answers, however long that takes
- C. It raises `ModelUnavailable`, an error that says how many attempts it made and what the last error was, so the program that called it can show a clear message instead of crashing
- D. It stops the whole Python program with `sys.exit()`

**Your answer:**

**6.** *(review: 'Duplicates and upserts')* The order feed of that page held 400,624 messages: 7,768 were **exact duplicates**, and 99,295 orders had more than one message. What is the difference between the two kinds of duplicates?

- A. There is none: both are rows that appear twice
- B. An exact duplicate is a photocopy, equal in every column that carries meaning (from a sender that retried); a **key duplicate** is several rows about the same thing that say different things, such as versions of one order, and only one of them is the truth today
- C. Exact duplicates come from joins, key duplicates from retries
- D. A key duplicate is a row whose primary key is NULL

**Your answer:**

**7.** *(review: 'Messy data in SQL')* The dearest item of the shop cost 6,735.00 reais, 36 standard deviations above the average price. What did 'Messy data in SQL' say to do with such an outlier (a value far away from the others)?

- A. Delete it: a value so far from the others must be an error
- B. Replace it with the average price
- C. Replace it with the median price
- D. Flag it, look at it, and decide: an outlier is not an error (Black Friday is real), and deleting it hides the most interesting row

**Your answer:**

**8.** *(review: 'Drill: count things with Python')* `counts = {}` (an empty dictionary), then `counts["10.0.0.2"] += 1`. What happens?

- A. Python raises a `KeyError` (the error "this key is not in the dictionary"): there is nothing to add 1 to yet. `counts.get(ip, 0) + 1`, `defaultdict(int)` or `Counter` avoid it
- B. The count becomes 1
- C. The count becomes 0
- D. Python creates the key with the value None

**Your answer:**

**9.** *(review: 'The eval harness and the gate')* The gate of that page ends with an **exit status** of 0, 1 or 2. What is an exit status?

- A. The number of rules that failed
- B. The number a program gives back when it ends, which scripts (and git) read: 0 means success, other numbers mean it failed or could not decide
- C. The time the program took, in seconds
- D. A line the program prints at the end, for people to read

**Your answer:**

**10.** *(review: 'Randomness you can repeat')* Two people on two computers run a script that starts Python's random number generator with the same seed, `random.Random(81)`. What do they get?

- A. Different numbers, because each computer has its own randomness
- B. The same numbers only if both computers have the same processor
- C. The same list of numbers: the numbers come from a formula, and the seed is the place where the list starts, so the same seed gives the same list on every computer, every time
- D. The same first number, then different ones

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a pipeline is, the three steps inside it, how it checks data, how it reacts to trouble, and how it tells you what happened. Every new word is explained the first time it appears.

### 1. A data pipeline: a program that moves data, every day, alone

Data does not arrive in a report by itself. Somebody writes a program that fetches it from where it is made, checks it, changes it into a useful shape, and stores it where others can read it. Such a program is a **data pipeline**, or **pipeline** for short. The name comes from water: water from a river goes through a pipe, a filter and a tank before it reaches your tap, and nobody stands next to the pipe while it flows.

Three things make a pipeline different from a script you run once:

- **It runs again and again**, usually on a schedule, such as every night at two o'clock ('Run it every night: cron' sets that up). Today's file is never quite like yesterday's.
- **Nobody watches it.** When something goes wrong at night, the pipeline itself must decide whether to go on or stop, and must leave a written record that a person can read in the morning.
- **Others build on what it writes.** Reports, dashboards and models read its output. A wrong row that slips through ends up in all of them.

Orbit's case, as Maya's ticket says: every night the order system leaves a file with the day's orders in a folder. A file that another system leaves in a folder for you to pick up is often called a **drop** (the system "drops" it there), and the folder a **drop folder** or **landing folder**. Our pipeline picks up the drop, checks it, and writes the result into Orbit's **data lake**: the folder where Orbit keeps its data as files, one folder per **dataset** (a named collection of data, such as "orders"). Later phases move the lake to proper storage; for now it is the folder `data/lake/`.

### 2. Extract, transform, load: ETL and ELT

Every pipeline does three things, and they have names:

- **Extract:** read the data from its source: a file, a database, another company's service. Here: read the CSV file of the day.
- **Transform:** change the data into the shape we want: check it, repair what can be repaired with certainty, change types (the text `"58.90"` becomes the number 58.90), add columns. Here: check every row, remove stray spaces, compute each item's total.
- **Load:** write the result where it is kept: a table of a database, or files in the lake. Here: add the good rows to a CSV file in `data/lake/orders/`.

When the steps run in this order, extract, transform, load, the pipeline is called **ETL**. Only clean data reaches the storage. Think of a restaurant kitchen that washes and cuts the vegetables at the back door, and puts only ready ingredients into the fridge.

There is a second order: **ELT**, extract, load, transform. The raw data is loaded first, exactly as it came, into a **data warehouse** (a database built for reports on large amounts of data), and the transform runs later, inside the warehouse, usually in SQL. The kitchen now puts the vegetables into the fridge as they arrived, and cooks prepare them from there when they need them.

| | ETL | ELT |
|---|---|---|
| Order | extract, transform, load | extract, load, transform |
| Where the transform runs | in the pipeline's own program (our Python) | inside the warehouse, in SQL |
| What is stored | only clean, checked data | the raw data, and clean tables made from it |
| A mistake in the transform | the raw data is gone; fetch it again from the source, if the source still has it | run the transform again on the stored raw data |
| Good when | the data must be checked or cleaned before anyone may store it (personal data that must not be kept, bad rows that would poison the warehouse); small volumes | storage is cheap and the warehouse is strong; many teams want to transform the same raw data in different ways |

ELT became common when warehouses became cheap and fast enough to keep everything. Orbit uses both: this phase writes a small ETL in Python, and the phase 'Pipelines on a schedule' moves to ELT, with the transforms written in SQL and run by dbt (a tool that runs SQL files in the right order and tests their results). Even our ETL keeps a little of the ELT idea: it never changes or deletes the drop file itself, so the raw data can always be read again, and it keeps the rejected rows exactly as they came.

### 3. The input: one day of orders, with broken rows added

The order system that Maya describes does not exist: Orbit is a made-up company. So the pipeline's module also makes the drop, from the shop's real data, with the function `make_drop()`:

1. It reads the orders placed on one day from `data/raw/olist/olist_orders_dataset.csv` (the Olist files that 'Meet the data: load the shop into Postgres' downloaded and confirmed: Kaggle, license CC BY-NC-SA 4.0, fine for learning on our own server).
2. It reads the items of those orders from `olist_order_items_dataset.csv`, and writes one row per item: the order's fields next to the item's.
3. It adds **11 broken rows that we made up** to test the checks, and writes the file `data/drops/orders/orders_2018-08-01.csv`.

The columns of a drop, in this order: `order_id`, `order_item_id` (1, 2, 3 inside an order), `customer_id`, `order_status`, `order_purchase_timestamp` (when it was bought), `product_id`, `seller_id`, `price`, `freight_value` (the delivery cost). For 1 August 2018 the shop has **347 items of 310 orders**, so the file has 347 real rows and 11 made-up ones: **358 rows**, 63,477 bytes.

**The made-up rows.** Each starts as a copy of a real row of the day, gets a made-up order id that starts with `fake` (so that nobody takes it for a real order), and has one thing broken:

| Made-up row | What is broken | The rule that catches it |
|---|---|---|
| 2 rows | a negative price, such as `-189.00` | `negative:price` |
| 2 rows | no purchase time at all | `missing:order_purchase_timestamp` |
| 1 row | the price written with a comma, `897,00`, as Brazil writes decimals | `not_a_number:price` |
| 1 row | a negative delivery cost, `-8.10` | `negative:freight_value` |
| 1 row | the time written day first, `01/08/2018 09:04:15` | `bad_timestamp` |
| 1 row | a purchase time from a year earlier, in the file of 1 August 2018 | `wrong_day` |
| 1 row | an unknown status, `lost` | `unknown_status` |
| 1 row | no order id | `missing:order_id` |
| 1 row | the line cut short after seven of the nine values | `wrong_field_count` |

One more change, this time to a **real** row: the status of one delivered item is written ` Delivered ` (a space before and after, and a capital letter). That row is untidy but not wrong, and the next part says why it must not be rejected. The file comes out the same every time: the places of the broken rows are chosen at random, but with a fixed **seed** (the starting number of the random number generator), so the same day always gives the same file.

### 4. Validation: rules for each row, and rules for the whole file

**Validation** means checking data against rules before anyone uses it. A rule is a yes-or-no question about the data: "is the price 0 or more?". There are two kinds of rules, and they lead to different actions.

**Rules for each row** look at one row alone. Ours, in the function `validate_row()`:

| Rule | A row breaks it when ... | Example |
|---|---|---|
| `wrong_field_count` | the line has fewer or more values than the header | a line cut after seven values |
| `missing:<column>` | a value is empty (only spaces counts as empty) | no purchase time |
| `bad_item_number` | `order_item_id` is not a whole number of 1 or more | `0`, `one` |
| `not_a_number:<column>` | the price or the freight is not a number | `897,00`, `NaN` |
| `negative:<column>` | the price or the freight is below 0 | `-189.00` |
| `bad_timestamp` | the purchase time is not written like `2018-08-01 14:03:11` | `01/08/2018 09:04:15` |
| `wrong_day` | the purchase time is on another day than the file's | 2017 in the file of 2018-08-01 |
| `unknown_status` | the status is not one of the eight the shop uses | `lost` |

Every rule that fails adds its reason, so a row can have several reasons (they are joined with `;`). The day of the file comes from its name, `orders_2018-08-01.csv`; a file whose name does not say its day cannot be checked, so it stops the run.

A trap hides in "is it a number?". Python's exact decimal numbers, `Decimal` (a number type that stores 58.90 exactly, right for money), accept the texts `NaN` ("not a number") and `Infinity`. A check that only asks "did `Decimal()` work?" would let them through. Ours also asks whether the number is finite.

**Rules for the whole file** look at all rows together, in the function `check_file()`:

- **The file must have rows.** A header with no rows under it is not "a quiet day": the shop always has orders, so an empty file means the export broke.
- **At most 10% of the rows may be rejected.** Two bad rows in 358 are the normal mess of real data. Two hundred bad rows mean that the file itself is wrong (a column was renamed, the decimal point became a comma everywhere), and loading its few "good" rows would hide the real problem. Our file has 11 of 358, 3.1%.

Two more whole-file rules sit in the extract step: the file must exist, and its header must name exactly the nine expected columns, in order. A renamed column would otherwise shift every value into the wrong place.

**What to do with a row that fails: reject, repair, or stop?**

- **Reject** it, and keep it. A rejected row goes into a separate file, `data/lake/orders_rejected/orders_rejected.csv`, with the file it came from, its line number and its reasons. Nothing is lost: a person can look at it, and a repaired row can be loaded later. This is the **dead-letter queue** of 'Structured output' (a place for the records that could not be processed), here as a file. The word **quarantine** is used for the same idea.
- **Repair** it, only when the repair is certain. ` Delivered ` is surely `delivered`, so the transform removes the spaces and writes small letters ('Messy data in SQL' did the same with e-mail addresses). `897,00` is probably 897.00, but "probably" is a guess, and a guess in a revenue report is worse than a gap: it is rejected.
- **Stop** the whole run, when the problem is with the file and not with a row: no file, a wrong header, no rows, too many bad rows.

What a rule must not do is throw away real data that only looks strange. A price of 6,735.00 reais is far above the others, and it is real ('Messy data in SQL': an outlier is not an error). So our rules ask "can this value be true at all?" (a negative price cannot), not "is it unusual?".

### 5. Exceptions: when the program cannot go on

An **exception** is Python's way of saying "this cannot go on as planned". When a function meets something it cannot handle, it **raises** an exception: it stops at once, and the exception travels back up to the function that called it, and to the one that called that one, until some code **catches** it. If nobody catches it, the program stops and prints a **traceback** (the list of calls that led to the error, the newest last). You have met several: `KeyError` (a key that is not in a dictionary), `FileNotFoundError` (no such file), `ValueError` (a value of the right type that makes no sense, such as `int("one")`).

```python
try:
    bought = datetime.strptime(stamp, "%Y-%m-%d %H:%M:%S")  # read a time from a text
except ValueError:  # the text is not written that way
    reasons.append("bad_timestamp")
else:  # runs only when the try block raised nothing
    if bought.date() != day:
        reasons.append("wrong_day")
```

- `try:` runs a block that may raise.
- `except ValueError:` catches only that kind of exception, and runs its block instead. Any other kind keeps travelling up.
- `else:` runs only when nothing was raised. (`finally:`, not used here, runs in every case, for cleaning up.)
- `raise PipelineError("...")` starts an exception yourself. `raise ... from error` keeps the original error attached, so the traceback shows both.

**The big decision of a pipeline: which problems stop the run, and which do not.**

| Problem | What the pipeline does | Why |
|---|---|---|
| One row breaks a rule | Reject the row, count it, go on | One bad row is normal; the other 347 are fine. Stopping would leave the whole day out because of one typo. |
| The file is missing | Stop the run, with `FileNotFoundError` | Without input there is nothing to do, and "zero rows loaded, success" would hide that the order system is broken. |
| The header is wrong, the file has no rows, too many rows are bad | Stop the run, with `PipelineError` | The file as a whole cannot be trusted. |
| A bug in our own code | Stop the run, log the traceback | Going on would produce wrong data that nobody notices. |

So the row rules never raise: `validate_row()` returns a list of reasons, and an empty list means a good row. A bad row is an expected event, not an emergency. Where a row check needs a function that raises (`datetime.strptime`, `Decimal`), the check catches that one exception right there and turns it into a reason.

The whole-file problems do raise. Our module defines its own exception, `PipelineError`, for "the file as a whole is wrong". A missing file raises Python's own `FileNotFoundError`, which we let through: it already says exactly what is wrong. And all checks run **before the first write**: when the run stops, nothing has been written, so the lake never holds half a day. (A crash in the middle of writing is still possible: 'Idempotency: safe to run twice' deals with it.)

**Where to catch.** Only at the top: the function `main()`, which runs when you start the module from the terminal, catches the two expected kinds, writes an ERROR line into the log, and ends the program with **exit code** 1 (the number a program gives back when it ends: 0 means success; 'Run it every night: cron' relies on it). Anything else is a bug: `main()` logs it with its traceback and raises it again, so the program still fails loudly.

The worst thing a pipeline can do with an exception is this:

```python
try:
    process(row)
except Exception:  # catches every kind of error, bugs included
    pass  # and says nothing
```

It **swallows** every error, including the bugs: the run "succeeds", rows silently go missing, and nobody ever knows why. Catch the narrowest exception you expect, at the place where you know what to do with it, and let everything else travel up.

'A client that survives errors' added another way to react: try again. That fits failures that may pass on their own (a server restarting). A broken row will be as broken on a second try, so a file pipeline rejects it instead. (Fetching data from another company's service, where retries do matter, is the subject of 'Get data from an API'.)

### 6. Logging: the pipeline's diary

A pipeline that runs at two in the morning cannot show you anything on a screen. It must write down what it did: a **log**, a file of short lines with the time of each event. Python's module `logging` does this, and does it better than `print()`:

- each message has a **level**, so you can choose how much you want to see;
- each message says when it happened and which part of the program wrote it;
- the same message can go to several places at once (a file and the terminal), and the code that writes it does not need to know where.

**The five levels**, from least to most serious:

| Level | Number | When to use it | Our pipeline |
|---|---|---|---|
| `DEBUG` | 10 | details for finding a bug | one line per rejected row |
| `INFO` | 20 | normal events worth keeping | "run start", and "run done" with the counts |
| `WARNING` | 30 | something a person should look at; the program goes on | "rejected 11 rows", with the count per reason |
| `ERROR` | 40 | something failed | "run failed: the file has a header but no rows" |
| `CRITICAL` | 50 | the whole program cannot work at all | (not used) |

You set a lowest level, and every message below it is skipped. At `INFO`, the `DEBUG` lines are not written; with our `--debug` switch, they are.

**Three parts of `logging`:**

- A **logger** is the object you write messages to: `log.info("run start: file=%s", source)`. Loggers have dotted names that form a family: `orbit.pipelines.orders_pipeline` belongs to `orbit.pipelines`, which belongs to `orbit`. A message travels up the family.
- A **handler** decides where messages go: `FileHandler` adds them to a file, `StreamHandler` writes them to the terminal.
- A **formatter** decides how a line looks. Ours: the time, the level, the logger's name, the message.

A rule that keeps this tidy: **a module only writes to its logger; the program decides where the lines go.** Our module never configures logging when another program imports it. Only `main()` calls `setup_logging()`, which connects the family `orbit.pipelines` to `data/logs/orders_pipeline.log` and to the terminal. (If nobody sets up logging, Python still prints messages of level WARNING and above to the terminal, through a small "last resort" handler, without time or level. You will see this when the tests or a Python snippet call `run()` directly.)

A trap we fell into while writing this module: the usual line `log = logging.getLogger(__name__)` names the logger after the module. But when the file is started with `python -m`, Python names the running module `__main__`, so the logger was called `__main__`, outside the family `orbit.pipelines`, and its lines never reached the log file. The module therefore writes its logger's name out: `logging.getLogger("orbit.pipelines.orders_pipeline")`.

**What a good log line says.** Our run writes three lines:

```
2026-12-26 12:24:49,527 INFO orbit.pipelines.orders_pipeline run start: file=data/drops/orders/orders_2018-08-01.csv
2026-12-26 12:24:49,537 INFO orbit.pipelines.orders_pipeline run done: file=orders_2018-08-01.csv day=2018-08-01 in=358 good=347 rejected=11 seconds=0.010
2026-12-26 12:24:49,537 WARNING orbit.pipelines.orders_pipeline rejected 11 rows: bad_timestamp=1, missing:order_id=1, missing:order_purchase_timestamp=2, negative:freight_value=1, negative:price=2, not_a_number:price=1, unknown_status=1, wrong_day=1, wrong_field_count=1
```

- **When and how serious:** the time, to the thousandth of a second, and the level.
- **Which input:** the file and the day, so that two runs can be told apart.
- **The counts:** rows in, good, rejected. They must add up (347 + 11 = 358): if they do not, rows went missing inside the pipeline. Tomorrow's line can be compared with today's: 358 rows on a normal day and 12 tomorrow is worth a question even when nothing failed.
- **Why:** the rejected rows per reason. "11 rejected" says that something is wrong; "negative:price=2" says what.
- **How long:** the seconds, so that a run that suddenly takes ten times longer is noticed.
- **In a fixed `key=value` form**, so that a person can read it and a program can search it (`grep "rejected="`).
- **Not in it:** passwords, and personal data such as names and addresses. A log is read by many people and kept for a long time.

The values are passed separately, `log.info("in=%d", count)`, not glued in with an f-string: the logging module fills them in only when the line is really written, which saves work for the many DEBUG lines that are skipped.

### 7. Where the pipeline writes, and what comes next

The layout, which the later iterations of this phase keep and grow:

```
data/raw/olist/                           the shop's original files: never changed
data/drops/orders/orders_2018-08-01.csv   the input: one file per day
data/lake/orders/orders.csv               the good rows of the dataset "orders"
data/lake/orders_rejected/orders_rejected.csv   the rejected rows, with their reasons
data/logs/orders_pipeline.log             the log of every run
```

`data/` is in `.gitignore`, so none of it goes into git. One folder per dataset means that a second dataset (the rides, in 'Files bigger than memory') gets its own folder next to `orders/`, and that one dataset can later be cut into one folder per day without touching the others.

A good row as it is stored: the same nine columns, cleaned (no spaces, the status in small letters, prices with two decimals), and two new ones: `item_total` (price plus freight, computed with `Decimal`, so that 149.50 + 8.30 is exactly 157.80) and `source_file`, so that every stored row says which drop it came from. A rejected row keeps its values **exactly as they came**, plus `source_file`, `line` and `reasons`.

What this first version does not do yet, and which iteration does it:

- **It adds rows to the end of the files.** Run it twice on the same drop and every row is stored twice. 'Idempotency: safe to run twice' rebuilds the load so that a second run changes nothing.
- **It writes CSV.** Parquet, a file format built for analysis, comes in 'File formats' and 'Inside a Parquet file'.
- **It reads the whole file into memory.** Fine for a few hundred rows a day; 'Files bigger than memory' reads piece by piece.
- **It has a few tests.** 'Test the pipeline' adds tests for the strange inputs.
- **Somebody has to start it.** 'Run it every night: cron' lets the server start it every night.

### Key terms

| Term | Meaning |
|---|---|
| **Data pipeline** | A program that fetches data, checks it, changes it and stores it, again and again, without anyone watching |
| **Extract / transform / load** | Read the data from its source / check it and change it into the shape we want / write it where it is kept |
| **ETL** | Extract, transform, load: data is cleaned in the pipeline before it is stored |
| **ELT** | Extract, load, transform: raw data is stored first, and transformed later inside the warehouse |
| **Data warehouse** | A database built for reports on large amounts of data |
| **Drop (drop folder)** | A file that another system leaves in a folder for a pipeline to pick up (the folder where it leaves it) |
| **Data lake** | A store of data kept as files, one folder per dataset; ours is data/lake/ |
| **Validation** | Checking data against rules before it is used |
| **Row rule / file rule** | A rule about one row alone (price 0 or more) / a rule about the whole file (it has rows, at most 10% rejected) |
| **Rejected row (quarantine, dead letter)** | A row that broke a rule, kept aside with its reason instead of being loaded or thrown away |
| **Exception** | Python's signal that something cannot go on; it travels up the calls until code catches it |
| **raise / try / except / else** | Start an exception / run code that may raise one / catch a given kind / run only when nothing was raised |
| **Traceback** | The list of calls that led to an exception, which Python prints when nobody catches it |
| **Swallowing an exception** | Catching an error and doing nothing with it, so that nobody ever learns about it |
| **Exit code** | The number a program gives back when it ends: 0 for success, another number for failure |
| **Logging** | Writing what a program does into a log, a file of time-stamped lines, with Python's logging module |
| **Log level** | How serious a message is: DEBUG, INFO, WARNING, ERROR, CRITICAL; messages below the chosen level are skipped |
| **Logger / handler / formatter** | The object a module writes to / the part that sends lines somewhere (a file, the terminal) / the part that decides how a line looks |
| **Decimal** | Python's exact decimal number type, right for money; it also accepts NaN and Infinity, which a check must refuse |

### Common mistakes

- Letting one bad row stop the whole run, or the opposite: carrying on when the file is missing and reporting "0 rows, success".
- Throwing bad rows away without keeping them and their reasons: nobody can find out what went wrong, or load them after a repair.
- "Repairing" what is only a guess (reading `897,00` as 897.00) instead of rejecting it.
- Rejecting real values that only look unusual, such as a very expensive item.
- Rules only for rows and none for the file: an empty file, or a file where everything is broken, then "succeeds".
- `except Exception: pass`: every error, bugs included, disappears.
- Catching exceptions deep inside the code, far from the place that knows what to do with them.
- Writing before all checks are done, so that a stopped run leaves half a day in the lake.
- `print()` instead of logging: no time, no level, nothing in a file, nothing to read in the morning.
- Log lines without numbers ("done") or with personal data in them.
- Configuring logging inside a module that other programs import.
- `logging.getLogger(__name__)` in a file that is also run with `python -m`: the logger is called `__main__`.
- Checking "is it a number?" with `Decimal()` alone: `NaN` and `Infinity` pass.
- Money in floating-point numbers (`float`): 0.1 + 0.2 is 0.30000000000000004.
- Running a pipeline that appends twice on the same input: every row twice.

### Read more

- Python docs, [*Errors and Exceptions*](https://docs.python.org/3/tutorial/errors.html): `try`, `except`, `else`, `finally`, `raise`, and your own exceptions.
- Python docs, [*Logging HOWTO*](https://docs.python.org/3/howto/logging.html): levels, loggers, handlers, formatters, and why a library should not configure logging.
- Python docs, [*csv*](https://docs.python.org/3/library/csv.html): `DictReader`, `DictWriter`, and why files are opened with `newline=""`.
- Python docs, [*decimal*](https://docs.python.org/3/library/decimal.html): exact decimal numbers, `quantize`, and the special values NaN and Infinity.
- The paper of this phase: Sergey Melnik and others, [*Dremel: Interactive Analysis of Web-Scale Datasets*](https://research.google/pubs/dremel-interactive-analysis-of-web-scale-datasets-2/) (VLDB 2010). It matters from 'Inside a Parquet file' on; read its introduction now, to see where the phase is going.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card and no database are needed: the pipeline reads the shop's original CSV files in `data/raw/olist/` (if that folder is empty, `uv run python -m orbit.data.olist` downloads them, as in 'Meet the data: load the shop into Postgres').

### 1. Make the day's file (1 min)

The **module** (a file of Python code) of this iteration is [`src/orbit/pipelines/orders_pipeline.py`](../../src/orbit/pipelines/orders_pipeline.py). It has two commands. The first makes the **drop**, the file of one day that the order system would leave for us:

```bash
uv run python -m orbit.pipelines.orders_pipeline make-drop 2018-08-01
```

(`python -m orbit.pipelines.orders_pipeline` runs the module as a program; `make-drop 2018-08-01` is the command and its day.) It printed one log line:

```
2026-12-26 12:24:49,443 INFO orbit.pipelines.orders_pipeline drop written: /home/ztadmin/orbit/data/drops/orders/orders_2018-08-01.csv (with 11 made-up broken rows)
```

Look at the file, and find the made-up rows:

```bash
head -3 data/drops/orders/orders_2018-08-01.csv
grep -n "fake\| Delivered " data/drops/orders/orders_2018-08-01.csv
```

`head -3` shows the first three lines (the header and two rows). `grep -n` prints the lines that contain `fake` or ` Delivered `, with their line numbers: the 11 made-up rows (line 13 is the one cut short, line 64 has the price `"897,00"` in quotes because of its comma) and line 293, the real row with the untidy status. It took 0.55 s (median of 7 runs): most of it is reading the two big files of the shop.

### 2. Read the code (2 min)

Open [`orders_pipeline.py`](../../src/orbit/pipelines/orders_pipeline.py). The text at the top lists the six steps of a run and the folders. Then read, in this order:

- `extract()`: `csv.DictReader` reads each row into a dictionary from column name to text, and the header is compared with `COLUMNS`. Note what it does **not** catch: a missing file raises `FileNotFoundError` straight through.
- `validate_row()`: the eight rules. It returns a list of reasons and never raises; the two `try` blocks catch exactly one kind of exception each.
- `transform()` and `check_file()`: the repair of good rows, and the two rules on the whole file.
- `run()`: the three steps in order. All checks happen before `append_csv()` writes anything.
- `setup_logging()` and `main()`: where the log lines go, and the only place that catches the run's exceptions.

### 3. Run it (2 min)

```bash
uv run python -m orbit.pipelines.orders_pipeline run data/drops/orders/orders_2018-08-01.csv --mode append
echo "exit code: $?"
```

(`$?` holds the **exit code** of the last command: 0 for success. `--mode append` makes the pipeline write the way this first version does, adding to the end of one file per dataset. A later page, 'Idempotency: safe to run twice', makes a safer way the default, so the code in the repo has both; the commands of this page ask for the first one.) What we got:

```
2026-12-26 12:24:49,527 INFO orbit.pipelines.orders_pipeline run start: file=data/drops/orders/orders_2018-08-01.csv
2026-12-26 12:24:49,537 INFO orbit.pipelines.orders_pipeline run done: file=orders_2018-08-01.csv day=2018-08-01 in=358 good=347 rejected=11 seconds=0.010 mode=append
2026-12-26 12:24:49,537 WARNING orbit.pipelines.orders_pipeline rejected 11 rows: bad_timestamp=1, missing:order_id=1, missing:order_purchase_timestamp=2, negative:freight_value=1, negative:price=2, not_a_number:price=1, unknown_status=1, wrong_day=1, wrong_field_count=1
exit code: 0
```

All 11 made-up rows were caught, each for its own reason, and all 347 real rows passed, the untidy ` Delivered ` among them. Now look at what it wrote:

```bash
wc -l data/lake/orders/orders.csv data/lake/orders_rejected/orders_rejected.csv
cut -d, -f1-3 data/lake/orders_rejected/orders_rejected.csv | head -4
cat data/logs/orders_pipeline.log
```

`wc -l` counts lines: 348 and 12 (each with its header line). `cut -d, -f1-3` shows the first three columns, cut at the commas: the source file, the line number and the reasons:

```
source_file,line,reasons
orders_2018-08-01.csv,13,wrong_field_count
orders_2018-08-01.csv,58,missing:order_id
orders_2018-08-01.csv,64,not_a_number:price
```

The log file holds the same lines as the terminal, and every later run adds to it. The good rows of the day: 347 items of 310 orders, 40,553.80 reais of prices, 48,431.03 with delivery, and statuses 343 `delivered` (the repaired row counted), 2 `canceled`, 2 `shipped`.

How fast? The run itself took **7.6 ms** for 358 rows (median of 9 runs; three batches of 9 gave 7.5, 7.6 and 7.9 ms), about 47,000 rows per second. The whole command, starting Python included, took 0.08 to 0.10 s (5 runs of `/usr/bin/time -f "%e s" uv run python -m orbit.pipelines.orders_pipeline run ...`). The command that measures the run itself, in a temporary folder so that it does not touch your lake:

```bash
uv run python -c "
import statistics, tempfile
from pathlib import Path
from orbit.pipelines.orders_pipeline import run

drop = Path('data/drops/orders/orders_2018-08-01.csv')


def once():
    with tempfile.TemporaryDirectory() as lake:  # a fresh folder, deleted afterwards
        return run(drop, lake=Path(lake)).seconds


times = [once() for _ in range(9)]
print(f'median of 9 runs: {statistics.median(times) * 1000:.1f} ms')
"
```

It also prints the WARNING line nine times, without time or level: this snippet does not set up logging, so Python's "last resort" handler prints the warnings.

### 4. Break it on purpose (3 min)

Four kinds of trouble. After each, `echo "exit code: $?"` shows how the program ended.

```bash
# A day without a file
uv run python -m orbit.pipelines.orders_pipeline run data/drops/orders/orders_2018-08-02.csv --mode append

# A file with a header but no rows
head -1 data/drops/orders/orders_2018-08-01.csv > data/drops/orders/orders_2018-08-03.csv
uv run python -m orbit.pipelines.orders_pipeline run data/drops/orders/orders_2018-08-03.csv --mode append

# A renamed column: sed (a tool that edits text) changes "price" to "item_price" on line 1
sed '1s/price/item_price/' data/drops/orders/orders_2018-08-01.csv > data/drops/orders/orders_2018-08-04.csv
uv run python -m orbit.pipelines.orders_pipeline run data/drops/orders/orders_2018-08-04.csv --mode append

# A stricter limit: at most 1% of the rows may be rejected
uv run python -m orbit.pipelines.orders_pipeline run data/drops/orders/orders_2018-08-01.csv --max-rejected-share 0.01 --mode append
```

The ERROR lines we got (the paths shortened):

```
ERROR ... run failed: [Errno 2] No such file or directory: 'data/drops/orders/orders_2018-08-02.csv'
ERROR ... run failed: the file has a header but no rows
ERROR ... run failed: orders_2018-08-04.csv: the header is [..., 'item_price', 'freight_value'], expected [..., 'price', 'freight_value']
ERROR ... run failed: 11 of 358 rows (3.1%) broke the rules, more than the 1% allowed: the file itself looks wrong
```

Each one ended with exit code 1, and `wc -l data/lake/orders/orders.csv` still says 348: no failed run wrote a single row, not even the last one, whose 347 good rows were ready. Delete the two test files: `rm data/drops/orders/orders_2018-08-0[34].csv`. Then see the DEBUG level, one line per rejected row:

```bash
uv run python -m orbit.pipelines.orders_pipeline --debug run data/drops/orders/orders_2018-08-01.csv --mode append
```

```
... DEBUG orbit.pipelines.orders_pipeline rejected line 13: wrong_field_count
... DEBUG orbit.pipelines.orders_pipeline rejected line 58: missing:order_id
...
```

### 5. The weakness, and the tests (2 min)

That last command ran the pipeline a second time on the same drop. Count again:

```bash
wc -l data/lake/orders/orders.csv data/lake/orders_rejected/orders_rejected.csv
```

695 and 23: every row is there twice (2 × 347 + the header, 2 × 11 + the header), because `append_csv()` opens the files with `"a"`, "add to the end". This is the known weakness that 'Idempotency: safe to run twice' removes. For now, start clean and run once:

```bash
rm -r data/lake/orders data/lake/orders_rejected
uv run python -m orbit.pipelines.orders_pipeline run data/drops/orders/orders_2018-08-01.csv --mode append
```

Then the tests:

```bash
uv run pytest tests/test_pipelines_orders_pipeline.py
```

[`tests/test_pipelines_orders_pipeline.py`](../../tests/test_pipelines_orders_pipeline.py) writes tiny files into a fresh temporary folder for each test, so it needs no database and no Olist files, and never touches `data/`. It checks every rule with one broken value each, a row with two problems, short and long lines, the repair of an untidy row, a whole run (counts, files, reasons, line numbers), that a missing file, an empty file, a wrong header and too many bad rows all stop the run **without writing anything**, that `make_drop()` gives the same file twice and that the run finds each of its broken rows, and the log file. 26 tests, 0.08 s.

### What you built

- Orbit's first pipeline, [`src/orbit/pipelines/orders_pipeline.py`](../../src/orbit/pipelines/orders_pipeline.py): extract (`extract`), check (`validate_row`, `check_file`), transform (`transform`), load (`append_csv`), all in `run()`, with a command line (`make-drop`, `run`) that ends with exit code 0 or 1
- The daily drop made from the shop's real data, with 11 made-up broken rows: `make_drop()`, in `data/drops/orders/`
- The layout of the lake: `data/lake/orders/` for the good rows, `data/lake/orders_rejected/` for the rejected rows with their reasons, `data/logs/orders_pipeline.log` for the log
- Tests that need no database: [`tests/test_pipelines_orders_pipeline.py`](../../tests/test_pipelines_orders_pipeline.py)

**For the assistant:** later iterations of this phase import this module (`from orbit.pipelines import orders_pipeline`) and reuse `extract`, `validate_row`, `transform`, `check_file`, `run` and `make_drop`, and keep the layout above unless they change it on purpose and say so.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **pipeline** is a program that fetches, checks and stores data again and again; a **drop** is the file another system leaves for it; an **exception** is Python's signal that something cannot go on; a **log** is a file of time-stamped lines that says what a program did.

**1.** What is the difference between ETL and ELT?

- A. ETL is written in Python, ELT in Java
- B. In ETL the data is transformed (checked, cleaned) before it is loaded, so only clean data is stored; in ELT the raw data is loaded first and transformed later inside the warehouse, usually in SQL
- C. ETL loads data once, ELT every night
- D. ELT has no transform step

**Your answer:**

**2.** In our pipeline, a row with a negative price does not stop the run, but a missing file does. Why the difference?

- A. One bad row is a normal event: it is rejected with its reason and the other 347 rows are fine. Without the file there is nothing to do, and "0 rows loaded, success" would hide that the order system is broken
- B. Python cannot raise an exception for a row
- C. A missing file is more common than a bad row
- D. There is no difference: both stop the run

**Your answer:**

**3.** You ran the pipeline with `--max-rejected-share 0.01` on the drop of 1 August (11 rejected rows of 358). What happened?

- A. It loaded the 347 good rows and logged a WARNING
- B. It stopped with "11 of 358 rows (3.1%) broke the rules, more than the 1% allowed", exit code 1, and wrote nothing, not even the good rows
- C. It loaded only the first 1% of the rows
- D. It rejected every row

**Your answer:**

**4.** Which of these is a rule on the **whole file**, not on a row?

- A. The price must be 0 or more
- B. The purchase time must be written like 2018-08-01 14:03:11
- C. At most 10% of the rows may be rejected
- D. The status must be one of the eight known statuses

**Your answer:**

**5.** A normal run printed INFO and WARNING lines, but not the line per rejected row. Those appeared only with `--debug`. Why?

- A. The DEBUG lines go only to the log file, never to the terminal
- B. The rejected rows are logged only when there are more than 10
- C. Without `--debug` the lowest level is INFO, and messages below the chosen level (DEBUG) are skipped
- D. `--debug` makes the pipeline reject more rows

**Your answer:**

**6.** One real row of the drop has the status ` Delivered ` (spaces around it and a capital D). What did the pipeline do with it?

- A. It rejected it with `unknown_status`
- B. It stopped the run
- C. It loaded it unchanged, with the spaces
- D. It accepted it and stored `delivered`: the repair is certain, so the transform removes the spaces and writes small letters; only uncertain values such as `897,00` are rejected

**Your answer:**

**7.** `validate_row()` does not only check that `Decimal(price)` works: it also asks whether the number is finite. Why?

- A. Finite numbers are faster to add up
- B. `Decimal` refuses negative numbers otherwise
- C. Prices must be whole numbers
- D. `Decimal` accepts the texts `NaN` and `Infinity`, which no price can be; without the extra question they would pass

**Your answer:**

**8.** You ran the pipeline twice on the same drop. `data/lake/orders/orders.csv` then had 695 lines instead of 348. Why?

- A. `append_csv()` adds rows to the end of the file, so the second run stored all 347 rows again: the known weakness that 'Idempotency: safe to run twice' removes
- B. The second run read the file twice
- C. The header is written again for every row
- D. The second run also loaded the rejected rows

**Your answer:**

**9.** The module names its logger `logging.getLogger("orbit.pipelines.orders_pipeline")` instead of the usual `logging.getLogger(__name__)`. What went wrong with `__name__`?

- A. `__name__` is too long for a logger name
- B. `__name__` changes every time the program starts
- C. Run with `python -m`, the module's `__name__` is `__main__`, so the logger fell outside the family `orbit.pipelines` that `setup_logging()` connects to the log file, and its lines never reached the file
- D. Loggers may not contain dots

**Your answer:**

**10.** Why does `run()` do every check (row rules and file rules) before it writes anything?

- A. So that a run that stops leaves nothing written: the lake never holds half of a file that was refused
- B. Because writing is slower than checking
- C. Because the csv module cannot read and write at the same time
- D. To use less memory

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Pipeline:** a program that fetches data, checks it and stores it, again and again, without anyone watching. **ETL** (extract, transform, load) cleans the data before storing it.
- **Validation:** checking data against rules. A rejected row is kept aside with its reason.
- **Exception:** Python's signal that something cannot go on; **logging** writes down what a program did, with a level per message.

### Data engineering

**1. Write a small ETL in Python: read a CSV, validate it, write the result.**

*Think of the three steps as three functions, of rules per row and rules on the whole file, of where the rejected rows go, and of what makes the run stop.*

**2. How do you handle errors in a data pipeline? When should one bad record stop the whole job?**

*Think of the difference between a bad row and a bad file, of a threshold, and of why "catch everything and go on" is dangerous.*

**3. What is the difference between ETL and ELT? When would you choose each?**

*Think of where the transform runs, what is stored, and what you can do when the transform had a bug.*

**4. What does a pipeline log, and what makes a log line useful?**

*Think of levels, counts that must add up, reasons, the time it took, and what must never be in a log.*

### Python

**5. How do exceptions work in Python, and how do you use them well?**

*Think of raise, try, except, else and finally, of catching narrowly, of your own exception classes, and of where to catch.*

**6. How do you set up logging in a Python application, and why not use print?**

*Think of loggers, handlers, formatters, the levels, and who configures logging: the library or the program.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 153 | Write a mini ETL in Python: read a CSV, validate it, write the result. | [Interview question 1](#answers-interview-questions), [Theory, parts 2 to 4](#2-extract-transform-load-etl-and-elt), [Practice, steps 2 and 3](#2-read-the-code-2-min) |
| DE 165 | How do you use exceptions and logging in Python (in a pipeline)? | [Interview questions 2, 4, 5 and 6](#answers-interview-questions), [Theory, parts 5 and 6](#5-exceptions-when-the-program-cannot-go-on), [Practice, step 4](#4-break-it-on-purpose-3-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 081 | [A small pipeline: read, check, write](phase-08-python-pipelines/081-a-small-pipeline-read-check-write.md) | Build | 6/10 | 9/10 | 2027-02-21 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column):

```
| N | 081 · A small pipeline: read, check, write | One daily drop of orders (358 rows, 11 of them made-up broken rows), read, checked and written as CSV, median of 9 runs | 7.6 ms per run; 347 good, 11 rejected | the whole command with Python's start: 0.08 to 0.10 s | the measuring snippet of practice step 3 |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git status` first: nothing under `data/` may be in the list (it is in `.gitignore`):

```bash
git status
git add -A
git commit -m "Iteration 081: A small pipeline: read, check, write"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'Meet the data: load the shop into Postgres', theory part 2. A value in quotes may hold commas and line breaks and is still one value. The csv module understands the quotes, so it finds three values: `7`, `Rua das Flores, 12` and `SP`. This is why our pipeline reads its file with the csv module and never by cutting lines at commas: the made-up row with the price `"897,00"` would otherwise have ten values.
*Why not the others:* A: counting commas ignores the quotes; that is the mistake the csv module avoids. B: the quotes end after `12`; the rest of the line is read normally. D: commas inside quoted values are allowed by the CSV rules.

**2. A.** Taught in 'Keys and normal forms', theory part 1. An **update anomaly**: when one fact (the seller's city) is written on many rows, a change must touch every one of them; a partial change left 1,083 rows with one city and 950 with another. Our drop is such a wide sheet too (the order's fields repeat on every item), which is fine for a file that is only read, not changed.
*Why not the others:* B: a sheet has no foreign keys to refuse anything; that was the point. C: no key was repeated; the rows were different items. D: nothing became NULL; the old city stayed on the rows that were not updated.

**3. D.** Taught in 'NULL: the value that is not there', theory part 4. Filling a hole changes the question the report answers: an order that never arrived would count as delivered on its promised date. COALESCE is right only when the hole really means that value (no items means a revenue of 0) or for display. Our pipeline follows the same idea: it does not invent a missing purchase date, it rejects the row.
*Why not the others:* A: a NULL is honest; a made-up date is not. B: COALESCE is about meaning, not speed. C: COALESCE works on any type, dates included.

**4. D.** Taught in 'A client that survives errors', theory part 3. A polite client never comes back sooner than the server asked: `ModelClient` waits for the longer of its own backoff and the `Retry-After` value.
*Why not the others:* A: 429 is a transient failure ("too fast"), worth a retry after a wait. B: coming back at once adds to the crowd that caused the 429. C: the client reads the header and respects it.

**5. C.** Taught in 'A client that survives errors', theory part 5. The client gives up cleanly, with a clear error: `ModelUnavailable` says how many attempts it made and what the last error was, and the program that called it decides what to show. Our pipeline does the same with `PipelineError`: a clear message, caught at the top, turned into a log line and an exit code.
*Why not the others:* A: an empty answer hides the failure, and the program would go on with nothing. B: endless retries are what the deadline and the maximum of attempts prevent. D: a library that ends the whole program takes the decision away from the code that called it.

**6. B.** Taught in 'Duplicates and upserts', theory part 1. Exact duplicates are photocopies, from senders that retried (at-least-once delivery); key duplicates are several versions of one thing, and you keep the right one, such as the newest. Deduplication first decides the key and which row wins.
*Why not the others:* A: the two need different cures (remove copies, or keep the newest version). C: retries make exact copies; joins can make both. D: a primary key is never NULL; a key duplicate is about the same key appearing on several rows.

**7. D.** Taught in 'Messy data in SQL', theory part 8. An outlier is a value far from the others, not necessarily a wrong one. Flag it, look at it, decide. This is why our row rules ask "can this value be true at all?" (a negative price cannot) and not "is it unusual?".
*Why not the others:* A: the item really cost 6,735.00; deleting it would make the revenue wrong. B and C: replacing a real value with a typical one makes up data.

**8. A.** Taught in 'Drill: count things with Python', theory part 3. `+= 1` first reads the old value, and a plain dictionary has none for a new key, so Python raises `KeyError`. It is one of the exceptions this page talks about: raised where something cannot go on. Our pipeline counts its reasons with a `Counter`, where a missing key counts as 0.
*Why not the others:* B: that is what `defaultdict(int)` or `Counter` would do, not a plain dictionary. C: nothing is created. D: Python never creates a key by reading it.

**9. B.** Taught in 'The eval harness and the gate', theory part 4. The exit status (also called **exit code**) is the number a program gives back when it ends: 0 accepted, 1 turned away, 2 cannot decide, for that gate. Scripts read it with `$?`. Our pipeline's `main()` returns 0 or 1 the same way.
*Why not the others:* A: the gate prints the failed rules, but its exit status is 0, 1 or 2. C: the time is measured separately. D: printed lines are for people; the exit status is for programs.

**10. C.** Taught in 'Randomness you can repeat', theory part 2. A random number generator computes its numbers with a formula from its state, and the seed is the first state. Same seed, same list, on every computer. Python's `random` module uses the Mersenne Twister. Our drop places its broken rows with a seeded generator, so the same day always gives the same file.
*Why not the others:* A: the numbers are pseudo-random: computed, not drawn from the machine. B: the formula does not depend on the processor. D: the whole list follows from the seed, not only the first number.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. B.** Theory part 2. ETL cleans in the pipeline and stores only clean data (our Python checks every row before writing). ELT stores the raw data first and transforms it later inside the warehouse, so a buggy transform can be run again on the stored raw data. Orbit uses ETL in this phase and ELT with dbt in 'Pipelines on a schedule'.
*Why not the others:* A: both can be written in any language. C: both can run once or every night. D: ELT has a transform; it only runs last.

**2. A.** Theory part 5. A bad row is expected: it is rejected with its reason, counted, and the run goes on. A missing file is a problem with the whole input: there is nothing to check, and reporting success with zero rows would hide that the order system failed. So the row rules return reasons and never raise, while a missing file raises `FileNotFoundError`, which `main()` turns into an ERROR line and exit code 1.
*Why not the others:* B: Python can raise anywhere; the pipeline chooses not to for rows. C: how often it happens is not the reason; what it means is. D: the run went on with 11 bad rows and stopped for the missing file of 2 August.

**3. B.** Practice step 4. 11 ÷ 358 = 3.1%, above the 1% allowed, so `check_file()` raised `PipelineError`. Because every check runs before the first write, nothing was written: `orders.csv` still had 348 lines.
*Why not the others:* A: that is what happens with the normal limit of 10%. C: the limit is about the share of rejected rows, not about how many rows to load. D: the row rules gave the same 11 rejections as before.

**4. C.** Theory part 4. "At most 10% rejected" can only be checked by looking at all rows together. The others look at one row alone.
*Why not the others:* A, B and D: each is decided from one row, without looking at the others; they are row rules (`negative:price`, `bad_timestamp`, `unknown_status`).

**5. C.** Theory part 6. Each message has a level, and the logger skips every message below its level. `setup_logging()` sets INFO unless `--debug` asks for DEBUG. The per-row lines are DEBUG on purpose: on a normal night you want the counts, not a line per row.
*Why not the others:* A: the DEBUG lines are skipped everywhere, file and terminal, at level INFO. B: the line per row is written for every rejected row, but only at DEBUG. D: the level changes what is written, not what is rejected; the counts stayed 347 and 11.

**6. D.** Theory parts 3 and 4. The repair is certain, so `transform()` removes the spaces and writes small letters: the stored status is `delivered`, and the day's 343 `delivered` items include it. `897,00` is different: probably 897.00, but a guess, so it is rejected.
*Why not the others:* A: `validate_row()` checks the status after removing spaces and changing to small letters, so it is known. B: one row never stops the run. C: the transform cleans every value before storing it.

**7. D.** Theory part 4. `Decimal("NaN")` and `Decimal("Infinity")` work without an error, so "did `Decimal()` work?" is not enough. The test file checks both: each gives `not_a_number:price`.
*Why not the others:* A: speed has nothing to do with it. B: `Decimal` accepts negative numbers; the `negative:price` rule refuses them. C: prices have cents; 58.90 is a fine price.

**8. A.** Practice step 5. `append_csv()` opens the files with `"a"`, add to the end. The header is written only when the file is new, so the second run added 347 more rows: 1 + 2 × 347 = 695 lines. The rejected file had 1 + 2 × 11 = 23. Running a pipeline twice must not double the data, and a later iteration fixes it.
*Why not the others:* B: each run reads the file once. C: the header is written once, at the top of a new file. D: the rejected rows go to their own file, `orders_rejected.csv`.

**9. C.** Theory part 6. `python -m orbit.pipelines.orders_pipeline` runs the module under the name `__main__`. The logger was then `__main__`, outside `orbit.pipelines`, where `setup_logging()` attached the file handler; Python's last-resort handler printed the WARNING without time or level, and the file stayed without those lines. Writing the name out fixes it.
*Why not the others:* A: logger names can be long. B: `__name__` depends on how the module is started, not on time. D: dots are what make the family of loggers.

**10. A.** Theory part 5. When a check fails, `run()` raises before `append_csv()` is called, so a refused file leaves no trace in the lake: no half day, nothing to clean up. (A crash in the middle of the writing itself is the subject of 'Idempotency: safe to run twice'.)
*Why not the others:* B: writing 347 rows took a few milliseconds; speed is not the reason. C: the csv module can read one file and write another at the same time. D: the order of the steps does not change the memory used much; the good rows are held either way.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Write a small ETL in Python: read a CSV, validate it, write the result.

First ask a few questions: how big is the file (does it fit in memory?), what are the rules, what happens to bad rows, and is it run again on the same file? Then write three steps as separate functions, so each can be tested alone. The core of ours, without comments and logging:

```python
import csv
from decimal import Decimal, InvalidOperation

COLUMNS = ["order_id", "price", "purchased_at"]


def extract(path):
    with open(path, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != COLUMNS:
            raise ValueError(f"unexpected header {reader.fieldnames}")
        return list(reader)


def validate(row):
    reasons = [f"missing:{c}" for c in COLUMNS if not (row[c] or "").strip()]
    try:
        price = Decimal(row["price"])
        if not price.is_finite():
            reasons.append("not_a_number:price")
        elif price < 0:
            reasons.append("negative:price")
    except (InvalidOperation, TypeError):
        reasons.append("not_a_number:price")
    return reasons


def load(path, rows, columns):
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def run(source, good_path, bad_path, max_bad_share=0.1):
    rows = extract(source)  # a missing file raises FileNotFoundError: the run stops
    good, bad = [], []
    for row in rows:
        reasons = validate(row)
        if reasons:
            bad.append({**row, "reasons": ";".join(reasons)})
        else:
            good.append(row)
    if not rows or len(bad) / len(rows) > max_bad_share:
        raise ValueError(f"{len(bad)} of {len(rows)} rows rejected: the file looks wrong")
    load(good_path, good, COLUMNS)
    load(bad_path, bad, [*COLUMNS, "reasons"])
    return len(rows), len(good), len(bad)
```

Points to say while writing it:

- **The csv module, not `split(",")`**: quoted values may hold commas and line breaks. `newline=""` lets the module handle line breaks.
- **Rules per row** return reasons instead of raising; **rules on the file** (header, not empty, share of bad rows) stop the run. Missing file: stop.
- **Rejected rows are kept** with their reasons (a dead-letter or quarantine file), never thrown away silently.
- **Check everything before writing**, so a refused file leaves nothing behind. For a real job, write to a temporary file and rename it at the end (the **atomic write** of 'Idempotency: safe to run twice').
- **Log the counts** (in, good, rejected by reason, seconds); they must add up.
- **Decimal for money**, not float.
- **What changes when it grows**: a file bigger than memory is read and written row by row (the csv reader already hands out one row at a time); with pandas, `pd.read_csv(..., chunksize=...)`; at a larger scale, Spark or DuckDB. Tests on tiny files for every rule.

#### 2. How do you handle errors in a data pipeline? When should one bad record stop the whole job?

- **Sort problems by what they mean, not by where they happen.** A bad **record** (one row breaks a rule) is normal: reject it with its reason, count it, go on. A bad **input** (missing file, wrong header, empty file) or a bug stops the run: going on would produce wrong or missing data silently.
- **A threshold turns many bad records into a bad input.** We stop when more than 10% of the rows are rejected: at that point the file itself is wrong (a changed format), and loading the rest would hide it. Choose the threshold with the people who use the data; alert on it.
- **Keep what you reject**: a dead-letter queue, quarantine table or file, with the source, line and reason, so it can be fixed and loaded later.
- **Transient failures** (a network error, a database restarting) get retries with backoff; **permanent** ones (a broken row) do not, because a retry gives the same result.
- **Fail before writing**, or write atomically, so a failed run leaves nothing half done; make the job safe to run again.
- **Never swallow errors**: no `except Exception: pass`. Catch narrowly where you can act; at the top, log with the traceback and exit with a non-zero **exit code**, so the scheduler sees the failure and alerts someone.
- **Make failures visible**: the log line says what failed and why; the scheduler sends an alert on a non-zero exit code.

#### 3. What is the difference between ETL and ELT? When would you choose each?

- **ETL**: extract, transform, load. The transform runs in the pipeline (Python, Spark, a tool), and only clean data reaches the storage. **ELT**: extract, load, transform. Raw data is loaded into the warehouse as it came, and transformed there, usually in SQL with dbt.
- **ELT's advantages**: the raw data is kept, so a buggy transform can be fixed and run again without going back to the source; many teams can build different tables from the same raw data; warehouses (Snowflake, BigQuery, Redshift, Databricks) are strong and storage is cheap, so the transform is fast and scales; SQL is known by analysts.
- **ETL's advantages**: data that must not be stored is removed before it lands (personal data, secrets); bad data never poisons the warehouse; less is stored and computed in an expensive warehouse; heavy transforms that SQL does badly (parsing files, calling services, machine learning) fit in code.
- **In practice they mix**: a pipeline extracts, does light cleaning and checks (a little T), loads into a raw layer, then transforms in the warehouse in layers (raw, cleaned, business tables: the bronze, silver and gold of a later phase).
- Our pipeline is a small ETL, but it keeps the drop file untouched and the rejected rows as they came: the raw data can always be read again.

#### 4. What does a pipeline log, and what makes a log line useful?

- **At the start**: which run, which input (file, day, or the time range of the data).
- **At the end**: counts **in, out, rejected by reason**, and the duration. The counts must add up (347 + 11 = 358); a gap means rows were lost inside the pipeline.
- **Levels**: DEBUG for details (each rejected row), INFO for normal events, WARNING for things to look at (rejected rows), ERROR for failures with the reason, and the traceback for unexpected errors (`log.exception`).
- **A fixed form**: `key=value` pairs or JSON lines (**structured logging**), so the lines can be searched and turned into charts; the same keys every night, so today can be compared with yesterday.
- **Context**: the run's id, the dataset, the version of the code; enough to find the run again.
- **Never**: passwords, tokens, personal data such as names, addresses or e-mails.
- **Where**: a file (with rotation, so it does not fill the disk), the terminal, and in a larger setup a central log system. Logs answer "what happened"; **metrics** (rows per run as numbers over time) and **alerts** answer "is something wrong now".

#### 5. How do exceptions work in Python, and how do you use them well?

- `raise` starts an exception; it travels up the calls until a `try ... except` catches it; uncaught, the program stops and prints a **traceback**. `except SomeError:` catches that type and its subtypes; `else:` runs when nothing was raised; `finally:` always runs (closing files, releasing locks; a `with` block does this for you).
- **Catch narrowly**: `except ValueError`, not `except Exception`, and certainly not a bare `except:`, which also catches Ctrl+C. Keep the `try` block small, so you know which line raised.
- **Catch where you can act.** A row check catches the `ValueError` of a date parser and turns it into a reason. The top of the program catches what it expects, logs it and exits with a code. Everything else travels up.
- **Your own exception classes** (`class PipelineError(Exception)`) name the failures of your domain, so callers can catch them separately from bugs.
- **`raise NewError(...) from error`** keeps the original cause in the traceback.
- **Do not use exceptions for normal flow** when a plain check is clearer; but **EAFP** ("easier to ask forgiveness than permission": try it and catch the error) is normal Python where a check would race or repeat work, such as opening a file instead of first asking whether it exists.
- **Never swallow**: an `except` that does nothing hides bugs. If you really must go on, log the error with its traceback first.

#### 6. How do you set up logging in a Python application, and why not use print?

- **Why not print**: no time, no level, no source, no way to send it to a file and the terminal at once, no way to turn details on and off without changing code.
- **Logger**: in each module `log = logging.getLogger(__name__)` (or a fixed name when the module is also run with `python -m`, where `__name__` is `__main__`). Write `log.info("in=%d good=%d", n_in, n_good)`, passing values as arguments, so the text is built only when the line is really written.
- **Handlers and formatters**: configured **once, by the application**, at its start (`logging.basicConfig(...)`, `logging.config.dictConfig(...)`, or code like our `setup_logging()`): a `FileHandler` (or `RotatingFileHandler`) and a `StreamHandler`, with a format such as `%(asctime)s %(levelname)s %(name)s %(message)s`.
- **Libraries never configure logging**: they only write to their loggers. Python's own advice is that a library adds at most a `NullHandler`.
- **Levels**: set the level per logger or handler; INFO in production, DEBUG when looking for a bug. Loggers form a family by their dotted names, and messages travel up to the parents' handlers unless `propagate` is turned off.
- `log.exception(...)` inside an `except` block logs at ERROR with the traceback.
- In larger systems: **structured logs** (JSON lines) collected centrally, with a run or request id in every line.

---

<!-- nav:start -->
**Previous:** [080 · Review: linear models](../phase-07-linear-models/080-review-linear-models.md) · **Next:** [082 · Get data from an API](082-get-data-from-an-api.md) · [Phase 08: The first pipeline](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, in 11 iterations)
<!-- nav:end -->
