# 022 · The first model, end to end

`ML` · `Build` · [Phase 02: One model, end to end](README.md) · 30 minutes

**Goal:** walk the whole life of a machine learning model once, with the smallest real model: build three inputs for every order (the distance from the seller to the customer, the weight of the parcel, the number of days the shop promised), train a ready-made logistic regression from scikit-learn on the 77,867 older orders, score it on the 18,603 orders of the exam, save it to a file, load it again, and ask it about a brand-new order. See honestly that its yes/no answers are no better than "always on time" (96.39% both), and that its probability is still useful: among the 5% of exam orders it finds riskiest are 76 of the 672 late orders, where a random pick would find about 34.

**You will learn:** what the life cycle of a model is, step by step; what training (`fit`) and inference (`predict`) are, and what each one costs; what a probability is and how a model turns it into a yes/no answer with a threshold; what scikit-learn's pipeline is, and why the filling of gaps, the scaling of columns and the model belong in one object; how to score a model next to the baseline without fooling yourself, and how to see whether a probability is useful when the yes/no answer is not; what a model file is, where ours goes, and the two rules for loading one; how long training, saving and one prediction take on our server.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Model, example, label, prediction:** from 'The first prediction'. A **model** is a rule that takes an **example** (here one order) and gives a **prediction** (late or on time); the **label** is the right answer, `late` = 1 if the order arrived on a later day than the shop promised, 0 if not.
- **Baseline, accuracy:** also from 'The first prediction'. The **baseline** is the simplest sensible prediction, "every order arrives on time"; **accuracy** is right predictions divided by all predictions.
- **Feature, training set, test set:** from 'Look before you model'. A **feature** is a column the model may use as an input, known at the moment of the prediction (the purchase). The **training set** is the 77,867 orders bought before 1 June 2018, which the model learns from; the **test set** is the 18,603 orders bought from that day on (672 late, 3.61%), the exam it never sees while learning. On the test set, "always on time" scores **96.39%** and catches **0** of the 672 late orders: that is the bar.
- **pandas, DataFrame, NaN:** **pandas** is the Python library for tables of data; its table is the **DataFrame**; **NaN** ("not a number") is its mark for a missing number.
- **scikit-learn:** the standard Python library of ready-made machine learning models, imported as `sklearn`, added to the project in 'The first prediction'.

> **From Leo, head of customer support:** My team can contact about one customer in twenty before the promised day, not more. So I do not need a machine that says "late" or "on time" for every order: I need a list each morning of the orders most likely to be late, so we call those first. Can you build the first version, from start to finish, and tell me honestly whether it finds more late orders than picking customers at random?

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Build the inputs, train, score, save, load and predict; look inside the file | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Five are about 'Look before you model', whose exam and inputs this page uses; two are about 'The first prediction', whose loader and baseline it uses; three come from further back: a join ('Joins and their traps'), the order of rows ('SELECT and the order of execution') and loading a model once ('Serve the model as an API'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 022` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **label** is the right answer of an example (was the order late?); the **training set** is what a model learns from and the **test set** is the exam it never sees while learning; a **query** is a question to the database, written in **SQL** (the language of databases); **NULL** is the database's mark for "no value here".

**1.** *(review: 'Look before you model')* The orders bought from 1 June 2018 on are the test set. Which use of them keeps the exam honest?

- A. Scoring the finished model on them once, at the end
- B. Looking at their late share by distance to decide which columns the model should use
- C. Adding them to the training set, so that the model learns from more orders
- D. Trying ten different models on them and keeping the one with the best score

**Your answer:**

**2.** *(review: 'Look before you model')* The lab found no seller-to-customer distance for 476 orders. Why?

- A. Those orders were canceled, so they have no address
- B. The zip code area of their customer or of their seller appears nowhere in `geolocation` (the table of map positions), so one of the two positions is unknown
- C. The seller and the customer live in the same town, so the distance is 0 and was stored as NULL
- D. The distance formula fails for distances above 4,000 km

**Your answer:**

**3.** *(review: 'Look before you model')* One order has two items, sent by two sellers who are 300 km and 1,200 km away from the customer. Which distance did the lab give that order, and why?

- A. 750 km, the average of the two
- B. 300 km, because the nearest seller ships first
- C. 1,200 km, the farthest seller: the parcel that travels farthest decides when the order is complete
- D. 1,500 km, the sum of the two trips

**Your answer:**

**4.** *(review: 'The first prediction')* `DummyClassifier(strategy="most_frequent").fit(inputs, labels)` was run on the 96,470 orders. What did `fit` learn there?

- A. One weight for every column of `inputs`
- B. Nothing at all: `fit` is ignored by a dummy
- C. The most common label (0, "on time"), which `predict` then gives for every order
- D. A separate rule for every order, from its purchase date

**Your answer:**

**5.** *(review: 'The first prediction')* A new script needs the label `late` for every delivered order. What should it do?

- A. Import `load_orders()` from `src/orbit/models/delivery/data.py`, where the one tested definition lives, and not define "late" a second time
- B. Write its own query that compares the two dates minute by minute
- C. Copy the body of `add_late_label()` into the script, so the script does not depend on other files
- D. Read the column `late` from the table `orders` in the database

**Your answer:**

**6.** *(review: 'Look before you model')* The cut between the training set and the test set is a fixed date in the code, `CUT_DATE = 2018-06-01`, not "the newest 20% of the orders". Why?

- A. A share would move the cut every time new orders arrive, so two models trained a month apart would be scored on different exams
- B. pandas cannot compute a share of rows
- C. A fixed date makes the split faster
- D. 20% would leave too few orders for training

**Your answer:**

**7.** *(review: 'Joins and their traps')* The query that finds each order's map positions uses `LEFT JOIN` with the table of positions per zip code area. Suppose it used a plain `JOIN` (an inner join) instead. What happens to an item whose customer's zip code area has no position?

- A. It is kept, and the database fills in the average position of Brazil
- B. It disappears from the result without any warning, because an inner join keeps only rows that found a partner; with `LEFT JOIN` it stays, with NULL positions
- C. The query stops with an error
- D. It appears twice

**Your answer:**

**8.** *(review: 'SELECT and the order of execution')* A query returns the delivered orders without an `ORDER BY`. Can a program count on getting them in the same order tomorrow?

- A. Yes: rows always come in the order they were loaded
- B. Yes: rows always come sorted by their key
- C. Yes, as long as nobody adds an index
- D. No: without ORDER BY the order is not promised; it can change when the data grows, when the database picks another way to run the query, or after an upgrade

**Your answer:**

**9.** *(review: 'Serve the model as an API')* Loading Qwen3-8B took 16.0 seconds on our server, and answering a short question about 3 seconds. What did that iteration do about it?

- A. It loaded the model again for every question, but on a faster graphics card
- B. It kept the answers of earlier questions in a file and replayed them
- C. It made the model smaller until loading took less than a second
- D. It ran the model as a server: a program that starts once, loads the model once, keeps it in memory and answers many requests

**Your answer:**

**10.** *(review: 'Look before you model')* You fill each missing distance with the median (the middle value after sorting) of the distances. On which orders do you compute that median?

- A. On all 96,470 orders, because more orders give a better median
- B. On the training orders only, and you use that same value for the test orders and for every new order: the exam must not shape anything the model uses
- C. On the test orders, because those are the ones that will be scored
- D. On each order's own items

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

The life of a model from the first row to a brand-new prediction, what each step does, and how to read the score honestly. Every new word is explained the first time it appears.

### 1. The life of a model

So far the late-delivery model had a label, a baseline and an exam, but no model. This page walks the whole road once. The path that every model follows, from data to use and back, is called the **life cycle of a model**:

| Step | What happens | On this page |
|---|---|---|
| 1. Data | collect the examples with their labels | `load_orders()`, 96,470 orders with `late` |
| 2. Features | turn raw data into the inputs the model reads | `load_features()`: distance, weight, promised days |
| 3. Split | set the exam aside | `split_by_time()`: 77,867 to learn from, 18,603 to test |
| 4. Train | let the model find its rule in the training examples | `model.fit(...)`, 82 ms |
| 5. Evaluate | score it on the exam, next to the baseline | accuracy, and the late orders among the riskiest |
| 6. Save | write the trained model to a file | `models/delivery/first_model.joblib`, 2,042 bytes |
| 7. Load and predict | another program reads the file and answers new examples | the probability for a made-up order |
| 8. Watch and retrain | check that it still works, train again when the world changes | later in the course |

An everyday picture: a new cook in a restaurant. She learns a dish from last month's orders and what the guests said (train), a stranger tastes it without telling her the answer in advance (evaluate), she writes the recipe on a card (save), the night shift reads the card and cooks for new guests (load and predict), and someone keeps an eye on the plates that come back, so the recipe is changed when tastes change (watch and retrain).

Every later machine learning phase makes one of these steps better. In this course the last row grows into its own chain of iterations, for example 'The world moved: drift by hand' and 'Retraining without hands'; the way the model reaches users grows from "a file loaded by a script" (this page) into 'A prediction service'. Today each step is done once, by hand, in the smallest form that works.

### 2. Three inputs, built by a helper

A model can only use what it is given. 'Look before you model' looked at candidate inputs on the training orders; this model takes three of them, all known at the moment of the purchase:

| Input (column) | What it is | Why it might matter | Missing |
|---|---|---|---|
| `distance_km` | the distance from the seller to the customer, in kilometres; for an order with several sellers, the **farthest** one | a parcel that travels far meets more trucks and more stops | 476 orders (zip code area without a map position) |
| `weight_kg` | the total weight of the parcel, in kilograms | heavy parcels may need other carriers | 16 orders (a product without a weight) |
| `promised_days` | the days from the day of the purchase to the day the shop promised | a generous promise is easier to keep | none |

Why these three: the distance carried the clearest signal on the training orders (4.08% late among the nearest quarter of the orders, 10.30% among the farthest quarter); the weight is the second input the course plan names for this model, with a weaker signal; and the promise is known at the purchase, differs a lot from order to order (from 3 to 156 days, median 24), and comes straight from the orders table. The delivery fee was left out on purpose: it grows with the distance, so it would partly say the same thing twice. We chose them from what 'Look before you model' showed (the signals by distance and weight were measured on the training orders only), and never by trying inputs on the exam and keeping the best.

The inputs come from [`src/orbit/models/delivery/features.py`](../../src/orbit/models/delivery/features.py), a **helper** (ready-made code that you use without writing it yourself):

1. **One SQL query** (a question to the database, written in SQL, the language of databases) returns one row per item of a delivered order (110,189 rows): its order, the weight of its product, the promised days, and the map positions of the customer and of the item's seller. The positions are first averaged per zip code area (the first five digits of a Brazilian postal code), because `geolocation` has many rows per area; joining it directly would repeat every item (**fan-out**: a join that returns more rows than you expect, from 'Joins and their traps').
2. **A distance formula** turns two map positions into kilometres along the curve of the Earth: the **haversine formula**. The helper `distance_km()` does it for every item at once. You write such a helper yourself, and learn how the formula works, in 'Features from time and place'. Here it is a tool: São Paulo to Rio de Janeiro gives about 360 km.
3. **pandas** brings the items back to one row per order: the farthest distance, the sum of the weights (missing if any item has no weight, so that a parcel never looks lighter than it is), and the promised days.

On the full shop it returns **96,470 rows, one per delivered order, 476 without a distance and 16 without a weight**: the same holes that 'Look before you model' counted. It took **1.16 s** (median of 5 runs). `add_features()` then puts the three columns next to the orders of `load_orders()`, matched by `order_id`.

### 3. Probability, and a model that gives one

A **probability** is a number from 0 to 1 that says how likely something is: 0 means "never", 1 means "certainly", 0.08 means "8 times in 100". A weather forecast that says "70% chance of rain" gives a probability: on the days it says that, it rains on about 7 out of 10.

The model of this page is a **logistic regression**: a small, fast, ready-made model that answers a yes/no question with a probability. For each order it gives one number, the probability that the order will be late. Here we use it as a **closed box**: we give it inputs and labels, and it gives probabilities. In one sentence, what happens inside: it multiplies each input by a number it has learned (a **weight**), adds the results up, and squeezes the total into a number between 0 and 1. How it learns those weights, and why the squeezing has the shape it has, is the subject of 'Logistic regression by hand', later in the course.

A probability becomes a yes/no answer with a **threshold**: the probability above which an order is called late. scikit-learn's `predict()` uses **0.5**: "late" when the model thinks late is more likely than on time. `predict_proba()` gives the probability itself. Two examples from our model, for a made-up parcel of 2.5 kg promised in 15 days and sent from São Paulo:

| Sent to | Distance | Probability of "late" | `predict()` at threshold 0.5 |
|---|---|---|---|
| Recife, in the north-east | 2,130 km | **0.320** | 0, on time |
| Campinas | 84 km | **0.077** | 0, on time |

Read the first row: the model thinks that about 32 of 100 such orders would be late, four times the risk of the near one. Both are below 0.5, so both are called "on time". The probability says much more than the yes/no answer: keep that in mind for part 6.

### 4. Training and inference: `fit` and `predict`

Two words name the two halves of a model's life:

- **Training** is letting the model find its rule in examples whose labels are known. In scikit-learn every model trains with the same method, **`fit(inputs, labels)`**. Like a student who practises on last year's exercises with the solutions.
- **Inference** is using the trained model on new examples, whose labels nobody knows yet. In scikit-learn: **`predict(inputs)`** for the yes/no answers and **`predict_proba(inputs)`** for the probabilities. Like the same student in the real exam, without the solutions.

Every scikit-learn model has these same methods, so a stronger model later in the course ('A stronger model takes over') can replace this one without changing the code around it.

What they cost on our server, for this model (5 runs each, median):

| What | Time |
|---|---|
| training (`fit`) on the 77,867 training orders | **82 ms** |
| probabilities for all 18,603 exam orders at once | 3.2 ms, which is **0.17 µs per order** (µs: a microsecond, a millionth of a second) |
| the probability for **one** order alone | **1.84 ms** (median of 100 calls) |

Two lessons. First, training a small model on tables is cheap: the slow part of this whole run is reading the database (0.37 s for the orders, 1.16 s for the inputs), not learning. Second, one order alone takes about ten thousand times longer per order than an order in a batch (a **batch** is many examples sent together). Almost all of those 1.84 ms are fixed work done once per call: checking the input table, its column names and types, building arrays. In a batch, that fixed cost is shared by 18,603 orders. A service that answers one customer at a time pays it on every request; 'A prediction service' measures this properly.

### 5. scikit-learn's pipeline: three steps, one object

Before the logistic regression can read the inputs, two problems must be solved:

- **Holes.** 476 orders have no distance and 16 no weight. The model needs a number in every cell.
- **Different sizes.** Distances run into the thousands (kilometres), weights are a few kilograms, promises a few dozen days. A model that adds up "weight times input" works best, and learns fastest, when the columns are numbers of similar size. Why exactly is shown in 'Linear regression by gradient descent'; here we follow the rule.

scikit-learn has one ready-made step for each problem, and a **pipeline** to chain them with the model. A **scikit-learn pipeline** (`Pipeline`) is a list of steps that is trained with one `fit` and used with one `predict`, as if it were one model. Ours, from `build_pipeline()` in [`train.py`](../../src/orbit/models/delivery/train.py):

| Step | scikit-learn tool | What `fit` learns from the training orders | What it does to every order after that |
|---|---|---|---|
| `fill` | `SimpleImputer(strategy="median")` | the median of each column: 443.97 km, 0.8 kg, 24 days | puts the median into each hole |
| `scale` | `StandardScaler()` | the average and the spread of each column | turns each value into "how many spreads from the average" |
| `model` | `LogisticRegression()` | one weight per column and one starting number | gives the probability of "late" |

**The fill step.** The **median** is the middle value after sorting: for the distances 50, 80, 120, 1,500, 2,000, the median is 120. An order without a distance gets 443.97 km, the median of the training orders. (Filling with 0 would claim that the seller lives next door: a false fact, as 'Look before you model' warned.)

**The scale step.** For each column, `StandardScaler` computes

```
scaled value = (value − average) ÷ spread
```

Read it: "the scaled value is the value minus the column's average, divided by the column's spread". The **spread** here is the **standard deviation**: how far the values typically are from their average. The training distances have an average of 608.58 km and a spread of 591.79 km. So for the order to Recife:

```
(2,130 − 608.58) ÷ 591.79 = 1,521.42 ÷ 591.79 = 2.57
```

"2.57 spreads above the average distance": a long trip. A weight of 2.5 kg becomes (2.5 − 2.46) ÷ 4.91 ≈ 0.01, close to the average weight; a promise of 15 days becomes (15 − 25.07) ÷ 8.16 ≈ −1.23, a short promise. Now all three are numbers of similar size. This way of scaling has a name, **standardization**; its reasons come in 'Linear regression by gradient descent'.

**Why one object, and not three separate steps?**

1. **Everything is learned from the training orders only.** `fit` computes the medians, averages and spreads on the training set and nothing else. If you computed them on all orders before the split, the exam would leak into the model: the rule from 'Look before you model'.
2. **A new order gets exactly the same treatment.** The fill values and the scaling travel inside the model. Training code and prediction code cannot drift apart, for example by filling with a different value. When they do drift apart in a real system, it is called training-serving skew, and 'One feature, two codes: training-serving skew' hunts it down later.
3. **One file holds everything.** Saving the pipeline saves the three steps with all they learned (part 7). The pipeline also remembers the names of its columns: asked about a table with a column called `distance` instead of `distance_km`, it refuses with an error instead of guessing.

The model step uses scikit-learn's default settings, which we checked in the documentation of version 1.10 that the project uses: a built-in **penalty** that keeps the weights small (the setting `alpha=1.0`; in 1.10 it replaces the older setting `C`, now deprecated), at most 100 rounds of improving the weights (`max_iter=100`; ours needed 9), and the solver (the method that finds the weights) chosen automatically, here `lbfgs`. Penalties are explained in the linear models phase; here we keep the defaults.

### 6. The score, honestly

The model was scored on the 18,603 exam orders, which it never saw while learning. First the usual way, with `predict()` at the threshold 0.5:

| Prediction | Right (of 18,603) | Accuracy | Called late | Late orders caught (of 672) |
|---|---|---|---|---|
| baseline "always on time" | 17,931 | 96.39% | 0 | 0 |
| our model, threshold 0.5 | 17,932 | **96.39%** | 3 | 2 |

One more right answer than doing nothing. The model called 3 orders late, and 2 of them were. As a yes/no machine, it is no better than the baseline. Why? Late orders are rare (7.53% of the training orders), so an order must look extreme before late becomes *more likely than not*. Only 3 of the 18,603 exam orders reached a probability above 0.5. The surest of them, 0.991, belongs to an order whose seller is 8,678 km away, more than the width of Brazil: a wrong map point, of the kind 'Gaps and wild values' treats later. A model can be very sure for a wrong reason.

**But the threshold of 0.5 is not what Leo asked for.** He can call one customer in twenty. So sort the exam orders by their probability, from the riskiest down, and take the top 5%: 930 orders. How many of the 672 late orders are among them? We compare with a random pick of 930 orders. A random pick of a share *s* of the orders catches, on average, the same share *s* of the late orders:

```
late orders expected in a random pick = s × all late orders
```

Read it: "the expected catch is the share picked times the number of late orders". With s = 5% = 0.05: 0.05 × 672 = 33.6. Our model's top 5% hold **76** late orders: 76 ÷ 33.6 = **2.3 times** as many as chance. The same count for other shares:

| Riskiest share of the exam orders | Orders | Late orders among them (of 672) | Random pick, on average | Times better than random |
|---|---|---|---|---|
| 1% | 186 | 26 | 6.7 | 3.9 |
| **5%** | **930** | **76** | **33.6** | **2.3** |
| 10% | 1,860 | 143 | 67.2 | 2.1 |
| 20% | 3,721 | 317 | 134.4 | 2.4 |
| 50% | 9,302 | 566 | 336.0 | 1.7 |

So the probability **ranks** the orders usefully, even though the yes/no answer at 0.5 is useless. Among Leo's 930 calls, 76 would reach a customer whose order will really be late, instead of about 34. That is still only 76 of 672: most late orders are missed, and 854 of the 930 calls would go to orders that arrive on time. This first model is weak, and the page says so. It is also the first number that a stronger model must beat on the same exam.

Ways of counting this properly have names, taught later: **precision** and **recall** (of the orders called late, how many were; of the late orders, how many were found) in 'Precision and recall', choosing the threshold by what mistakes cost in 'The threshold is a business decision', and scoring the whole ranking at once in 'ROC-AUC by hand'.

**One more honest number: the average probability.** On the training orders, the model's probabilities average 7.53%, exactly the training late share: a logistic regression does that on the data it learned from. On the exam they average **8.96%**, while only **3.61%** of the exam orders were late. The model learned in a stormier period (Black Friday, February and March 2018) and expects that world; June to August 2018 was calmer. So "0.320" for the order to Recife is probably too high in a calm month. Whether a probability of 30% really means 30 in 100 is called calibration, and 'Is 70% really 70%? Calibration' measures it.

### 7. The model file: save, load, predict

A trained model lives in the memory of the program that trained it, and disappears when that program ends. To use it elsewhere, it is written to a **model file**: the trained object, turned into bytes on disk, which another program reads back and uses without training again. Like the recipe card in part 1.

- **The tool: joblib**, a library that writes Python objects to a file (`joblib.dump(model, path)`) and reads them back (`joblib.load(path)`). It came into the project with scikit-learn, which uses it.
- **Where ours goes:** `models/delivery/first_model.joblib`, in the folder `models/` at the top of the project. The file `.gitignore` (the list of what git, the project's history, must skip) has the line `/models/`, so model files stay out of git: they are rebuilt from the code and the data in a few seconds, as 'Setup and first LLM call' said of model weights. (The leading `/` means "only the folder at the top": the code in `src/orbit/models/` is still saved in git.)
- **Its size: 2,042 bytes.** It holds three medians, three averages, three spreads, three weights, one starting number, the column names and the description of the steps. Qwen3-8B's weights take about 16 GB: the same idea, eight million times bigger.
- **Loading it again** in a fresh program gives exactly the same probabilities: the script checks it on all 18,603 exam orders.

Two rules for loading a model file:

1. **Load only files you made or trust.** A joblib file is built on pickle, Python's way of saving objects, and reading such a file can run code hidden inside it. A model file from a stranger is like a program from a stranger. scikit-learn's documentation, page *Model persistence*, warns about exactly this.
2. **Load it with the same library versions that saved it.** A file saved with one version of scikit-learn may fail or behave differently in another, and scikit-learn warns when the versions differ. Our `uv.lock` (the file with the exact version of every library) pins scikit-learn 1.10.0, so the project always loads what it saved.

What our file does **not** hold: which orders trained it, when, with which code, and what it scored. Two files called `first_model.joblib` from two days could differ, and nobody could tell. Recording that is the job of 'Track every experiment' and 'Which model is the real one? A registry'.

**A brand-new order.** The last step of the life on this page: an order that is in no table. The helper's `distance_km()` turns the seller's and the customer's map positions into kilometres, the parcel's weight and the promise are known, and the loaded model gives its probability (part 3: 0.320 to Recife, 0.077 to Campinas). An order with an unknown distance gets the training median, 443.97 km, from the fill step, and then a probability of 0.102.

### 8. The whole life in thirty lines

All of this is the function `main()` of [`src/orbit/models/delivery/train.py`](../../src/orbit/models/delivery/train.py). Without its printing, it reads:

```python
# 1. Data: the examples with their label, and the three inputs next to them.
orders = add_features(load_orders(), load_features())
# 2. Split: learn from the past, take the exam on the newest three months.
train, test = split_by_time(orders)
# 3. Pipeline: fill the gaps, put the columns on one scale, a logistic regression.
model = build_pipeline()
# 4. Train (fit): the pipeline learns medians, averages, spreads and weights.
model.fit(train[FEATURES], train[LABEL])
# 5. Score on the exam, which the model has never seen.
probabilities = late_probability(model, test)
called = pd.Series(model.predict(test[FEATURES]), index=test.index)  # threshold 0.5
flagged, caught = caught_in_top(test[LABEL], probabilities, TOP_SHARE)
# 6. Save the trained pipeline to a file.
size = save_model(model)
# 7. Load it again, as a different program would, and check it answers the same.
loaded = load_model()
same = np.allclose(late_probability(loaded, test), probabilities)
# 8. Predict for brand-new orders that no table holds.
new = made_up_orders()
new["late probability"] = late_probability(loaded, new)
```

Every step has a name and one or two lines. The small functions it calls (`build_pipeline`, `late_probability`, `caught_in_top`, `save_model`, `load_model`, `made_up_orders`) are in the same file, each with a comment that says what goes in and what comes out. The whole command, with starting Python, importing the libraries and reading the database, takes **3.25 s** (median of 5 runs).

### Key terms

| Term | Meaning |
|---|---|
| **Life cycle of a model** | The road every model follows: data, features, split, train, evaluate, save, load and predict, then watch and retrain |
| **Training (fit)** | Letting a model find its rule in examples whose labels are known; in scikit-learn, `fit(inputs, labels)` |
| **Inference (predict)** | Using a trained model on new examples; in scikit-learn, `predict` for answers and `predict_proba` for probabilities |
| **Probability** | A number from 0 to 1 that says how likely something is; 0.08 means 8 times in 100 |
| **Threshold** | The probability above which a model's answer becomes "yes"; scikit-learn's `predict` uses 0.5 |
| **Logistic regression** | A small ready-made model that gives a probability for a yes/no question; opened up in 'Logistic regression by hand' |
| **scikit-learn** | The standard Python library of ready-made machine learning models, imported as sklearn; every model has `fit` and `predict` |
| **scikit-learn pipeline** | A chain of steps (`Pipeline`) that is trained with one `fit` and used with one `predict`, as one object |
| **SimpleImputer** | scikit-learn's step that fills missing values, here with each column's median from the training data |
| **StandardScaler** | scikit-learn's step that turns each value into (value − average) ÷ spread, with the average and spread from the training data |
| **Haversine formula** | A formula for the distance between two map positions along the curve of the Earth |
| **Batch** | Many examples sent to a model together; it shares the fixed cost of each call |
| **Model file** | A trained model written to disk, so that another program can load it and predict without training again |
| **joblib** | The Python library that saves objects such as a trained pipeline to a file and loads them back |

### Common mistakes

- Computing the fill values or the scaling on all orders before the split. The exam then shapes the model; inside a pipeline, `fit` sees the training orders only.
- Reporting "96.39% accuracy" as a success. The baseline scores the same; the model called 3 orders late. Always put the baseline and the late orders caught next to the accuracy.
- Throwing a model away because its yes/no answers are useless. Its probability can still rank the orders well: 76 late orders in the riskiest 5%, against about 34 at random.
- Reading a probability as a promise. 0.320 means "about 32 in 100 such orders", and our model's probabilities are too high on the calmer exam months (8.96% on average against 3.61% late).
- Filling a missing distance with 0, which claims that the seller lives next door.
- Committing the model file to git, or loading a model file from someone you do not trust.
- Loading a model file with another version of scikit-learn than the one that saved it.
- Timing one prediction and multiplying by a million to estimate a batch, or the other way round: one order alone took 1.84 ms, one order in a batch 0.17 µs.
- Saving a model file without writing down which data, code and versions made it.

### Read more

- scikit-learn docs, [*Pipelines and composite estimators*](https://scikit-learn.org/stable/modules/compose.html): what a pipeline is and why it prevents leaks.
- scikit-learn docs, [*LogisticRegression*](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html): the settings and their defaults (look at `alpha`, the replacement of `C`, and `solver="auto"`).
- scikit-learn docs, [*Model persistence*](https://scikit-learn.org/stable/model_persistence.html): joblib and pickle, the security warning, and versions.
- scikit-learn docs, [*Common pitfalls and recommended practices*](https://scikit-learn.org/stable/common_pitfalls.html): its first two sections, "Inconsistent preprocessing" (new data scaled differently from the training data) and "Data leakage" (preprocessing that sees the test data), are the two reasons for the pipeline in theory part 5.
- Pedro Domingos, [*A Few Useful Things to Know About Machine Learning*](https://homes.cs.washington.edu/~pedrod/papers/cacm12.pdf) (2012), the paper of this phase: the section "Feature engineering is the key" is about what this page did in part 2.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. The shop's **database** (PostgreSQL, in the container `orbit-postgres`) must be running with the shop loaded, as after 'Meet the data: load the shop into Postgres'. Nothing on this page changes the database: every query only reads. The only file it writes is the model file in `models/delivery/`; to undo it, delete that folder (`rm -r models/delivery`).

### 1. Build the three inputs (2 min)

Open [`src/orbit/models/delivery/features.py`](../../src/orbit/models/delivery/features.py). The text at the top lists its four steps and explains every word; `ITEM_ROWS_SQL` is the one query, `distance_km()` the distance **helper** (ready-made code you use without writing it), `features_from_items()` the step back to one row per order. Then run it:

```bash
uv run python -m orbit.models.delivery.features
```

(`python -m` runs the file as a program; `uv run` runs it with the project's libraries.) What our server printed:

```
96,470 orders, three inputs each
missing: {'distance_km': 476, 'weight_kg': 16, 'promised_days': 0}
       distance_km  weight_kg  promised_days
count      95994.0    96454.0        96470.0
mean         602.1        2.4           24.4
std          593.9        4.8            8.8
min            0.0        0.0            3.0
25%          189.3        0.3           19.0
50%          435.6        0.8           24.0
75%          800.3        2.0           29.0
max         8677.9      184.4          156.0
```

`describe()` gives, per column, how many values are filled in (`count`), the average (`mean`), the spread (`std`, the standard deviation), the smallest, the three quartile edges (25%, 50% = the median, 75%) and the largest value. Check the holes: 476 distances and 16 weights, as in 'Look before you model'. Notice the largest distance, 8,678 km: wider than Brazil, a wrong map point. Remember it for step 2.

### 2. The whole life of the model (3 min)

```bash
uv run python -m orbit.models.delivery.train
```

Open [`src/orbit/models/delivery/train.py`](../../src/orbit/models/delivery/train.py) while it runs: `main()` at the bottom has the eight numbered steps of theory part 8, and every function above it says what goes in and what comes out. What our server printed:

```
trained on 77,867 orders in 82 ms
exam: 18,603 orders, 672 late (3.61%)
accuracy at threshold 0.5: 17,932 of 18,603 right (96.39%); baseline 'always on time': 17,931 (96.39%)
called late: 3, of them really late: 2
riskiest 5% (930 orders): 76 of 672 late orders  (random pick of 930: about 33.6)
average probability on the exam: 8.96%
model file: models/delivery/first_model.joblib, 2,042 bytes; loaded, same answers: True
prediction time: 0.17 µs per order in a batch, 1.84 ms for one order alone (median of 100)
             distance_km  weight_kg  promised_days  late probability
to Recife       2130.403        2.5           15.0             0.320
to Campinas       83.635        2.5           15.0             0.077
```

Read it line by line:

- **Training** (`fit`, the model finding its rule) took 82 ms. Five runs gave 80, 82, 82, 86 and 87 ms. Your times will differ a little; the other numbers must not, because nothing here is random.
- **Accuracy at 0.5** (the **threshold**, the probability above which `predict` says "late"): one more right answer than the **baseline**. As a yes/no machine the model is no better than doing nothing.
- **The riskiest 5%**: 76 late orders where a random pick finds about 33.6. This is the line Leo cares about.
- **The average probability**, 8.96%, against 3.61% really late: the model expects the stormier months it learned from.
- **The model file** and the check that the loaded copy answers the same on all 18,603 orders.
- **Prediction time**: in a **batch** (many orders at once) and alone. The two made-up orders at the end are the brand-new predictions.

Where does the rest of the time go? Time the whole command, and the two reads from the database alone:

```bash
time uv run python -m orbit.models.delivery.train
uv run python -c "
import time
from orbit.models.delivery.data import load_orders
from orbit.models.delivery.features import load_features
for load in (load_orders, load_features):
    start = time.perf_counter()  # a clock for short durations, in seconds
    load()
    print(load.__name__, round(time.perf_counter() - start, 2), 's')
"
```

`time` (a command of the terminal) prints how long the command after it took; `real` is the time on the clock. Ours, median of 5 runs: 3.25 s for the whole command, 0.37 s for `load_orders` and 1.16 s for `load_features`. Training, at 82 ms, is the smallest part: on a small model, reading the data costs more than learning from it.

### 3. Look inside the model file (2 min)

Where is the file, and does git really skip it?

```bash
ls -l models/delivery/
git check-ignore -v models/delivery/first_model.joblib
```

`ls -l` lists the files with their size; `git check-ignore -v` names the line of `.gitignore` (the list of what git skips) that matches. Ours printed `2042` bytes and `.gitignore:12:/models/	models/delivery/first_model.joblib`.

Now load the file in a fresh Python, as another program would, with **joblib** (the library that saves and loads Python objects):

```bash
uv run python -c "
import joblib
model = joblib.load('models/delivery/first_model.joblib')
print(model)                                     # the pipeline and its three steps
print(model.feature_names_in_)                   # the columns it expects, by name
print(model.named_steps['fill'].statistics_)     # the medians it fills holes with
print(model.named_steps['scale'].mean_.round(2), model.named_steps['scale'].scale_.round(2))
print(model.named_steps['model'].coef_.round(3)) # one weight per column
"
```

`named_steps['fill']` picks one step of the **pipeline** (the chain fill, scale, model) by its name; the names that end in `_` are what `fit` learned. What our server printed:

```
Pipeline(steps=[('fill', SimpleImputer(strategy='median')),
                ('scale', StandardScaler()), ('model', LogisticRegression())])
['distance_km' 'weight_kg' 'promised_days']
[443.97454646   0.8         24.        ]
[608.58   2.46  25.07] [591.79   4.91   8.16]
[[ 0.5    0.087 -0.449]]
```

The medians (443.97 km, 0.8 kg, 24 days), the averages and spreads of theory part 5, and one weight per column. A peek through the side of the closed box: a positive weight means "more of this, more risk" (distance, a little for weight), a negative one "more of this, less risk" (a longer promise). What the weights mean exactly is for 'Logistic regression by hand'.

### 4. Your own orders, and the riskiest share (2 min)

Ask the loaded model about orders that you make up. `np.nan` is a missing value:

```bash
uv run python -c "
import numpy as np
import pandas as pd
from orbit.models.delivery.train import late_probability, load_model
model = load_model()  # reads models/delivery/first_model.joblib
orders = pd.DataFrame(
    {
        'distance_km': [2130.0, 2130.0, 2130.0, np.nan, 84.0],
        'weight_kg': [2.5, 2.5, 30.0, 2.5, 2.5],
        'promised_days': [15.0, 30.0, 15.0, 15.0, 15.0],
    },
    index=['Recife, 15 days', 'Recife, 30 days', 'Recife, 30 kg', 'distance unknown', 'Campinas'],
)
orders['late probability'] = late_probability(model, orders).round(3)
print(orders)
"
```

What our server printed:

```
                  distance_km  weight_kg  promised_days  late probability
Recife, 15 days        2130.0        2.5           15.0             0.320
Recife, 30 days        2130.0        2.5           30.0             0.171
Recife, 30 kg          2130.0       30.0           15.0             0.433
distance unknown          NaN        2.5           15.0             0.102
Campinas                 84.0        2.5           15.0             0.077
```

A longer promise halves the risk; a heavier parcel raises it; an unknown distance gets the median, 443.97 km. Change the numbers and watch the probability move. Then try a column with a wrong name, `'distance'` instead of `'distance_km'`, in `model.predict_proba(...)`: the pipeline refuses with `ValueError: The feature names should match those that were passed during fit.`

Last, the table of theory part 6, from the saved model:

```bash
uv run python -c "
from orbit.models.delivery.data import load_orders
from orbit.models.delivery.features import add_features, load_features
from orbit.models.delivery.split import split_by_time
from orbit.models.delivery.train import caught_in_top, late_probability, load_model
model = load_model()
train, test = split_by_time(add_features(load_orders(), load_features()))
p = late_probability(model, test)
late = test['late'].sum()
for share in (0.01, 0.05, 0.10, 0.20, 0.50):
    flagged, caught = caught_in_top(test['late'], p, share)
    print(f'top {share:>4.0%}: {flagged:>5} orders, {caught:>3} of {late} late; random about {share * late:.1f}')
print('average probability: training', late_probability(model, train).mean().round(4), 'exam', p.mean().round(4))
"
```

`caught_in_top` sorts the orders by probability, keeps the given share from the top, and counts the late ones among them. What our server printed:

```
top   1%:   186 orders,  26 of 672 late; random about 6.7
top   5%:   930 orders,  76 of 672 late; random about 33.6
top  10%:  1860 orders, 143 of 672 late; random about 67.2
top  20%:  3721 orders, 317 of 672 late; random about 134.4
top  50%:  9302 orders, 566 of 672 late; random about 336.0
average probability: training 0.0753 exam 0.0896
```

### 5. The tests (1 min)

```bash
uv run pytest tests/test_delivery_model.py
```

**pytest** (the tool that runs the project's tests) runs [`tests/test_delivery_model.py`](../../tests/test_delivery_model.py). Thirteen of its fourteen tests need no database: the distance helper (São Paulo to Rio, about 360 km; a missing position gives NaN), made-up items brought back to one row per order (the farthest seller, a weight that is missing if any item has none), the loader with a fake connection, the pipeline trained on a tiny table of eight orders (it learns the median of the known distances, and a far order gets a higher probability than a near one), the count of late orders among the riskiest, and a save-and-load round trip in a temporary folder that must give the same probabilities. The last test builds the inputs from the real shop and is skipped when PostgreSQL cannot be reached. On our server: 14 passed in 2.5 s.

### What you built

- The three inputs of the late-delivery model, from one query and a distance helper: [`src/orbit/models/delivery/features.py`](../../src/orbit/models/delivery/features.py) (distance to the farthest seller, parcel weight, promised days; 476 and 16 holes)
- The first real model and its whole life in one script: [`src/orbit/models/delivery/train.py`](../../src/orbit/models/delivery/train.py) (a scikit-learn pipeline of fill, scale and logistic regression; trained in 82 ms; scored on the exam; saved, loaded and asked about new orders)
- The model file `models/delivery/first_model.joblib` (2,042 bytes, git-ignored, rebuilt by the script)
- The first scores of a model on the exam: accuracy 96.39% (the same as the baseline), and 76 of the 672 late orders among the riskiest 5%, against about 34 at random
- Tests that need no database: [`tests/test_delivery_model.py`](../../tests/test_delivery_model.py)

**For the assistant:** the late-delivery model's inputs come from `orbit.models.delivery.features` (`load_features()`, `add_features()`, `FEATURES = ["distance_km", "weight_kg", "promised_days"]`, `distance_km()`); the model is trained by `uv run python -m orbit.models.delivery.train`, which writes `models/delivery/first_model.joblib` (git-ignored); load it with `load_model()` and score with `late_probability()`. Its numbers on the exam: accuracy 96.39% at threshold 0.5 (17,932 right, 3 called late, 2 caught), 76 of 672 late orders in the riskiest 5% (930 orders), average probability 8.96%. A stronger model must beat 76 on the same exam.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: **training** (`fit`) is the model finding its rule in examples with known labels; **inference** (`predict`, `predict_proba`) is using it on new examples; a **probability** is a number from 0 to 1 that says how likely something is; the **threshold** turns a probability into yes or no; a **pipeline** is a chain of steps trained and used as one object; a **model file** is the trained model saved to disk.

**1.** What does `model.fit(train[FEATURES], train[LABEL])` learn, for our pipeline?

- A. Only the weights of the logistic regression; the medians and the scaling are fixed numbers written in the code
- B. The labels of the test orders
- C. From the training orders only: the median of each column (fill step), the average and spread of each column (scale step), and one weight per column plus a starting number (model step)
- D. Nothing until `predict` is called

**Your answer:**

**2.** At the threshold 0.5, the model scored 96.39% on the exam, the same as "always on time". Why?

- A. The model is broken and predicts at random
- B. The exam contains no late orders
- C. Accuracy cannot be computed for a logistic regression
- D. Late orders are rare, so almost no order looks more likely late than on time: only 3 exam orders got a probability above 0.5, so the model nearly always says "on time", like the baseline

**Your answer:**

**3.** Among the 930 exam orders that the model finds riskiest (5%), 76 were late; a random pick of 930 would hold about 33.6. What does that show?

- A. The model's accuracy is 76%
- B. Nothing, because the accuracy did not beat the baseline
- C. The probability ranks the orders usefully: the riskiest 5% hold 2.3 times as many late orders as chance, even though the yes/no answer at 0.5 is useless
- D. The model catches 76% of the late orders

**Your answer:**

**4.** Why are the filling of holes and the scaling inside the pipeline, together with the model, and not done once on the whole table before training?

- A. So that they learn from the training orders only, and travel with the model: a new order gets exactly the same fill values and scaling, in one file
- B. Because a logistic regression cannot read a DataFrame
- C. Because the pipeline makes training ten times faster
- D. Because scikit-learn refuses to scale data outside a pipeline

**Your answer:**

**5.** Where does `train.py` save the model, and why is that file not in git?

- A. In `models/delivery/first_model.joblib` at the top of the project; `.gitignore` (the list of what git skips) has the line `/models/`, because a model file is rebuilt from the code and the data in seconds, with the library versions pinned in `uv.lock`
- B. In `src/orbit/models/delivery/`, next to the code, so that git saves it
- C. In the database, in a table of models
- D. Nowhere: the model is trained again for every prediction

**Your answer:**

**6.** Which order of steps is the life cycle of a model, as on this page?

- A. Train, then split, then collect the data, then evaluate
- B. Save, train, load, evaluate, predict
- C. Predict first, then train on the predictions
- D. Data and features, split, train, evaluate on the exam, save, load, predict for new examples, and later watch and retrain

**Your answer:**

**7.** The loaded model gave 0.320 for the made-up order from São Paulo to Recife. What does that number mean?

- A. The order will arrive 0.32 days late
- B. The model's estimate that about 32 of 100 such orders would be late; at the threshold 0.5 it is still called "on time"
- C. The model is 32% sure that it is a real order
- D. 32% of the parcel's weight will be late

**Your answer:**

**8.** One prediction took 0.17 µs per order in a batch of 18,603, and 1.84 ms for one order alone. Why the difference?

- A. The model is loaded again for each single order
- B. Each call has fixed work (checking the table, its column names and types, building arrays); in a batch that cost is shared by thousands of orders, alone one order pays it all
- C. Single orders use the graphics card, batches do not
- D. The batch skips the scaling step

**Your answer:**

**9.** On the exam the model's probabilities average 8.96%, but only 3.61% of the exam orders were late. Why?

- A. A bug in `predict_proba`
- B. The test set has missing labels
- C. The model learned from 2016 to May 2018, when 7.53% were late (Black Friday, February and March 2018); June to August 2018 was calmer, and its probabilities still expect the old world
- D. The average of probabilities is always twice the late share

**Your answer:**

**10.** A colleague sends you `better_model.joblib` by email. What do you check before `joblib.load()` (the call that reads a model file back into Python)?

- A. That you trust the sender, because loading such a file can run code hidden in it, and that it was saved with the same scikit-learn version as yours
- B. Nothing: a model file holds only numbers
- C. That the file is larger than 1 MB
- D. That its name ends in `.joblib`

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Training** (`fit`): the model learns from examples with known answers. **Inference** (`predict`): it answers new examples.
- **Pipeline:** a chain of steps (fill holes, scale, model) trained and used as one object.
- **Baseline:** the simplest sensible prediction, here "every order arrives on time".
- **Probability** and **threshold:** a number from 0 to 1, and the cut above which it becomes "yes".

### Machine learning

**1. Walk me through the life cycle of a machine learning model.**

*Think of the eight steps of this page, from the data to a prediction for a new order, and of the two that come after: watching and retraining.*

**2. Your model has the same accuracy as the baseline. Is it useless?**

*Think of the threshold of 0.5 on a rare class, and of the riskiest 5%: 76 late orders against about 34.*

**3. Why do you put preprocessing into a pipeline with the model?**

*Think of where the medians and averages are learned, what a new order needs, and what goes into the file.*

**4. How do you save a trained model and use it in another program? What can go wrong?**

*Think of joblib, the folder that git skips, loading files you do not trust, versions, and what the file does not record.*

**5. What is the difference between training and inference, and what does each cost?**

*Think of `fit` once on 77,867 orders in 82 ms, against predictions in a batch and one at a time.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The plan gives this iteration no question from the banks: the life cycle of a model comes back in the bank questions of later iterations, such as 'From a business goal to an ML task', 'Precision and recall' and 'A prediction service'.

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 022 | [The first model, end to end](phase-02-first-model/022-the-first-model-end-to-end.md) | Build | 7/10 | 9/10 | 2027-01-17 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 2 of the practice (put the next free number in the first column). This row is the bar for every stronger model of late deliveries:

```
| N | 022 · The first model, end to end | Late-delivery logistic regression (scikit-learn pipeline: median fill, standard scaling) on 3 inputs (distance, weight, promised days), test set 18,603 orders (672 late) | accuracy 96.39% at threshold 0.5 (17,932 right, 3 called late, 2 caught); riskiest 5% (930 orders): 76 of 672 late; fit 82 ms, file 2,042 bytes, 1.84 ms for one order | baseline "always on time": 96.39% (17,931 right), 0 caught; a random 5%: about 33.6 late | `uv run python -m orbit.models.delivery.train` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. The model file stays out, because `.gitignore` skips `models/`:

```bash
git status
git add -A
git commit -m "Iteration 022: the first model, end to end"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'Look before you model', theory part 7. The test set is used once, at the end, to measure the finished model. That is exactly what this page does: the pipeline learns on the training orders, and the 18,603 exam orders are only predicted.
*Why not the others:* B: choosing features by looking at the exam lets the exam shape the model, and its score becomes too optimistic. C: training on the exam makes the score meaningless. D: keeping the best of ten tries on the exam is tuning by the exam; choosing between models needs a validation set ('An honest exam: validation').

**2. B.** Taught in 'Look before you model', theory parts 3 and 6. 278 customers and 7 sellers have a zip code area with no row in `geolocation`, so their map position, and with it the distance, is unknown. This page's helper keeps those orders with a missing distance, and the pipeline fills it with the training median.
*Why not the others:* A: the loader keeps only delivered orders. C: two places in the same town give a small distance, not NULL; the smallest distance is 0 km, and it is a number. D: the formula works for any distance; the 8,678 km is a wrong map point, not a failure of the formula.

**3. C.** Taught in 'Look before you model', theory part 6. An order is complete when its last item arrives, and that is usually the one that travels farthest. So the order gets the distance to its farthest seller, with `max` over its items. This page's helper does the same.
*Why not the others:* A: the average would hide the long trip that decides the delivery. B: the nearest seller's item arrives first, but the order is not complete then. D: the two parcels travel at the same time, not one after the other.

**4. C.** Taught in 'The first prediction', practice step 5. `fit` let the dummy look at the labels and find the most common one, 0; `predict` then gave 0 for every order, which scored 93.23%. This page uses the same two methods on a real model, which learns much more in `fit`.
*Why not the others:* A: a dummy learns no weights; it never looks at the inputs. B: `fit` is what finds the most common label. D: the dummy gives every order the same answer.

**5. A.** Taught in 'The first prediction', theory part 7 and "For the assistant". The label is defined once, in `add_late_label()`, tested on made-up orders and checked against SQL; every later step imports it. This page's `train.py` does exactly that.
*Why not the others:* B: minute by minute calls 1,292 on-time orders late. C: a copy can drift away from the original without anyone noticing. D: the table `orders` has no column `late`; the label is computed from two dates.

**6. A.** Taught in 'Look before you model', theory part 10. The exam must stay the same for every model, so that their scores can be compared; a share like "the newest 20%" would move with every new month of data. This page's model is scored on the same 18,603 orders as the baseline.
*Why not the others:* B: pandas computes shares easily. C: speed is not the reason. D: 20% would leave a similar number of orders; the problem is that the cut moves.

**7. B.** Taught in 'Joins and their traps', theory part 2. An inner join keeps only rows that found a partner, so an item whose zip code area has no position would vanish, and its order could lose items or disappear without a word. `LEFT JOIN` keeps every item, with NULL positions; the distance of such an order is then missing, which we can count and fill.
*Why not the others:* A: SQL never invents a value. C: a row without a partner is not an error. D: repeated rows come from a key that repeats on the other side (fan-out), which the averaging per area prevents.

**8. D.** Taught in 'SELECT and the order of execution', theory part 6. The database returns rows in whatever order its work produced them. That is why `load_orders()` ends with `ORDER BY order_purchase_timestamp, order_id`, and why this page's ranking of the riskiest orders uses a stable sort (ties keep their order): the same input must give the same result.
*Why not the others:* A and B: neither the load order nor the key is promised without ORDER BY. C: an index can change the plan, but so can many other things; without ORDER BY nothing is promised.

**9. D.** Taught in 'Serve the model as an API', theory part 1. Load once, answer many times: the server keeps the weights in memory, so each question pays only for its answer. This page saves the trained model to a file for the same reason: a program loads it once and then predicts, without training again.
*Why not the others:* A: loading for every question would make each answer wait 16 seconds. B: the server writes every answer again; it keeps no saved answers. C: the model was not made smaller.

**10. B.** Taught in 'Look before you model', theory part 3. Fill values are decided on the training set and applied unchanged to the test set and to every new order. A median computed on all orders would carry information from the exam into the model. This page's pipeline does it for you: its `fit` sees the training orders only.
*Why not the others:* A: all orders include the exam, so it would leak. C: computing anything from the exam is "seeing" it. D: an order without a distance has no distance among its own items to take a middle value of.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. C.** `fit` trains every step of the pipeline in turn, on the training orders only: the fill step learns the three medians (443.97 km, 0.8 kg, 24 days), the scale step the averages and spreads (for example 608.58 km and 591.79 km), and the logistic regression its weights. Practice step 3 shows all of them in the loaded file.
*Why not the others:* A: no number of the pipeline is written by hand; all are learned. B: the model never sees the test labels. D: `fit` does the learning; `predict` only uses what was learned.

**2. D.** With 7.53% late orders in training, an order must look extreme before "late" becomes more likely than "on time". Only 3 exam orders crossed 0.5; 2 were late. So the answers at 0.5 are nearly all "on time", the same as the baseline: 17,932 right against 17,931.
*Why not the others:* A: its ranking finds 2.3 times more late orders than chance, which a random model would not. B: the exam has 672 late orders. C: accuracy works for any yes/no answers.

**3. C.** A random pick of 5% catches on average 5% of the 672 late orders: 0.05 × 672 = 33.6. The model's riskiest 5% hold 76, so 76 ÷ 33.6 = 2.3 times as many. That is what Leo needs: a list in the right order, not a yes/no answer.
*Why not the others:* A: 76 is a count of late orders, not a percentage. B: a useless threshold does not make the probability useless. D: 76 of 672 is 11.3% of the late orders.

**4. A.** Inside the pipeline, `fit` computes the medians and the scaling from the training orders only, so the exam cannot leak into them. And they are saved with the model, so a new order gets the same treatment that the training orders got.
*Why not the others:* B: a logistic regression reads a DataFrame without trouble. C: the pipeline adds no speed; it adds safety. D: `StandardScaler` works on its own too; the reason is where it learns and what travels together.

**5. A.** `MODEL_FILE` is `models/delivery/first_model.joblib` at the top of the project; `git check-ignore -v` showed the line `/models/` of `.gitignore`. The file can be rebuilt in a few seconds from the code and the data, so git keeps the code, not the file.
*Why not the others:* B: `src/orbit/models/` holds code and is saved in git; the model file goes to the top-level `models/`. C: nothing on this page writes to the database. D: the whole point of the file is to predict without training again.

**6. D.** The life cycle of this page: collect the examples and build the inputs, split off the exam, train, evaluate next to the baseline, save, load, predict for new orders; watching and retraining come later in the course.
*Why not the others:* A: the split must come before training, so that the model never sees the exam. B: a model must be trained before it can be saved. C: a model cannot predict before it is trained.

**7. B.** A probability from 0 to 1: 0.320 means "about 32 times in 100". With the threshold 0.5, `predict` still says 0, "on time". The same parcel sent 84 km to Campinas got 0.077: the distance raises the risk four times.
*Why not the others:* A: the model predicts late or on time, not days. C: it says nothing about whether the order is real. D: weight is one of the inputs, not the output.

**8. B.** Most of the 1.84 ms is fixed work per call, done once whether the call carries 1 order or 18,603. In the batch, the whole call took about 3.2 ms, so each order's share is tiny. A service that answers one customer at a time pays the fixed cost on every request.
*Why not the others:* A: the model was loaded once, before both measurements. C: this page uses no graphics card. D: every order goes through all three steps, in a batch or alone.

**9. C.** On the data it learned from, a logistic regression's probabilities average the training late share, 7.53%. The exam months were calmer (3.61%), and the model cannot know that; its probabilities expect the old world. 'Is 70% really 70%? Calibration' measures and repairs this.
*Why not the others:* A: `predict_proba` works as documented; the gap comes from the data. B: every exam order has its label. D: there is no such rule; on the training orders the two are equal.

**10. A.** A joblib file is built on pickle, and loading it can run code hidden inside, so a model file from a stranger is as dangerous as a program from a stranger. And a file saved with another scikit-learn version may fail or behave differently; `uv.lock` pins our version.
*Why not the others:* B: the file can hold any Python object, and loading builds it, which can run code. C and D: size and name say nothing about safety.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Walk me through the life cycle of a machine learning model.

- **Frame the problem:** the action, the moment of the prediction, the label and the metric (for late deliveries: warn customers at the purchase; label = delivered on a later day than promised; judged against "always on time").
- **Data and labels:** collect examples whose outcome is known (96,470 delivered orders), check the label two ways.
- **Features:** build inputs that are known at prediction time (distance to the farthest seller, weight, promised days), with a plan for missing values.
- **Split:** hold out a test set that looks like the future (a **split by time**, cut at 2018-06-01); a validation set for choices.
- **Train:** fit a **pipeline** (preprocessing + model) on the training data only (our logistic regression: 82 ms).
- **Evaluate:** on the test set, next to the **baseline**, with a metric that fits the decision (accuracy tied the baseline at 96.39%; the riskiest 5% held 76 late orders against 33.6 at random).
- **Package:** save the trained pipeline as an **artifact** (a model file, 2,042 bytes) with its versions; record the data, code and metrics (an experiment tracker, a **model registry**).
- **Deploy and serve:** batch scoring or an online service; the same preprocessing as in training.
- **Monitor:** inputs (**data drift**), predictions, the real outcomes when they arrive (here about 10 days later), latency and errors.
- **Retrain:** on a schedule or when monitoring says so, compare with the current model on the same exam, release safely (shadow, canary), keep a way back.

#### 2. Your model has the same accuracy as the baseline. Is it useless?

- Not necessarily. With a rare class, the default **threshold** of 0.5 may almost never be crossed: our model called 3 of 18,603 orders late and tied "always on time" at 96.39%.
- Look at the **ranking**: sort by predicted probability and count positives in the top k. Our riskiest 5% held 76 of 672 late orders, against 33.6 expected at random: 2.3 times the base rate (the **lift**).
- Then choose the threshold from the business: Leo can contact 5% of customers, so the operating point is "the top 5%", not 0.5. Measure it with **precision and recall** at that point, and the whole ranking with **ROC-AUC** or the area under the precision-recall curve.
- Also check **calibration**: our average probability on the test set was 8.96% against 3.61% real, because the test period was calmer than training.
- It is useless only if the ranking is no better than random, or if its gain does not pay for its cost.

#### 3. Why do you put preprocessing into a pipeline with the model?

- **No leakage:** imputation values and scaling statistics are learned in `fit` on the training data only; doing them on the full dataset before the split leaks test information. With cross-validation, the pipeline refits them inside every fold.
- **No training-serving skew:** the exact same transformations, with the same learned values, are applied at prediction time; they travel inside one object.
- **One artifact:** saving the pipeline saves the medians (443.97 km, 0.8 kg, 24 days), the means and standard deviations, and the weights together; the pipeline also checks the input column names.
- **Easier experiments:** swap a step or the model and tune settings of every step with the same tools (`GridSearchCV` over the whole pipeline).
- For mixed column types, a `ColumnTransformer` inside the pipeline applies different steps to different columns.

#### 4. How do you save a trained model and use it in another program? What can go wrong?

- **How:** serialize the trained pipeline (`joblib.dump`), store the file outside git (ours: `models/delivery/first_model.joblib`, 2,042 bytes, ignored by `/models/`), load it with `joblib.load` in the serving code, and call `predict_proba`. Check after loading that it reproduces the training run's predictions on a fixed set (ours matched on all 18,603 test orders).
- **Security:** pickle-based files can execute code when loaded; load only trusted artifacts, or use a format that holds only data (for example skops for scikit-learn, ONNX for many frameworks).
- **Versions:** loading with another scikit-learn version can fail or change results; pin versions (our `uv.lock`) and store them with the model. scikit-learn warns on a mismatch.
- **Inputs:** the serving code must build the same features the same way; the pipeline catches wrong column names, not wrong meanings.
- **Provenance:** the file alone does not say which data, code and settings made it, or how it scored; a **model registry** and experiment tracking record that, so you can roll back and reproduce.

#### 5. What is the difference between training and inference, and what does each cost?

- **Training** (`fit`) learns the parameters from labeled data. It runs rarely (once per release, nightly at most), offline, and can take seconds to days. Ours: 82 ms on 77,867 orders, far less than the 1.5 s spent reading the data.
- **Inference** (`predict`) applies the learned parameters to new inputs. It runs all the time, often online, and its **latency** and cost per prediction matter.
- **Batch versus online:** in a batch, fixed per-call costs are shared: 0.17 µs per order for 18,603 orders, against 1.84 ms for one order alone, which is mostly input checking. Online services fight that overhead (lighter input handling, compiled models, micro-batching).
- For large neural networks the picture changes: training needs many GPUs for days, and inference cost dominates over the life of a popular model.

---

<!-- nav:start -->
**Previous:** [021 · Look before you model](021-look-before-you-model.md) · **Next:** [023 · From a business goal to an ML task](023-from-a-business-goal-to-an-ml-task.md) · [Phase 02: One model, end to end](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant answers from the handbook and shows where it found the answer.* (The whole RAG pipeline, in 10 iterations)
<!-- nav:end -->
