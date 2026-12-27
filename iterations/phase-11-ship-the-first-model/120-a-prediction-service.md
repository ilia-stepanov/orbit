# 120 · A prediction service

`Platform` · `Build` · [Phase 11: Ship the first model](README.md) · 30 minutes

**Goal:** turn the late-delivery model into a service, as 'Serve the model as an API' did for the language model: a program that loads the champion of the registry once, waits for requests from other programs, checks every order against a fixed form, computes its three inputs with the same code that built the training data, and answers with a probability and the stamp of the model version that made it. Then measure how long an answer takes (p50 8.10 ms, p99 9.65 ms, one request after another; about 18 ms when the service rests between requests), follow one request through every step with its own time, and find out what the slowest requests have in common.

**You will learn:** what an API, HTTP, an endpoint and a request and response schema are for a model service, and how FastAPI and Pydantic check every request (types, patterns, ranges, unknown fields, rules that need two fields) and say what is wrong with 422; the difference between an invalid order and an order with an unknown value; why the service must compute its inputs with the training code, and what that costs (the training code takes 3.5 ms for one order, twice as long as the model); loading once in the lifespan, and the stamp in every answer; latency, p50, p90 and p99 and why the slowest requests matter; the Server-Timing header and how to split a request's time into our code, FastAPI's own work and the way there and back; every step between a request arriving and the prediction going back, with its measured time; the cold start and the warm-up; why a service that rests between requests answers more slowly; why the slowest request of our measurement was the measuring script's own fault; and why, for this model, `async def` beat FastAPI's thread pool by three times when eight requests came at once.

**Words you need first:**

- **Terminal, uv:** the terminal is the text window where you type commands; **uv** is the tool that installs Python and the libraries the project needs, and `uv run ...` runs a command with them ('Setup and first LLM call'). All commands on this page run in the project folder, `~/orbit`.
- **The late-delivery model:** a scikit-learn **pipeline** with three steps (fill a missing value with the median of the training orders, put the three inputs on one scale, a logistic regression) that gives the probability that an order arrives late. Its three inputs: **distance_km** (from the farthest seller to the customer), **weight_kg** (the whole parcel) and **promised_days** (from the purchase to the promised day) ('The first model, end to end').
- **Registry, champion, stamp:** MLflow's model registry keeps numbered versions of the model; the label `@champion` marks the version in use; `load_in_use()` loads it (or, when the registry does not answer, the last champion this computer saw), and its `stamp()` names the model, the version and the run that trained it ('Which model is the real one? A registry').
- **Server, API, HTTP, endpoint, FastAPI, Pydantic, uvicorn, 422:** a **server** is a program that waits for requests from other programs; an **API** is the agreed way to ask it; **HTTP** is the language of these requests (a method such as GET or POST, a path, headers, a body); an **endpoint** is one address of a server; **FastAPI** is the Python library we write servers with, **Pydantic** the library that checks data against a description, **uvicorn** the program that runs the server on a port, and **422** the answer "the request is not valid" ('Serve the model as an API').
- **Percentile, p50, p90:** the value that 50 or 90 out of 100 requests stay under ('Serve the model as an API').
- **Thread, GIL, event loop:** a **thread** is a line of work inside a program; the **GIL** (global interpreter lock) lets only one thread of a Python program run Python code at a time; the **event loop** is the part of asyncio (Python's library for `async def` code) that switches between tasks in one thread ('A client that survives errors'). Theory part 8 says how FastAPI uses them.
- **LIMITS:** the physical limits of the model's inputs, measured on the real shop, in `checks.py` ('Tests for machine learning code').

> **From Priya, head of the shop:** Next month our checkout page will warn a shopper when the parcel will probably arrive late, and offer a faster seller, while the shopper is still paying. So the page must ask your model and get the answer back during the purchase. Our web team needs an address to call and the exact form of what to send, and I need to know how long the slowest answers take, not the usual ones: a shopper who waits is a shopper who leaves.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read how the service is built, and where the time of a request goes | 5 min |
| [Practice](#practice) | Start the service, ask it, send it wrong orders, measure it | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Two come from 'Which model is the real one? A registry', whose champion the service loads; one each from 'Tests for machine learning code' and 'Python that other people can read', the two pages before it; and six from further back: two from 'A client that survives errors', whose threads, GIL and event loop decide how the service runs its work, one each from 'The first model, end to end' (the pipeline the service runs) and 'Structured output' (Pydantic, which checks every request), and two from 'Is 70% really 70%? Calibration' and 'The threshold is a business decision', because the service answers with a probability and leaves the decision to the caller. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 120` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: the **registry** is MLflow's catalog of trained models; **`@champion`** is the label on the version in use; a **thread** is a line of work inside a program; the **GIL** lets only one thread run Python code at a time; the **pipeline** is the chain of steps that makes up the late-delivery model.

**1.** *(review: 'Which model is the real one? A registry')* The registry is down when the service starts, so `load_in_use()` loads the last champion that `models/delivery/registry/champion.json` names. What risk did that page name for this local copy?

- A. The local file may be a different model with the same SHA-256
- B. If someone moved `@champion` while the registry was down, the service does not know it yet; `confirmed_at` says how old its knowledge is
- C. The local copy is always one version behind the registry
- D. The local copy cannot be loaded without MLflow's client library

**Your answer:**

**2.** *(review: 'Which model is the real one? A registry')* The service loads `models:/late-delivery@champion` when it starts. Someone moves `@champion` from version 1 to version 2. What has to change in the service's code?

- A. Nothing: the alias now points at version 2, and the service gets it the next time it loads the model (at its next start)
- B. The version number written in the code, from 1 to 2
- C. The path of the model file inside the code
- D. The service must be rebuilt with the new model file inside it

**Your answer:**

**3.** *(review: 'A client that survives errors')* Inside async code (a function written with `async def`), that page gave one rule: never call something that blocks, such as `time.sleep()`. Why?

- A. `time.sleep()` is less exact than `asyncio.sleep()`
- B. `time.sleep()` raises an error inside async code
- C. It freezes the one thread that runs the event loop (the part of asyncio that switches between tasks), and every other task waits with it; `await asyncio.sleep()` pauses only this task
- D. It starts a new process for every call

**Your answer:**

**4.** *(review: 'A client that survives errors')* In the usual Python (CPython), the GIL (global interpreter lock) lets only one thread run Python code at any moment. Which kind of work do threads in one Python program still speed up?

- A. Calculation, as long as there are fewer threads than processor cores
- B. None: with the GIL, threads never help
- C. Only work on the graphics card
- D. Work that waits (for the network or the disk): a thread that waits lets go of the GIL, so another one can run meanwhile; calculation does not get faster

**Your answer:**

**5.** *(review: 'The first model, end to end')* The late-delivery model's pipeline starts with a fill step, `SimpleImputer(strategy="median")`. A brand-new order arrives whose distance is unknown. What does the pipeline put in its place?

- A. The median distance of the training orders, 443.97 km, learned by `fit`; 0 would claim that the seller lives next door, a false fact
- B. 0 km, because an unknown distance is no distance
- C. The median of the orders being scored at that moment
- D. Nothing: the pipeline refuses an order with a hole

**Your answer:**

**6.** *(review: 'Structured output')* Why did that page check data that comes from outside the program with a Pydantic class, and not with Python's own **dataclass** (a class that only holds named fields)?

- A. A dataclass cannot hold text
- B. Pydantic classes take less memory
- C. A dataclass takes type hints but does not check them while the program runs (`Ticket(urgency="urgent")` is accepted without a word); data that arrives from outside, such as a web request, must be checked at the boundary, and Pydantic does that
- D. A dataclass cannot be turned into JSON

**Your answer:**

**7.** *(review: 'Tests for machine learning code')* Among the invariance tests (changes that must not move the model's output) was "one order alone instead of in a batch of 50". Why does that one matter for a service?

- A. A service always sends orders in batches of 50
- B. A service asks about one order at a time, and the test showed that the probability of an order alone is exactly the one it gets in a batch (largest change 0)
- C. Batches of 50 are faster to score
- D. It checks that the model ignores the order id

**Your answer:**

**8.** *(review: 'Python that other people can read')* `main(argv=None)` of `train.py` takes the words of the command line as an argument. Why?

- A. argparse refuses to work without it
- B. It makes the program start faster
- C. To hide the options from the `--help` text
- D. `None` means "the words typed in the terminal", and a test can pass `["--alpha", "10"]` instead, without a terminal

**Your answer:**

**9.** *(review: 'Is 70% really 70%? Calibration')* The service will answer with the model's probability, for example 0.32. What did that page find about this model's probabilities on the summer exam (June to August 2018)?

- A. They were too high everywhere, about 2.5 times the real share of late orders, although they had been calibrated on the training orders (ECE 0.0029)
- B. They were exactly calibrated
- C. They were too low everywhere
- D. They could not be checked, because the exam has no labels

**Your answer:**

**10.** *(review: 'The threshold is a business decision')* `threshold.py` holds the prices of a call and Leo's limit of calls, but no threshold number. Why does the threshold not belong to the model file?

- A. Thresholds cannot be saved with joblib
- B. A threshold depends on the prices, the capacity of the team and the period, so it is chosen again on validation for each model and each use; the model gives the probability, and whoever acts on it chooses the line
- C. The threshold is always 0.5
- D. scikit-learn forbids thresholds below 0.1

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a prediction service is, what it accepts, how it computes the inputs, what it answers, how long that takes and where the time goes. Every new word is explained the first time it appears. The numbers come from runs on our server (Python 3.12.16, FastAPI 0.168.3, Pydantic 2.14.4, uvicorn 0.58.0, httpx 0.29.0, scikit-learn 1.10.0, pandas 3.1.2; 80 logical CPUs, shared with other programs) on 27 December 2026. Every time is the median of three runs of the lab's scripts in [`labs/120-a-prediction-service/`](../../labs/120-a-prediction-service/), whose [`results.md`](../../labs/120-a-prediction-service/results.md) has every run; each command is in the practice.

### 1. From a model file to a service

Until now, the late-delivery model lived in scripts: a script loaded the model file, judged some orders, printed, and ended. Priya's checkout page cannot run our scripts. It needs a **prediction service**: a program that starts once, loads the model once, and then waits for requests from other programs, each asking about one order, and answers each in milliseconds. 'Serve the model as an API' built exactly this for the language model; the restaurant picture of that page holds here too (a kitchen that stays open, ovens hot, each order only needs cooking). Two things differ. Our model is small (2,042 bytes) and runs on the processor, not the graphics card, so an answer takes milliseconds, not seconds. And our inputs are not text: the service must turn an order into three numbers first.

The service is [`src/orbit/serving/delivery_service.py`](../../src/orbit/serving/delivery_service.py), next to the language model's server. Its **API**, the agreed way to ask it, has four **endpoints** (addresses):

| Method and path | What it does | Answer |
|---|---|---|
| `GET /health` | "Are you up?" Asked by people and by programs that watch services | `{"status": "ok"}` |
| `GET /model` | Which model answers: name, version, run, alias, where it was loaded from, when the registry last confirmed it | the stamp and more |
| `POST /predict` | Judge one order | the probability, the inputs, notes, the stamp |
| `POST /predict/batch` | Judge up to 1,000 orders in one request | one answer per order |

### 2. What comes in: the request schema

A **schema** is the fixed form a request (or a response) must have: which fields, of which type, in which range. FastAPI reads the JSON body (JSON: a text format for data, such as `{"customer_zip": "50030"}`) into a Pydantic class, and Pydantic checks every field. Our request is an **order as the shop knows it at the moment of the purchase**:

```json
{
  "order_id": "web-2018-06-02-0001",
  "customer_zip": "50030",
  "purchase_time": "2018-06-02T10:15:00",
  "promised_date": "2018-06-17",
  "items": [{"seller_zip": "01310", "weight_g": 2500}]
}
```

A customer in Recife (zip code area 50030), one item from a seller in São Paulo (01310), 2.5 kg, promised for 15 June. **Why raw facts and not the three numbers?** The checkout page does not know the distance between two zip code areas, and should not have to: computing the inputs is the model's business, and if every caller computed them, every caller could compute them differently (part 3).

**The checks**, all in the classes `Order` and `Item`:

| Rule | Why | Wrong example |
|---|---|---|
| a zip code area is exactly five digits, as text | `"01310"` and `1310` are different areas; the leading zero matters | `"1310"`, or the number `50030` |
| the weight is a number from 0 to 300,000 g, sent as a number (`strict=True`) | 300 kg is the physical limit of `LIMITS` in `checks.py`; a weight sent as text means a bug at the caller | `-5`, `"2500"` |
| the weight must be there, but may be `null` | `null` means "the shop does not know", which is allowed (16 real orders have no weight) | the field left out |
| 1 to 50 items | the largest real order has 21 | `[]` |
| the promised day is 1 to 200 days after the purchase day | the limits of `LIMITS` (the real ones run from 3 to 156) | a promise before the purchase |
| the items weigh at most 300 kg together | a rule over several fields, checked after the single fields | two items of 200 kg |
| no field the service does not know (`extra="forbid"`) | see below | `"weight": 2500` instead of `"weight_g"` |

The ranges are not written twice: the service reads them from `LIMITS`, the limits that 'Tests for machine learning code' measured on the real shop, so if the data checks change them, the service follows. A time with a time zone (`2018-06-03T01:30:00+00:00`) is turned into the shop's local time first, because the purchase times of the training orders are local times in Brazil without a zone.

**A wrong request costs almost nothing.** Pydantic stops it before our code runs, and FastAPI answers **422** with one entry per problem: where (`loc`), what (`msg`) and the value sent (`input`). One order with three mistakes:

```json
{"detail": [
  {"type": "string_pattern_mismatch", "loc": ["body", "customer_zip"],
   "msg": "String should match pattern '^[0-9]{5}$'", "input": "1310"},
  {"type": "missing", "loc": ["body", "items", 0, "weight_g"], "msg": "Field required"},
  {"type": "extra_forbidden", "loc": ["body", "items", 0, "weight"],
   "msg": "Extra inputs are not permitted", "input": 2500}
]}
```

**Why forbid unknown fields?** The language model's server ignores them, so that requests written for OpenAI's API, which has many more fields, still work. Ours must not. Look at the third mistake: the caller wrote `weight` instead of `weight_g`. If the service ignored the unknown field, the weight would count as missing, the model would quietly use the median weight of the training orders (0.8 kg), and the 2.5 kg parcel would get a wrong probability with status 200 and no warning. A **silent** mistake ('Code review: find the bugs') is worse than a loud one.

**Invalid or unknown.** Two different things. An **invalid** order breaks a rule (a four-digit zip code): it is refused with 422. An order with an **unknown** value is valid: a weight sent as `null`, or a zip code area that the map of positions does not know (19,015 areas have positions; `99999` has none). The service then does what training did for the 476 real orders without a distance and the 16 without a weight: the input stays missing, the pipeline's fill step puts in the training median (444.0 km, 0.8 kg), and the answer says so in its `notes`, with the input shown as `null`.

### 3. One path from an order to the three inputs

The training data came from one SQL query (a question to the database in its language) that returns one row per item, and one Python function, `features_from_items()` of [`features.py`](../../src/orbit/models/delivery/features.py), that turns those rows into one row per order with the three inputs. The service builds **the same item rows** from the request and calls **the same function**:

1. `item_rows()` (in the service): one row per item, with the columns of the training query: the order's number, the promised days, the weight in grams, and the map positions of the customer and the seller, looked up in the zip map. An area the map does not know gets "not a number" (NaN), exactly as the query's LEFT JOIN gives NULL for it.
2. `features_from_items()` (the training code): the distance to the farthest seller with the haversine formula, the total weight in kg (missing if any item's weight is missing), the promised days.
3. `late_probability()` (the training code): the pipeline's probability of "late".

The zip map itself comes from the same SQL: this page moved the part of the training query that averages the map points of each area into its own constant, `ZIP_POSITION_SQL`, which the training query and the service's `load_zip_positions()` both use. The training numbers did not move: `uv run python -m orbit.models.delivery.train --metrics` still prints AUC 0.734282 and Leo's list 76.

**One twin is left, and it is guarded.** The promised days are computed by the training query in SQL (`promised::date - purchase::date`) and, for a new order, in Python (`promised_days()` in `features.py`, which drops the time of day first, so an order bought at 23:59 on 1 June and promised for 15 June was promised 14 days). Two codes for one input can drift apart. So a test sends **all 96,470 real delivered orders** through the service's path, and checks that none is refused and that the inputs equal the training inputs: weights and promised days exactly, distances to within one part in a billion (two reads of the zip map can differ in the last digits, because PostgreSQL adds the map points in a different order each time, as 'Which model is the real one? A registry' found). The test passed. The plan's 'One feature, two codes: training-serving skew' breaks this on purpose and measures the damage.

**What one path costs.** `features_from_items()` was written for 96,470 orders at once: it works on whole pandas columns (groupby, sums, maxima). On one order, all that machinery runs for a single row. Measured in-process (`steps.py`, below): `item_rows()` 0.27 ms, **`features_from_items()` 3.55 ms**, the model 1.72 ms. The inputs cost twice as much as the model. A hand-written path for one order would be faster, and would be a second code for every input. We keep one code and pay 3.5 ms; making the shared code fast for one row is the better cure, and comes when a measurement says it is needed.

### 4. What goes out, and what the service loads once

**The response schema**, the class `Prediction`:

```json
{
  "order_id": "web-2018-06-02-0001",
  "late_probability": 0.3201,
  "inputs": {"distance_km": 2132.35, "weight_kg": 2.5, "promised_days": 15.0},
  "notes": [],
  "model": {"model": "late-delivery", "version": "1", "run_id": "0a7fbad35f0b45e7ad00ce86c0c52c43"}
}
```

The probability, the inputs as the model saw them (so that a strange answer can be explained: was the distance unknown?), notes in words, and **the stamp**: every answer says which model version made it, so that Ada's question of 'Which model is the real one? A registry' ("which model scored my order?") has an answer for every single prediction. The service answers with a probability, not with "late" or "on time": where to draw the line depends on what the caller does with it (a warning at checkout, a call by Leo's team), as 'The threshold is a business decision' taught.

**The lifespan.** FastAPI runs the code of the `lifespan` once, before the first request, and the service loads two things there: the champion, with `load_in_use()` (from the registry in 0.77 to 1.07 s, most of it importing MLflow's client; or from the local copy), and the zip map, 19,015 areas from the database in 0.24 s. Then a **warm-up**: it judges one made-up order (part 7 says why). From the start of the program to "ready": 2.6 to 2.7 s. `GET /model` shows what was loaded:

```json
{"model": "late-delivery", "version": "1", "run_id": "0a7fbad35f0b45e7ad00ce86c0c52c43",
 "alias": "champion", "source": "registry", "confirmed_at": "2026-12-27T05:11:30+00:00",
 "sha256": "8381ae643db5ad21...", "inputs": ["distance_km", "weight_kg", "promised_days"],
 "zip_areas": 19015, "loaded_in_s": 1.066, "started_at": "2026-12-27T05:11:30+00:00"}
```

The service needs the database only at start; if the registry is down, it starts from the local copy and says `"source": "local copy (registry unreachable)"`.

### 5. Latency, percentiles, and how to see inside a request

**Latency** is the time one request takes, from sending it to receiving the whole answer. With many requests there are many latencies, and 'Serve the model as an API' summed them up with **percentiles** by the nearest-rank method:

> p-th percentile = the value at place ⌈p/100 × n⌉ in the sorted list of n latencies

Read it as "sort the n latencies from small to large, multiply n by p/100, round up (that is what ⌈ ⌉ means), and take the value at that place, counting from 1". Our load script sends 2,000 orders one after another and leaves the first out (part 7), so n = 1,999: the **p50** (the median) is the latency at place ⌈0.5 × 1,999⌉ = 1,000, the **p90** at place 1,800, the **p99** at place ⌈0.99 × 1,999⌉ = ⌈1,979.01⌉ = 1,980: only 19 requests were slower. Ours, one request at a time:

```text
p50 8.10 ms   p90 8.40 ms   p99 9.65 ms   slowest 49.16 ms   (121 requests per second)
```

**Why the slow ones matter.** The average hides them, and they are the ones people remember: a shopper does not feel our median, she feels her own wait. And they add up: a checkout page that calls five services, each with a p99 of 50 ms, meets at least one slow answer in about 5% of its pages (1 − 0.99⁵ = 0.049). Jeffrey Dean and Luiz André Barroso called this *The Tail at Scale*: the bigger the system, the more often the tail decides.

**Seeing inside a request: Server-Timing.** The client only sees the total. To know where the time went, the service writes its own times into a standard HTTP header, **Server-Timing** (defined by the W3C, the body that writes web standards; browsers' developer tools show it):

```text
server-timing: features;dur=3.912, model;dur=1.704, answer;dur=0.113, app;dur=6.010
```

`features`, `model` and `answer` are measured inside `score()` with a clock. `app` comes from a small **middleware** (code that every request passes on its way in and every answer on its way out), `TimeEachRequest`: it notes the time when the request reaches the app and adds the time in between when the answer starts to leave. So the load script can split every request into three parts:

- **our code** = features + model + answer;
- **FastAPI's own work** = app − our code: reading the body, checking it, turning the answer into JSON;
- **outside** = the client's time − app: the way through the network and back, uvicorn reading and writing HTTP, and the client library itself.

### 6. What happens between a request arriving and the prediction going back

One `POST /predict`, step by step, with the times we measured (medians; `steps.py` for the steps inside, the load script for the parts):

| # | Step | Who | Time |
|---|---|---|---|
| 1 | The client turns the order into JSON and sends it over the open connection | httpx (the client library) | part of "outside" |
| 2 | uvicorn reads the bytes from the port and turns them into an HTTP request (method, path, headers, body) | uvicorn | part of "outside" |
| 3 | The middleware notes the time; FastAPI finds the endpoint for `POST /predict` | FastAPI | part of "FastAPI" |
| 4 | The body becomes Python dicts (`json.loads`, 0.002 ms) and Pydantic checks it against `Order`: 0.023 ms. A wrong order stops here with 422 | FastAPI, Pydantic | 0.02 ms |
| 5 | `item_rows()`: positions from the zip map, promised days | our code | 0.27 ms |
| 6 | `features_from_items()`: distance, weight, promised days | the training code | 3.55 ms |
| 7 | The pipeline: fill the gaps, scale, logistic regression | the model | 1.72 ms |
| 8 | The answer: probability, inputs, notes, stamp | our code | 0.12 ms |
| 9 | FastAPI checks the answer against `Prediction` again and turns it into JSON: 0.007 ms; the middleware adds `app` to the headers | FastAPI | 0.01 ms |
| 10 | uvicorn writes the HTTP answer; the client reads it and parses the JSON | uvicorn, httpx | part of "outside" |

From the load script, one request at a time: **our code 6.13 ms** (features 4.22, model 1.79, answer 0.12), **FastAPI 0.30 ms**, **outside 1.65 ms**, total p50 8.10 ms. And for `GET /health`, which does nothing: p50 2.24 ms, of it FastAPI 0.22 ms and outside 2.01 ms. So about 2 ms of every answer is the trip through HTTP on the same computer, and about 1 ms of it is the client library: with Python's own small `http.client` instead of httpx (the load script's `--stdlib`), `/health` took a p50 of 0.99 ms instead of 2.24, and `/predict` 7.18 ms instead of 8.10, with "outside" 0.79 ms instead of 1.65. (With several requests at once, "outside" also holds the time a request waits in line before the app starts on it: part 8.) The biggest single step of all is step 6, the training code's work on one order.

**Keep the connection.** A connection is the open line between client and server. Opening one costs a little; httpx's `httpx.post(...)` without a client object also builds a new client every time. Sending each order that way gave a p50 of 13.18 ms instead of 8.10 ms. The web team should keep one `httpx.Client` (or its equivalent) and reuse it.

### 7. The slowest requests, and what they had in common

**The first request after a start.** Started fresh, without the warm-up, the service took **35 ms** for its first `/predict` and 7.3 ms for the second (three fresh starts each, `cold_start.py`). Inside it, the model alone took about 28 ms instead of 1.8, and Python imported **32 new modules** during that one request: scikit-learn loads part of itself only on its first `predict_proba`. This is the **cold start** of 'Serve the model as an API' (1.70 s against 0.09 s on the graphics card). The cure is the same, a **warm-up**: the lifespan judges one made-up order before the service says it is ready. With it, the first `/predict` took **7.8 ms**, no new module was imported, and the start took at most 0.1 s longer (medians 2.60 s without and 2.63 s with the warm-up).

**A quiet service is slower.** The first request of every load run was slow too, even with the warm-up (between 10 and 24 ms), and the next three or four got faster one by one (the sample output in practice step 4 shows them). So we asked the load script to rest before each request (`--pause`, a wait that is not timed), 500 requests each, three runs:

| Rest before each request | p50 (ms) | p99 (ms) | Features (ms) | Model (ms) |
|---|---|---|---|---|
| none | 8.16 | 10.93 | 4.24 | 1.81 |
| 5 ms | 12.11 | 14.60 | 6.72 | 2.87 |
| 20 ms | 18.11 | 22.11 | 10.43 | 4.47 |
| 50 ms | 18.12 | 23.40 | 10.43 | 4.47 |

The same orders, the same code, and every step inside the service about 2.5 times slower when the service rested 20 ms or more between requests (FastAPI's own part too: 0.58 ms instead of 0.30). The likely reason is the processor, not our code: when a core has nothing to do, the operating system lowers its clock (on this server it may run anywhere between 1.2 and 3.6 GHz, chosen by the setting `schedutil`, which follows how busy the core was lately) and lets it sleep, and a few milliseconds of work are over before it is fast again. We did not measure the clock itself, so this is the likely cause, not a proven one. It matters for Priya: the shop had 96,470 delivered orders from September 2016 to August 2018, on average one every 11 minutes, so the checkout page will send a request every few minutes, not every few milliseconds, and should expect about **18 ms** (p99 about 22 ms), not 8. A server can be told to keep its clock high; we did not change that on a shared server.

**One request in 2,000 took about 40 ms more.** In every run, one request was slow, around number 685 out of 2,000 for `/predict` and around 689 for `/health`: always at the same count, never at the same time. Server-Timing said the time was **outside** the service. The load script also asks Python to report its own **garbage collector** (the part of Python that frees objects nobody can reach any more; it runs by itself every so many new objects, and while it runs, the program does nothing else) through `gc.callbacks`. That slow request contained one collection of the oldest generation (Python sorts objects by age into three generations, 0 to 2; a collection of generation 2 looks at every object in the program) in the **load script**, of 40 to 42 ms. The slowest request was the measuring tool's own pause. The service's side was checked too: 10,000 runs of the whole path inside one program (`steps.py`, part 2) had no collection of generation 2 at all, 19 small ones (17 of generation 0, 2 of generation 1) of at most 0.10 ms, and none of them in the 20 slowest runs (three runs, the same each time). Lesson: before you blame the service, check the client.

**The rest of the tail.** In all three runs, the next slowest requests were numbers 1 to 4 (14 to 18 ms), most likely the processor waking up after the rest before the run, as above; once, request 395 also took 17 ms, with every step of our code slower at once. Nothing in our code changes from one request to the next, so that time went to the computer: the server is shared, and another program on it can take the processor away for a few milliseconds. Inside one program, without HTTP, the same path had a p50 of 5.89 ms, a p99 of 6.14 ms and a slowest run of 9.06 ms (medians of three runs of 10,000).

### 8. Many requests at once: `async def` against the thread pool

So far one request at a time. **Where FastAPI runs an endpoint:** an `async def` endpoint runs in the **event loop**, the one thread of the service that receives every request, so nothing else happens while it calculates. A plain `def` endpoint runs in a worker thread of FastAPI's **thread pool** (40 threads, the default of the library AnyIO underneath), so that the event loop stays free meanwhile. Priya's shoppers do not wait for each other, so we sent 8 and 32 at once, from 8 or 32 threads of the load script, to `/predict` written in three ways (`variants.py` adds the other two to the same service):

| `/predict` written as | At once | p50 (ms) | p99 (ms) | Slowest (ms) | Requests per second | Features per request (ms) |
|---|---|---|---|---|---|---|
| `async def` (the service) | 1 | 8.10 | 9.65 | 49.16 | 121 | 4.22 |
| `async def` (the service) | 8 | 54.14 | 58.55 | 118.71 | 146 | 4.29 |
| `async def` (the service) | 32 | 215.37 | 223.75 | 248.71 | 148 | 4.21 |
| `def` (FastAPI's thread pool) | 1 | 9.58 | 12.68 | 34.36 | 103 | 4.12 |
| `def` (FastAPI's thread pool) | 8 | 154.12 | 285.67 | 345.47 | 51 | 31.96 |
| `def` with a lock around `score()` | 8 | 138.93 | 225.86 | 278.12 | 57 | 11.20 |

And `/health`, asked one at a time while 8 clients kept `/predict` busy: p50 54.60 ms and p99 58.71 ms with `async def`, p50 20.20 ms and p99 80.67 ms with `def` (`/health` alone: p50 2.24 ms).

**What the numbers say.**

- **More at once does not mean more per second.** Our work is calculation that holds the GIL, so one process calculates one order at a time, whatever the number of requests. With 8 at once, each request waits behind the others: the p50 becomes about 8 × 6.5 ms. Throughput (requests answered per second, all together) is the number that cannot grow, and latency is what grows instead.
- **The thread pool made it three times worse.** FastAPI's documentation suggests a plain `def` when in doubt, and 'A client that survives errors' measured why that may not fit calculation: four threads made four pure-Python calculations slower than one after another (5.4 s against 2.1 s), because the threads take turns on the GIL in the middle of the work. Here the same happened: with `def`, features took about 32 ms per request instead of 4, and the service answered 51 requests per second instead of 146. One at a time, `def` also costs about 1 ms more (9.58 against 8.10 ms): FastAPI makes **two** hops to its thread pool for a `def` endpoint, one to run it and one to check its answer. A lock that lets only one thread score at a time did not help (57 per second): the other threads, and the event loop, still take the GIL away in the middle of the calculation.
- **So `/predict` is `async def`.** It runs in the event loop, one order after another, with no thread and no hop. The price: while an order is scored, the loop does nothing else. `/health` asked during the load of 8 at once waited p50 54.6 ms (it queues behind the orders in front of it), against 20.2 ms with `def`; and any call that waits (a database, another service) must never be added to this endpoint without `await`, or it freezes everything (the rule of 'A client that survives errors': nothing that blocks inside async code).
- **The way to more throughput is more processes**, each with its own GIL: `uvicorn --workers N`. How many, and for which load, is the design exercise of 'Review: ship the first model'.

### Key terms

| Term | Meaning |
|---|---|
| **Prediction service** | A program that loads a model once and answers requests from other programs with predictions |
| **API** | Application programming interface: the agreed way in which one program asks another for something (addresses, what to send, what comes back) |
| **HTTP** | The language of the web: a request has a method, a path, headers and a body; a response has a status code, headers and a body |
| **Endpoint** | One address of a service, with its method, such as `POST /predict` |
| **Request and response schema** | The fixed form a request or a response must have: fields, types, ranges; here the Pydantic classes `Order` and `Prediction` |
| **FastAPI** | A Python library for web services: you write a function per endpoint, and it checks requests with Pydantic, calls the function, and turns the answer into JSON |
| **Validation (of a request)** | Checking a request against its schema before any work is done; a failed check is answered with 422 and the list of problems |
| **extra="forbid"** | Pydantic's setting that refuses a field the schema does not know, so that a misspelled field is an error, not a silent default |
| **Lifespan** | Code that runs once when the service starts (load the model, warm up) and once when it stops |
| **Latency** | The time one request takes, from sending it to receiving the whole answer |
| **p50 and p99** | The latency that 50 (the median) and 99 out of 100 requests stay under |
| **Tail latency** | The slowest requests, the p99 and beyond; the ones users remember |
| **Throughput** | How many requests are answered per second, all together |
| **Server-Timing** | A standard HTTP header in which a server reports how long its steps took |
| **Middleware** | Code that every request passes through on its way in, and every answer on its way out |
| **Cold start** | The first requests after a start, which pay for one-time work such as importing code |
| **Warm-up** | A made-up request sent before real users arrive, so that the one-time work is done by then |
| **Garbage collector** | The part of Python that frees objects nobody can reach any more; while it runs, the program pauses |
| **Concurrency** | How many requests are on their way at the same time |

### Common mistakes

- Letting each caller compute the model's inputs. Then every caller computes them a little differently. Take raw facts, and compute the inputs in the service with the training code.
- Ignoring unknown fields in a model's request. A misspelled field becomes a missing value, the model fills in a median, and the answer is wrong with status 200.
- Treating an unknown value as an invalid request. A missing weight is allowed (training had 16); say so in the answer instead of refusing.
- Writing the limits of the inputs a second time in the service. Read them from the data checks.
- Answering without the version. A prediction that does not say which model made it cannot be traced.
- Loading the model inside the endpoint. Load once, in the lifespan, and warm up before the first real request.
- Reporting the average latency. Report p50 and p99 (and the slowest), with the number of requests.
- Timing only from the outside. Without Server-Timing you cannot tell your code from FastAPI, the network or the client.
- Trusting the load script. Ours caused the slowest request itself (its own garbage collector).
- Assuming more requests at once means more answers per second. With work that holds the GIL, one process answers one at a time; threads made it three times worse here.
- A new HTTP client and connection for every request (`httpx.post` in a loop): the p50 went from 8.10 to 13.18 ms.

### Read more

- FastAPI documentation, [*Request Body*](https://fastapi.tiangolo.com/tutorial/body/) and [*Lifespan Events*](https://fastapi.tiangolo.com/advanced/events/): Pydantic models as request bodies, and code that runs at start and stop.
- FastAPI documentation, [*Concurrency and async / await*](https://fastapi.tiangolo.com/async/): when FastAPI runs a function in the event loop and when in its thread pool.
- Pydantic documentation, [*Models*](https://docs.pydantic.dev/latest/concepts/models/) (extra fields) and [*Strict Mode*](https://docs.pydantic.dev/latest/concepts/strict_mode/).
- W3C, [*Server Timing*](https://www.w3.org/TR/server-timing/): the header the service uses to report its steps.
- Jeffrey Dean and Luiz André Barroso, [*The Tail at Scale*](https://doi.org/10.1145/2408776.2408794), Communications of the ACM, 2013: why the slowest requests decide in large systems, and what to do about them.

## Practice

Everything runs in the **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. You need **two terminals**: one for the service, one for the commands. The service reads the shop's database (PostgreSQL, in the container `orbit-postgres`) once at start, only to read; nothing is written anywhere. No graphics card. Your times will differ from ours a little: the server is shared.

### 1. Start the service (2 min)

The service loads the champion of 'Which model is the real one? A registry'. If you want it from the registry, start the tracking server in a third terminal as on that page (`uvx ... mlflow server ... --port 5050`) and set `export MLFLOW_TRACKING_URI=http://127.0.0.1:5050` in the service's terminal; without it, the service uses the local copy the registry left in `models/delivery/registry/`. In the **second terminal**, start the service with uvicorn (the program that runs a FastAPI service and listens on a port) on port 8120:

```bash
uv run uvicorn orbit.serving.delivery_service:app --port 8120
```

```text
INFO:     Started server process [1820946]
INFO:     Waiting for application startup.
INFO:     model late-delivery version 1 from the registry in 0.77 s; 19,015 zip areas in 0.24 s
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8120 (Press CTRL+C to quit)
```

Open [`src/orbit/serving/delivery_service.py`](../../src/orbit/serving/delivery_service.py) meanwhile: the text at the top lists what it does, step by step, and the words it uses; `Order` and `Item` are the request schema, `score()` the one path, `create_app()` the endpoints.

### 2. Ask it (2 min)

In the **first terminal** (curl is a command that sends one HTTP request and prints the answer):

```bash
curl http://127.0.0.1:8120/health
curl http://127.0.0.1:8120/model
curl -i http://127.0.0.1:8120/predict -H "Content-Type: application/json" -d '{
  "customer_zip": "50030", "purchase_time": "2018-06-02T10:15:00",
  "promised_date": "2018-06-17", "items": [{"seller_zip": "01310", "weight_g": 2500}]}'
```

`-i` prints the headers too: look for `server-timing`. The probability is 0.320, as for the made-up order to Recife in 'The first model, end to end' (the distance is 2,132 km here instead of 2,130 km, because the service uses the zip areas' average positions, not the cities' centers). Now a customer whose area has no position, and an item without a weight:

```bash
curl http://127.0.0.1:8120/predict -H "Content-Type: application/json" -d '{
  "customer_zip": "99999", "purchase_time": "2018-06-02T10:15:00",
  "promised_date": "2018-06-17", "items": [{"seller_zip": "01310", "weight_g": null}]}'
```

Both inputs come back as `null`, two notes say that the medians were used (444.0 km and 0.8 kg), and the probability is 0.099. FastAPI also writes a page about the API from the schemas: open `http://127.0.0.1:8120/docs` in a browser to see every endpoint, the fields of `Order` and an example. (This page was written without a browser; we checked that the page answers.)

### 3. Send it wrong orders (1 min)

```bash
curl http://127.0.0.1:8120/predict -H "Content-Type: application/json" -d '{
  "customer_zip": "1310", "purchase_time": "2018-06-02T10:15:00",
  "promised_date": "2018-06-01", "items": [{"seller_zip": "01310", "weight": 2500}]}'
```

The answer is 422 with three problems (theory part 2). Fix the zip code and the field name, and send it again: now the promise one day before the purchase is the problem, `"promised_date is -1 days after the purchase; it must be 1 to 200 days after it"`. Pydantic checks the single fields first, and the rules over several fields only when the single fields are right.

### 4. Measure it (3 min)

The load script [`labs/120-a-prediction-service/load_test.py`](../../labs/120-a-prediction-service/load_test.py) (read its first lines) sends 2,000 made-up orders, one after another, over one open connection, and reports the percentiles, the parts of each request and the five slowest:

```bash
uv run python labs/120-a-prediction-service/load_test.py
```

```text
2,000 requests to /predict, 1 at a time, connections kept open
  status: [200] (0 not 200)
  first request: 21.95 ms = ours 17.28 (features 11.63, model 5.26, answer 0.39) | FastAPI  0.66 | outside  4.00
  the other 1,999: p50 8.10 ms, p90 8.40 ms, p99 9.65 ms, max 50.04 ms (mean 8.22 ms)
  throughput: 121 requests per second (16.51 s in all)
  medians of the parts (ms):
    features    4.22   our code
    model       1.79   our code
    answer      0.12   our code
    fastapi     0.30   FastAPI's own work
    outside     1.65   network, uvicorn, client
  the five slowest (after the first), in ms:
    #685     50.04 = ours  6.14 (features 4.23, model 1.79, answer 0.12) | FastAPI  0.30 | outside 43.60 (of it, the client's garbage collector 41.92)
    #1       17.59 = ours 15.25 (features 10.51, model 4.43, answer 0.31) | FastAPI  0.82 | outside  1.52
    #2       16.95 = ours 14.92 (features 10.44, model 4.20, answer 0.28) | FastAPI  0.57 | outside  1.46
    #3       15.05 = ours 13.16 (features 9.03, model 3.86, answer 0.27) | FastAPI  0.50 | outside  1.39
    #4       14.39 = ours 12.29 (features 8.41, model 3.62, answer 0.26) | FastAPI  0.48 | outside  1.62
```

(The numbers are from one of our three runs.) Then the empty trip, 500 orders with a rest of 20 ms before each, and 8 requests at once:

```bash
uv run python labs/120-a-prediction-service/load_test.py --path /health
uv run python labs/120-a-prediction-service/load_test.py --requests 500 --pause 20
uv run python labs/120-a-prediction-service/load_test.py --concurrency 8
```

Compare the p50 of `/health` with the "outside" part of `/predict`; the features and model times after a rest with those without one (theory part 7); and the requests per second with 8 at once with those of one at a time (theory part 8).

### 5. Where the time goes, and the first request (1 min)

Two more scripts of the lab, each with its own explanation at the top. Stop the service first (**Ctrl+C** in the second terminal): `cold_start.py` starts its own copies on port 8122, and `steps.py` needs no service at all.

```bash
uv run python labs/120-a-prediction-service/cold_start.py   # about 20 s
uv run python labs/120-a-prediction-service/steps.py        # about 90 s
```

`cold_start.py` starts the service six times in fresh Python programs, without and with the warm-up, and prints the first requests (theory part 7). `steps.py` times every step of theory part 6 on its own, 2,000 times each, and then runs the whole path 10,000 times and looks for the garbage collector in the slowest runs. If you want to see the thread pool lose (theory part 8): `uv run uvicorn variants:app --app-dir labs/120-a-prediction-service --port 8120`, then the load script with `--path /predict-def --concurrency 8`.

### 6. Run the tests (1 min)

```bash
uv run pytest -q tests/test_delivery_service.py
```

We got `28 passed` in about 9 s. The tests need no tracking server and no model file: a small pipeline trained on made-up orders and a zip map of five cities stand in, and FastAPI's TestClient (a pretend client that sends requests to the service inside the same program) runs the lifespan and the endpoints. They check the endpoints and the stamp, that an answer equals what the training code computes by hand for the same items, the unknown values, thirteen kinds of wrong request (each must get 422 without `score()` running), the warm-up, and, with the shop's database, that all 96,470 real orders pass the checks and get exactly the training inputs (`27 passed, 1 skipped` without the database).

### What you built

- [`src/orbit/serving/delivery_service.py`](../../src/orbit/serving/delivery_service.py): the late-delivery service with `GET /health`, `GET /model`, `POST /predict` and `POST /predict/batch`; the schemas `Order`, `Item`, `Batch`, `Prediction`; the one path `score()` (`item_rows()`, the training code's `features_from_items()`, the pipeline); the lifespan with `load_in_use()`, the zip map and the warm-up; Server-Timing with the middleware `TimeEachRequest`.
- In [`src/orbit/models/delivery/features.py`](../../src/orbit/models/delivery/features.py): `ZIP_POSITION_SQL` (one SQL for training and service), `load_zip_positions()`, `promised_days()`.
- 28 tests in [`tests/test_delivery_service.py`](../../tests/test_delivery_service.py).
- The lab [`labs/120-a-prediction-service/`](../../labs/120-a-prediction-service/): `load_test.py`, `steps.py`, `cold_start.py`, `variants.py` and `results.md`.
- An answer for Priya: an address, the exact form of an order, and the slowest answers: p99 9.65 ms when requests come one after another, about 22 ms when each one finds the service resting (which is how the checkout page will call it), about 59 ms with 8 at once.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

A few words used below: an **endpoint** is one address of the service; the **schema** is the fixed form of a request; **422** is the answer "the request is not valid"; **p50** and **p99** are the latencies that 50 and 99 out of 100 requests stay under; **Server-Timing** is the header in which the service reports its own times.

**1.** One `POST /predict`, step by step, measured in-process. Which step took the most time?

- A. The model's `predict_proba`, 1.72 ms
- B. Pydantic checking the order, 0.023 ms
- C. Turning the answer into JSON, 0.007 ms
- D. `features_from_items()`, the training code's step from items to the three inputs: 3.55 ms, twice the model, because code written for whole columns of 96,470 orders runs all its machinery for one row

**Your answer:**

**2.** The service takes raw facts (zip code areas, the purchase time, the promised date, the weights) and computes the three inputs itself, with `features_from_items()`. Why not let the checkout page send the three numbers?

- A. The three numbers would make the request too long
- B. So that the inputs are computed by the same code that built the training data: if each caller computed the distance its own way, the inputs could drift from training's, and nothing would crash
- C. FastAPI cannot check numbers
- D. The checkout page is not allowed to know the weight

**Your answer:**

**3.** The web team sends `"weight": 2500` instead of `"weight_g": 2500`. What does the service answer, and why is it built that way?

- A. 200: it ignores the unknown field and uses the median weight
- B. 422, with two problems: `weight_g` is missing, and `weight` is not allowed (`extra="forbid"`); ignoring the field would quietly use the median weight of 0.8 kg and give a wrong probability with status 200
- C. 500: the service crashes on the unknown field
- D. 200: Pydantic renames `weight` to `weight_g` by itself

**Your answer:**

**4.** The load script reported, for 1,999 requests one at a time, a p50 of 8.10 ms and a p99 of 9.65 ms. What does the p99 say?

- A. The average of the slowest 1% of the requests
- B. 99% of the time went to the model
- C. 1,980 of the 1,999 requests (99 in 100) took 9.65 ms or less, and 19 took longer
- D. The service answers 99 requests per second

**Your answer:**

**5.** Started fresh without the warm-up, the service took about 35 ms for its first `/predict` and 7.3 ms for the next one. What was the reason, and what does the service do about it?

- A. scikit-learn loads part of itself only on its first `predict_proba` (Python imported 32 new modules during that request); the lifespan judges one made-up order before the service is ready, and the first `/predict` then took 7.8 ms
- B. The first request opens the database for every order
- C. The model file is read from the disk at every request until the cache is warm
- D. uvicorn waits 40 ms before its first answer

**Your answer:**

**6.** In every run, one request in 2,000, always around number 685, took about 40 ms more than the others. Server-Timing showed the service's own part as usual. What was it?

- A. A collection of the garbage collector inside the service
- B. The load script's own garbage collector: a collection of generation 2 of 40 to 42 ms ran in the client while that request was on its way
- C. The registry checking the champion
- D. The database reloading the zip map

**Your answer:**

**7.** With 8 requests at once, `/predict` written as a plain `def` (FastAPI's thread pool) and as `async def` (the event loop) were measured on the same service. What came out?

- A. They were equal, because both run on one processor
- B. `def` was faster, because 8 threads calculate in parallel
- C. `def` answered 51 requests per second and `async def` 146: the threads took turns on the GIL in the middle of the calculation (features about 32 ms per request instead of 4), and FastAPI makes two hops to its pool for a `def` endpoint; so `/predict` is `async def`
- D. `async def` failed with errors under load

**Your answer:**

**8.** With 8 at once, `async def` `/predict` had a p50 of about 54 ms instead of 8.10 ms one at a time, and answered about 146 requests per second instead of 121. Why did the latency grow so much more than the throughput?

- A. The network was full
- B. The event loop has a limit of 8 requests
- C. The load script slowed down
- D. The work holds the GIL, so one process scores one order at a time; each request waits behind the others in front of it (about 8 × 6.5 ms), and only more processes, each with its own GIL, can answer more per second

**Your answer:**

**9.** An order arrives whose customer zip code area (`99999`) has no map position. What does the service do?

- A. It refuses the order with 422
- B. It sets the distance to 0 km
- C. It crashes with a 500
- D. The order is valid: the distance stays unknown (shown as `null`, with a note), and the pipeline fills in the training median, 444.0 km, as it did for the 476 real orders without a distance

**Your answer:**

**10.** Priya asks which model made a probability that looks strange, and whether it came from the registry. Where does she look?

- A. Every answer carries the stamp (model, version, run id), and `GET /model` shows the version in use, its alias, where it was loaded from (registry or local copy), when the registry last confirmed it, and its SHA-256
- B. In the uvicorn log, which prints the model with every request
- C. Nowhere: the service does not know which model it loaded
- D. In the checkout page's code

**Your answer:**

## Interview questions

Answer each one out loud, as in an interview, then compare with the model answers in [Answers: interview questions](#answers-interview-questions). A **prediction service** is a program that keeps a model loaded and answers requests with predictions; **latency** is how long one request takes; **p99** is the latency that 99 out of 100 requests stay under.

### Serving a model

**1. What happens between a request arriving and the prediction going back?**
Hint: the bytes, HTTP, routing, the check, the inputs, the model, the answer, the way back; which step costs what (our numbers); what changes under load.

**2. How do you validate the input of a model service, and what do you do with values you do not know?**
Hint: a schema with types, patterns and ranges from the data checks; unknown fields; rules over two fields; 422 with reasons; invalid against unknown; the answer says what was filled in.

**3. How do you make sure the service computes the inputs exactly as training did?**
Hint: raw facts in, one shared function, one SQL for the lookup table; a twin that cannot be avoided gets a test on every real order; what one path costs.

**4. How do you measure the latency of a service, and why the p99 and not the average?**
Hint: many requests, the first one apart, percentiles with their n, the slowest; the tail at scale; a client that is not the bottleneck; medians of several runs.

**5. Your p99 is much higher than your p50. How do you find out why?**
Hint: split each slow request (Server-Timing): our code, the framework, outside; cold start; garbage collector (on which side?); queueing; a shared machine; the slowest requests' numbers, not a guess.

**6. In FastAPI, should a model endpoint be `def` or `async def`?**
Hint: what each runs in; the GIL; our numbers with 8 at once; the price of `async def` (nothing else runs meanwhile; never a blocking call inside); more throughput means more processes.

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The plan gives this iteration no question from the banks: the bank questions about serving are answered by the iterations of the phase that build on this service, 'Online or batch?' (when to serve predictions online and when in batch) and 'One feature, two codes: training-serving skew' (the skew that this page's one path prevents), and the bank question about threads, processes and the GIL, which part 8 of the theory uses, was answered in 'A client that survives errors' (the later page 'Threads, processes and async' goes deeper).

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 120 | [A prediction service](phase-11-ship-the-first-model/120-a-prediction-service.md) | Build | 7/10 | 9/10 | 2027-05-08 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from steps 4 and 5 of the practice (put the next free number in the first column):

```
| N | 120 · A prediction service | The late-delivery model as a FastAPI service (`POST /predict`, schemas with ranges from LIMITS, inputs from the training code, stamp in every answer); latency over HTTP on the same computer, 2,000 orders one after another, medians of 3 runs | p50 8.10 ms, p99 9.65 ms, 121 per second (our code 6.13 ms: features 4.22, model 1.79; FastAPI 0.30; outside 1.65); after a rest of 20 ms before each request p50 18.11 ms; cold start 35 ms → 7.8 ms with the warm-up | `def` endpoint (thread pool) with 8 at once: 51 per second, p99 286 ms, against `async def` 146 per second, p99 59 ms; `/health` p50 2.24 ms; http.client instead of httpx 7.18 ms; all 96,470 real orders get the training inputs | `uv run python labs/120-a-prediction-service/load_test.py` (service on port 8120); `cold_start.py`, `steps.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 120: a prediction service for the late-delivery model"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'Which model is the real one? A registry', theory part 8: the local copy is safe because a version never changes, so the file is exactly the model the registry last named; but if `@champion` was moved while the server was down, the service does not know it yet. `confirmed_at` says how old the knowledge is, and this page's `GET /model` shows it.
*Why not the others:* A: one changed byte changes the SHA-256, which is checked before loading. C: the copy is the last champion seen, not one behind. D: the local copy needs no MLflow at all (it loaded in 0.06 s for that reason).

**2. A.** Taught in 'Which model is the real one? A registry', theory part 2: "a service that loads `@champion` picks up a new version when someone moves the label, with no change to its code"; going back is moving the label back. Our service loads the champion once, in its lifespan, so it gets the new version at its next start.
*Why not the others:* B, C: the point of an alias is that no version number or path is written in the code. D: putting the model file inside the service is the other choice that page weighed, and the reason it was not taken.

**3. C.** Taught in 'A client that survives errors', theory part 6: async code runs in one thread, and the event loop switches between tasks only at an `await`. A call that blocks without `await` stops that thread, so every other task stops too. This page's `/predict` is `async def` and contains only calculation, never a call that waits, for exactly this reason (theory part 8).
*Why not the others:* A: the exactness of the clock is not the issue; the whole thread stops. B: Python raises nothing; the program quietly gets slow. D: `time.sleep()` starts nothing.

**4. D.** Taught in 'A client that survives errors', theory part 6: threads help with **I/O-bound** work (limited by waiting), because a waiting thread lets go of the GIL; for **CPU-bound** work (calculation) they take turns: four pure-Python calculations took 2.1 s one after another, 5.4 s in four threads and 0.7 s in four processes. This page met the same thing in FastAPI's thread pool (theory part 8).
*Why not the others:* A: under the GIL, calculations in threads take turns whatever the number of cores. B: threads do help while they wait. C: threads have nothing to do with the graphics card.

**5. A.** Taught in 'The first model, end to end', theory part 5: the fill step learns the median of each column on the training orders (443.97 km, 0.8 kg, 24 days) and puts it into every hole, also for orders it has never seen. This page's service relies on it for an unknown zip code area or a weight sent as `null`, and says so in the answer's notes.
*Why not the others:* B: 0 km is a false fact, which that page warned against. C: the medians come from `fit` on the training orders; otherwise one order's answer would depend on the other orders scored with it. D: filling holes is what the step is for.

**6. C.** Taught in 'Structured output', theory part 3: Python does not check type hints while a program runs, so a dataclass accepts any value; data from outside (a model, a web request, a file from another team) is checked when it arrives, at the boundary, and Pydantic gives a list of every problem. This page's `Order` and `Item` are Pydantic classes for that reason, and FastAPI turns their list of problems into a 422 answer.
*Why not the others:* A: a dataclass holds any value, text included. B: memory was not the reason. D: a dataclass can be turned into JSON (with `dataclasses.asdict()` and `json.dumps()`); it is the checking that is missing.

**7. B.** Taught in 'Tests for machine learning code', theory part 5: among the invariances, "one order alone instead of in a batch of 50 (what a service does)" had a largest change of exactly 0. So the service's answer for one order is the probability the batch scoring of the exam would give, and `/predict/batch` gives the same answers as `/predict` (a test of this page checks it).
*Why not the others:* A: a service mostly asks about one order. C: speed was not what the test checked. D: that is another invariance (the id).

**8. D.** Taught in 'Python that other people can read', theory part 5: `main(argv=None)` takes the words as an argument; `None` means "the words typed in the terminal", and a test can pass a list instead. This page's `create_app(in_use=None, zips=None)` uses the same idea: uvicorn passes nothing and the service loads the real model; the tests pass a small one.
*Why not the others:* A: argparse reads `sys.argv` by itself when given nothing. B: it changes no speed. C: the options still appear in `--help`.

**9. A.** Taught in 'Is 70% really 70%? Calibration': the model was calibrated on its own training orders (ECE 0.0029), too low in the spring and about 2.5 times too high in the summer exam, when far fewer orders were late. So the probabilities the service sends are good for ranking orders, and should not be shown to a shopper as an exact chance without that caveat.
*Why not the others:* B: the summer exam had an ECE of 0.0535. C: too low was the spring, not the summer. D: the exam has labels: that is how calibration was measured.

**10. B.** Taught in 'The threshold is a business decision': `threshold.py` "holds the prices and the limit but no threshold number: the threshold belongs to a model and a period, and is chosen again on validation each time the model is trained". That is why the service answers with a probability: Priya's warning at checkout and Leo's list of calls may need different lines.
*Why not the others:* A: joblib can save any number. C: 0.5 called 3 orders late on the exam: useless for Leo's team. D: scikit-learn has no such rule.

### Answers: quiz after

**1. D.** Theory parts 3 and 6: in `steps.py`, `features_from_items()` took a median of 3.55 ms, the model 1.72 ms, `item_rows()` 0.27 ms, Pydantic 0.023 ms. The training code works on whole pandas columns (groupby, sums, maxima), which pays off for 96,470 orders and costs fixed overhead on one. We keep it, because one code for training and serving is worth 3.5 ms.
*Why not the others:* A: the model is second. B: the check is the cheapest step. C: the JSON answer is tiny (0.007 ms).

**2. B.** Theory parts 2 and 3: computing the inputs is the model's business; the service builds the same item rows as the training query and calls the same `features_from_items()`, and a test checks all 96,470 real orders against the training inputs. A caller's own distance code could drift (another formula, another position per zip area) without any error: 'One feature, two codes: training-serving skew' produces that bug on purpose.
*Why not the others:* A: three numbers are shorter than the raw facts. C: Pydantic checks numbers well (the weight's range). D: the checkout page knows the weights; it sends them.

**3. B.** Theory part 2: `weight_g` is required (it may be `null`, but must be there) and `extra="forbid"` refuses unknown fields; the answer lists both problems with `loc`, `msg` and `input`. Ignoring the unknown field, as the language model's server does, would turn a typo into a silent wrong answer.
*Why not the others:* A: that is the silent mistake the setting prevents. C: Pydantic stops the request before our code runs; nothing crashes. D: Pydantic renames nothing unless told to (with an alias).

**4. C.** Theory part 5: by the nearest-rank method, the p99 of 1,999 latencies is the one at place ⌈0.99 × 1,999⌉ = 1,980 in the sorted list, so 1,980 requests took that long or less and 19 took longer. With fewer requests a p99 means little (with 10, it is the slowest one).
*Why not the others:* A: that would be an average of the tail, another number. B: the time split is Server-Timing's job. D: requests per second is the throughput (121 one at a time).

**5. A.** Theory part 7: the model alone took about 28 ms in that first request (instead of 1.8), and 32 modules were imported during it, by scikit-learn's first `predict_proba`; this is the cold start of 'Serve the model as an API'. The warm-up in the lifespan pays it before the service says it is ready, at a cost of about 0.1 s of start.
*Why not the others:* B: the database is read once, at start (the zip map). C: the model is loaded once, in the lifespan. D: uvicorn adds no such wait.

**6. B.** Theory part 7: Server-Timing put the extra time outside the service, and the load script's `gc.callbacks` showed a generation 2 collection in the client during that request. It came at the same request number in every run because the collector runs after a certain count of new objects, not at a certain time. Inside the service, 10,000 runs had no generation 2 collection at all.
*Why not the others:* A: the service's own time for that request was normal. C: the registry is asked once, at start. D: the zip map is loaded once, at start.

**7. C.** Theory part 8: with `def`, 8 worker threads calculated at once and took turns on the GIL in the middle of the work, as 'A client that survives errors' measured for plain Python (four threads slower than one after another); and FastAPI makes two hops to its pool per `def` request. One at a time, `def` cost about 1 ms more. A lock that lets one thread score at a time did not help (57 per second).
*Why not the others:* A: the way the work is run changed the throughput about three times. B: under the GIL, threads do not calculate in parallel. D: every one of the requests got 200.

**8. D.** Theory part 8: the time per request inside the service stayed about 6 ms; the rest was waiting in line, which the load script counts as "outside" (the request waits before the app starts on it). One process with the GIL answers one order at a time, so more requests at once mean longer waits, not more answers; more processes (`uvicorn --workers N`) are the way to more throughput, and 'Review: ship the first model' designs it.
*Why not the others:* A: the requests travel on the same computer; the "outside" time was the line. B: the event loop has no such limit (32 at once were served too, with a longer line). C: the client's own part is about 2 ms.

**9. D.** Theory part 2: an unknown value is not an invalid request. The zip map gives NaN for an unknown area, exactly as the training query's LEFT JOIN gives NULL, the pipeline's fill step puts in the training median, and the answer shows `"distance_km": null` and a note. The probability was 0.099.
*Why not the others:* A: 422 is for orders that break a rule; `99999` has five digits. B: 0 km would claim the seller lives next door, a false fact. C: nothing crashes; the path handles missing values as training did.

**10. A.** Theory part 4: the stamp in every answer names the version and run (from there, `registry show` of 'Which model is the real one? A registry' leads to the code, data and settings), and `GET /model` says `"source": "registry"` or `"local copy (registry unreachable)"`, with `confirmed_at` and the SHA-256 of the loaded file.
*Why not the others:* B: the uvicorn log prints one line per request without the model. C: the service knows exactly what it loaded (`InUse`). D: the checkout page only sees what the service sends.

### Answers: interview questions

#### 1. What happens between a request arriving and the prediction going back?

1. **Transport and HTTP.** The client sends the order as JSON over a **connection** (kept open for the next request); the web server (**uvicorn**) reads the bytes from the port and parses the HTTP request: method, path, headers, body.
2. **Routing and middleware.** The framework (**FastAPI**) passes the request through the **middleware** (ours notes the time) and finds the endpoint for `POST /predict`.
3. **Validation.** The body is parsed from JSON and checked against the **request schema** (Pydantic): types, patterns, ranges, unknown fields, rules over several fields. A wrong order is refused here with **422** and a list of reasons, and costs about 0.02 ms.
4. **Features.** The order's raw facts become the model's inputs, with **the same code as in training** (our item rows, then `features_from_items()`): lookups in the zip map loaded at start, the distance, the weight, the promised days: 4 ms, the biggest step, because the shared code is built for many rows.
5. **Inference.** The pipeline fills the gaps with training medians, scales, and the logistic regression gives the probability: 1.7 ms.
6. **The response.** Probability, inputs, notes and the **stamp** (model, version, run); FastAPI checks it against the **response schema** and serializes it to JSON; Server-Timing headers go with it.
7. **Back.** uvicorn writes the HTTP response; the client parses it.

**Our numbers**, one request at a time: total p50 8.10 ms = our code 6.13 ms + FastAPI 0.30 ms + outside 1.65 ms (about 1 ms of which is the client library: `http.client` did the empty trip in 0.99 ms, httpx in 2.24 ms). **Under load**, a queue appears before step 2 (or, with `def` endpoints, in the thread pool), and it dominates: with 8 at once, the p50 rose to about 54 ms while each request's own work stayed about 6 ms. Done once, at start, and so not in any request: loading the model from the registry, the zip map, and a **warm-up** that pays the cold start (otherwise the first request took about 35 ms).

#### 2. How do you validate the input of a model service, and what do you do with values you do not know?

- **A schema for every request:** types (a zip code area is text of five digits, a weight is a number), ranges taken from the **data checks** of the training data (weights 0 to 300 kg, promises 1 to 200 days; written once and read by both), lengths (1 to 50 items), and rules over several fields (the total weight).
- **Refuse unknown fields** (`extra="forbid"`): a misspelled field would otherwise become a missing value and a silent median.
- **Strict where it matters:** a number sent as text is refused.
- **Refuse early and say why:** 422 with the place, the message and the value of every problem; no model work for a broken request.
- **Invalid is not unknown:** a missing weight or an unknown zip area is a valid order with an unknown value. Do what training did (here: the training median, as for the 16 orders without a weight and the 476 without a distance), and say so in the answer (inputs as `null`, a note), so the caller can decide whether to trust it.
- **Test it on real data:** all 96,470 real orders passed the checks; a check that refuses real customers is a bug too.

#### 3. How do you make sure the service computes the inputs exactly as training did?

- **Take raw facts, not features.** Callers send what they know (zip code areas, dates, weights); the service computes the inputs.
- **One code for both.** The service builds the rows the training query returns and calls the training function (`features_from_items()`); the lookup table (positions per zip area) comes from the same SQL constant as the training query.
- **Guard what cannot be shared.** The promised days are computed in SQL for training and in Python for a new order; a test sends every real order (96,470) through the service's path and compares the inputs with the training inputs: equal (distances to one part in a billion, because the database's parallel sums move the last digits).
- **Know the price.** The shared code was built for batches: 3.5 ms for one order, twice the model. Make the shared code faster, rather than writing a second one.
- **Later:** a feature store (one place that serves the same features to training and serving) and monitoring that compares the inputs seen in production with the training inputs.

#### 4. How do you measure the latency of a service, and why the p99 and not the average?

- **Many requests, realistic ones**, over a kept connection, the first one reported apart (cold start); medians of several runs, because the machine is shared.
- **Percentiles with their count:** p50, p90, p99 and the slowest, and say n (our p99 of 1,999 requests is place 1,980). Report the throughput next to it, and the concurrency.
- **Why the tail:** the average hides the slow requests, and users remember their own wait; a page that calls several services meets the tail more often (five calls with p99 50 ms: about 5% of pages hit one). Promises about speed (service-level objectives) are written with percentiles.
- **Check the client:** our slowest request was the load script's own garbage collector, and the client library cost about 1 ms of each 8 ms request. A load script must be measured too.
- **See inside:** a Server-Timing header (or traces) splits each request into our code, the framework, and outside.

#### 5. Your p99 is much higher than your p50. How do you find out why?

- **Look at the slowest requests one by one**, not the average: split each into our code, the framework and outside (ours with Server-Timing).
- **Outside, while the service's part is normal:** the network, a queue in front of the service, or the client itself (ours: the load script's garbage collector, about 40 ms, one request in 2,000; found with `gc.callbacks`).
- **Inside, every step slower at once:** the machine (another program took the processor; our 15 to 17 ms requests), or the garbage collector in the service (ours had no generation 2 collection in 10,000 runs; if it had, `gc.freeze()` after start, fewer objects per request).
- **The first requests:** cold start (ours 35 ms → 8 ms with a warm-up).
- **Under load:** queueing, which grows with concurrency when the work holds the GIL (p50 8 ms → about 54 ms with 8 at once); then more processes.
- Fix the biggest measured cause, measure again.

#### 6. In FastAPI, should a model endpoint be `def` or `async def`?

- **`def`** runs in FastAPI's thread pool (40 threads): the event loop stays free, and a blocking call cannot freeze the service. **`async def`** runs in the event loop: no thread, but nothing else runs while it calculates.
- **Measure it.** For our model (about 6 ms of Python work that holds the GIL), with 8 requests at once: `def` 51 requests per second, `async def` 146; one at a time `def` cost about 1 ms more (FastAPI makes two hops to the pool per request). The threads took turns on the GIL in the middle of the calculation; a lock did not help.
- **The price of `async def`:** `/health` waits behind the queue (p50 54.6 ms under load), and any call that waits for something must be awaited, or it freezes everything.
- **For more throughput**, neither: more processes (`uvicorn --workers N`), each with its own GIL, or a model runtime that releases the GIL. Work that mostly waits (a database, another service) is the opposite case: `async def` with async libraries, or `def` threads.

<!-- nav:start -->
**Previous:** [119 · Which model is the real one? A registry](119-which-model-is-the-real-one-a-registry.md) · **Next:** [121 · The Orbit console](121-the-orbit-console.md) · [Phase 11: Ship the first model](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Orbit has a console, with three tabs to click.* (The Orbit console, the next iteration)
<!-- nav:end -->
