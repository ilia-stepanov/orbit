# 122 · Online or batch?

`Platform` · `Lab` · [Phase 11: Ship the first model](README.md) · 30 minutes

**Goal:** give the same late-delivery predictions in two ways and measure both. **Online:** the prediction service of 'A prediction service' judges one order when a program asks. **Batch:** a nightly job judges every order still on its way (2,604 on the night of 1 June 2018) in one go and writes the answers into a table that the shop and Leo's team read in the morning. Measure the cost of each (online, the service worked 6,456 ms of processor time per 1,000 predictions; the batch 3.3 ms, about 2,000 times less; the whole nightly run took 3.1 s), the freshness (a nightly prediction comes a median of 10.4 hours after the purchase, and cannot exist at all for an order that is being placed right now), and what happens when each one breaks. Then write down the rule for choosing, and the hybrid that uses both.

**You will learn:** what online inference and batch inference are, with an everyday picture; how a nightly batch job is built on what the course already has (the training query with one changed WHERE part, the training code for the inputs, one call to the model, a table written in one transaction for one logical date); why the same order gets the same probability both ways, and why the difference was 2e-16 and not 0; how to measure cost fairly: wall time, CPU time per 1,000 predictions, throughput and memory, and where the gap of 2,000 times comes from (a fixed cost per request against a cost per row); a trap that made the nightly job use 18 seconds of processor time for 3 seconds of work (OpenBLAS starting 64 threads at import); freshness, measured on the shop's real timestamps, and the question that decides it: which inputs are known only at the moment of the prediction; how each way fails (a refused connection, a service that hangs, a crash in the middle of a nightly write, a night that did not run), and why a timeout is part of the design; the hybrid, precomputed predictions first and the service as the fallback, measured on three mornings; the rule for choosing; and the answer to "When do you serve predictions online, and when in batch?".

**Words you need first:**

- **Terminal, uv:** the terminal is the text window where you type commands; **uv** is the tool that installs Python and the libraries the project needs, and `uv run ...` runs a command with them ('Setup and first LLM call'). All commands on this page run in the project folder, `~/orbit`.
- **The late-delivery model:** a scikit-learn **pipeline** (fill a missing value with the training median, put the inputs on one scale, a logistic regression) that gives the probability that an order arrives late. Its three inputs: **distance_km** (from the farthest seller to the customer), **weight_kg** and **promised_days** ('The first model, end to end'). `features_from_items()` in `features.py` computes them from rows of items; the training query `ITEM_ROWS_SQL` gives those rows.
- **Registry, champion, stamp:** the registry keeps numbered versions of the model; `@champion` marks the one in use; `load_in_use()` loads it, and its stamp names the model, version and run ('Which model is the real one? A registry').
- **The prediction service:** `src/orbit/serving/delivery_service.py`, a FastAPI program that answers `POST /predict` (one order) and `POST /predict/batch` (up to 1,000 orders) with a probability; one request at a time it answered with a p50 (median) of 8.10 ms and 121 requests per second ('A prediction service').
- **Throughput, latency, p50:** **throughput** is how many answers per second, all together; **latency** is how long one answer takes; **p50** is the median latency ('A prediction service').
- **cron, logical date, idempotent:** **cron** starts a job at set times ('Run it every night: cron'); the **logical date** is the day of data a run is for, not the day it runs; a job is **idempotent** when running it again changes nothing ('Idempotency: safe to run twice').
- **Transaction:** a group of database changes that happen all together or not at all ('Transactions and isolation').
- **Leo's list:** the riskiest orders, as many as Leo's support team can call (930 on the exam, one order in twenty) ('The threshold is a business decision').

> **From Leo, head of customer support:** Every morning before nine my team needs the list of orders still on their way that will probably be late, sorted, so we can call those customers before they call us. Priya's checkout asks your service about one order at a time while the shopper pays. Should my team ask the same service 2,600 times every morning, or should a job make the whole list at night? Tell me what each way costs, how old the answers are when we use them, and what my morning looks like if something breaks.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the two ways, what each costs, how fresh each is, how each breaks, and the rule | 5 min |
| [Practice](#practice) | Run the nightly job, compare the two ways, break things, try the hybrid | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Three come from 'A prediction service', the online way this page measures; one each from 'Which model is the real one? A registry', 'Tests for machine learning code' and 'Track every experiment', the pages before it in this phase; two from 'Run it every night: cron' and 'Idempotency: safe to run twice', on which a nightly job stands; and two from further back: 'The threshold is a business decision' (Leo's list of calls, which a nightly job can fill) and 'Broadcasting: math without loops' (why working on whole columns is fast). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 122` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: the **prediction service** is the program of 'A prediction service' that answers one order per request over **HTTP** (the language of web requests); **p50** is the median time of a request; a **connection** is the open line between a client and a server; **cron** is the program that starts jobs at set times.

**1.** *(review: 'A prediction service')* A web team sends each order with `httpx.post(...)` in a loop, which builds a new client and a new connection for every request. What did that page measure, and what did it advise?

- A. Nothing changed: a connection costs nothing on the same computer
- B. The p50 went from 8.10 ms to 13.18 ms; keep one client (one open connection) and reuse it for every request
- C. The service refused the requests with 422
- D. The p50 halved, because every request got a fresh connection

**Your answer:**

**2.** *(review: 'A prediction service')* One request after another, the service answered with a p50 of 8.10 ms. Priya's checkout will call it every few minutes, not every few milliseconds. What did that page tell her to expect, and why?

- A. 8.10 ms, because the code does the same work every time
- B. About 2 ms, because a quiet service has nothing in its queue
- C. A 422 for the first request after every rest
- D. About 18 ms (p99 about 22 ms): with a rest of 20 ms or more before each request, every step inside the service was about 2.5 times slower, most likely because an idle processor core lowers its clock and sleeps

**Your answer:**

**3.** *(review: 'A prediction service')* `GET /health`, which does no work at all, had a p50 of 2.24 ms, and the service's own part of it (from the Server-Timing header) was 0.22 ms. What did that tell the page about every request?

- A. That FastAPI is slow at routing
- B. That the health check secretly loads the model
- C. That about 2 ms of every answer is the trip through HTTP on the same computer (uvicorn, the network, the client library), and about 1 ms of it the client library itself
- D. That the server's clock is wrong by 2 ms

**Your answer:**

**4.** *(review: 'Which model is the real one? A registry')* The model was trained three times with the same command, code and database, and gave three model files with three different SHA-256 codes, but the same AUC and the same 76 late orders on Leo's list. Why?

- A. scikit-learn picks a random seed for every training
- B. PostgreSQL averages each zip code area's map points with parallel workers whose partial sums come in a different order each time, and decimals added in another order can end in another last digit
- C. The model file stores the date of the training
- D. The three trainings used different versions of the data

**Your answer:**

**5.** *(review: 'Tests for machine learning code')* `scripts/check_model.sh` runs the model's tests with `ORBIT_REQUIRE_DB=1`. What does that setting change?

- A. A database test that cannot reach the database fails instead of being skipped, so a check on a computer without the database cannot say "passed" without running the data and behavior tests
- B. It makes the tests use a copy of the database
- C. It makes the tests faster by keeping one connection open
- D. It lets the tests write into the shop's tables

**Your answer:**

**6.** *(review: 'Track every experiment')* In the sweep of twenty recorded runs, the best setting on the spring months (alpha 100, without `weight_kg`) caught 271 against 265. What happened when it went to the summer exam once, and what did the product do?

- A. It caught 90 against 76, so it replaced the course model
- B. It caught 68 against the course model's 76 on Leo's list, so the product kept the course model, and the record shows the claim, the choice and the result side by side
- C. It could not be scored on the exam, because it has only two inputs
- D. The exam was skipped, because the spring result was clear

**Your answer:**

**7.** *(review: 'Run it every night: cron')* Orbit's crontab line is `0 5,7,9 * * * $HOME/orbit/pipelines/nightly.sh` on a server whose clock runs on UTC. What does it mean, and what do the 07:00 and 09:00 runs do on a good night?

- A. Every 5, 7 and 9 minutes; each run loads the day again
- B. At 05:00 on the 7th and 9th of every month; they send the report
- C. At 05:00, 07:00 and 09:00 shop time; they do the work twice more to be sure
- D. At 05:00, 07:00 and 09:00 UTC (02:00, 04:00 and 06:00 in São Paulo) every day; on a good night the later two find the day's marker `_SUCCESS` and stop at once, and after a failure they try again

**Your answer:**

**8.** *(review: 'Idempotency: safe to run twice')* A corrected drop of a day has one item fewer than the first one. Loaded into a table, which way leaves the right rows?

- A. "Replace the day" (`DELETE` every row of the day, then `INSERT` the day's rows, in one transaction): the removed item goes; an upsert never deletes, so it would stay and the day's revenue would be wrong
- B. The upsert, because it touches only the rows that changed
- C. Both leave the removed item in the table
- D. Neither: a day can only be loaded once

**Your answer:**

**9.** *(review: 'The threshold is a business decision')* Leo's team can make 930 calls. Why did that page say to keep the limit as a count (the riskiest orders until the calls run out), and not as a threshold number?

- A. Because thresholds cannot be stored in a database
- B. Because a count is faster to compute
- C. Because probabilities shift from one period to another: the line that gave 1,028 calls in the spring gave 2,449 in the summer; a threshold number does not keep its share of calls, so it is used only as a floor
- D. Because the threshold is always 0.5

**Your answer:**

**10.** *(review: 'Broadcasting: math without loops')* Why is one NumPy operation on a whole array often thousands of times faster than a Python loop over its numbers?

- A. Vectorization: the operation runs once over all the numbers in compiled code (the processor's own instructions), instead of Python doing the slow work of one step per number
- B. NumPy uses the graphics card
- C. NumPy skips some of the numbers
- D. NumPy rounds every number to an integer first

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.
## Theory

Two ways to serve one model, what each costs, how fresh each answer is, how each breaks, the hybrid, and the rule for choosing. Every new word is explained the first time it appears. The numbers come from runs on our server (Python 3.12.16, FastAPI 0.168.3, scikit-learn 1.10.0, pandas 3.1.2, NumPy 2.5.5, psycopg 3.3.11, PostgreSQL 19.0; 80 logical CPUs, shared with other programs) on 27 December 2026, with the champion of the registry (version 1). Timings are medians of three runs of the scripts in [`labs/122-online-or-batch/`](../../labs/122-online-or-batch/), whose [`results.md`](../../labs/122-online-or-batch/results.md) has every run; each command is in the practice.

### 1. Two ways to serve one model

A model's answer can be made at two moments.

- **Online inference** (also called real-time or dynamic inference): the answer is computed when a program asks for it, for the thing it asks about, and sent back at once. *Inference* is the word for using a trained model to make a prediction. Our prediction service does this: the checkout sends one order, and 8 ms later the probability comes back.
- **Batch inference** (also called offline or static inference): the answers are computed ahead of time, for a whole set of things at once (every order still on its way, every customer, every product), usually on a schedule, and stored. Whoever needs an answer later **looks it up** instead of asking a model. An answer made this way is a **precomputed prediction**.

A picture: a restaurant cooks each dish when it is ordered (online); a bakery bakes all the bread at four in the morning, and the shop sells it all day from the shelf (batch). The bakery is far cheaper per loaf and never makes a customer wait for the oven, but it can only sell what it decided to bake last night, and the bread gets older during the day. The restaurant can cook anything on the menu, fresh, but needs a cook standing ready all day, and a customer waits if the kitchen is slow or closed.

Orbit has both kinds of user for the same model:

| Who | What they need | When the order exists |
|---|---|---|
| Priya's checkout page | a warning while the shopper pays ("this parcel will probably arrive late; a faster seller is here") | only now: the basket, the seller and the promised date are chosen in this minute |
| Leo's support team | every morning, the list of orders on their way that will probably be late, sorted, to call the riskiest | since yesterday or earlier |

This page builds the batch way, measures both, and finds the rule.

### 2. The nightly job: the same model, the same code, once a night

The batch way is [`src/orbit/models/delivery/batch.py`](../../src/orbit/models/delivery/batch.py). One run is for one **logical date** D (the day of data, from 'Idempotency: safe to run twice') and judges every order **open at midnight after D**: placed by then, not canceled or unavailable, not yet delivered, and placed in the last 60 days. (An order older than that and still not delivered is a case for customer support, not for a forecast: 1,107 orders of the shop still say "shipped", some since 2016.) On the night of 1 June 2018 that was **2,604 orders** with 2,973 items. One run, in five steps:

1. **The model**, once: `load_in_use()`, the champion and its stamp, as the service loads it.
2. **One query.** The training query `ITEM_ROWS_SQL` of `features.py`, with **only its WHERE part changed**, from "delivered orders" to "orders open at midnight". `open_items_sql()` cuts the training query at its WHERE line and its ORDER BY line, and keeps everything else as it is: the zip positions, the columns, the joins, the promised days counted in SQL. If someone changes the training query so that it no longer has one WHERE and one ORDER BY line, the function raises an error instead of guessing (a test checks it). One code for the inputs, not two: that is the lesson of 'A prediction service', and the subject of the later page 'One feature, two codes: training-serving skew'.
3. **The inputs, for all orders at once:** `features_from_items()`, the training code itself.
4. **The model, in one call:** the pipeline's `predict_proba` on all 2,604 rows together.
5. **The table.** The answers go into `ml.late_delivery_predictions` (a new **schema**, a named folder of tables, called `ml`, in the shop's database): one row per order and day, with the probability, the three inputs, the stamp and `scored_at`, the clock time of the run. The key is (day, order_id). In **one transaction**, the run deletes the day's old rows and loads the new ones with COPY (PostgreSQL's fast bulk load, from 'Meet the data'). That is "replace the day" of 'Idempotency: safe to run twice', inside a table: a second run of the same day gives the same rows, and a crash in the middle leaves the table as it was (part 5 shows it).

```text
day 2018-06-01 (orders open at 2018-06-02 00:00 shop time): 2,604 orders, 2,973 items
model late-delivery version 1 (run 0a7fbad3), from the registry
seconds: model 1.190, query 0.243, score 0.059, write 0.129
ml.late_delivery_predictions: day 2018-06-01 replaced (0 deleted, 2,604 inserted)
```

The shop reads it with one lookup by order id (`latest_prediction()`: the newest row of an order). Leo's list is one query: the riskiest open orders of last night, as many as his team can call. (The limit stays a count, as 'The threshold is a business decision' taught, because the probabilities of one night are not those of another.) cron would start the job at night for yesterday, which is what it does without `--day`; the crontab line would be, for example, `0 5 * * * cd $HOME/orbit && OPENBLAS_NUM_THREADS=1 $HOME/.local/bin/uv run python -m orbit.models.delivery.batch >> data/logs/batch.log 2>&1` (05:00 on the server's UTC clock is 02:00 in São Paulo; part 3 explains `OPENBLAS_NUM_THREADS`; cron gives a job almost nothing of your shell, so the full path of `uv` is written out, as 'Run it every night: cron' warned). We do not install it: the page tells you how, and you decide.

**The same predictions both ways.** `two_ways.py` sent the same 2,604 open orders to the service as raw facts (zip code areas, purchase time, promised date, weights), one request per order, and compared each probability with the batch's. All 2,604 were compared; the largest difference was **2.2 × 10⁻¹⁶** (written 2.2e-16: 0.00000000000000022). Not exactly 0, because the service reads the zip positions with its own query at start, and the batch with its own; PostgreSQL adds up each area's map points with parallel workers, in a different order each time, so the last digit of a position can differ ('Which model is the real one? A registry'). The size tells the cause: a different formula would differ in the second digit, not the sixteenth. A test (`tests/test_delivery_batch.py`) checks the same on made-up orders, without a database: the batch and the service give equal probabilities to within 10⁻¹².

### 3. What each way costs, measured

Four numbers describe a cost, and each answers another question:

| Number | Question it answers |
|---|---|
| **wall time** | how long we wait, by the clock on the wall |
| **throughput** | how many predictions per second |
| **CPU time** | how long the processor worked (user time, our code, plus system time, the operating system working for us), however long we waited; this is what a server bill is made of |
| **memory** | how much the program holds; a service holds it all day, a nightly job for a few seconds |

To compare ways that judge different numbers of orders, the CPU time is turned into **CPU time per 1,000 predictions**:

> CPU per 1,000 = CPU seconds ÷ n × 1,000 × 1,000

Read it as "divide the processor seconds by the number of predictions n, which gives seconds per prediction; multiply by 1,000 to get milliseconds, and by 1,000 again to get it per 1,000 predictions". Worked on the service: answering the 2,604 orders one by one took 16.81 s of the service's processor time, so 16.81 ÷ 2,604 = 0.006455 s per prediction, × 1,000 = 6.455 ms, × 1,000 = **6,455 ms per 1,000 predictions**. (The script reads the service's CPU time from Linux's `/proc/<PID>/stat`, the live record of a running program, before and after.)

The 2,604 open orders of 1 June, three ways (`two_ways.py`, medians of three runs):

| Way | Wall time | Per second | CPU per 1,000 (the side that predicts) | CPU per 1,000 (the side that asks) |
|---|---|---|---|---|
| online, one order per request (`/predict`) | 20.3 s | 128 | 6,456 ms | 1,573 ms |
| online, 1,000 orders per request (`/predict/batch`) | 0.40 s | 6,545 | 134 ms | 17 ms |
| batch, one call in one program | 0.009 s | 300,220 | 3.3 ms | |

The probabilities were the same in all three. **The batch used about 2,000 times less processor time per prediction** (6,456 ÷ 3.3 ≈ 1,960).

**Where the gap comes from: a fixed cost per request.** Every request pays the same steps whatever it holds: HTTP in and out, FastAPI routing, Pydantic checking, and the training code's pandas machinery (groupby, sums) set up once per call. 'A prediction service' timed one order: features 4.2 ms and the model 1.8 ms, almost all of it this fixed setting-up, and only a tiny part real arithmetic. One call for 2,604 orders pays the fixed part once and the per-row part 2,604 times; 2,604 calls pay the fixed part 2,604 times. A picture: driving to the shop once with a list against driving there for each item. `/predict/batch` sits in between: 1,000 orders per request, three trips, still HTTP and JSON for every order, 134 ms per 1,000. This is **vectorization** ('Broadcasting: math without loops'): one operation over whole columns in compiled code instead of one step per row. On all 96,470 delivered orders, scoring ran at 493,000 orders per second (2.0 ms of CPU per 1,000).

**The whole nightly run.** cron starts a fresh Python every night, so the run's cost is not only the scoring. `nightly_cost.py` starts the job in a fresh program, three times per size:

| Size | Orders | Whole run | Imports | Load the champion | Query | Features + model | Write | Memory peak |
|---|---|---|---|---|---|---|---|---|
| the night | 2,604 | 3.08 s | 1.27 s | 0.99 s | 0.18 s | 0.04 s | 0.07 s | 302 MB |
| every delivered order | 96,470 | 3.80 s | 1.26 s | 0.99 s | 0.92 s | 0.20 s | (none) | 408 MB |
| ten times the shop | 964,700 | 5.66 s | 1.26 s | 0.99 s | 0.90 s | 1.69 s | (none) | 945 MB |

Three seconds a night, and about nine tenths of it is starting Python (about 0.5 s: the whole run minus the timed steps), importing the libraries and loading the model; the predictions themselves take 0.04 s. (In a fresh program, the scoring of the night took 0.04 s instead of 0.009 s: scikit-learn's first `predict_proba` imports more of itself, the cold start of 'A prediction service'.) Ten times more orders made the run only 2.6 s longer, but the memory three times bigger, because the whole table of items is in memory at once; a much bigger shop would read and score in chunks.

**A trap: 18 seconds of processor time for 3 seconds of work.** The night's run used **17.90 s of CPU time** in a wall time of 3.08 s, almost all of it during the imports (16.68 s). **OpenBLAS**, the library that does NumPy's and SciPy's matrix math, starts one helper thread per processor core when it is imported (64 here, the most this build allows), and these threads keep the processor busy for a moment while they start. (We measured the effect, not the inside of OpenBLAS.) `import numpy` alone took 0.13 s of wall time and 6.82 s of CPU time. With `OPENBLAS_NUM_THREADS=1` and `OMP_NUM_THREADS=1` (one thread for OpenBLAS, and one for OpenMP, another library of threads that scikit-learn uses), the same run took **2.44 s** of CPU and the same 3.11 s of wall time; even ten times the shop scored as fast (5.46 s against 5.66 s) with 4.50 s of CPU instead of 21.60 s. On a shared server, and in any bill that counts processor time, a small batch job should set these two variables. (Python's library threadpoolctl can do the same from inside a program.)

**What the online way costs at Orbit's size.** The service holds **305 MB** of memory all day (311 MB after the 2,604 requests), almost all of it Python and its libraries, not data. It answers the checkout's orders: a median of 198 new orders a day in the summer of 2018 (part 4), about 1.3 s of CPU a day at 6.5 ms each. So at Orbit's size **both ways are cheap**; what decides is freshness and failure, below. Cost decides at scale: 100 million predictions a night would take about 650,000 s (7.5 days) of CPU one request at a time at our 6.5 ms, and about 200 s in batch at our 2.0 ms per 1,000 (an estimate from the measured rates, not a run).

### 4. Freshness: how old is the answer when it is used?

**Freshness** is the age of a prediction at the moment it is used: the time since it was computed. An online answer is 8 ms old when the checkout reads it. A nightly answer computed at 02:00 is 7 hours old when Leo's team reads it at 09:00, and 15 hours old at 17:00. Whether that matters depends on two questions.

**Question 1: does the thing exist before the moment of use?** `freshness.py` replayed the shop's real timestamps for the 61 nights of June and July 2018:

```text
orders open at midnight: median 2,118 (from 995 to 2,789)
new orders during the next day, in no list until the following night: median 198 (from 91 to 316)
hours from the purchase to the first nightly prediction: median 10.4, p90 16.8, longest 26.0
share of the promised time gone by then: median 1.9%, p90 4.4%; delivered before their first nightly prediction: 0
late orders: 359; days from the first prediction to the promised date: online median 18.4, batch median 17.9
```

For **Leo**, the batch is fresh enough. His team calls about orders that exist since yesterday; a nightly answer comes a median of 10.4 hours after the purchase, when 1.9% of the promised time is gone; not one order was delivered before its first nightly prediction; and for the 359 orders that were late, the batch gave a median of 17.9 days of warning before the promised date, against 18.4 days online. Half a day out of eighteen.

For **Priya's checkout**, the batch cannot work at all: the order is being created at this minute, so last night's job could not know it. Could the night prepare answers for every order that *might* be placed? Only for inputs it can list ahead of time. Only 7.5% of the new orders (928 of 12,378) had pairs of zip code areas (customer, seller) that an earlier order already had; the shop has 14,964 customer areas and 2,224 seller areas, 33,279,936 pairs, and each pair would need an answer for every weight and every promised day. Even at our batch speed of 493,000 per second, the pairs alone are 67 s for **one** weight and **one** promise; for every combination, the table would be bigger than the shop. Precomputing works when the set of possible questions is small and known (every open order, every customer, every product); online works when the question is made at the moment it is asked.

**Question 2: do the inputs change between the night and the moment of use?** For our model, no: the distance, the weight and the promised days are all fixed when the order is placed. That is why the nightly probability of an existing order equaled the online one to the sixteenth digit. A richer model would change this: an input such as "how many orders the seller has waiting right now", "the carrier has scanned the parcel", or "there is a storm in the customer's city this afternoon" is known only at the moment of use, and a prediction made at night with last night's value is stale. Two more things change after the night even for our model:

- **New orders.** A median of 198 a day are in no nightly list until the following night.
- **The model.** If someone moves `@champion` to version 2 at 10:00, the table still holds version 1's answers until the next night (each row says which version made it: the stamp), and the service changes only at its next start ('Which model is the real one? A registry'). Both ways need a rule for that moment.

### 5. How each way fails

`failures.py` breaks each way on purpose.

**Online: the service is not running.** A request to a port where nothing listens gets `ConnectError` after a median of **6.4 ms** (20 tries; most of it is `httpx.post` building a new client each time; with a kept client it was about 1.3 ms, part 6). Fast, and the caller knows at once.

**Online: the service hangs** (it accepts the connection and never answers: a stuck process, an overloaded machine). The caller waits until its **timeout**, the longest it agrees to wait: `ReadTimeout` after a median of **308 ms** with a timeout of 0.3 s, and after **5,022 ms** with httpx's default timeout (5 seconds). A checkout that waits five seconds loses the shopper ('A prediction service': a shopper who waits is a shopper who leaves). So the online way needs two decisions written in its caller: **how long to wait** (here 0.3 s, against a p99 of about 22 ms) and **what to do without an answer** (show no warning; the purchase goes on). An online failure is felt by a person, live, at that moment.

**Batch: a crash in the middle of the night's write.** The script writes the night (2,604 rows), takes a **fingerprint** of the table (the number of rows and an MD5 hash, a short code computed from every (order, probability) pair: any changed row changes it), writes again but stops on purpose after 1,000 rows, and looks:

```text
before the crash: 2,604 rows, fingerprint cb3c454f7565
after the crash:  2,604 rows, fingerprint cb3c454f7565
run again: 2,604 deleted, 2,604 inserted, 2,604 rows, fingerprint cb3c454f7565
```

The delete and the half-finished COPY were one transaction, so PostgreSQL rolled both back: no reader ever saw the day empty or half-written. Running the night again is safe. (The fingerprint was the same inside each run of the script and different from one run to the next, because each run reads the zip positions again: the parallel sums of part 2.)

**Batch: the night's run did not happen** (cron did not start it, the database was down at 02:00, the job failed). Nothing breaks in the morning: the table still holds the night before, one day older. A batch failure is felt by nobody at once; the answers get older, and there are hours to fix it before anyone needs them. The danger is the opposite one: nobody notices. Every row carries its day and `scored_at`, so the reader can tell how old an answer is, and the problems of cron from 'Run it every night: cron' (nobody told, no retry) apply to this job too.

### 6. The hybrid: precomputed first, online as the fallback

Most real systems use both. A **hybrid** reads the precomputed answer when there is a fresh one, and asks the service when there is not (a **fallback**: what a program does when its first way fails). `failures.py` builds the shop's read in a few lines (`hybrid()`): look in the table; if last night's run wrote this order, use it; otherwise ask the service with a timeout of 0.3 s; if no answer comes, show no warning. Three mornings after the night of 1 June, with the 2,604 orders open at midnight and the 142 orders placed during 2 June:

| Morning | From the table | From the service | No answer |
|---|---|---|---|
| a normal morning | 2,604, median **0.29 ms** each | 142 (the new orders), median **8.4 ms** | 0 |
| the night's run did not happen | 0 (the rows are two days old) | 2,746, median 8.9 ms | 0 |
| the service is down | 2,604, median 0.29 ms | 0 | 142, after a median of 1.3 ms |

A lookup by key in the table was about 30 times faster than asking the model, and each way covers the other's failure: when the night failed, the service answered everything (at about 9 ms each, still fine); when the service was down, the table answered every order it knew, and only the new orders got nothing, quickly. The rules of the hybrid: a **freshness limit** for stored answers (here "written last night"); a **check of the version** if the model may have changed (each row has its stamp; the service's `GET /model` says which version is in use); a **timeout** and a **default** for the online part. For Orbit: the checkout is online (the order does not exist yet), Leo's list is batch, and the page "where is my order?", which may show "your parcel may arrive late", is the hybrid.

A second kind of mix splits the **inputs** instead of the answers: inputs that change slowly (a customer's habits over months, a seller's average delay) are computed at night and stored, and the online service reads them and adds the inputs of the moment (the basket now, the search a minute ago) before it predicts. Chip Huyen calls this "online prediction with batch features" (Read more). Our model needs no stored inputs, because all three are known at the purchase; a richer model would.

### 7. The rule for choosing

Ask these questions in order; the first one that forces an answer decides:

| Question | If yes | Our case |
|---|---|---|
| Is an input known only at the moment of the prediction (a basket being filled, a search being typed, the page being viewed now)? | **online** (batch cannot know it) | the checkout: yes |
| Can you list everything that will need an answer ahead of time, and is the list a reasonable size? | **batch** is possible | open orders (about 2,000 a night): yes |
| Is an answer from last night fresh enough for the use? (Does a few hours of age change the decision?) | **batch** | Leo's calls: yes (17.9 against 18.4 days of warning) |
| Must the answer arrive within milliseconds of a request? | online, or a **precomputed lookup** (0.29 ms) | the order page: lookup |
| Is the volume large and the deadline loose? | **batch** (2,000 times less CPU per prediction here) | not at Orbit's size |
| What hurts more: a stale answer, or no answer at that moment? | stale hurts more: online; no answer hurts more: batch, or the hybrid | |

Short form: **batch when the questions are known in advance and a few hours of age do not change the answer; online when the question exists only at the moment it is asked, or when its inputs change by the minute; the hybrid when you want the cheap, fast, robust lookup most of the time and the service for what the night could not know.** Online pays for freshness with a server that must be up all day, a latency budget and a timeout; batch pays for its low cost and calm failures with staleness and with answers only for what it listed.

### Key terms

| Term | Meaning |
|---|---|
| **Online inference** | Computing a prediction when a program asks for it, for the thing it asks about, and answering at once (real-time or dynamic inference) |
| **Batch inference** | Computing predictions ahead of time for a whole set of things at once, usually on a schedule, and storing them (offline or static inference) |
| **Precomputed prediction** | A prediction made before anyone asks, stored in a table, and looked up when someone does |
| **Freshness** | The age of a prediction at the moment it is used: the time since it was computed |
| **Throughput** | How many predictions are made per second, all together |
| **Wall time** | How long we wait for something, by the clock on the wall |
| **CPU time** | How long the processor worked for a program (user time plus system time), whatever the wall time |
| **CPU time per 1,000 predictions** | CPU seconds ÷ number of predictions × 1,000 × 1,000 ms: a way to compare the cost of ways that judge different numbers of orders |
| **Fixed cost per request** | The work every request pays whatever it holds (HTTP, checks, setting up the code); a batch pays it once for all rows |
| **Hybrid serving** | Reading a fresh precomputed prediction when there is one, and asking the online service when there is not |
| **Fallback** | What a program does when its first way fails (here: the service when the table has no fresh row; no warning when the service does not answer) |
| **Timeout** | The longest a caller agrees to wait for an answer before giving up |
| **Fingerprint (of a table)** | A short code computed from every row, which changes if any row changes; used to prove that two states are equal |
| **OpenBLAS** | The library that does NumPy's and SciPy's matrix math; by default it starts one thread per processor core; `OPENBLAS_NUM_THREADS=1` limits it to one |

### Common mistakes

- Asking the online service in a loop for a list that could be made in one call. Here: 20 s and 6,456 ms of CPU per 1,000 orders, against 0.009 s and 3.3 ms in one call.
- Choosing batch for a question that exists only at the moment it is asked. A nightly job cannot judge a basket that is being filled now.
- Computing the inputs of the batch with its own copy of the feature code. Use the training code, and change only which rows are read (here: one WHERE part).
- Appending each night's answers without a key. A second run doubles them; replace the night's rows in one transaction.
- Storing predictions without the day, the time of scoring and the model version. The reader cannot tell how old an answer is or which model made it.
- Calling a service without a timeout. httpx's default made the caller wait 5 s for a service that hung; a checkout cannot.
- Assuming a nightly table that was not updated is an error the shop will see. It is not: the answers silently get older. Watch the age of the newest row.
- Comparing only wall times. Report CPU time per 1,000 predictions and memory too, and say how many predictions, in what batch size.
- Letting a small job start 64 math threads on a shared server. 17.9 s of CPU for a 3-second run; `OPENBLAS_NUM_THREADS=1` made it 2.4 s.
- Expecting batch and online to give bit-for-bit equal numbers. Here they differed by 2e-16 because two reads of the same database average in another order. Compare with a tolerance far smaller than any real difference.

### Read more

- Google, Machine Learning Crash Course, [*Production ML systems: Static versus dynamic inference*](https://developers.google.com/machine-learning/crash-course/production-ml-systems/static-vs-dynamic-inference): the two ways, with their costs and limits, in a few pages.
- Chip Huyen, [*Real-time machine learning: challenges and solutions*](https://huyenchip.com/2022/01/02/real-time-machine-learning-challenges-and-solutions.html) (2022): the stages from batch prediction to online prediction with online features, from the author of *Designing Machine Learning Systems* (O'Reilly, 2022).
- psycopg documentation, [*Transactions management*](https://www.psycopg.org/psycopg3/docs/basic/transactions.html): `conn.transaction()`, autocommit, and when a block is a real transaction or only a savepoint.
- HTTPX documentation, [*Timeouts*](https://www.python-httpx.org/advanced/timeouts/): the default of 5 seconds and how to set your own.
- [threadpoolctl](https://github.com/joblib/threadpoolctl): see and limit the threads of OpenBLAS and OpenMP from inside a Python program.

## Practice

Everything runs in the **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. The scripts read the shop's database (PostgreSQL, in the container `orbit-postgres`), and three of them **write one new table** into it, `ml.late_delivery_predictions`, in a new schema (a named folder of tables) `ml`; nothing else in the shop is touched, and step 6 removes it. Two scripts start their own copy of the prediction service on port 8122 and stop it at the end, so a service you run on port 8120 is not disturbed. No graphics card. Your times will differ from ours a little: the server is shared.

**The model.** Every script loads the champion with `load_in_use()` of 'Which model is the real one? A registry': from the registry if the tracking server runs (start it in another terminal as on that page, `uvx ... mlflow server ... --port 5050`, and `export MLFLOW_TRACKING_URI=http://127.0.0.1:5050` in this one), otherwise from the local copy the registry left in `models/delivery/registry/`.

### 1. Run the nightly job for one night (2 min)

The batch way, [`src/orbit/models/delivery/batch.py`](../../src/orbit/models/delivery/batch.py) (read its first lines: what it does, step by step, and the words it uses). `--day` is the logical date (the day of data the run is for): the job judges the orders open at midnight after it; `--show 5` prints the five likeliest to be late:

```bash
uv run python -m orbit.models.delivery.batch --day 2018-06-01 --show 5
```

```text
day 2018-06-01 (orders open at 2018-06-02 00:00 shop time): 2,604 orders, 2,973 items
model late-delivery version 1 (run 0a7fbad3), from the registry
seconds: model 1.190, query 0.243, score 0.059, write 0.129
ml.late_delivery_predictions: day 2018-06-01 replaced (0 deleted, 2,604 inserted)
the 5 likeliest to be late:
  d064d4d070d914984df25775004fce96  0.335  distance 2,956 km, promised 29 days
  560d3fab356e794f6cae1c03cff6466e  0.332  distance 2,828 km, promised 24 days
  ...
```

Run the same command again: the last line now says `2,604 deleted, 2,604 inserted` (the night was replaced, not added). Then look at the table the way the shop would, with psql (PostgreSQL's terminal client, run inside the container):

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit -c "
  SELECT day, count(*), round(avg(late_probability)::numeric, 3) AS mean, max(model_version) AS version
  FROM ml.late_delivery_predictions GROUP BY day"
```

One row: day 2018-06-01, 2,604 orders, version 1. Leo's list for the morning would be `... WHERE day = '2018-06-01' ORDER BY late_probability DESC LIMIT 130` (his limit as a count: one order in twenty of 2,604 is 130).

### 2. The same predictions two ways (2 min)

[`labs/122-online-or-batch/two_ways.py`](../../labs/122-online-or-batch/two_ways.py) scores the same 2,604 orders three ways: in batch in one call; through the service, one order per request; and through the service's `/predict/batch`, 1,000 per request. It measures the wall time (how long we wait), the throughput (predictions per second), the CPU time per 1,000 predictions (how long the processor worked; for the service, read from Linux's `/proc` folder, where Linux keeps live facts about every running program) and the service's memory, and compares the probabilities. `--repeats 1` makes it take about 30 s instead of 70:

```bash
uv run python labs/122-online-or-batch/two_ways.py --repeats 1
```

```text
orders open at the end of 2018-06-01: 2,604 (2,973 items)
medians of 3 runs:
  batch, one call               0.009 s    300,220 per s  CPU     3.3 ms per 1,000
      runs (s): 0.041, 0.009, 0.008
  online, one per request      20.325 s        128 per s  CPU  6455.5 ms per 1,000, client CPU  1572.5 ms
      runs (s): 20.246, 20.430, 20.325
  online, 1,000 per request     0.398 s      6,545 per s  CPU   134.4 ms per 1,000, client CPU    16.7 ms
      runs (s): 0.405, 0.285, 0.398
  the service's memory: 305 MB when ready, 311 MB after, peak 311 MB
  online, one per request vs batch: 2,604 of 2,604 orders compared, largest difference 2.2e-16
  online, 1,000 per request vs batch: 2,604 of 2,604 orders compared, largest difference 2.2e-16
```

(Ours, with the default three repeats.) With one repeat, your batch line shows the slow first call (about 0.04 s: theory part 3). Compare the CPU per 1,000 of the first two lines, and look at the last two: the same numbers, to the sixteenth digit.

### 3. What a night costs (2 min)

[`labs/122-online-or-batch/nightly_cost.py`](../../labs/122-online-or-batch/nightly_cost.py) starts the job in a fresh Python program, as cron would, for three sizes (the night, every delivered order, ten times the shop), and times every step with two clocks. The size "night" writes the table as step 1 did:

```bash
uv run python labs/122-online-or-batch/nightly_cost.py --repeats 1
uv run python labs/122-online-or-batch/nightly_cost.py --repeats 1 --one-thread
```

```text
night: 2,604 orders (2,973 items), medians of 3 runs
  whole run 3.08 s (CPU 17.90 s), memory peak 302 MB
  steps (s): imports 1.267, load model 0.993, query 0.184, features 0.008, model 0.029, write 0.065
  CPU (s):   imports 16.681, load model 0.976, query 0.015, features 0.008, model 0.029, write 0.024
  scoring (features + model): 70,358 per s, CPU 14.2 ms per 1,000
all: 96,470 orders (110,189 items), medians of 3 runs
  ...
```

Find where the 3 seconds go (imports and loading the model), and the CPU time of the imports with and without `--one-thread` (16.7 s against 1.1 s: theory part 3).

### 4. How fresh, and for whom (1 min)

[`labs/122-online-or-batch/freshness.py`](../../labs/122-online-or-batch/freshness.py) only reads: it replays the shop's real timestamps for June and July 2018 (the nightly lists, the new orders of each day, the hours from purchase to the first nightly prediction, the warning time for the late orders, and the pairs of zip code areas for the checkout question):

```bash
uv run python labs/122-online-or-batch/freshness.py
```

The output is in theory part 4. Read the line about the late orders (Leo's question) and the last two lines (Priya's).

### 5. Break things, then try the hybrid (2 min)

[`labs/122-online-or-batch/failures.py`](../../labs/122-online-or-batch/failures.py) asks a port where nothing listens, waits for a stand-in service that never answers, crashes the nightly write on purpose after 1,000 rows (and compares the table's fingerprint, a short code computed from every row, before and after), and then reads every order of the morning the hybrid way (the table if last night's run wrote it, otherwise the service with a timeout of 0.3 s, otherwise no warning), on three mornings:

```bash
uv run python labs/122-online-or-batch/failures.py      # about 40 s
```

```text
1. online, no service on the port: ConnectError after a median of 6.38 ms (20 tries)
2. online, the service hangs: ReadTimeout after a median of 311 ms with a timeout of 0.3 s (5 tries); with httpx's default timeout: ReadTimeout after 5,022 ms
3. batch, a crash in the middle of the write: stopped on purpose after 1,000 rows
   before the crash: 2,604 rows, fingerprint cb3c454f7565
   after the crash:  2,604 rows, fingerprint cb3c454f7565
   run again: 2,604 deleted, 2,604 inserted, 2,604 rows, fingerprint cb3c454f7565
4. the hybrid: 2,604 orders open at midnight and 142 placed during 2018-06-02
  a. a normal morning (2018-06-02):
    table: 2,604 (median 0.30 ms); service: 142 (median 8.82 ms)
  b. the night's run did not happen (2018-06-03):
    service: 2,746 (median 8.86 ms)
  c. the service is down:
    table: 2,604 (median 0.27 ms); none: 142 (median 1.26 ms)
```

(One of our three runs; your fingerprint will be another code: theory part 5 says why.) Open the script at `def hybrid`: the whole rule of theory part 6 is eight lines of code.

### 6. Run the tests, and clean up (1 min)

```bash
uv run pytest -q tests/test_delivery_batch.py
```

We got `11 passed` in about 3 s. Eight tests need no database (a small model trained on made-up orders): the batch query is the training query with another WHERE part, the batch gives the same probabilities as the service's `score()` for the same orders (together and one by one), unknown values stay missing, the rows carry the stamp. Three use the shop's database and are skipped without it: the night of 1 June has 2,604 open orders; writing a day twice gives the same rows and a crash changes nothing; the newest prediction of an order is found. The one that writes does it inside a transaction that is rolled back at the end, so it leaves nothing.

Now remove what steps 1, 3 and 5 wrote (the schema `ml` and its table; nothing else):

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit -c "DROP SCHEMA ml CASCADE"
```

### What you built

- [`src/orbit/models/delivery/batch.py`](../../src/orbit/models/delivery/batch.py): the nightly batch of the late-delivery model: `open_items_sql()` (the training query with the WHERE part for "open at midnight"), `load_open_items()`, `score()` (the training code's `features_from_items()` and one call of the pipeline), `write_predictions()` (replace the day in one transaction, COPY), `latest_prediction()` (the shop's lookup), `run()` and the command `python -m orbit.models.delivery.batch --day ... [--dry-run] [--show N]`.
- 11 tests in [`tests/test_delivery_batch.py`](../../tests/test_delivery_batch.py).
- The lab [`labs/122-online-or-batch/`](../../labs/122-online-or-batch/): `two_ways.py`, `nightly_cost.py`, `freshness.py`, `failures.py` (with the hybrid), `common.py` (shared helpers) and `results.md`.
- An answer for Leo: his list comes from a nightly job (3 s a night, 2,000 times less processor time per prediction than asking the service, fresh enough: 17.9 days of warning instead of 18.4), and if the night fails his morning still works through the service; Priya's checkout stays online, because its order does not exist until the shopper creates it.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

A few words used below: **online inference** is a prediction made when a program asks; **batch inference** is predictions made ahead of time for many things at once and stored; **CPU time** is how long the processor worked; **freshness** is how old a prediction is when it is used; the **hybrid** reads a stored prediction first and asks the service when there is none; **Pydantic** is the library that checks the form of every request; a **transaction** is a group of database changes made all together or not at all; **COPY** is PostgreSQL's fast way to load many rows at once.

**1.** For the same 2,604 open orders, the service used 6,456 ms of CPU time per 1,000 predictions when asked one order per request, and the batch 3.3 ms in one call. Where does a gap of about 2,000 times come from?

- A. The batch uses a smaller model
- B. A fixed cost per request: every request pays HTTP, FastAPI, the Pydantic check and the setting-up of the pandas code for its one order; one call for 2,604 orders pays that once, and the real arithmetic per order is tiny
- C. The batch runs on the graphics card
- D. The service computes the inputs with another formula

**Your answer:**

**2.** The whole nightly run, in a fresh Python program as cron starts it, took 3.08 s for 2,604 orders. Where did most of the time go?

- A. Into the model's `predict_proba`, about 3 s
- B. Into writing the table, about 2 s
- C. Into the query, about 2.5 s
- D. Into importing the libraries (1.27 s), loading the champion from the registry (0.99 s) and starting Python itself (about 0.5 s); the features and the model together took 0.04 s

**Your answer:**

**3.** The nightly run used 17.90 s of CPU time in 3.08 s of wall time, 16.68 s of it during the imports. What was it, and what fixed it?

- A. OpenBLAS (NumPy's matrix library) starts one thread per processor core when it is imported, 64 here, and they keep the processor busy for a moment; with `OPENBLAS_NUM_THREADS=1` and `OMP_NUM_THREADS=1` the run used 2.44 s of CPU in the same wall time
- B. The database query ran on 64 cores
- C. Python's garbage collector ran 64 times
- D. The model was trained again at every run

**Your answer:**

**4.** The service and the batch gave the same 2,604 orders probabilities that differed by at most 2.2e-16. Why not exactly 0, and what does the size say?

- A. The service rounds every probability to four digits
- B. The batch uses a newer model version
- C. Both use the same training code, but each read the zip positions with its own query, and PostgreSQL's parallel sums can change the last digit of an average; a difference in the sixteenth digit points to that, while another formula would differ in the second digit
- D. Floating-point numbers are random

**Your answer:**

**5.** Why can the nightly batch not give Priya's checkout its warning?

- A. The batch is too slow for 2,604 orders
- B. The table cannot be read during the day
- C. The batch's probabilities are less exact
- D. The order does not exist at night: the basket, the sellers and the promised date are chosen during the checkout; only 7.5% of new orders even had pairs of zip code areas seen before, and listing every possible order (33 million pairs of areas, times every weight and promise) is not possible

**Your answer:**

**6.** For Leo's morning list, how much does the batch cost in freshness, measured on June and July 2018?

- A. The list is a week old
- B. A nightly prediction comes a median of 10.4 hours after the purchase, when 1.9% of the promised time is gone; the late orders got a median of 17.9 days of warning instead of 18.4 online; so the batch is fresh enough for calls
- C. A third of the orders were delivered before their first nightly prediction
- D. The batch is fresher than the service

**Your answer:**

**7.** The service hangs: it accepts the connection and never answers. What did the caller wait, and what is the lesson?

- A. Nothing: httpx notices a hung server at once
- B. 6 ms, as for a port where nothing listens
- C. Until its timeout: 308 ms with a timeout of 0.3 s, and 5,022 ms with httpx's default; the caller of an online service must choose how long to wait and what to do without an answer (here: show no warning)
- D. Forever, because HTTP has no timeouts

**Your answer:**

**8.** `failures.py` stopped the nightly write on purpose after 1,000 of 2,604 rows. What did the table hold afterwards, and why?

- A. The same 2,604 rows with the same fingerprint, because the delete of the day and the COPY of the new rows were one transaction, which PostgreSQL rolled back; running the night again gave the same rows
- B. 1,000 rows: the half that was written
- C. No rows of that day: the delete had already happened
- D. 3,604 rows: the old ones and the 1,000 new ones

**Your answer:**

**9.** On a normal morning, the hybrid answered 2,604 orders from the table (median 0.29 ms) and 142 from the service (median 8.4 ms). What happened on the morning after a night whose run did not happen?

- A. Every order (2,746) went to the service, because last night's rows were missing, and the service answered each in about 9 ms: the morning still worked
- B. Every order got no answer
- C. The hybrid used the two-day-old rows without a word
- D. The hybrid ran the nightly job itself

**Your answer:**

**10.** Ravi, head of ads, wants a model that predicts whether a shopper will click an ad, using the page the shopper is looking at right now and what he searched a minute ago. By this page's rule, which way?

- A. Batch every night for every shopper, because batch is cheaper
- B. Batch every hour, because hourly answers are fresh enough
- C. Online, because the inputs (the page now, the search a minute ago) are known only at the moment of the prediction; parts that do not change by the minute (a shopper's long-term interests) can still be precomputed at night and read by the online service
- D. Neither: such a model cannot be served

**Your answer:**

## Interview questions

Answer each one out loud, as in an interview, then compare with the model answers in [Answers: interview questions](#answers-interview-questions). **Online inference** means computing a prediction when a program asks; **batch inference** means computing many predictions ahead of time and storing them; **freshness** is how old a prediction is when it is used.

### Serving choices

**1. When do you serve predictions online, and when in batch?**
Hint: is the input known before the moment of use; can you list what needs an answer; how fresh must it be; latency; volume; what hurts more, stale or missing; the hybrid; our numbers and our two users.

**2. How would you compare the cost of serving a model online and in batch?**
Hint: wall time, throughput, CPU time per 1,000 predictions, memory and how long it is held; the fixed cost per request; the whole run, not only the scoring; a trap in the CPU time.

**3. How do you build a nightly batch scoring job that is safe to run again?**
Hint: a logical date; the same feature code as training; one transaction that replaces the day; the stamp and the time of scoring in every row; what a crash leaves; scheduling and alerts.

**4. Your prediction service goes down. What should the product do?**
Hint: the caller's timeout and default; a refused connection against a hung one; precomputed answers as the fallback; what still works, and for which orders; the opposite failure (the night did not run).

**5. What is freshness, and how do you measure it?**
Hint: the age at use; which inputs change between the computation and the use; what the night cannot know; numbers from real timestamps.

**6. Batch and online give slightly different probabilities for the same order. Is that a bug?**
Hint: how big is the difference; same code or not; what a tolerance should be; when it would be a real skew.

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The plan gives this iteration one:

| Question | In English | Where the answer is |
|---|---|---|
| ML 403 | When do you serve predictions online, and when in batch? | Theory parts 1 and 3 to 7 (the two ways, cost, freshness, failures, the hybrid, the rule), interview question 1 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 122 | [Online or batch?](phase-11-ship-the-first-model/122-online-or-batch.md) | Lab | 7/10 | 9/10 | 2027-05-12 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from the practice (put the next free number in the first column):

```
| N | 122 · Online or batch? | The late-delivery model (champion v1) for the 2,604 orders open at midnight after 2018-06-01: online (the service, one order per request, and /predict/batch with 1,000) against a nightly batch (training query with another WHERE, features_from_items, one predict_proba, table replaced in one transaction); medians of 3 runs, shared server | batch 0.009 s, 3.3 ms CPU per 1,000; online one per request 20.3 s, 128 per s, 6,456 ms CPU per 1,000; /predict/batch 0.40 s, 134 ms per 1,000; same probabilities (largest difference 2.2e-16); whole nightly run 3.08 s, memory 302 MB (service 305 MB all day) | nightly CPU 17.90 s → 2.44 s with OPENBLAS_NUM_THREADS=1; freshness: first nightly prediction median 10.4 h after purchase, late orders warned 17.9 against 18.4 days; hung service: 5,022 ms with httpx's default timeout, 308 ms with 0.3 s; crash mid-write: table unchanged; hybrid lookup 0.29 ms against service 8.4 ms | `uv run python labs/122-online-or-batch/two_ways.py`; `nightly_cost.py`, `freshness.py`, `failures.py`; `python -m orbit.models.delivery.batch --day 2018-06-01` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 122: online or batch, the nightly batch of the late-delivery model"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'A prediction service', theory part 6: `httpx.post(...)` without a client object builds a new client and opens a new connection every time; that gave a p50 of 13.18 ms instead of 8.10 ms with one kept `httpx.Client`. This page's scripts keep one client too, and the hybrid's "no answer" took about 1.3 ms with a kept client against 6.4 ms with `httpx.post`.
*Why not the others:* A: opening a connection costs a little, even on one computer, and a new httpx client costs more. C: 422 is the answer to an invalid order, not to a new connection. D: the p50 grew, it did not halve.

**2. D.** Taught in 'A prediction service', theory part 7: with a rest of 20 ms or more before each request, the p50 was 18.11 ms and the p99 22.11 ms, and every step inside the service was about 2.5 times slower; the likely cause, not proven, is the processor lowering its clock and sleeping while idle. The checkout calls every few minutes, so it should expect about 18 ms. This page's hybrid timings (8.4 ms for the service) came with requests one after another, without rests.
*Why not the others:* A: the code is the same, but the processor was not as fast after a rest. B: 2 ms was the empty trip of `/health`, not a prediction. C: a rest does not make a request invalid.

**3. C.** Taught in 'A prediction service', theory part 6: Server-Timing split each request into our code, FastAPI's own work and "outside"; `/health` does nothing, so its 2.24 ms was almost all outside (2.01 ms): the trip through HTTP on the same computer, and about 1 ms of it the client library (with Python's own `http.client` the empty trip took 0.99 ms). This is part of the fixed cost per request that this page's batch pays only once.
*Why not the others:* A: FastAPI's own part was 0.22 ms. B: `/health` touches no model. D: both times came from the same clock on the same computer.

**4. B.** Taught in 'Which model is the real one? A registry', theory part 4: the distances come from averages of map points that PostgreSQL computes with parallel workers; which rows each worker gets changes from run to run, and decimals added in another order can end in another last digit. So the model files differ in the last digits of their numbers, while the AUC and the 76 do not move. This page met the same thing: the batch and the service differed by 2.2e-16, and the table's fingerprint changed between runs of the script.
*Why not the others:* A: the model has no random step (no seed is needed, that page said). C: joblib stores the model, not a date. D: the data were the same rows; only the order of the sums changed.

**5. A.** Taught in 'Tests for machine learning code', theory part 8: a database test that cannot reach the database is skipped, and a skip counts as "not failed"; `ORBIT_REQUIRE_DB=1` turns the skip into an error, so the check cannot pass without running the data and behavior tests. This page's three database tests use the same fixture style, and are skipped without the database unless the variable is set.
*Why not the others:* B: it does not choose a database (`POSTGRES_DB` does). C: it changes nothing about connections. D: the tests never write into the shop's tables (this page's one writing test rolls back).

**6. B.** Taught in 'Track every experiment', theory part 5: the spring winner caught 68 against 76 on the summer exam, and its list cost R$ 230 more than calling nobody; the product kept the course model, and the record holds the claim, the choice and the result. The champion that this page's nightly job and service both load is that course model, version 1.
*Why not the others:* A: it caught fewer, not more. C: a model with two inputs is scored like any other (the registry's challenger is that model). D: the exam was run once, on purpose.

**7. D.** Taught in 'Run it every night: cron', theory parts 2 and 4: the five fields are minute, hour, day of month, month, day of week, so `0 5,7,9 * * *` is minute 0 of hours 5, 7 and 9, every day, on the server's UTC clock (02:00, 04:00 and 06:00 in São Paulo); the later runs find `_SUCCESS` and stop at once unless the first one failed. This page's crontab line for the nightly batch uses the same hour, `0 5 * * *`.
*Why not the others:* A: every 5 minutes would be `*/5` in the first field. B: the third field is the day of the month, and it is `*`. C: the times are on the server's clock, and a good night does the work once.

**8. A.** Taught in 'Idempotency: safe to run twice', theory part 5: with a corrected drop that lost an item, the upsert updated 1 row and kept the removed one (347 rows), while "replace the day" left 346; an upsert never deletes. This page's nightly job replaces its day the same way, inside one transaction: an order delivered since yesterday disappears from tonight's list instead of staying in it.
*Why not the others:* B: the upsert keeps the removed item. C: "replace the day" removes it. D: both ways can load a day again; that is what idempotent means.

**9. C.** Taught in 'The threshold is a business decision', theory part 9: the line 0.1270 gave 1,028 calls in the spring and 2,449 in the summer, because the summer's probabilities ran higher; so the team takes the riskiest orders until the calls run out (top k), and the threshold is only a floor. A nightly list applies it night by night: the riskiest of last night's open orders, as many as the team can call.
*Why not the others:* A: a database stores numbers well. B: speed was not the reason. D: 0.5 called almost nobody on the exam.

**10. A.** Taught in 'Broadcasting: math without loops', theory part 3: vectorization means one operation over a whole array in compiled code (that page cites `matrix @ query` 5,540 times faster than a Python loop in 'Search by meaning in NumPy'). This page's batch is the same idea one level up: one call for 2,604 orders instead of 2,604 requests, about 2,000 times less processor time per prediction.
*Why not the others:* B: NumPy runs on the processor. C: it computes every number. D: it keeps the numbers' type.

### Answers: quiz after

**1. B.** Theory part 3: every request pays the same fixed steps (HTTP, FastAPI, Pydantic, and the pandas machinery of the training code set up for one row), and 'A prediction service' measured them at about 6 ms per order. One call for all 2,604 orders pays the fixed part once; the arithmetic per order is a few microseconds (3.3 ms per 1,000 orders). Like driving to the shop once with a list instead of once per item.
*Why not the others:* A: it is the same champion, version 1, in both. C: no graphics card was used. D: both use `features_from_items()`, and the probabilities matched to 2.2e-16.

**2. D.** Theory part 3, `nightly_cost.py`: imports 1.27 s, load the champion 0.99 s, query 0.18 s, features 0.008 s, model 0.029 s, write 0.065 s, and the rest of the 3.08 s (about 0.5 s) Python starting. A nightly job starts a fresh Python every night, so the start is part of its cost; the scoring is the smallest part.
*Why not the others:* A: the model step took 0.029 s. B: the write took 0.065 s. C: the query took 0.18 s.

**3. A.** Theory part 3: `import numpy` alone used 6.82 s of CPU in 0.13 s of wall time; the run's imports 16.68 s. With one thread for OpenBLAS and OpenMP, the run used 2.44 s of CPU and took the same wall time (3.11 s), and even ten times the shop scored as fast. On a shared server, or with a bill by processor time, a small job should set the two variables.
*Why not the others:* B: the query's CPU in our process was 0.015 s (the database works in its own process). C: the garbage collector was not involved. D: the job loads a trained model; it never trains.

**4. C.** Theory part 2: the code is the same (the training query and `features_from_items()` for the batch; `item_rows()` and `features_from_items()` for the service), but each read the zip positions separately, and the parallel averages of PostgreSQL can end in another last digit ('Which model is the real one? A registry'). The size of a difference tells its cause; 'One feature, two codes: training-serving skew' looks at real differences.
*Why not the others:* A: the service sends the full number. B: both load the champion, version 1. D: the arithmetic is exact and repeatable; only the order of the database's sums changed.

**5. D.** Theory part 4: the checkout's order is created during the checkout; a nightly job judges what existed at midnight. `freshness.py`: 928 of 12,378 new orders (7.5%) had pairs of areas already seen, and the shop has 14,964 × 2,224 = 33,279,936 pairs before weights and promises. Batch needs a list of questions known in advance.
*Why not the others:* A: the batch judged 2,604 orders in 0.009 s. B: the table can be read at any time (0.29 ms per lookup). C: the probabilities are the same as the service's.

**6. B.** Theory part 4: hours from purchase to the first nightly prediction: median 10.4, p90 16.8; 1.9% of the promised time gone; no order delivered before its first nightly prediction; for the 359 late orders, 17.9 days of warning against 18.4 online. Leo's calls do not need minute-fresh answers.
*Why not the others:* A: the job runs every night; the longest wait was 26 hours. C: none was. D: the service answers at the purchase; the batch comes later.

**7. C.** Theory part 5: a hung service accepts the connection, so the caller cannot tell it from a slow one and waits for its timeout (308 ms with 0.3 s, 5,022 ms with httpx's default of 5 s). A port where nothing listens is refused at once (about 6 ms). The checkout must set a timeout far below a shopper's patience and a default (no warning).
*Why not the others:* A: a hung server looks like a slow one. B: that was the refused connection, a different failure. D: httpx has a default timeout of 5 s.

**8. A.** Theory part 5: `write_predictions()` deletes the day's rows and loads the new ones with COPY inside `conn.transaction()`; the crash raised an error inside that block, so PostgreSQL rolled the whole block back. The fingerprint (row count and MD5 of every (order, probability) pair) was the same before the crash, after it, and after a full re-run.
*Why not the others:* B, C: a transaction never leaves half of its changes. D: the delete and the insert are in the same transaction, and the key (day, order_id) forbids duplicates.

**9. A.** Theory part 6: the hybrid uses a stored row only if last night's run wrote it; on the next day the rows were two days old, so every order went to the service, at a median of about 9 ms each. Each way covered the other: when the service was down instead, the table answered the 2,604 known orders and only the 142 new ones got no warning, after about 1.3 ms.
*Why not the others:* B: the service was up and answered all of them. C: the freshness limit refused the old rows. D: the reader never runs the job; scheduling is cron's (and the people on call's) business.

**10. C.** Theory parts 6 and 7: the first question of the rule is whether an input is known only at the moment of the prediction; the page being viewed and a search a minute ago are, so the answer must be online. The slow-changing inputs can be computed at night and read by the online service ("online prediction with batch features").
*Why not the others:* A, B: a nightly or hourly job cannot know the page the shopper opens now. D: an online service with fresh inputs can serve it.

### Answers: interview questions

#### 1. When do you serve predictions online, and when in batch?

- **Online** (computed when asked): when an input exists only at the moment of the prediction (a basket being filled, a search, the page being viewed), when inputs change by the minute, or when the set of possible questions is too large to list. Our checkout: the order does not exist until the shopper creates it; only 7.5% of new orders even had pairs of zip areas seen before, out of 33 million possible pairs.
- **Batch** (computed ahead of time, stored, looked up): when you can list what needs an answer (open orders, customers, products) and an answer from last night is fresh enough. Leo's morning list: 2,604 orders, 3 s a night, about 2,000 times less processor time per prediction than asking the service one by one (3.3 against 6,456 ms per 1,000), and the late orders still got 17.9 days of warning instead of 18.4.
- **The hybrid**, which most real systems use: read a fresh stored answer (0.29 ms), ask the service when there is none (8.4 ms, for the 142 orders placed since the night), and a default when neither works. Or split the inputs: slow ones computed at night, fast ones at the request.
- **What else decides:** the latency budget (a lookup beats any model), the volume and deadline (batch is far cheaper at scale), and the failure you can live with: online fails in front of a user, live; batch fails quietly, with older answers and hours to fix it.

#### 2. How would you compare the cost of serving a model online and in batch?

- **Measure the same predictions both ways**, and check that they are the same numbers (ours: 2,604 orders, largest difference 2.2e-16).
- **Four numbers:** wall time, throughput, **CPU time per 1,000 predictions** (the bill), and memory with how long it is held. Ours: online one per request 20.3 s, 128 per s, 6,456 ms per 1,000; `/predict/batch` 134 ms; batch 0.009 s, 3.3 ms; the service holds 305 MB all day, the nightly job 302 MB for 3 s.
- **Explain the gap:** a fixed cost per request (HTTP, validation, setting up the feature code), paid once per call; vectorized code pays per row only.
- **Count the whole run**, not only the scoring: our night was 3.08 s, of which starting Python, the imports and loading the model were about 2.8 s, scoring 0.04 s.
- **Watch the CPU traps:** OpenBLAS started 64 threads at import and made a 3 s job use 17.9 s of CPU; `OPENBLAS_NUM_THREADS=1` made it 2.4 s.
- **Then scale it:** at Orbit's size both are cheap (about 200 checkout requests a day); at 100 million predictions a night, our rates say about 7.5 days of CPU online against about 200 s in batch.

#### 3. How do you build a nightly batch scoring job that is safe to run again?

- **A logical date** as its argument (the day of data, not the clock), defaulting to yesterday on the business's clock.
- **The same feature code as training**: ours reads the training query with only its WHERE part changed, and calls the training function; no second code for any input.
- **The model by its alias** from the registry, with its stamp written into every row, with the day and the time of scoring.
- **Replace the day in one transaction** (delete the day's rows, COPY the new ones, key (day, order_id)): a second run gives the same rows; a crash leaves the table as it was (we stopped it after 1,000 of 2,604 rows: same fingerprint).
- **Schedule and watch it:** cron or a scheduler, a run lock, an alert on failure, and an alert on the **age of the newest row**, because a night that does not run breaks nothing visible.
- **Readers** check freshness and version, and fall back to the service when the row is too old.

#### 4. Your prediction service goes down. What should the product do?

- **Every caller has a timeout and a default.** A port with nothing listening is refused in milliseconds; a hung service makes the caller wait until its timeout (5,022 ms with httpx's default, 308 ms with 0.3 s). The checkout then shows no warning and the purchase goes on: a missing warning is better than a lost sale.
- **Precomputed answers as the fallback:** with last night's table, the order page still answered every order that existed at midnight (2,604 of them, 0.29 ms each); only the orders placed since then had no prediction.
- **The opposite failure** is covered the same way: when the night's run did not happen, the service answered every order (about 9 ms each).
- **Then fix it:** health checks, more than one process or machine, alerts; and measure how many answers fell back, so a silent outage shows up.

#### 5. What is freshness, and how do you measure it?

- **Freshness is the age of a prediction when it is used**: about 8 ms online; for a nightly batch at 02:00, 7 hours at 09:00 and 15 hours at 17:00.
- **Measure it on real timestamps:** ours replayed June and July 2018: the first nightly prediction came a median of 10.4 hours after the purchase (p90 16.8), with 1.9% of the promised time gone; a median of 198 new orders a day are in no list until the next night.
- **Ask what changes between the computation and the use:** for our model, nothing (all inputs are fixed at the purchase), so an old answer is still right; for a model with live inputs (the seller's backlog now, a parcel scan, the weather), it goes stale. The model version can change too: store the stamp.
- **Judge it against the decision:** Leo's late orders got 17.9 days of warning instead of 18.4: fresh enough.

#### 6. Batch and online give slightly different probabilities for the same order. Is that a bug?

- **Look at the size first.** Ours differed by at most 2.2e-16 over 2,604 orders: the last digit of a float, from two separate reads of averages that PostgreSQL sums in parallel, in a different order each time. Not a bug.
- **Check that the code is the same:** ours is (the training query and `features_from_items()` in both); a test compares them on made-up orders to within 1e-12.
- **Use a tolerance** far below any real difference and far above rounding noise, and compare inputs as well as outputs.
- **A real skew** looks different: another formula or unit moves the second or third digit and changes decisions; the later page 'One feature, two codes: training-serving skew' produces one and measures it.

<!-- nav:start -->
**Previous:** [121 · The Orbit console](121-the-orbit-console.md) · **Next:** [123 · One feature, two codes: training-serving skew](123-one-feature-two-codes-training-serving-skew.md) · [Phase 11: Ship the first model](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 41 iterations)
<!-- nav:end -->
