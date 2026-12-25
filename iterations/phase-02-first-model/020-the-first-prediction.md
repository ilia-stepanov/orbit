# 020 · The first prediction

`ML` · `Build` · [Phase 02: One model, end to end](README.md) · 30 minutes

**Goal:** begin the machine learning part of the course. Add the two libraries for it to the project, load the shop's delivered orders from the database with the answer "was it late?" attached to each one, make the simplest prediction there is, "every order arrives on time", and measure how often it is right: 93.23% of the time. Then see why that high score means nothing, because it never catches a single late order.

**You will learn:** what machine learning is and how it differs from writing rules by hand; what a model, an example, a label and a prediction are; how to turn a question about the business ("will this order be late?") into a label that a program can compute, and which decisions hide inside that step; what a baseline is and why you build one before any model; what accuracy is, how to compute it, and why it misleads when the answer you care about is rare; what `uv add` writes into `pyproject.toml` and `uv.lock`.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **uv, `pyproject.toml`, `uv.lock`:** uv is the tool from 'Setup and first LLM call' that installs Python and the libraries (ready-made code) a project needs. `pyproject.toml` lists what the project needs; `uv.lock` records the exact version of every library that was installed.
- **Database, table, row, column:** from 'Meet the data: load the shop into Postgres'. The shop's database is PostgreSQL ("Postgres"); the table `orders` has one row per order, and a column for each kind of value (its status, its dates).
- **NULL:** the database's mark for "no value here", such as the delivery date of an order that has not arrived ('NULL: the value that is not there').
- **`connect()`:** the function in `src/orbit/data/shop_db.py` that opens a connection to the shop's database, with the password from the file `.env`.

> **From Leo, head of customer support:** Every week my team answers hundreds of messages that say "where is my order?", and most of them come after the promised day has passed. If we knew which orders will probably be late, we could warn those customers first, before they get angry. Before anyone builds something clever, tell me two things: how many orders really arrive late, and how good a lazy guess already looks. I want to know what "good" means before someone shows me a big number.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Add the libraries, load the orders, check the label, score the baseline | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about the shop's data from phase 01, which this iteration reads: missing values ('NULL: the value that is not there'), counting ('SELECT and the order of execution', 'Drill: count things with Python'), joins, views, transactions and `connect()`. Two come from further back: how `uv run` works ('Setup and first LLM call') and how the prompts were scored ('Prompting techniques'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 020` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **query** is a question to the database, written in **SQL** (the language of databases); **NULL** is the database's mark for "no value here"; a **package** or **library** is ready-made code that a project installs.

**1.** *(review: 'Setup and first LLM call')* You type `uv run python scripts/check_gpu.py`. What does `uv run` add, compared with typing `python scripts/check_gpu.py`?

- A. It installs a fresh copy of Python for this one run and deletes it afterwards
- B. It sends the script to the graphics card instead of the processor
- C. It runs the script on another server, where the packages are installed
- D. It runs the script inside the project's own environment (the folder `.venv`), so the script can use exactly the packages that the project installed

**Your answer:**

**2.** *(review: 'NULL: the value that is not there')* Of the 2,965 orders without a delivery date (`order_delivered_customer_date` is NULL), 1,107 have the status `shipped`. Which kind of blank is that?

- A. "Never": these orders will never be delivered
- B. "Not yet": the parcel is on its way, and the date will be filled in when it arrives
- C. "Unknown": the date exists somewhere, but our data lost it
- D. A mistake of the loader, which forgot to copy the dates

**Your answer:**

**3.** *(review: 'NULL: the value that is not there')* A query has `WHERE order_delivered_customer_date > order_estimated_delivery_date`. What happens to an order whose delivery date is NULL?

- A. The comparison is true, so the row is kept
- B. The comparison gives "unknown", and WHERE keeps only rows where the test is true, so the row is left out
- C. The comparison is false, and the database fills in today's date instead
- D. The query stops with an error

**Your answer:**

**4.** *(review: 'SELECT and the order of execution')* A column holds three values: 4, NULL and 2. What does `avg()` of that column give?

- A. 2, because NULL counts as 0, so (4 + 0 + 2) ÷ 3
- B. NULL, because one NULL makes the whole average NULL
- C. 3, because `avg()` skips the NULL, so (4 + 2) ÷ 2
- D. 6, because `avg()` adds the values up

**Your answer:**

**5.** *(review: 'Joins and their traps')* To get the weight of each parcel, you join `orders` with `order_items` (one row per item) on `order_id`, and then count the late orders with `count(*)`. What goes wrong?

- A. Nothing: a join never changes the number of rows
- B. The orders without items appear twice
- C. The database refuses to count after a join
- D. An order with 3 items appears 3 times after the join (fan-out), so it is counted 3 times; the count is no longer at the grain "one order"

**Your answer:**

**6.** *(review: 'Meet the data: load the shop into Postgres')* Every piece of Orbit that reads the shop calls `connect()` from `shop_db.py`. Where does it find the database's password?

- A. It is written in the code of `shop_db.py`
- B. It asks the person at the keyboard every time
- C. In the git-ignored file `.env` (a variable set in the terminal wins over the file), together with the host, the port, the user and the database name
- D. In `pyproject.toml`, next to the list of packages

**Your answer:**

**7.** *(review: 'CTEs, subqueries and views')* Maya wants every report to use the same definition of "a delivered order". Which object from that page saves a query under a name, so that anyone can read from it and always gets the result on the data of now?

- A. A temporary table, which disappears when the connection closes
- B. A view: a saved query with a name; it stores no rows, and every read runs the query again
- C. A materialized view, which always shows the data of this second
- D. A CTE, which every other query can read by its name

**Your answer:**

**8.** *(review: 'Drill: count things with Python')* `statuses` is a Python list of the 99,441 order statuses. Which line gives the most common status and how often it appears?

- A. `max(statuses)`
- B. `sorted(statuses)[0]`
- C. `Counter(statuses).most_common(1)`, with `Counter` from the module `collections`
- D. `len(set(statuses))`

**Your answer:**

**9.** *(review: 'Prompting techniques')* On the exam of 20 refund questions, a "prompt" that always answers REFUND, without reading the ticket, would score 10 out of 20. What is that number good for?

- A. It is the level of pure guessing: a prompt that does not clearly beat it has not shown that it reads the tickets at all
- B. It is the best score any prompt can reach
- C. It proves that half of the prompts are wrong
- D. Nothing: a prompt that does not read the ticket is not worth scoring

**Your answer:**

**10.** *(review: 'Transactions and isolation')* A program reads all 96,000 delivered orders with one `SELECT`, while another program updates some of those orders at the same moment. In PostgreSQL, does one have to wait for the other?

- A. No: the reader reads a snapshot (the versions committed when its statement started) and needs no lock; the writer does not wait for the reader either
- B. Yes: the writer waits until the reader has finished
- C. Yes: the reader waits until the writer commits
- D. The database refuses one of the two with an error

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What machine learning is, how a question becomes a label, and how to set the bar that every model must beat. Every new word is explained the first time it appears.

### 1. Machine learning: finding the rule in examples

Until now, every program in this course followed rules that a person wrote: "if the server answers 503, wait and try again". **Machine learning** turns this around. You give a program many **examples** whose answers you know, and the program finds the rule itself.

An everyday picture: how do you tell a ripe watermelon? You could write rules ("a yellow spot underneath, a hollow sound"), and they would miss half the cases. Or you could knock on a thousand watermelons, cut each one open, and let your ears learn which sound goes with a ripe one. The second way is machine learning: the rule comes from the examples.

Four words that every later page uses:

- An **example** is one case to learn from or to test on. For Leo's question, an example is one order.
- The **label** is the right answer of an example: the thing we want to predict. Here: did the order arrive late, yes or no? We write it as a number, **1 for late** and **0 for on time**, because programs count numbers more easily than words.
- A **model** is the rule that takes an example and gives an answer. It can be found by a program from examples, or written by hand; today's model is the simplest rule there is.
- A **prediction** is the model's answer for one example, given *before* the right answer is known. Leo needs it on the day of the purchase, when the parcel has not left yet.

So the job of the whole phase reads: from the orders of the past, whose labels we know, find a rule that predicts the label of tomorrow's orders. Questions with two possible answers (late or not, spam or not) are called **classification** into two **classes**; questions whose answer is a number (how many days?) come later.

### 2. From a question to a label

"Will this order be late?" sounds clear. To compute it for 99,441 orders, every word needs a decision.

**What does "late" mean?** The table `orders` has two dates for it:

- `order_estimated_delivery_date`: the day the shop promised, shown to the customer at the purchase;
- `order_delivered_customer_date`: the day and time the customer really received the parcel.

Our definition: **an order is late when it arrived on a later day than the promised day.** There is a trap in "later". The promised date has no time of day: in all 99,441 orders it is stored as midnight, `00:00:00`. The delivery has a real time, such as `15:00`. Compared minute by minute, a parcel that arrives at 15:00 on the promised day is "after midnight", so it would count as late, although the shop kept its promise. We compared the two ways on our data:

| Compared by | Late orders | Share of the 96,470 |
|---|---|---|
| the minute (`delivered > promised`) | 7,826 | 8.11% |
| the day (`delivered day > promised day`) | **6,534** | **6.77%** |

The difference, 1,292 orders, is exactly the orders that arrived on the promised day itself. One small choice moves the size of the problem by a fifth. A label is a decision, and it must be written down, not guessed.

**Which orders count?** A model can only learn from examples whose answer we know. The statuses of the 99,441 orders, and how many have a delivery date:

| Status | Orders | With a delivery date | Used? |
|---|---|---|---|
| delivered | 96,478 | 96,470 | the 96,470 with a date |
| shipped | 1,107 | 0 | no: not arrived yet, the answer is not known |
| canceled | 625 | 6 | no: never meant to arrive |
| unavailable | 609 | 0 | no |
| invoiced, processing, created, approved | 622 | 0 | no |

We keep **only orders with the status `delivered` and a delivery date: 96,470 orders**. Why not the others:

- An order that is still `shipped` has no outcome yet. Counting it as "on time" would invent an answer, and some of those parcels are late right now. (This is the "not yet" kind of NULL from 'NULL: the value that is not there'.)
- A canceled order was never meant to arrive. Six canceled orders do have a delivery date, which does not mean what it says, so they are left out too.
- Eight orders say `delivered` but have no date: the "unknown" kind of NULL. Their label cannot be computed.

So our examples are 96,470 orders, and **6,534 of them (6.77%) arrived late**. About one order in fifteen.

One more decision, for later: the model may only use what is known at the moment of the prediction. The delivery date is used to *make the label*, and never as an input: on the day of the purchase, nobody knows it yet. 'Leakage: when the answer hides in the data' is about what goes wrong when an answer slips into the inputs.

### 3. The baseline: the simplest prediction

Before building any model, make the simplest prediction that makes sense, and score it. This is the **baseline**: the bar that every real model must clear. A model that does not beat it has learned nothing useful, however clever it looks.

An everyday example: a weather forecaster who says "tomorrow will be like today" is right surprisingly often. A new weather model that is right less often than that guess is worse than useless, because it costs money. That guess is the forecaster's baseline.

Our baseline: **"every order arrives on time"**. It predicts 0 for every order, without looking at the order at all. Why build it first:

1. **It sets the bar.** "Our model is right 93% of the time" means nothing until you know that this guess is right 93.23% of the time (part 4).
2. **It tests the whole road.** To score even this guess, the data must be loaded, the label computed and the score measured. If something is broken there, you find it now, with a rule so simple that it cannot be the problem.
3. **It is cheap and honest.** Five lines of code, no training, no settings to tune. Sometimes a simple rule is hard to beat, and then the right decision is to ship the rule.

The kinds of baseline you meet most often:

| Baseline | What it predicts | For our orders |
|---|---|---|
| the most common answer (**majority class**) | the answer that is right most often, for everybody | "on time", always |
| a random guess | answers at random, in the same proportions as the real labels | "late" for about 6.77% of orders, picked at random |
| a simple rule | one rule a person would write, or the rule the business uses today | for example "late if the promise is less than a week away" |

scikit-learn, the machine learning library added in this iteration (part 6), even has a ready-made baseline, `DummyClassifier` ("dummy" because it never looks at the inputs). `DummyClassifier(strategy="most_frequent")` is exactly our "always on time".

### 4. Accuracy: how often the prediction is right

The first way to score a prediction is **accuracy**: the share of predictions that are right.

```
accuracy = right predictions ÷ all predictions
```

Read it out loud: "accuracy is the number of right predictions divided by the number of all predictions". It goes from 0 (all wrong) to 1 (all right), often written as a percentage. A small example first: four orders with the labels 0, 0, 1, 0 (the third one was late), and the baseline predicts 0, 0, 0, 0. It is right on orders 1, 2 and 4: accuracy = 3 ÷ 4 = 0.75, or 75%.

Now on our real orders. The baseline says "on time" for all 96,470. It is right on every order that really was on time: 96,470 − 6,534 = 89,936 orders. So:

```
accuracy = 89,936 ÷ 96,470 = 0.9323, or 93.23%
```

93.23%. It sounds excellent. In a report, "our system is right 93% of the time" would get a nod. Now look at what this system does.

### 5. Why a high score can mean nothing

The baseline never says "late". Of the 6,534 orders that were really late, it caught **0**. For Leo, who wants to warn exactly those customers, it is worth nothing, and still it scores 93.23%.

The reason: for the guess "always on time", accuracy is the share of orders that are on time, nothing more.

```
accuracy of "always on time" = 1 − share of late orders = 1 − 0.0677 = 0.9323
```

The rarer the late orders, the higher this score, and the less it says. If only 1 order in 100 were late, the same do-nothing guess would score 99%.

We scored three guesses that all ignore the order, on the same 96,470 orders:

| Prediction | Accuracy | Late orders caught (of 6,534) |
|---|---|---|
| always on time (the baseline) | **93.23%** | **0** |
| always late | 6.77% | 6,534 |
| random: "late" for 6.77% of orders | 87.34% | 440 |

Read the table from the bottom. The random guess tries: it calls about one order in fifteen late, and it catches 440 late orders. Its accuracy is **lower** than the do-nothing baseline. "Always late" catches every late order and scores a terrible 6.77%. So accuracy can rise while the thing you care about falls to zero. When one answer is rare, accuracy mostly measures how rare it is.

**Where does 87.34% come from?** If a share *p* of the orders is late, and the random guess says "late" for the same share *p*, picked without looking:

```
expected accuracy = p × p + (1 − p) × (1 − p)
```

Read it: "p times p, plus one minus p times one minus p". The first part is the chance that an order is late *and* the guess says late (both happen with chance p, and they do not depend on each other, so the chances multiply). The second part is the chance that the order is on time *and* the guess says on time. With p = 0.0677:

```
0.0677 × 0.0677 + 0.9323 × 0.9323 = 0.0046 + 0.8692 = 0.8738, or about 87.4%
```

Our run gave 87.34%, close to the 87.38% the formula expects: random guesses wobble a little from run to run. The expected number caught is p × 6,534 ≈ 442; we caught 440. The guess uses a **seed**, the starting number of the random number generator, so that it picks the same "random" orders on every run and the 440 can be checked.

So, from now on, a score for the late-delivery model is always given **next to the baseline's 93.23%**, and next to the number of late orders it catches. Better measures for rare answers (**precision** and **recall**: of the orders called late, how many were; of the late orders, how many were found) are the subject of 'Precision and recall', later in the course.

### 6. The libraries for machine learning

Two libraries do most of the everyday work of machine learning in Python, and this iteration adds them to the project:

- **pandas** (version 3.1.2): the library for tables of data in memory. Its table is the **DataFrame**: named columns and one row per example, like a sheet of a spreadsheet inside Python. One column of it is a **Series**. 'Look before you model' explores a DataFrame properly; here we only fill one.
- **scikit-learn** (version 1.10.0, imported as `sklearn`): the standard Python library of ready-made models and scores. 'The first model, end to end' trains its first model; here we use only its `DummyClassifier`, to check our baseline.

Both are free under the BSD license (use, change and ship them, also in products, if you keep the license text). The command that adds them:

```bash
uv add pandas scikit-learn
```

`uv add` does three things at once:

1. **`pyproject.toml`** (the file that lists what the project needs) gets two new lines in `dependencies`: `"pandas>=3.1.2"` and `"scikit-learn>=1.10.0"`. `>=` reads "this version or newer": uv writes the newest version on the day as the lowest one allowed.
2. **`uv.lock`** (the file with the exact version of every package) gets the two libraries *and the libraries they need*, called **dependencies**. We repeated the command on a copy of the project from before the change: the lock file went from 78 to 86 packages. The 8 new ones are pandas, scikit-learn, and six that they pull in: python-dateutil (dates, for pandas), scipy (scientific math), joblib and cloudpickle (running work in parallel and saving Python objects), threadpoolctl (controls how many processor threads the math uses) and narwhals (lets scikit-learn read tables from several table libraries). NumPy (fast arrays of numbers) was already there.
3. **`.venv`** (the project's private folder of installed packages) gets them installed, so `uv run` can import them.

In this project the command has already been run: in the same change, the lead also added **sentence-transformers** and **pgvector**, two libraries for the phase *Ask the documents*, and the lock file now lists 88 packages. Running `uv add pandas scikit-learn` again finds both libraries already listed, answers `Resolved 88 packages in 2ms`, and changes nothing, in either file: we checked with `diff` before and after. Adding a library twice is harmless.

### 7. The loader and the baseline in Orbit's code

The code goes into the folder of the late-delivery model, [`src/orbit/models/delivery/`](../../src/orbit/models/delivery/) (the product keeps one folder per model, see [docs/architecture.md](../../docs/architecture.md)):

- [`data.py`](../../src/orbit/models/delivery/data.py) has **`load_orders()`**, which every later iteration of this phase uses. It sends one SQL query that keeps the delivered orders with a date, puts the rows into a pandas DataFrame, turns the five date columns into pandas dates, and adds the label column `late` (1 or 0). It returns **96,470 rows, oldest purchase first, with the 8 columns of `orders` plus `late`**.
- [`baseline.py`](../../src/orbit/models/delivery/baseline.py) has the three guesses of part 5, `accuracy()`, `late_caught()`, and a `main()` that prints the table.

Three choices in `data.py` are worth knowing:

- **The label is computed in Python, not in SQL.** `add_late_label()` sets the time of every date to midnight (`.dt.normalize()`) and compares the days. Because it is a Python function, a test can check it on four made-up orders, without a database: one early, one at 15:00 on the promised day (on time), one at 00:05 the next day (late), one with a missing approval date. In the practice, a SQL query counts the same label a second, independent way, and both give 6,534.
- **The rows come through psycopg, not through `pd.read_sql`.** pandas has a function that reads a query into a DataFrame, but its documentation supports only SQLAlchemy (another database library), ADBC (a newer standard for database connections) and SQLite. With our psycopg connection it works but prints a warning. Our loader takes the rows from psycopg (the library that talks to PostgreSQL) and builds the DataFrame itself: no new library, and no warning.
- **The dates are converted by hand,** with `pd.to_datetime`. pandas guesses each column's type from its values; a column that is empty in every row (possible in a small test) would stay plain Python objects, and date arithmetic would fail.

How long does it take? Loading the 96,470 orders took **0.45 s** (median of 5 runs of the script; 0.43 to 0.49 s). Measured inside one program, about 0.25 s is the query and sending the rows, and 0.15 s is building the DataFrame. The DataFrame takes **25.9 MB** of memory. The whole command, with starting Python and importing pandas, took about 0.85 s.

### Key terms

| Term | Meaning |
|---|---|
| **Machine learning** | Letting a program find a rule in examples whose answers are known, instead of writing the rule by hand |
| **Example** | One case that a model learns from or is tested on; for the late-delivery model, one delivered order |
| **Label** | The right answer of an example, the thing to predict; here late = 1 or on time = 0 |
| **Model** | A rule that takes an example and gives a prediction, found from examples or written by hand |
| **Prediction** | A model's answer for one example, given before the right answer is known |
| **Classification** | A prediction task whose answer is one of a few classes, such as late or on time |
| **Baseline** | The simplest sensible prediction, scored before any model, to set the bar that every model must beat |
| **Majority class baseline** | A baseline that always predicts the most common answer, such as "every order arrives on time" |
| **Accuracy** | Right predictions divided by all predictions; misleading when one answer is rare |
| **Seed** | The starting number of a random number generator; the same seed gives the same random numbers on every run |
| **pandas** | The Python library for tables of data in memory |
| **DataFrame** | pandas' table: named columns and one row per example |
| **scikit-learn** | The standard Python library of ready-made machine learning models and scores, imported as sklearn |
| **DummyClassifier** | scikit-learn's ready-made baseline, which never looks at the inputs |
| **Dependency** | A library that a project, or another library, needs in order to run |

### Common mistakes

- Reporting accuracy without the baseline next to it. 93% is a great score for some tasks and exactly the do-nothing score for ours.
- Judging a model by accuracy when the answer you care about is rare. Always also ask: how many of the rare cases did it catch?
- Counting the orders that have not arrived yet as "on time". Their answer is not known; they are not examples yet.
- Comparing a date without a time (`2018-03-09 00:00`) with a date and time (`2018-03-09 15:00`) minute by minute. It made 1,292 orders that kept their promise look late.
- Using the delivery date as an input of the model. It is the answer, and on the day of the purchase it does not exist.
- Leaving the definition of the label in someone's head. Write it in one function, test it, and let every later step import it.
- A random baseline without a seed: its number changes on every run, and nobody can check it.
- Building the DataFrame without fixing the date types, so a column that happens to be empty stays plain Python objects.

### Read more

- Pedro Domingos, [*A Few Useful Things to Know About Machine Learning*](https://homes.cs.washington.edu/~pedrod/papers/cacm12.pdf) (2012), the paper of this phase. Read its first two pages today: what learning is, and why it is "representation, evaluation and optimization".
- Google's Machine Learning Crash Course, [*Accuracy, recall, precision*](https://developers.google.com/machine-learning/crash-course/classification/accuracy-precision-recall): why accuracy misleads on rare classes, with a small example.
- scikit-learn docs, [*DummyClassifier*](https://scikit-learn.org/stable/modules/generated/sklearn.dummy.DummyClassifier.html): the ready-made baselines and their strategies.
- pandas docs, [*10 minutes to pandas*](https://pandas.pydata.org/docs/user_guide/10min.html), and [*read_sql*](https://pandas.pydata.org/docs/reference/api/pandas.read_sql.html) (look at which connections it supports).
- uv docs, [*Managing dependencies*](https://docs.astral.sh/uv/concepts/projects/dependencies/): what `uv add` writes, and how version ranges are chosen.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. The shop's **database** (PostgreSQL, in the container `orbit-postgres`) must be running with the shop loaded, as after 'Meet the data: load the shop into Postgres'; `docker compose -f infra/docker-compose.yml ps` should say `healthy`. Nothing on this page changes the database: every query only reads.

### 1. The libraries for machine learning (2 min)

Add **pandas** (tables of data in Python) and **scikit-learn** (ready-made machine learning models) to the project with **uv** (the tool that installs the project's libraries):

```bash
uv add pandas scikit-learn
```

They are already in the project, so uv answers `Resolved 88 packages in 2ms` and changes nothing. See what the command wrote when it was first run, in **`pyproject.toml`** (the list of what the project needs) and in the history of **`uv.lock`** (the exact versions):

```bash
grep -E "pandas|scikit-learn" pyproject.toml
uv tree --package pandas --package scikit-learn
uv run python -c "import pandas, sklearn; print(pandas.__version__, sklearn.__version__)"
```

- `grep -E "a|b" file`: print the lines of the file that contain a or b.
- `uv tree --package ...`: draw the named packages with the packages each one needs, from the lock file.
- The last line imports both libraries and prints their versions.

What our server printed:

```
    "pandas>=3.1.2",
    "scikit-learn>=1.10.0",
pandas v3.1.2
├── numpy v2.5.5
└── python-dateutil v4.0.0
    └── tzdata v2026.6
scikit-learn v1.10.0
├── joblib v1.6.0
│   └── cloudpickle v3.1.3
├── narwhals v2.31.0
├── numpy v2.5.5
├── scipy v1.18.1
│   └── numpy v2.5.5
└── threadpoolctl v3.8.0
3.1.2 1.10.0
```

The tree shows why two libraries brought eight packages into the lock file: each library needs others, and those need others again.

### 2. Load the orders with their label (3 min)

Open [`src/orbit/models/delivery/data.py`](../../src/orbit/models/delivery/data.py). The text at the top lists its three steps and explains every word; `LABELED_ORDERS_SQL` is the query, and `add_late_label()` is the definition of "late". Then run it:

```bash
uv run python -m orbit.models.delivery.data
```

(`python -m orbit.models.delivery.data` runs the file as a program; at the bottom of the file, it calls `load_orders()` and prints the first rows.) What our server printed:

```
96,470 delivered orders, 6,534 of them late
  order_delivered_customer_date order_estimated_delivery_date  late
0           2016-11-09 07:47:38                    2016-10-04     1
1           2016-10-26 14:02:13                    2016-10-27     0
2           2016-10-27 18:19:38                    2016-11-07     0
3           2016-11-03 10:58:07                    2016-11-29     0
4           2016-10-31 11:07:42                    2016-11-23     0
```

Read the first row: promised for 4 October 2016, delivered on 9 November: late, so `late` is 1. The second row arrived one day early: 0. The numbers on the left (0, 1, 2 ...) are the **index** of the DataFrame, pandas' name for each row.

How much memory does the DataFrame take? One line:

```bash
uv run python -c "
from orbit.models.delivery.data import load_orders
orders = load_orders()
print(orders.dtypes)
print(round(orders.memory_usage(deep=True).sum() / 1e6, 1), 'MB')
"
```

`dtypes` lists the type of each column: `str` for the texts, `datetime64[us]` for the five dates (a date and time, to the microsecond), `int64` (a whole number) for `late`. `memory_usage(deep=True)` adds up the bytes of every column, the texts included; our server printed **25.9 MB**.

### 3. Count the label a second way, in SQL (2 min)

A label that matters deserves a second, independent count. Open **psql** (PostgreSQL's tool for typing SQL) inside the container:

```bash
docker exec -it orbit-postgres psql -U orbit -d orbit
```

and count the late orders by the day and by the minute:

```sql
\timing on
SELECT count(*) AS delivered,
       count(*) FILTER (WHERE order_delivered_customer_date::date > order_estimated_delivery_date::date) AS late_by_day,
       count(*) FILTER (WHERE order_delivered_customer_date > order_estimated_delivery_date) AS late_by_minute
FROM orders
WHERE order_status = 'delivered'
  AND order_delivered_customer_date IS NOT NULL;
```

Two new pieces of SQL: `::date` turns a date and time into the date alone (`2018-03-09 15:00` becomes `2018-03-09`); `count(*) FILTER (WHERE ...)` counts only the rows that pass the test inside, so one pass over the table gives three counts. What our database answered:

```
 delivered | late_by_day | late_by_minute
-----------+-------------+----------------
     96470 |        6534 |           7826
(1 row)

Time: 24.013 ms
```

6,534: the same as the Python label. Two ways, written separately, agree. And 7,826 − 6,534 = 1,292 orders that arrived on the promised day, which "by the minute" would wrongly call late. Leave psql with `\q`.

### 4. The first prediction, and its score (2 min)

```bash
uv run python -m orbit.models.delivery.baseline
```

[`baseline.py`](../../src/orbit/models/delivery/baseline.py) loads the orders with `load_orders()`, makes three predictions that never look at an order, and scores each one. What our server printed:

```
Loaded 96,470 delivered orders in 0.44 s
Late (delivered on a day after the promised day): 6,534 (6.77%)

prediction                   accuracy   late orders caught
always on time (baseline)      93.23%       0 of 6,534
always late                     6.77%   6,534 of 6,534
random, 6.77% late             87.34%     440 of 6,534
```

Notice:

- **The first line is the baseline.** 93.23%, and 0 late orders caught. Every model of this phase is measured against this line.
- **The random guess has a lower accuracy and catches more.** Accuracy rewards doing nothing when late orders are rare.
- **The load time.** Five runs gave 0.43, 0.45, 0.49, 0.47 and 0.44 s: median 0.45 s. Your times will differ a little; the counts must not.

### 5. The tests, and scikit-learn's own baseline (1 min)

```bash
uv run pytest tests/test_delivery_baseline.py
```

[`tests/test_delivery_baseline.py`](../../tests/test_delivery_baseline.py) needs no database for nine of its ten tests: it builds four made-up orders by hand (early, 15:00 on the promised day, 00:05 the next day, no approval date) and checks the label, the loader with a fake connection, the scores, and that our baseline agrees with scikit-learn's `DummyClassifier`. The tenth test reads the real database and is skipped when PostgreSQL cannot be reached. On our server: 10 passed in 1.6 s.

Then check the baseline with the library itself:

```bash
uv run python -c "
from sklearn.dummy import DummyClassifier
from sklearn.metrics import accuracy_score
from orbit.models.delivery.data import load_orders
orders = load_orders()
inputs = orders[['order_purchase_timestamp']]   # any column: the dummy never looks at it
dummy = DummyClassifier(strategy='most_frequent').fit(inputs, orders['late'])
print(accuracy_score(orders['late'], dummy.predict(inputs)))
"
```

`fit` lets the dummy look at the labels to find the most common one (0); `predict` gives that answer for every order; `accuracy_score` is scikit-learn's accuracy. It printed `0.9322690992018244`: our 93.23%. ('The first model, end to end' explains `fit` and `predict` properly.)

### What you built

- The machine learning libraries in the project: pandas 3.1.2 and scikit-learn 1.10.0, listed in `pyproject.toml` and pinned in `uv.lock`
- The definition of the label "late" (delivered on a later day than promised, delivered orders with a date only) and the loader of the examples: [`src/orbit/models/delivery/data.py`](../../src/orbit/models/delivery/data.py)
- The baseline "every order arrives on time", with its score and two other guesses for comparison: [`src/orbit/models/delivery/baseline.py`](../../src/orbit/models/delivery/baseline.py)
- Tests that need no database: [`tests/test_delivery_baseline.py`](../../tests/test_delivery_baseline.py)
- The numbers every later model is compared with: 96,470 orders, 6,534 late (6.77%), baseline accuracy 93.23% with 0 late orders caught

**For the assistant:** every later piece of the late-delivery model reads its examples with `from orbit.models.delivery.data import load_orders`, which returns one row per delivered order, sorted by purchase time, with the 8 columns of `orders` and the label `late` (1 = late). Do not define "late" a second time.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: an **example** is one case to learn from (one order); its **label** is the right answer (late = 1, on time = 0); a **prediction** is a model's answer before the right answer is known; the **baseline** is the simplest sensible prediction; **accuracy** is right predictions divided by all predictions.

**1.** The loader keeps only the 96,470 orders with the status `delivered` and a delivery date. Why not also the 1,107 orders that are `shipped`?

- A. Shipped orders are always on time, so they would make the problem too easy
- B. The database does not allow reading them
- C. Their outcome is not known yet: some may arrive late, so calling them "on time" would invent an answer
- D. They are too few to matter

**Your answer:**

**2.** An order was promised for 9 March and arrived on 9 March at 15:00. The promised date is stored as `2018-03-09 00:00:00`. What is its label in our loader, and why?

- A. 1 (late), because 15:00 is after 00:00
- B. 0 (on time), because the loader compares days, and it arrived on the promised day; compared by the minute, 7,826 orders instead of 6,534 would count as late
- C. It is left out, because the times do not match
- D. 0, because every order with a time after noon is on time

**Your answer:**

**3.** The baseline "every order arrives on time" has an accuracy of 93.23%. How many of the 6,534 late orders does it catch?

- A. All of them
- B. None of them
- C. 93.23% of them
- D. About half of them

**Your answer:**

**4.** Why do you build a baseline before any model?

- A. It sets the bar that a model must beat to be worth anything, it tests the whole road (data, label, score) with a rule too simple to be wrong, and it costs almost nothing
- B. Because a baseline is always better than a model
- C. Because scikit-learn refuses to train a model without one
- D. To have a model ready that customers can use in production

**Your answer:**

**5.** In another shop, 90 of every 100 orders arrive on time and 10 arrive late. What is the accuracy of "every order arrives on time" there?

- A. 10%
- B. 50%
- C. 90%
- D. 100%

**Your answer:**

**6.** The random guess scored 87.34% and caught 440 late orders; "always on time" scored 93.23% and caught 0. What does that show?

- A. The random guess is a bug and should be removed
- B. When late orders are rare, accuracy rewards doing nothing: a higher accuracy can come with fewer late orders found, so a score must be read next to the baseline and next to the late orders caught
- C. Random guesses are better than any model
- D. Accuracy always falls when a prediction says "late" more often

**Your answer:**

**7.** What is the label of the late-delivery model?

- A. The promised delivery date
- B. The status of the order
- C. The model's guess for an order
- D. The right answer of each example: 1 if the order arrived on a later day than promised, 0 if not

**Your answer:**

**8.** Which sentence describes machine learning?

- A. Writing many if-then rules by hand, as precisely as possible
- B. Storing every past order, so that the answers can be looked up
- C. Giving a program many examples with known answers, and letting it find the rule that predicts the answers of new examples
- D. Asking a language model to guess the answer

**Your answer:**

**9.** You run `uv add pandas scikit-learn` today, in this project. What changes?

- A. `pyproject.toml` gets the two lines a second time
- B. uv installs the newest versions over the old ones
- C. `uv.lock` grows by eight more packages
- D. Nothing: both libraries are already listed in `pyproject.toml` and pinned in `uv.lock`, so uv answers `Resolved 88 packages` and leaves both files as they are

**Your answer:**

**10.** `predict_at_random()` takes a `seed`. Why?

- A. The same seed gives the same "random" guesses on every run, so the result (440 late orders caught) can be repeated and checked
- B. The seed makes the guesses better
- C. Without a seed the function cannot make random numbers at all
- D. The seed sets how many orders are called late

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Model:** a rule that takes an example (here, an order) and gives a **prediction** (late or on time).
- **Label:** the right answer of an example, known for the past and predicted for the future.
- **Baseline:** the simplest sensible prediction, such as "always the most common answer".
- **Accuracy:** right predictions divided by all predictions.

### Machine learning

**1. What is a baseline, and why do you build one before any model?**

*Think of the 93.23% that "always on time" scored, what a model's score means without it, and what else building it checks.*

**2. When is accuracy a misleading measure, and what do you look at instead?**

*Think of a rare answer: 6.77% late orders, a baseline that catches none of them, and a random guess with a lower score that catches some.*

**3. How would you define the label for "will this order arrive late?"**

*Think of the decisions: late by the day or by the minute, which orders have a known answer, and what may and may not be used as input.*

**4. What is machine learning, and when would you not use it?**

*Think of rules written by hand against rules found in examples, and of what machine learning needs: examples with answers, a pattern to find, a cost of mistakes.*

**5. Which baseline would you choose for a yes/no prediction, for a number (such as the days a delivery takes), and for recommendations?**

*Think of "the most common answer", "the average", and "the most popular items".*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The plan gives this iteration no question from the banks: the ideas of this page (baselines, accuracy, labels) come back in the bank questions of later iterations, such as 'From a business goal to an ML task' and 'Precision and recall'.

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 020 | [The first prediction](phase-02-first-model/020-the-first-prediction.md) | Build | 6/10 | 9/10 | 2027-01-15 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 4 of the practice (put the next free number in the first column). This row is the bar for every later model of late deliveries:

```
| N | 020 · The first prediction | Late-delivery baseline "every order arrives on time", on all 96,470 delivered orders (6,534 late, 6.77%) | accuracy 93.23%, 0 of 6,534 late orders caught | a random guess with the same late share: 87.34%, 440 caught | `uv run python -m orbit.models.delivery.baseline` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 020: the first prediction"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'Setup and first LLM call', theory part 8 and practice step 2. `uv run` runs the command inside the project's environment, `.venv`, which `uv sync` filled with exactly the versions in the lock file. That is how this page's scripts can import pandas: `uv add` installed it into the same `.venv`.
*Why not the others:* A: uv reuses the installed Python and `.venv`; nothing is deleted after the run. B: the processor or graphics card is chosen by the code (PyTorch), not by `uv run`. C: everything runs on the same machine.

**2. B.** Taught in 'NULL: the value that is not there', theory part 1. A shipped order is on its way: its delivery date is "not yet". This page builds on exactly that: such an order has no answer yet, so it cannot be an example for the model.
*Why not the others:* A: "never" is the canceled orders (619 without a date). C: "unknown" is the 8 orders that say `delivered` but have no date. D: the loader checks every table against its file; the blanks are in the data itself.

**3. B.** Taught in 'NULL: the value that is not there', theory part 2. Any comparison with NULL gives "unknown" (three-valued logic), and WHERE keeps only the rows where the test is "true". So the order silently drops out, which is one reason our loader says out loud which orders it keeps.
*Why not the others:* A: NULL compared with anything is never "true". C: SQL never invents a value for NULL. D: comparing with NULL is allowed; it only gives "unknown".

**4. C.** Taught in 'SELECT and the order of execution', theory part 3. `avg()`, like `sum`, `min`, `max` and `count(column)`, skips NULLs: it divides the sum of the values that are there by how many are there, (4 + 2) ÷ 2 = 3.
*Why not the others:* A: that is what `avg(COALESCE(x, 0))` would give, a different question. B: aggregate functions skip NULLs; only plain arithmetic such as `NULL + 1` gives NULL. D: that is `sum()`.

**5. D.** Taught in 'Joins and their traps', theory parts 4 and 5. One order meets each of its items, so an order with 3 items becomes 3 rows (fan-out). A count of late orders after the join counts items, not orders. Count at the grain "one order": aggregate the items per order first, or use `count(DISTINCT order_id)`.
*Why not the others:* A: a join returns one row per matching pair, which can be more rows than either table. B: with a plain (inner) join, orders without items disappear; with a LEFT JOIN they appear once. C: counting after a join is allowed; it only counts something else.

**6. C.** Taught in 'Meet the data: load the shop into Postgres', theory part 5 and practice step 4. `connect()` reads the settings from `.env`, which `.gitignore` keeps out of git, and a variable set in the terminal wins over the file. The page's loader, `load_orders()`, opens its connection with the same function.
*Why not the others:* A: a password in the code would go into git. B: the scripts run without anyone typing. D: `pyproject.toml` is committed and lists packages, never secrets.

**7. B.** Taught in 'CTEs, subqueries and views', theory part 5. A view is a saved query with a name; it stores no rows, so every read runs it again on the current data, and every report shares one definition. Our loader keeps its one definition of "delivered order with a known outcome" in one function for the same reason.
*Why not the others:* A: a temporary table lives only in one connection. C: a materialized view stores its result and shows the data of its last refresh, not of now. D: a CTE exists only inside the one query that defines it.

**8. C.** Taught in 'Drill: count things with Python', theory part 2. `Counter` counts the whole list in one call, and `most_common(1)` gives the biggest count with its key: in our shop `[('delivered', 96478)]`.
*Why not the others:* A: `max` of texts gives the last in alphabetical order (`unavailable`), not the most common. B: the first in alphabetical order (`approved`). D: the number of different statuses (8).

**9. A.** Taught in 'Prompting techniques', theory part 5. Half of the right answers were REFUND, so answering REFUND without reading scores 50%: the level of pure guessing. A prompt has to clearly beat it to show it reads the tickets. This iteration gives that idea its proper name, the baseline.
*Why not the others:* B: a good prompt scored more than 10. C: a score of a fixed answer says nothing about other prompts. D: scoring the do-nothing answer is exactly what makes the other scores meaningful.

**10. A.** Taught in 'Transactions and isolation', theory part 3. PostgreSQL keeps several versions of a row; a reader reads the versions in its snapshot, takes no lock, and never waits for a writer; writers never wait for readers. Our loader's one `SELECT` therefore never blocks the shop.
*Why not the others:* B and C: readers and writers do not block each other in PostgreSQL; only two writers of the same row wait for each other. D: nothing is refused; each sees a consistent picture.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. C.** A model learns from examples whose answer is known. A shipped order has not arrived, so nobody knows yet whether it will be late; labeling it "on time" would put invented answers into the data, and some of those parcels are late right now.
*Why not the others:* A: nobody knows that; that is exactly the problem. B: the database reads them without trouble; we choose to leave them out. D: 1,107 orders is more than one per hundred; the reason is the missing answer, not the size.

**2. B.** `add_late_label()` sets both dates to midnight (`.dt.normalize()`) and compares the days. The promise was "by 9 March", and the parcel came on 9 March: 0, on time. Compared minute by minute, the 1,292 orders that came on the promised day would count as late, 7,826 instead of 6,534.
*Why not the others:* A: that is the minute-by-minute trap; the promised date has no real time. C: every delivered order with a date is kept. D: the time of day plays no role at all.

**3. B.** It never says "late", so it catches none of the 6,534 late orders. Its 93.23% comes only from the orders that were on time anyway: 89,936 ÷ 96,470.
*Why not the others:* A: that is "always late", which catches all of them and scores 6.77%. C: 93.23% is the share of all orders it gets right, not of the late ones. D: it catches exactly 0.

**4. A.** The baseline is the bar: our "93% right" means nothing until you know that doing nothing scores 93.23%. Scoring it also runs the whole road (load, label, score) with a rule too simple to be the problem, and it takes five lines.
*Why not the others:* B: a good model beats the baseline; that is the point of the comparison. C: scikit-learn trains models without any baseline. D: our baseline catches no late order; it is a measuring stick, not a product.

**5. C.** For "always on time", accuracy is the share of orders that are on time: 90 ÷ 100 = 90%, the same formula as 89,936 ÷ 96,470 = 93.23% in our shop. The rarer the late orders, the higher the do-nothing score.
*Why not the others:* A: 10% is the accuracy of "always late". B: 50% would be a coin toss on a shop with as many late as on-time orders. D: it is wrong on all 10 late orders.

**6. B.** The random guess calls about one order in fifteen late, catches 440, and pays for its wrong "late" calls with a lower accuracy. Doing nothing scores higher and finds nothing. So a score is read next to the baseline and next to the late orders caught (later: precision and recall).
*Why not the others:* A: the guess works as designed; its numbers match the formula p × p + (1 − p) × (1 − p) ≈ 87.4%. C: it is a baseline too; a real model must beat it. D: a model that says "late" for exactly the late orders would have 100% accuracy; saying "late" more often hurts only when the calls are wrong.

**7. D.** The label is the known right answer of each example, the thing to predict: 1 if the order arrived on a later day than promised, 0 if not. It is computed from the two dates, which is why the delivery date can never be an input.
*Why not the others:* A: the promised date is one of the two dates the label is computed from. B: the status chooses which orders are examples (only `delivered`). C: the guess is the prediction; the label is the truth it is compared with.

**8. C.** Machine learning gives a program examples with known answers and lets it find the rule; the rule then predicts the answers of new examples. Like learning the sound of a ripe watermelon from a thousand knocks, instead of writing rules.
*Why not the others:* A: that is ordinary programming. B: a lookup only answers orders it has seen; a model must answer tomorrow's orders. D: a language model is one kind of model, but asking it is not how a model is learned from our orders.

**9. D.** `uv add` finds both libraries already in `pyproject.toml` with versions that the lock file satisfies, prints `Resolved 88 packages in 2ms`, and writes nothing new: we compared both files before and after. The first run, on the project before the change, added two lines to `pyproject.toml` and 8 packages to the lock file.
*Why not the others:* A: uv never lists a library twice. B: `uv add` keeps the locked versions; upgrading is a separate request (`uv lock --upgrade-package pandas`). C: the 8 packages came with the first run only.

**10. A.** The seed is the starting number of the random number generator. With the same seed, `rng.random()` gives the same numbers, so the same orders are called late on every run, and 440 can be checked by anyone.
*Why not the others:* B: a seed changes which orders are picked, not how good the guess is on average. C: without a seed, NumPy picks a fresh starting number itself; the guesses are only different each run. D: the share of "late" calls is set by `late_share`.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. What is a baseline, and why do you build one before any model?

- A **baseline** is the simplest sensible predictor, scored on the same data and with the same metric as the real model. Typical ones: the **majority class** (always predict the most common label), a **random** or **stratified** guess (random labels in the true proportions), and a **heuristic**: a one-line rule, or whatever the business does today.
- **Why first:**
  - It **gives the metric a meaning.** On late deliveries, "93% accuracy" sounds great until you see that "always on time" scores 93.23% and catches no late order. Every later model is reported as a gain over the baseline.
  - It **tests the pipeline end to end**: loading, the label, the evaluation code. A bug shows up with a model too simple to be the cause.
  - It **sets expectations and sometimes wins.** If a simple rule gets most of the value, you may ship it and spend the effort elsewhere. A complex model must earn its cost in serving, monitoring and explaining.
- **Good practice:** keep the baseline in the code and in the results table forever (our scoreboard row: 93.23%, 0 of 6,534 caught), and score it on the same exam set as each model. scikit-learn has `DummyClassifier` and `DummyRegressor` for this.

#### 2. When is accuracy a misleading measure, and what do you look at instead?

- **Accuracy** (correct ÷ total) misleads when the classes are **imbalanced** (one answer is rare) and when the two kinds of mistake cost different amounts.
- Our case: 6.77% of orders are late. "Always on time" has 93.23% accuracy and finds 0 of the 6,534 late orders. A random guess that calls 6.77% late has a *lower* accuracy, 87.34%, and finds 440. Accuracy went down while the useful behavior went up. The accuracy of the majority baseline is just 1 − (share of the rare class).
- **Instead:** look at the **confusion matrix** (a 2 × 2 table of predicted against true labels), and at **recall** (of the late orders, how many were found) and **precision** (of the orders flagged late, how many were late), or a single number that combines them, such as **F1** or the area under the **precision-recall curve**. Choose them with the business: Leo pays for a missed late order (an angry customer) and for a false warning (a confused customer who got a "sorry" message), and the balance decides the threshold.
- Always report the metric next to the baseline's value on the same data.

#### 3. How would you define the label for "will this order arrive late?"

- **Write the definition down, as code:** late = delivered on a later **calendar day** than the estimated delivery date. In Olist the estimate has no time (always 00:00), so comparing timestamps would mark the 1,292 on-the-day deliveries as late (7,826 instead of 6,534).
- **Choose the population with a known outcome:** only status `delivered` with a delivery date (96,470 orders). Exclude orders in flight (`shipped`: outcome unknown, and including them as on time biases the label toward "on time"), canceled orders (no delivery meant, even the six with a date), and delivered orders without a date (8, unknown).
- **Fix the moment of prediction:** the prediction is made at purchase, so inputs may only use what is known then (the promised date, the seller, the distance, the weight), never the delivery or carrier dates. Using them would be **leakage**.
- **Check the label:** count it two independent ways (we did, in pandas and in SQL: both 6,534), look at the class balance (6.77% positive), and agree the definition with the business owner: "late" for Leo means "after the day we promised".
- **Consider the alternatives:** a threshold ("more than 2 days late"), or predicting the number of days instead (a regression), depending on the action the business will take.

#### 4. What is machine learning, and when would you not use it?

- **Machine learning** is learning a function from examples: given inputs and known labels from the past, an algorithm finds parameters of a model that predict the labels of new inputs. You program the learning procedure and the data, not the rule.
- **Use it when:** the rule is hard to write by hand but there are many examples with answers (which orders will be late, which emails are spam); the pattern is stable enough that the past predicts the future; the scale is too big for people; and an imperfect prediction is still worth something.
- **Do not use it when:** a simple rule or a lookup works (a tax rate, "orders over 100 reais ship free"); there are no labeled examples, or too few; mistakes must be impossible and explainable line by line (some legal or safety rules); the pattern changes faster than you can collect data; or the baseline already gets most of the value. Start every project with the baseline and ask whether machine learning adds enough to pay for itself.

#### 5. Which baseline would you choose for a yes/no prediction, for a number (such as the days a delivery takes), and for recommendations?

- **Yes/no (classification):** the majority class ("always on time"), and a stratified random guess; then the best simple rule, for example "late if the seller is in another state". Report accuracy *and* recall of the rare class.
- **A number (regression):** predict the **mean** of the training labels for every case (it minimizes the squared error), or the **median** (it minimizes the absolute error); for things in time, "the same as last week" or a moving average. For delivery days, the shop's own promise is a strong baseline: the model must beat the estimate already shown to customers.
- **Recommendations:** **most popular items** (overall, or recent), and "items the user bought or viewed before"; a random selection as the floor. Personalized models often beat popularity by less than people expect.
- In every case: the same data split and the same metric for the baseline and the model.

---

<!-- nav:start -->
**Previous:** [019 · Review: SQL basics](../phase-01-sql-basics/019-review-sql-basics.md) · **Next:** [021 · Look before you model](021-look-before-you-model.md) · [Phase 02: One model, end to end](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first model predicts which orders will arrive late.* (The first model, end to end, in 2 iterations)
<!-- nav:end -->
