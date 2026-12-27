# 127 · Review: ship the first model

`Platform` · `Review` · [Phase 11: Ship the first model](README.md) · 30 minutes

**Goal:** check what stayed from the whole phase, with two quizzes that cover all eleven pages; see the phase as one chain of decisions, each with the alternatives it beat and the number that decided, and read honestly what did not go as planned; learn a step-by-step method for "the service is too slow: why?"; then do the design exercise of the phase on paper: the late-delivery service must answer **a hundred requests per second**. What would you measure first, where is the bottleneck, what would you change, and what does each change cost? New measurements of this page answer it: one worker process takes at most 151 requests per second, two take 287, four take 509, and at 100 random arrivals per second one worker already keeps one answer in a hundred waiting 48 ms. Last, read the decision record that the phase leaves for this service, after writing your own in five lines.

**You will learn:** how the eleven pages are one production path for one small model (readable code, tests, tracking, a registry, a service, a console, online and batch, one code for the inputs, the right kind of concurrency, a cache, a review); the decisions of the phase and when the other side would win; seven findings that did not go as planned, and why each made the product better; a **bottleneck**, and the six steps that find it (define, reproduce, split the time, read p50 and p99 apart, find the full resource, change one thing and measure again); a **capacity estimate**: service time, capacity, utilization, the workers needed, and the rough rule time ≈ S ÷ (1 − ρ), worked with our numbers; why random arrivals make a queue that one request after another never shows; why more workers make room but not speed; and what an **architecture decision record (ADR)** is and what goes into one.

**Words you need first:**

- **The late-delivery model:** a scikit-learn **pipeline** (fill a missing value with the median of the training orders, put the three inputs on one scale, a logistic regression) that gives the probability that an order arrives late, from **distance_km**, **weight_kg** and **promised_days** ('The first model, end to end'). On the **exam** (the 18,603 orders of June to August 2018, 672 late) it scores a ROC-AUC of 0.7343 and catches 76 late orders on **Leo's list** of 930 calls.
- **The service:** the FastAPI program of 'A prediction service' (`src/orbit/serving/delivery_service.py`): it takes an order's raw facts, computes the three inputs with the training code, and answers with a probability and the **stamp** (model, version, run). **FastAPI** is the Python library it is written with, **uvicorn** the program that runs it on a port.
- **Latency, p50, p99, throughput:** latency is the time one request takes; p50 and p99 are the latencies that 50 and 99 requests in 100 stay under; throughput is how many requests are answered per second, all together ('A prediction service').
- **Server-Timing:** a standard HTTP header in which the service reports how long each of its steps took ('A prediction service').
- **GIL, process, worker:** the GIL (global interpreter lock) lets only one thread of a Python process run Python code at a time; a **process** is a running program with its own memory and its own GIL; `uvicorn --workers N` starts N **worker processes** of the same service ('Threads, processes and async').
- **Registry, champion:** MLflow's catalog of model versions; `@champion` marks the version in use ('Which model is the real one? A registry').

> **From Priya, head of the shop:** The warning at checkout works. Now I want it on the product pages, while people browse: "from this seller, your parcel will probably be late". Kenji says that means up to a hundred requests a second in the evening, against a few orders an hour today. Before I promise it, tell me what you would check first and what you would change, and write the decision down, so that the next team knows why the service is built the way it is.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered. This page takes about 35 minutes instead of 30: the design teaches something only when you write it yourself.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 review questions about the whole phase, then check them | 5 min |
| [Theory](#theory) | The phase in one table, the decisions, the honest findings, the method for a slow service, the design at 100 per second, the decision record | 7 min |
| [Practice](#practice) | Watch a queue form (optional), write the design on paper, write the decision record in five lines and compare | 10 min |
| [Quiz after](#quiz-after) | Answer 10 harder questions that join the pages, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer "Your model service is too slow. How do you find out why?" out loud, then compare | 5 min |
| [Finish](#finish) | Write down your scores and what was measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

This is the review that ends the phase, so both quizzes cover all of it. These ten questions come back to ten pages of the phase, one question per page (the eleventh, 'Drill: an LRU cache', returns in the quiz after), and none of them repeats a question those pages asked. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 127` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page. Each question says in which iteration it was taught.

A few words used below: the **exam** is the 18,603 orders of June to August 2018, kept for one honest score; **precision** is the share of the orders called late that really are late; a **thread** is a line of work inside a program; the **GIL** lets only one thread of a Python process run Python code at a time; **ROC-AUC** is the chance that a random late order gets a higher probability than a random on-time one (0.5 is a coin).

**1.** *(review: 'Python that other people can read')* After the refactoring, `train.py` had 392 lines instead of 229, and 15 functions instead of 8. Why did that page still call it more readable?

- A. Because ruff counts readability by the number of functions
- B. It did not: it called the new file harder to read, a price paid for the tests
- C. Because longer files run faster once Python has cached them
- D. Readable is not short: what shrank is what a reader must hold in their head at once (the old `main()` was 51 lines, the new one 5); each function does one thing and has a docstring, and every choice of a run is named once, in `Settings`

**Your answer:**

**2.** *(review: 'Tests for machine learning code')* Ten more kilograms raised the probability of every exam order (by a median of +0.0146), yet that page wrote no directional test for weight (a test that a change of one input must move the probability one way). Why not?

- A. Nobody at Orbit knows which way weight should push (a heavy parcel may travel more slowly, or be handled with more care), so the test would pin the model's habit, not a truth; directional tests were written only for promised days and distance, where the world's direction is known
- B. Weight is not an input of the model
- C. The effect was too small to measure on 18,525 orders
- D. A test about weight would need the graphics card

**Your answer:**

**3.** *(review: 'Track every experiment')* MLflow's autolog (its switch that records every training run by itself) recorded a `training_precision_score` of 0.8551 for the late-delivery model. Why was that number no reason to be pleased?

- A. Autolog rounds every metric to two digits, so the real precision is unknown
- B. It was measured on the training orders and averaged over both classes, each weighted by its size; at the threshold 0.5 the model called 6 training orders late and none of them was, so the precision of the late class was 0.0
- C. Precision cannot be computed for a logistic regression
- D. It was computed on the exam, which must be looked at only once

**Your answer:**

**4.** *(review: 'Which model is the real one? A registry')* Ada asks which version of the model was in use last Tuesday. MLflow's registry knows only where the label `@champion` points now. Where does the answer come from?

- A. From the newest model file in `models/delivery/`
- B. From the tag `champion.history` that `promote()` writes on each version, with the times the label came on and went off (in UTC, world time), because MLflow keeps no history of an alias
- C. From MLflow's stages, which keep the full history of every version
- D. Nowhere: once a label moves, the question cannot be answered

**Your answer:**

**5.** *(review: 'A prediction service')* A checkout page calls five services, one after another, and each has a p99 of 50 ms (99 answers in 100 are faster). In about how many pages does at least one of the five calls take 50 ms or more?

- A. About 1 page in 500, because the slow answers average out
- B. About 1 page in 100, the same as for one service
- C. About 5 pages in 100: the chance that all five are fast is 0.99⁵ = 0.951, so 1 − 0.951 = 0.049
- D. About 50 pages in 100

**Your answer:**

**6.** *(review: 'The Orbit console')* Besides the answer itself, what did that page say an internal tool for a data and machine learning team should show?

- A. Nothing else: the fewer details, the more people trust the answer
- B. Where the answer comes from, which model version answered, how sure it is and what is unknown, what was checked, which parts work right now, and how long it took
- C. The Python source code of each endpoint, so that people can check it
- D. One green or red light per tab

**Your answer:**

**7.** *(review: 'Online or batch?')* In the summer of 2018 the shop got a median of 198 new orders a day. What did that page conclude about the cost of serving them at this size?

- A. Both ways are cheap (the service would use about 1.3 s of processor time a day at 6.5 ms per order), so freshness and failures decide; cost decides only at scale (100 million predictions a night: about 7.5 days of processor time one request at a time, against about 200 s in batch, an estimate from the measured rates)
- B. The online service is too expensive even at this size
- C. Batch is more expensive, because it starts Python every night
- D. Cost cannot be compared, because the two ways judge different orders

**Your answer:**

**8.** *(review: 'One feature, two codes: training-serving skew')* Martin Zinkevich's *Rules of Machine Learning* (Google) names three sources of training-serving skew (a difference between the inputs a model gets in training and when it serves). Which list is it?

- A. Too little data, too many inputs, too strong a penalty
- B. A slow service, a full disk, a lost connection
- C. A random split, a leak, a threshold chosen on the exam
- D. Two codes that handle the data differently; data that changed between training and serving (a table joined at training time is different later); a feedback loop, in which the model's own answers change the data it later learns from

**Your answer:**

**9.** *(review: 'Threads, processes and async')* Python 3.13 and later have a **free-threaded** build of CPython (the usual Python program), without the GIL. What would it change for the nearest-seller job in 8 threads (5.02 s, against 1.92 s one after another), and why does Orbit not use it yet?

- A. Nothing: threads stay limited by the GIL in every build
- B. It would make the job slower, because the one GIL is replaced by eight
- C. Threads could run Python code on several cores at once, as processes do today but with shared memory; it costs roughly 5 to 10% on one thread, needs C libraries that support it, and makes races more likely; Orbit's `pyproject.toml` pins Python 3.12 (`>=3.12,<3.13`)
- D. It has been the default since Python 3.13, and Orbit already runs it

**Your answer:**

**10.** *(review: 'Code review: find the bugs')* A script computes `roc_auc_score(y, model.predict(X))` for the first model and prints 0.5015, while the model's exam ROC-AUC is 0.7343. What went wrong?

- A. `predict()` gives yes/no calls at the threshold 0.5, not probabilities; the model calls almost nobody late, so almost every (late, on-time) pair becomes a tie, which counts one half
- B. The exam was shuffled before scoring
- C. ROC-AUC must be computed on the training rows
- D. `roc_auc_score` needs the labels as text

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Part 1 puts the whole phase into one table. Part 2 lists the decisions with the alternatives they beat. Part 3 reads honestly what did not go as planned. Part 4 is the method for a slow service. Part 5 is the design exercise: a hundred requests per second, with a capacity estimate from measured numbers. Part 6 is the decision record. Every number comes from a page of the phase, measured on our server (80 logical CPUs, shared with other programs, no graphics card), except the measurements of part 5 marked *this page*, made for this review with the commands of [`labs/127-review-ship-the-first-model/`](../../labs/127-review-ship-the-first-model/) (its [`results.md`](../../labs/127-review-ship-the-first-model/results.md) has every run; each row is the median of three runs). Every word is explained the first time it appears.

### 1. The phase in one table

Eleven pages, one model, and everything around it that a model needs in production. D. Sculley and his colleagues drew this in the paper of the phase, *Hidden Technical Debt in Machine Learning Systems* (NeurIPS 2015): the model code is a small box in the middle, surrounded by much bigger boxes of data checks, configuration, serving and monitoring. Our model is 2,042 bytes; the rest of this phase is the bigger boxes. Words in the table, each taught on its page: a **linter** flags suspicious code; a **floor** is the lowest score a test accepts; a **sweep** is a set of training runs that differ in one or two settings; a **snapshot** is an exact copy of data kept unchanged; **CPU time** is how long the processor worked; a **hit rate** is the share of requests a cache answers.

| Iteration | The idea in one line | Numbers we measured |
|---|---|---|
| 'Python that other people can read' | Small functions, one `Settings` object for every choice, results returned instead of printed, machines check the style | `main()` 51 → 5 lines; every earlier command printed the same numbers (only the timings differed); ruff runs 407 rules by default; a stricter set found 1 problem in the package and 524 in the repository; mypy "Success" checked little until hints were added |
| 'Tests for machine learning code' | No exact answers for a model: data tests, training-code tests on made-up orders with a known rule, behavior tests, all in the check before every change | 13 planted bugs all caught (the 112 older tests missed 5, all in training); floor AUC 0.70 below the bootstrap range 0.7178 to 0.7509; 2,000 made-up orders failed a ± 0.05 band in 77 of 300 seeds, 20,000 in none |
| 'Track every experiment' | Every run recorded with its settings, scores, code version, data fingerprint and files, on an MLflow server | 20 runs; the spring winner (alpha 100, without weight) caught 271 against 265 on validation, then 68 against 76 on the exam: the course model stays; tracking cost 0.19 s per run |
| 'Which model is the real one? A registry' | Numbered versions, a movable `@champion`, five ingredients stored per version, a rebuild that proves it | three trainings, three different files; the snapshot rebuilt version 1 to the last bit; the champion from the registry in 1.0 s, from the local copy in 0.06 s; MLflow's retries 247 s without a health check |
| 'A prediction service' | Raw facts in, inputs by the training code, the champion loaded once, a stamp and Server-Timing in every answer | p50 8.10 ms, p99 9.65 ms, 121 per second; features 4.22 ms, model 1.79 ms; resting service 18 ms; cold start 35 → 7.8 ms; `async def` 146 per second against the thread pool's 51 |
| 'The Orbit console' | One page for Orbit's people: three tabs, the product's code reused, every answer with its source and version | handbook 1.83 s, data 11.29 s, late deliveries 11.68 ms per answer; a slow tab did not slow the others |
| 'Online or batch?' | The same predictions at the moment of asking or for all known orders at night; the rule for choosing; the hybrid | 2,604 orders: one request each 20.3 s, `/predict/batch` 0.40 s, batch 0.009 s; about 2,000 times less CPU time per prediction in batch; a table lookup 0.29 ms |
| 'One feature, two codes: training-serving skew' | A second code for an input changes the model silently; one source of truth, a guard test, a row-by-row check | radius 6378.137 km: AUC 0.7343 → 0.7342; miles 0.7740 on the summer exam but 0.6604 → 0.6284 on spring validation; meters 0.4180; all 96,470 orders compared in about 4 s, no skew |
| 'Threads, processes and async' | Waiting needs threads or async code; calculating in Python needs processes (each with its own GIL) | 8 threads 5.02 s against 1.92 s one after another; 8 processes 0.37 s; a blocking call inside async code 7.01 s; FastAPI's pool of 40 threads |
| 'Drill: an LRU cache' | A dict plus a doubly linked list gives get and put in constant time; the hit rate decides what a cache saves | capacity 1,000: hit rate 0.547; one model call 1,818 µs against a hit 0.29 µs; without a lock the list broke in 89 of 100 runs |
| 'Code review: find the bugs' | Read a training script by its claim, then the life of a model, following the exam rows; kind comments with a reproduction | Leo's AUC 0.8632 from five silent mistakes; fixed 0.7098; a model that calls nobody gets a weighted F1 of 0.9461 |

### 2. The decisions, and the alternatives they beat

Every page chose something and measured at least one alternative. Each row is a decision you can defend in an interview, in four parts: the decision, the alternative, the evidence, the limit (when the other side would win).

| Decision | Alternatives measured or weighed | The evidence | When the other side would win |
|---|---|---|---|
| One frozen `Settings` for every choice of a run | a dict; constants spread over files | `TOP_SHARE` and `CALL_SHARE` were two names for one 5%; a frozen object refused `settings.alpha = 3.0` ('Python that other people can read') | a tiny script nobody else reads |
| Behavior tests with measured tolerances and floors | exact answers (`auc == 0.734282`) | one day earlier as the cut moved the AUC to 0.734020; harmless changes would turn exact tests red ('Tests for machine learning code') | code with one right answer per input, such as the orders pipeline |
| Tracking switched on with `--track` | always on; on whenever a setting is in the terminal | the default command still prints what earlier pages show and needs no server; a forgotten `export` would record runs nobody meant ('Track every experiment') | a team where every run must be recorded: always on, through the scheduler |
| Choose on validation months, look at the exam once | choose on the exam | the spring winner lost the summer exam, 68 against 76 ('Track every experiment') | never |
| A data snapshot per version, named by its hash | "the orders table" as the data version | the database gave three model files in three trainings; the snapshot rebuilt version 1 exactly ('Which model is the real one? A registry') | a table format with time travel, which keeps the versions without a copy per model |
| Aliases and tags | MLflow's stages | stages are deprecated since MLflow 2.9 ('Which model is the real one? A registry') | an older team's MLflow that only has stages |
| The last champion kept locally | refuse to start without the registry; the model file built into the service | a registry outage would stop every restart; a built-in file needs a new build for every new champion ('Which model is the real one? A registry') | strict releases: the file built in, released with canaries ('Serving and safe releases') |
| Raw facts in, inputs by the training code | the caller sends the three numbers; a hand-written fast path | a fast path is 290 times faster (0.014 against 4.06 ms) but a second code; miles raised a score by luck, meters ruined it, and nothing crashed ('A prediction service', 'One feature, two codes: training-serving skew') | never as a second code; a faster *shared* code, yes |
| `/predict` as `async def` | plain `def` (FastAPI's thread pool) | 146 against 51 per second with 8 at once ('A prediction service') | an endpoint that waits for a database or another service: `def`, or async libraries |
| Batch for known orders, online for new ones, the hybrid for the order page | online for everything; batch for everything | about 2,000 times less CPU time per prediction in batch; batch cannot know an order being placed now ('Online or batch?') | inputs that change by the minute: online |
| Processes for calculation | threads | 8 threads 5.02 s, 8 processes 0.37 s, against 1.92 s ('Threads, processes and async') | calculation in C that releases the GIL (NumPy, hashlib): threads |
| The ready `functools.lru_cache` or `OrderedDict` in the product | the hand-made list of the drill | 128 ns and 295 ns against 576 ns per request ('Drill: an LRU cache') | an interview, where the hand-made one is the task |
| Review by the claim, then the life of a model | read top to bottom once | five silent mistakes, each raised the score; the fixed script 0.7098 against Leo's 0.8632 ('Code review: find the bugs') | a script without a model: the usual traps of Python |

### 3. What did not go as planned, read honestly

A phase that only went to plan would teach less. Seven findings surprised us, and each one changed the product or the way we read a number:

- **The summer was lucky for two wrong ideas.** The spring winner of the sweep (without the weight) lost on the summer exam ('Track every experiment'). And a distance computed in miles, a bug, raised the summer AUC to 0.7740 and Leo's list to 149, while on the spring validation months it lowered the AUC from 0.6604 to 0.6284 ('One feature, two codes: training-serving skew'). In the summer of 2018 the promised days mattered about 3.6 times more than in training, so anything that weakened the distance happened to fit it. Lesson: a better exam score is not proof; choose on validation, and treat a skew as a new model that nobody validated.
- **Reading the database is not repeatable to the last digit.** PostgreSQL averages the map points of each zip code area with parallel workers, in a different order each time, so the last digit of a distance moves, three trainings give three model files, and the data fingerprint changes on every load ('Which model is the real one? A registry'). The AUC (0.734282) and the 76 never changed. That is why a version stores a snapshot, and why every comparison in the phase has a tolerance: 1e-9 in the tests and the consistency check, 2.2e-16 between batch and service.
- **A resting service is slower.** With a rest of 20 ms before each request, every step took about 2.5 times longer: p50 18 ms instead of 8 ('A prediction service'). The likely cause is the processor lowering its clock when idle, not proven. This page met it again (part 5).
- **The slowest request was the measuring tool's fault.** One request in 2,000 took about 40 ms more: the load script's own garbage collector (the part of Python that frees unused objects, and pauses the program while it runs), not the service ('A prediction service').
- **The thread pool lost, against the advice.** FastAPI's documentation, and 'Threads, processes and async' in general, suggest a plain `def` endpoint; for our 6 ms of calculation holding the GIL, `async def` answered three times more per second ('A prediction service'). The code of the service says so in a comment. General advice is a starting point; a measurement on your own work decides.
- **64 threads nobody asked for.** OpenBLAS (the library that does NumPy's matrix math) started one thread per core at import: 17.9 s of CPU time for a 3-second nightly run; `OPENBLAS_NUM_THREADS=1` made it 2.4 s ('Online or batch?').
- **Two questions are still open.** Inside the console, a prediction took 9.56 ms against 6.0 ms when the service ran alone, and nobody found out why ('The Orbit console'). And the idle slowdown is a likely cause, not a proven one. Saying "we do not know yet" is part of an honest report.

### 4. Finding out why a service is slow

A **bottleneck** is the one part of a system that limits all of it, the way the neck of a bottle limits how fast it pours, however wide the bottle is. Speeding up anything else changes almost nothing; speeding up the bottleneck moves everything, until another part becomes the bottleneck. "The service is too slow" is a symptom; the bottleneck is the cause. Six steps find it, and the phase used each one:

1. **Define "slow" with a number.** Which number (p50, p99, requests per second), for whom, since when, and against which target? "Slow" for Priya meant the slowest answers: "a shopper does not feel our median, she feels her own wait" ('A prediction service').
2. **Reproduce it with a load like the real one.** One request after another, the service gave p99 9.65 ms. With shoppers who arrive at random moments, 100 per second gave p99 48 ms (*this page*, part 5). A test that does not look like the real traffic measures another service.
3. **Split the time, and check the client.** Server-Timing splits each answer into the steps inside the service (features, model, answer), FastAPI's own work, and "outside" (the network, uvicorn, the client). Before blaming the service, check the measuring side: the garbage collector of the load script ('A prediction service'), or, on this page, a sending script that could not send 400 per second (part 5).
4. **Read p50 and p99 apart.** A slow p50 means every request does too much work (4 ms of feature code on every request). A slow p99 with a good p50 means some requests **wait**: in a line behind others, for the garbage collector, for a cold start (35 ms before the warm-up), for a resting core, for another program on a shared server.
5. **Find the full resource.** Measure **cores busy** (CPU time ÷ wall time, from 'Threads, processes and async'): a process at 1.0 is calculating all the time, so the processor is the bottleneck; a process near 0 is waiting, so look at what it waits for. For a service, **utilization** (the share of time it is busy, part 5) says how close it is to full.
6. **Change one thing, measure again with the same load, keep it or undo it.** The warm-up (35 → 7.8 ms), `async def` against `def` (146 against 51 per second), `OPENBLAS_NUM_THREADS=1` (17.9 → 2.4 s of CPU time): each was one change, measured the same way before and after. Then write the decision down (part 6).

Brendan Gregg's **USE method** (Read more) is a checklist for step 5 on a whole server: for every resource (processors, memory, disks, network), check its Utilization, its Saturation (work waiting in line) and its Errors. A profiler (a tool that measures the time of every function) goes one level deeper than Server-Timing; 'Find the slow line: profiling' uses one, on a training loop.

### 5. The design exercise: a hundred requests per second

**The requirements first.** Before any estimate, ask what changes the design: is 100 per second the average or the busiest minute (Black Friday 2017 had 1,176 orders, more than five times a normal day of 2018, 'From a business goal to an ML task')? What p99 does the page need? What happens without an answer (the rule of 'Online or batch?': wait at most 0.3 s, then show no warning)? How often does the same question come back? Which questions are about orders that already exist? Today the shop gets a median of 198 new orders a day, about one every seven minutes ('Online or batch?'): 100 per second is a new service, not a small change.

**What we measured** (*this page*: the service of 'A prediction service', unchanged, on one computer, champion version 1, `OPENBLAS_NUM_THREADS=1`; medians of three runs).

The most requests per second, with 16 requests on their way at once (the load script of 'A prediction service', which sends the next request when an answer comes back, a **closed loop**):

| Worker processes | 1 | 2 | 4 |
|---|---|---|---|
| Requests per second at most | **151** | **287** | **509** |

Real shoppers do not wait for each other: they arrive when they arrive, an **open loop**. A new script, [`at_a_rate.py`](../../labs/127-review-ship-the-first-model/at_a_rate.py), sends requests at planned moments, with random gaps between them (the gaps of people who arrive independently: on average 10 ms at 100 per second, but some 1 ms, some 30 ms), and times each request from its planned moment, so that a late client cannot hide a slow service. "app" is the service's own time per request, from Server-Timing:

| Workers | Rate (per second) | p50 (ms) | p99 (ms) | Slower than 50 ms | app (ms) |
|---|---|---|---|---|---|
| 1 | 100, equal gaps | 8.86 | 11.90 | 0.0% | 6.42 |
| 1 | 50 | 18.71 | 54.92 | 1.9% | **10.03** |
| 1 | 100 | 16.03 | **48.21** | 0.9% | 6.20 |
| 1 | 130 | 30.47 | **100.74** | 23.8% | 6.26 |
| 1 | 150 | 389.28 | 754.85 | 98.3% | 6.32 |
| 2 | 100 | 16.75 | 39.83 | 0.6% | 7.69 |
| 2 | 200 | 25.72 | 55.91 | 2.4% | 6.38 |
| 4 | 100 | 19.29 | 41.06 | 0.6% | **11.72** |
| 4 | 200 | 13.10 | 35.55 | 0.2% | 6.62 |

**The capacity estimate.** A **capacity estimate** turns measured numbers into "how many machines or processes for this load", before anyone buys or starts them. Four words:

- **Service time S:** how long one worker is busy with one request. One worker answers at most 151 per second, so S ≈ 1 ÷ 151 s = 6.6 ms (the service's own part is 6.2 ms; uvicorn's reading and writing of HTTP is the rest).
- **Capacity μ** (the Greek letter mu): the most requests per second one worker can answer, 151.
- **Arrival rate λ** (lambda): requests that arrive per second, 100.
- **Utilization ρ** (rho): the share of time a worker is busy.

> ρ = λ ÷ (N × μ)

Read it as "utilization equals the arrival rate divided by the number of workers times the capacity of one". One worker at 100 per second: ρ = 100 ÷ (1 × 151) = 0.66, busy two thirds of the time.

**Why a worker that is only two thirds busy still makes people wait.** With equal gaps, each request finds the worker free: p99 11.90 ms. With random gaps, requests sometimes arrive in little crowds, and the second and third of a crowd wait for the first: p99 48.21 ms, the same work. A rough rule, from the simplest model of a waiting line (the M/M/1 queue: random arrivals, random work times, one server):

> time in the system ≈ S ÷ (1 − ρ)

Read it as "the time a request spends, waiting plus being served, is about the service time divided by one minus the utilization". One worker at 100 per second: 6.6 ÷ (1 − 0.66) = 6.6 ÷ 0.34 = 19.4 ms; we measured a mean of 18.76 ms. At 130 per second: ρ = 0.86, 6.6 ÷ 0.14 = 47 ms; we measured 36.39 ms (the rule assumes very uneven work times, and ours are steady, so it is pessimistic). The shape is what matters: at half busy the time doubles, at 90% busy it is ten times the work, and as ρ approaches 1 the line grows without end. At 150 per second, 99% of one worker's capacity, the p50 was 389 ms and still growing when the run ended. Think of a supermarket checkout: a cashier who is busy two thirds of the time still has a short line now and then; one who is busy 99% of the time has a line that never goes away.

**How many workers.** Choose the highest utilization you accept, ρ_target, and turn the formula around:

> N = λ ÷ (μ × ρ_target)

Read it as "workers needed equal the arrival rate divided by one worker's capacity times the utilization you accept". With every worker at most half busy (ρ_target = 0.5, a common choice for random arrivals and sudden peaks): 100 ÷ (151 × 0.5) = 100 ÷ 75.5 = 1.32, rounded up: **2 workers**. For a peak of 200 per second: 200 ÷ 75.5 = 2.65, so 3; with four, we measured p99 35.55 ms at 200 per second. Each worker is a whole Python with the model and the zip map, about 305 MB of memory ('Online or batch?'), and one busy core at full load: four workers cost about 1.2 GB and four of the server's 80 cores.

**The surprise: more workers made room, not speed.** At 100 per second, one, two and four workers gave a p99 of 48, 40 and 41 ms. With four workers, each one answers about 25 requests per second and rests most of the time, and a resting worker is slow: the service's own time rose from 6.20 ms (one worker) to 11.72 ms (four), the same effect as at 50 per second on one worker (10.03 ms) and as the resting service of 'A prediction service'. More workers raised the most requests per second (509 with four) and made the service safe at 200 per second. They did not make one answer faster. (We checked one other possible cause: opening a new connection for every request, so that the operating system spreads them over the workers, was slower, p99 54 ms, and the four workers had shared the work anyway.)

**A run that measured the client.** At 400 per second with four workers, the sending script kept its own processor busy all the time and sent its requests up to 450 ms late: one Python program with httpx cannot send that many. That number describes the client, so it is not used here: step 3 of part 4, in practice. A test at that rate needs several sending processes or a load tool built for it ('Load test and capacity').

**What to measure first, and the bottleneck.** The Server-Timing header already answers the first question: of the 6.2 ms inside the service, **4.1 ms is the feature step**, the training code's `features_from_items()`, built with pandas for 96,470 orders and run here for one; the model takes 1.7 ms, the answer 0.1 ms, FastAPI 0.3 ms. And the process calculates one order at a time (the GIL). So the bottleneck is processor time per request inside one process, and two thirds of it is the feature step.

**What to change, in order, with the cost of each:**

| # | Change | What it buys | What it costs | Evidence |
|---|---|---|---|---|
| 1 | More worker processes (`OPENBLAS_NUM_THREADS=1 uvicorn ... --workers N`), later more machines behind a load balancer | about 1.9 times the rate with 2 workers, 3.4 times with 4 | 305 MB and a core each; one copy of everything in memory per worker; a new champion only when every worker restarts; no faster answers at low load | *this page*; 'Online or batch?' |
| 2 | The feature step made fast for one order, **in the shared code** of `features.py`, so training and serving both use it | attacks two thirds of every request: the same rules took 0.014 ms in plain Python | careful work in code that training uses too; it must pass the consistency check over all 96,470 orders and the guard test; as a second code it would be a skew waiting to happen | 'One feature, two codes: training-serving skew' |
| 3 | `/predict/batch` for a page that shows many products at once | one request instead of twenty: 134 against 6,456 ms of CPU time per 1,000 orders | callers must change; a big batch holds the worker's one event loop while it is scored, and other requests wait behind it | 'Online or batch?' |
| 4 | Orders that already exist come from the nightly table | a lookup of 0.29 ms, and the service never sees that traffic | answers up to a day old; the nightly job must be watched | 'Online or batch?' |
| 5 | A cache of answers, keyed by the order's facts and the model version | a hit takes 0.29 µs against 1,818 µs for the model alone | helps only questions that come back: the hit rate decides, and nobody has measured it on real product pages yet; stale answers; one cache per worker | 'Drill: an LRU cache' |
| | **Not** threads (a plain `def` endpoint) | | 51 against 146 per second, p99 286 ms | 'A prediction service' |
| | **Not** a timeout longer than the page can wait | | httpx waits 5 s by default for a service that hangs | 'Online or batch?' |

Two consequences that are easy to miss. Under load, `GET /health` waits behind the orders in the event loop (54.6 ms with 8 at once): a load balancer that checks it with a short timeout would take a busy service for a dead one. And keeping every core's clock high (a setting of the server) might remove the resting slowdown; we did not change it on a shared server, so its effect is unmeasured.

**How you know it worked.** The same open-loop test, the same seed, three runs, against the changed service, with a pass line written before the run: for example "p99 under 50 ms at 100 per second and under 100 ms at 200 per second". That is the gate of 'The eval harness and the gate' applied to speed.

### 6. The decision record

An **architecture decision record (ADR)** is a short document that records one important decision: why it was needed, what was decided, what else was considered, and what it costs. Michael Nygard proposed the form in 2011 (Read more): short records, one or two pages, kept with the code, numbered, each with a **context** (the forces at play, as neutral facts), a **decision** (written as "we will ..."), a **status** (proposed, accepted, or later deprecated or superseded) and **consequences** (all of them, the bad and the neutral ones too). An ADR is never rewritten when the decision changes: a new one supersedes it, and the old one stays, so that a newcomer can read why things are as they are. Think of the minutes of a meeting: you do not edit last year's minutes, you write new ones that refer to them.

Why an ADR matters for a model service: a year from now, someone will ask "why does the service compute the distance itself instead of taking it from the caller?" or "why not threads?". Without a record, the answer is lost with the people who knew, and the next team rediscovers the skew of 'One feature, two codes: training-serving skew' or the thread pool's 51 requests per second the hard way.

Orbit's records live in [`docs/decisions/`](../../docs/decisions/), in one format: a title that states the decision, a line with the date, the status and the iteration, then **Context**, **Options** (the alternatives considered), **What was measured**, **Decision**, **Consequences**, and **What would make us change it**. The phase leaves [0004: Serve the late-delivery model from one FastAPI service that takes raw orders, with worker processes for more traffic and a nightly table for known orders](../../docs/decisions/0004-late-delivery-service-on-raw-orders.md). Its five alternatives are the rows of part 2 that concern the service; its measurements are the numbers of 'A prediction service', 'Online or batch?', 'One feature, two codes: training-serving skew', 'Which model is the real one? A registry' and part 5; its last part names the measurements that would reopen it.

A good ADR has numbers where a weak one has adjectives ("fast", "simple", "best practice"), names the alternatives it beat, and lists its bad consequences as plainly as its good ones. In a design interview, the same shape is the answer to "what are the trade-offs?".

### Key terms

| Term | Meaning |
|---|---|
| **Architecture decision record (ADR)** | A short, numbered document kept with the code that records one decision: its context, the decision, the alternatives considered and the consequences; never rewritten, only superseded by a new record |
| **Bottleneck** | The one part of a system that limits all of it; speeding up anything else changes almost nothing |
| **Capacity estimate** | A calculation from measured numbers of how many workers or machines a given load needs, made before they are started or bought |
| **Service time** | How long one worker is busy with one request: about 6.6 ms for our service |
| **Utilization** | The share of time a worker is busy: arrival rate ÷ (workers × capacity of one) |
| **Queue (waiting line)** | Requests that wait for a busy worker; its wait grows quickly as utilization approaches 1 |
| **Closed loop** | A load test in which each client sends its next request only when the previous answer is back; it measures the most a service can take |
| **Open loop** | A load test in which requests leave at planned moments, whatever happened to earlier ones, as real users arrive; it measures what a given rate does to latency |
| **Headroom** | The capacity left unused on purpose, so that random crowds and peaks do not build a line |
| **Worker process** | One of several copies of a service, each a whole process with its own memory and GIL, started by `uvicorn --workers N` |
| **USE method** | A checklist for a slow server: for every resource, its utilization, saturation (work waiting) and errors |

### Common mistakes

- Answering "it is slow" with a change before a measurement. Reproduce, split the time, and find the bottleneck first.
- Load testing one request after another and calling it the latency at 100 per second. Random arrivals make a line: p99 11.90 ms with equal gaps, 48.21 ms with random gaps, the same work.
- Planning a worker for 100% of its capacity. At 86% busy the p99 was about 101 ms; at 99% the line grew without end.
- Expecting more workers to make one answer faster. They add room; at low load each worker rests and runs more slowly.
- Adding threads to a Python service that calculates. The thread pool answered 51 per second against 146.
- Writing a faster second code for an input to win back the 4 ms. Make the shared code faster instead, and check it row by row.
- Trusting the load tool. Check its own processor and its lag; at 400 per second ours was the limit.
- Reading only the p50, or only the average. The tail is where the waiting shows.
- Starting several workers without `OPENBLAS_NUM_THREADS=1`: each would start 64 math threads on a shared server.
- A decision record with adjectives instead of numbers, without the alternatives, or without its bad consequences; or editing an old record instead of superseding it.
- Calling a gain on one summer a better model. Choose on validation; look at the exam once.

### Read more

- Michael Nygard, [*Documenting Architecture Decisions*](https://www.cognitect.com/blog/2011/11/15/documenting-architecture-decisions) (2011): the original proposal, with title, context, decision, status and consequences; and [adr.github.io](https://adr.github.io/), a collection of templates and tools for ADRs.
- Brendan Gregg, [*The USE Method*](https://www.brendangregg.com/usemethod.html): utilization, saturation and errors, for every resource, to find a bottleneck quickly.
- Wikipedia, [*Little's law*](https://en.wikipedia.org/wiki/Little%27s_law) and [*M/M/1 queue*](https://en.wikipedia.org/wiki/M/M/1_queue): requests in the system equal the arrival rate times the time each spends, and the simplest waiting line behind the rule of part 5.
- Google, *Site Reliability Engineering*, [*Handling Overload*](https://sre.google/sre-book/handling-overload/): what a service should do when more arrives than it can answer.
- uvicorn documentation, [*Deployment*](https://uvicorn.dev/deployment/): `--workers` (each worker started as a fresh process) and running behind a process manager; FastAPI documentation, [*Server Workers*](https://fastapi.tiangolo.com/deployment/server-workers/).
- The paper of this phase: D. Sculley, Gary Holt, Daniel Golovin, Eugene Davydov, Todd Phillips, Dietmar Ebner, Vinay Chaudhary, Michael Young, Jean-François Crespo and Dan Dennison, [*Hidden Technical Debt in Machine Learning Systems*](https://proceedings.neurips.cc/paper_files/paper/2015/hash/86df7dcfd896fcaf2674f757a2463eba-Abstract.html), NeurIPS 2015. Reread its picture now: every box around the small model box is a page of this phase.

## Practice

In a Review, what you write goes into the `interview/` folder (the place for everything you prepare for the interview itself). The design file is ready for you, with the facts measured in this phase (with the page each comes from) and short prompts in *italics* where you write. It is a Markdown file: plain text with a few marks, such as `#` for a heading. Write short notes; use only the measured facts about the project. Step 2 is optional and needs the shop's database (PostgreSQL, in the container `orbit-postgres`; the service only reads its zip map at start); the other steps need nothing running. No graphics card.

### 1. Set up (1 min)

Open [`interview/designs/late-delivery-service-at-100-per-second.md`](../../interview/designs/late-delivery-service-at-100-per-second.md) (the design, with the five steps of a capacity question) in your editor, and have a timer ready. Do not open `docs/decisions/0004-...` yet.

### 2. Watch a line form (optional, 3 min)

Everything runs in the **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. In one terminal, start the service with one worker process (uvicorn runs it on port 8120; `OPENBLAS_NUM_THREADS=1` and `OMP_NUM_THREADS=1` keep NumPy's math libraries to one thread each, as 'Online or batch?' advised):

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run uvicorn orbit.serving.delivery_service:app --port 8120 --workers 1
```

In a second terminal, send 100 requests per second for 20 seconds, first with equal gaps, then with random gaps, then 130 per second (the script [`at_a_rate.py`](../../labs/127-review-ship-the-first-model/at_a_rate.py) explains itself at the top: read its first lines):

```bash
uv run python labs/127-review-ship-the-first-model/at_a_rate.py --rate 100 --even
uv run python labs/127-review-ship-the-first-model/at_a_rate.py --rate 100
uv run python labs/127-review-ship-the-first-model/at_a_rate.py --rate 130
```

One of our runs of the second command:

```text
2,000 requests to /predict at 100 per second (random gaps), 20 s
  sent at 101.6 per second; status not 200: 0
  after the first 100: p50 15.65 ms, p90 29.41 ms, p99 44.61 ms, max 132.86 ms (mean 18.16 ms)
  answers slower than 50 ms: 10 of 1,900 (0.5%)
  the service's own time (app), median: 6.18 ms
  this script: lag p99 4.28 ms, worst 28.61 ms, cores busy 0.37 (near 1.0 would mean the client is the bottleneck)
```

Compare the three p99 values: the service's own time ("app") stays about 6.2 ms, and the rest is the line. Look at the last line too: the client was a third busy, so the numbers describe the service. If time is left, stop the service (**Ctrl+C**), start it with `--workers 2`, and run `--rate 200`. Stop the service at the end.

### 3. The design on paper (4 min)

The situation: Priya's ticket, 100 requests per second.

1. **Requirements (1 min).** Answer each question in *italics* with your assumption, marked *assumed*.
2. **The estimate (1 min).** Put your ρ_target into N = λ ÷ (μ × ρ_target) with μ = 151, and the memory per worker.
3. **Measure first, the bottleneck, the changes (2 min).** One line each: what you look at first, the bottleneck in one sentence, and the five changes in your order, each with its cost.

Only then read **A model answer** at the end of the file, and mark one thing it has that yours does not.

### 4. The decision record in five lines, then compare (2 min)

In the part "The decision record in five lines" of the design file, write the context, the decision, the alternatives with the number that decided, the consequences (the bad ones too) and what would make you change it. Then open [`docs/decisions/0004-late-delivery-service-on-raw-orders.md`](../../docs/decisions/0004-late-delivery-service-on-raw-orders.md) and compare: which alternative did you forget, and which bad consequence?

### What you built

- [`interview/designs/late-delivery-service-at-100-per-second.md`](../../interview/designs/late-delivery-service-at-100-per-second.md): your design of the service at a hundred requests per second, with the measured facts, your assumptions, a capacity estimate, the bottleneck, the changes in order with their costs, your five-line decision record, and a model answer to compare with.
- For the product, from this page: the decision record [`docs/decisions/0004-late-delivery-service-on-raw-orders.md`](../../docs/decisions/0004-late-delivery-service-on-raw-orders.md), and the lab [`labs/127-review-ship-the-first-model/`](../../labs/127-review-ship-the-first-model/) (`at_a_rate.py`, the open-loop test, and `results.md` with every run). Nothing in the service changed.
- An answer for Priya: one worker process takes at most 151 requests per second, and at 100 random arrivals per second it already keeps one answer in a hundred waiting about 48 ms. Run two workers for 100 per second and four for the evening peak (four answered 200 per second with p99 36 ms); about 305 MB and one core each. If the p99 must fall, the next step is the feature step, two thirds of every request, made fast in the shared code. Orders that already exist come from the nightly table and never reach the service.

**The phase leaves**, in `src/orbit/models/delivery/`: `settings.py`, `evaluate.py`, `train.py` with its command line, `checks.py` and `synthetic.py` with their tests, `tracking.py` and `sweep.py`, `registry.py`, `batch.py`; in `src/orbit/serving/`: `delivery_service.py` and `delivery_consistency.py`; the console in `src/orbit/console/` and `ui/console/`; `scripts/check_model.sh` in the check before every change; and the drills in `gym/125-*` and `gym/126-*`.

## Quiz after

These questions cover the whole phase and this page's theory. Most join two or more pages and use their numbers; a few are about the design and the decision record. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: **Server-Timing** is the header in which the service reports its steps; **utilization** is the share of time a worker is busy; an **open loop** sends requests at planned moments, as real users arrive; a **worker process** is one copy of the service with its own GIL; an **ADR** is a short record of one decision; the **consistency check** compares training and served inputs row by row.

**1.** Server-Timing says that 4.1 of the service's 6.2 ms per request go to the feature step (`features_from_items()`, the training code). A colleague proposes the hand-written twin of 'One feature, two codes: training-serving skew', which computes the same inputs in 0.014 ms. What does the phase say?

- A. The twin passes the consistency check today, but it is a second code that every later change must keep equal, and nothing would crash if it drifted; the cure is to make the shared code in `features.py` fast for one order, so training and serving both use it, guarded by the consistency check and the guard test
- B. Use the twin: it passes the check today, so it will always be right
- C. The feature step cannot be made faster, because pandas is already written in C
- D. Remove the feature step and let the caller send the three numbers

**Your answer:**

**2.** One worker takes at most 151 requests per second. At 100 per second with equal gaps its p99 was 11.90 ms; with random gaps, 48.21 ms; at 130 per second, about 101 ms. The service's own time stayed about 6.2 ms in all three. Why?

- A. The client was too slow to send 100 requests per second
- B. The model is slower for random orders
- C. The garbage collector of the service runs more often with random gaps
- D. Utilization ρ = λ ÷ μ is 0.66 at 100 per second and 0.86 at 130; with random arrivals, requests sometimes come in little crowds and wait in line behind each other; the wait grows roughly like S ÷ (1 − ρ), so it climbs steeply near full, and at 150 per second the line grew without end

**Your answer:**

**3.** Priya wants 100 requests per second, with every worker at most half busy. One worker takes 151 per second. How many workers does the capacity estimate N = λ ÷ (μ × ρ_target) give?

- A. 1
- B. 2
- C. 4
- D. 8

**Your answer:**

**4.** At 100 requests per second, one, two and four workers gave a p99 of 48, 40 and 41 ms, and the service's own time rose from 6.20 ms (one worker) to 11.72 ms (four). At 50 per second on one worker it was 10.03 ms. What explains it, joined with 'A prediction service'?

- A. Four workers fight for the GIL, which slows each of them down
- B. The registry is asked again by every worker for every request
- C. Four workers need four times the memory, so the computer swaps
- D. With four workers each one answers about 25 requests per second and rests most of the time; a resting service runs every step more slowly (that page: p50 18 ms instead of 8 after a rest of 20 ms; the likely cause is the processor lowering its clock, not proven); so workers add room for more requests (509 per second with four), not speed at low load

**Your answer:**

**5.** Would an LRU cache in front of the model ('Drill: an LRU cache') get the product pages to 100 requests per second?

- A. Yes: a hit takes 0.29 µs, so every request becomes 6,000 times faster
- B. Not by itself: its key must hold everything the answer depends on (the order's facts and the model version), so it helps only questions that come back; average time = h × t_hit + (1 − h) × t_miss, and nobody has measured the hit rate h on real product pages yet ('Online or batch?' found only 7.5% of new orders on pairs of zip code areas seen before); it is also one cache per worker process
- C. Yes, as long as the cache has no limit
- D. No, because caches only work for text

**Your answer:**

**6.** Which of these belongs in an architecture decision record?

- A. The context as neutral facts, the decision ("we will ..."), the alternatives considered with the numbers that decided, all the consequences (the bad ones too), and what would make us change it; when the decision changes, a new record supersedes it and the old one stays
- B. Only the decision, so that the record stays short
- C. The full source code of the service at the time of the decision
- D. A list of the decision's advantages, rewritten each time the service changes

**Your answer:**

**7.** The service runs four worker processes, and the nightly table answers Leo's list. At 10:00 someone moves `@champion` from version 1 to version 2. When does each part use version 2?

- A. Everything switches at once, because the alias is read on every request
- B. Never, until someone edits the version number in the code
- C. Each worker only when it restarts, because `load_in_use()` runs once in its lifespan; the table at the next night's run; every answer and every row carries its stamp, so a mix of versions is visible, and the workers can be restarted one at a time
- D. The table switches at once, the workers at midnight

**Your answer:**

**8.** The spring winner of the sweep (alpha 100, without the weight) lost on the summer exam, 68 against 76; a distance in miles, a bug, raised the summer AUC to 0.7740 while it lowered the spring AUC from 0.6604 to 0.6284. What do the two findings have in common?

- A. Both prove that the weight is a useless input
- B. Both show that the exam was computed wrongly
- C. Both are reasons to choose models on the exam from now on
- D. Both are differences that one period happened to favor: the summer of 2018 weighed the promised days about 3.6 times more than training did, so anything that weakened another input could look better; choose on validation, look at the exam once, and treat a skew as a new model that nobody validated

**Your answer:**

**9.** "Your model service is too slow." What does the method of this page do before changing anything?

- A. Add worker processes, because more processes always help
- B. Rewrite the feature step in plain Python
- C. Define slow with a number, reproduce it with a load like the real one, split the time per step (Server-Timing) and check the client (the load script's garbage collector once caused the slowest request), read p50 and p99 apart, and find the full resource
- D. Switch every endpoint to a plain `def`, so that FastAPI's thread pool takes over

**Your answer:**

**10.** The tests compare model weights with `rtol=1e-9`, the consistency check counts two values as equal within 1e-9 + 1e-9 × |value|, and batch and service probabilities differed by at most 2.2e-16. Why tolerances at all?

- A. Because scikit-learn's logistic regression is random
- B. Because the tests would otherwise be too slow
- C. Because PostgreSQL averages each zip code area's map points with parallel workers in a different order each time, and decimals added in another order can end in another last digit; so two reads of the same data differ by about 1e-11 km, far below any real difference (the radius skew moved a distance by about 0.9 km)
- D. Because the model file is compressed with a lossy method

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

Start with question 1, the plan's question for this page: answer it out loud about this service, with a timer, in about two minutes, then compare with the model answer. If time is left, answer question 2, the design, in five minutes on paper.

A few words that appear below:

- **Latency, p50, p99, throughput:** the time of one request; the times that 50 and 99 requests in 100 stay under; requests answered per second.
- **Bottleneck:** the one part that limits the whole system.
- **Utilization:** the share of time a worker is busy.
- **Worker process:** one copy of the service with its own memory and its own GIL (the lock that lets one thread of a Python process run Python code at a time).
- **ADR:** an architecture decision record, a short document of one decision, its alternatives and its consequences.

### Performance and design

**1. Your model service is too slow. How do you find out why?**

*Six steps: define slow with a number; reproduce with a load like the real one; split the time per step and check the client; read p50 and p99 apart; find the full resource; change one thing and measure again. One example from this service for each.*

**2. The service must answer a hundred requests per second. What would you measure first, and what would you change?**

*Requirements first (average or peak, which p99, what happens without an answer); the capacity estimate from measured numbers; the bottleneck; the changes in order with the cost of each; how you would know it worked.*

**3. Why can more worker processes not make one answer faster?**

*Throughput against latency; what a worker does with one request; the resting worker of this page.*

**4. What is an architecture decision record, and what would yours for this service say?**

*Nygard's parts; why never rewritten; the decision, two alternatives with numbers, two bad consequences, what would reopen it.*

### Project deep dive

**5. Walk me through what happens to one request, and where its time goes.**

*From the client to uvicorn, FastAPI's check, the inputs by the training code, the model, the answer with the stamp; the measured time of each step.*

**6. What did not go as planned in this project?**

*Two or three honest findings, each with the number and what it changed.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The plan gives this iteration no question from the banks. The bank questions of the phase were answered on its pages, and the design exercise brings several of them back for a service under load: clean production code (ML 467, 'Python that other people can read'), testing machine learning code (ML 407, 'Tests for machine learning code'), tracking experiments (ML 425, 'Track every experiment'), reproducibility (DE 492 and ML 405, 'Which model is the real one? A registry'), online or batch (ML 403, 'Online or batch?'), training-serving skew (ML 400, 'One feature, two codes: training-serving skew'), the GIL and threads, processes or asyncio (ML 460, 'Threads, processes and async'), the LRU cache (DE 167, AI 419 and 442, ML 24 and 25, 'Drill: an LRU cache') and reviewing a training script (ML 69, 'Code review: find the bugs'). Load testing for language models, and how many cards a given traffic needs, come in 'Load test and capacity'.

## Finish

1. Finish the design file: your assumptions marked, the five-line decision record, and one thing the model answer had that yours did not.

2. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 127 | [Review: ship the first model](phase-11-ship-the-first-model/127-review-ship-the-first-model.md) | Review | 7/10 | 8/10 | 2027-05-20 |
```

3. Add what this page measured to the [scoreboard](../../docs/scoreboard.md) (put the next free number in the first column):

```
| N | 127 · Review: ship the first model | The late-delivery service (`async def`, champion version 1, OPENBLAS_NUM_THREADS=1) with 1, 2 and 4 uvicorn worker processes: the most requests per second (16 at once), and latency at a fixed rate with random arrivals, 20 s per run, medians of 3 runs | most per second: 151, 287, 509; at 100 per second: p99 48.21 ms (1 worker), 39.83 ms (2), 41.06 ms (4); 4 workers at 200 per second: p99 35.55 ms | 1 worker at 100 per second with equal gaps: p99 11.90 ms; at 130 per second p99 100.74 ms; at 150 per second the line grew without end (p50 389 ms); service's own time 6.20 ms busy against 10.03 ms at 50 per second | `uv run python labs/127-review-ship-the-first-model/at_a_rate.py --rate 100` and `labs/120-a-prediction-service/load_test.py --concurrency 16` (service with `--workers N` on port 8120) |
```

4. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

5. Save a snapshot of your work in git (the project's history) and upload it. `git add -A` also takes your design file in `interview/`:

```bash
git status
git add -A
git commit -m "Iteration 127: review of phase 11, the service at 100 requests per second, decision record"
git push
```

**Phase 11 is over.** You can now cut a long script into small, typed, documented functions and prove that nothing changed; test a model with data tests, training-code tests on a made-up world and behavior tests, and check the tests by planting bugs; record every training run with its lineage and choose honestly from twenty; register versions, rebuild one exactly, and keep a service running through a registry outage; serve the model behind a checked schema with the training code computing its inputs, and measure every step of a request; show it all on one page for people who do not use a terminal; choose between online, batch and the hybrid by a rule; find a skew that nothing else notices; pick threads, processes or async code by measuring cores busy; build an LRU cache by hand; review a training script kindly and find its silent mistakes; estimate the capacity of a service and find its bottleneck; and write the decision down. If a quiz score was low on this page, the answers say where each idea was taught: reread that part before you move on.

**Next: Phase 12, [*Tables built for questions*](../phase-12-data-modeling/README.md).** The shop's tables were designed for taking orders; analysts need tables shaped for their questions. You design the shop's analytical model step by step, including the hardest part: remembering how things looked in the past.

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'Python that other people can read', theory part 2. The new `train.py` is longer because it has more functions, each with a docstring; what a reader must hold at once shrank: `main()` went from 51 lines to 5 (read the options, run, print), and every choice lives once in `Settings`. A recipe book is longer than one paragraph that mixes shopping, cooking and serving, and easier to use.
*Why not the others:* A: ruff checks rules about code, not readability by counting functions. B: the page called it more readable, and said why. C: length does not decide speed, and Python's cache of compiled files is not about readability.

**2. A.** Taught in 'Tests for machine learning code', theory part 5. A directional test checks the model's rule against what Orbit knows about the world: a longer promise gives the carrier more time, a longer trip takes more time. For weight nobody knows the direction, so a test would only freeze the model's present habit and fail on a model that learned otherwise for good reasons.
*Why not the others:* B: `weight_kg` is one of the three inputs. C: the effect was measured, +0.0146 median, from +0.0012 to +0.0431. D: nothing in these tests uses a graphics card.

**3. B.** Taught in 'Track every experiment', theory part 7. Autolog's metrics are on the training data, and without a positive class it averages precision over both classes, weighted by their sizes (MLflow's code sets `average` to `weighted`), the trap of 'Precision and recall': the 92% of on-time orders hide that the 6 orders called late were all on time.
*Why not the others:* A: the value has four digits; rounding is not the problem. C: precision only needs calls and labels, from any classifier. D: autolog never sees the exam; that is part of what it misses.

**4. B.** Taught in 'Which model is the real one? A registry', theory part 2. MLflow knows only where an alias points now, so `promote()` keeps the history itself, as a tag on each version (`... on, ... off, ... on` with times in UTC). With it, "which model last Tuesday?" is a lookup.
*Why not the others:* A: files are overwritten; the newest file says nothing about last Tuesday. C: stages are deprecated since MLflow 2.9, and they kept no history either. D: the page answers it with the tag.

**5. C.** Taught in 'A prediction service', theory part 5. The chance that one call is fast is 0.99; that all five are fast is 0.99 × 0.99 × 0.99 × 0.99 × 0.99 = 0.951; so at least one is slow in 1 − 0.951 = 0.049, about 5 pages in 100. Jeffrey Dean and Luiz André Barroso called this *The Tail at Scale*: the more services a page calls, the more often the slowest one decides.
*Why not the others:* A: slow answers do not cancel out; the page waits for the slowest call. B: that would be true for one call only. D: that would need each call to be slow about one time in eight.

**6. B.** Taught in 'The Orbit console', theory part 1. The people who open an internal tool decide things with it, so it must show what they need to trust or doubt an answer: its source (chunks, SQL, period), the version (the stamp), how sure ("a chance, not a verdict", notes on filled-in values), the checks, the state of each part, and the time.
*Why not the others:* A: an answer nobody can trace is an answer nobody can defend. C: source code helps engineers, not Leo's team; the console shows facts about each answer. D: a light per tab is part of "which parts work", not all of it.

**7. A.** Taught in 'Online or batch?', theory part 3. At 198 new orders a day and 6.5 ms of CPU time each, the service uses about 1.3 s of processor time a day; the nightly run takes 3 seconds. So at Orbit's size the choice is made by freshness (can the night know the order?) and failure (what hurts more, stale or none?). Cost decides at scale, as the estimate for 100 million predictions shows.
*Why not the others:* B: 1.3 s a day is nothing; the service's 305 MB of memory is the bigger cost, and still small. C: starting Python costs about 3 s a night, cheap. D: the page compared them per 1,000 predictions for exactly that reason.

**8. D.** Taught in 'One feature, two codes: training-serving skew', theory part 1. The page produced the first source on purpose (miles, meters, a radius); the second is a joined table that changes (a rebuilt zip map); the third comes in a later phase (a recommender that only shows what it already ranks high).
*Why not the others:* A: those are about training a model, not about a gap between training and serving. B: those are failures of a service, which make noise; skew makes none. C: those are the silent mistakes of a training script ('Code review: find the bugs').

**9. C.** Taught in 'Threads, processes and async', theory part 8. The free-threaded build switches the GIL off, so threads truly run in parallel; the Python docs give roughly 5 to 10% on one thread in 3.14, a C extension that is not marked safe turns the GIL back on, and races such as the lucky `counter += 1` become real. Orbit stays on 3.12: `uv run python -VV` prints Python 3.12.16.
*Why not the others:* A: removing the GIL is the whole point of that build. B: there is no GIL at all in it, not eight. D: it is a separate, optional build; PEP 779 made it "officially supported but still optional" in 3.14.

**10. A.** Taught in 'Code review: find the bugs', theory part 3 (mistake 8 and its relative). ROC-AUC needs scores that rank the orders; `predict()` gives 0 or 1 at the threshold 0.5, and the model calls almost nobody late, so nearly every pair is a tie worth one half, and the AUC falls to about 0.5. `predict_proba(X)[:, 1]` is the right input.
*Why not the others:* B: shuffling the rows does not change a ROC-AUC. C: scoring the training rows is mistake 6, the opposite of a fix. D: labels of 0 and 1 are what `roc_auc_score` expects.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** Theory parts 2 and 5, with 'A prediction service' (part 3) and 'One feature, two codes: training-serving skew' (parts 2 and 6). The twin is fast and right today; tomorrow someone changes the training rule and forgets the twin, and the model is quietly served other inputs. Make the one code fast for one order, and the consistency check over all 96,470 orders proves it stayed the same.
*Why not the others:* B: passing today says nothing about the next change; that is why the guard test exists. C: the 4 ms is pandas' machinery set up for one row, not arithmetic; the same rules took 0.014 ms. D: letting callers compute the inputs is the skew of every caller, the first common mistake of 'A prediction service'.

**2. D.** Theory part 5. ρ = 100 ÷ 151 = 0.66; the rough rule gives 6.6 ÷ 0.34 = 19.4 ms against a measured mean of 18.76 ms. With equal gaps each request finds the worker free, so only the work shows. At 150 per second, ρ is about 0.99 and the line grows for the whole run.
*Why not the others:* A: the client was a third busy and sent 101.6 per second; at 400 per second it was the limit, not here. B: the service's own time stayed about 6.2 ms with every pattern. C: the service's garbage collector was checked in 'A prediction service' (tiny collections, none in the slowest runs); the wait is outside the service's own time.

**3. B.** Theory part 5. N = 100 ÷ (151 × 0.5) = 100 ÷ 75.5 = 1.32, rounded up to 2. One worker would be 66% busy, with p99 48 ms already measured and no room for a peak; for 200 per second the same formula gives 3, and four were measured at p99 36 ms.
*Why not the others:* A: one worker would be more than half busy (0.66). C: four is the choice for a peak of 200, not what the formula gives for 100. D: eight would leave each worker resting most of the time, which this page showed makes each answer slower.

**4. D.** Theory parts 3 and 5, with 'A prediction service' (part 7). The service's own time is our code inside one worker; it rose when the worker had less to do, both with fewer requests (50 per second) and with more workers sharing 100 per second. Throughput (most per second) grew with workers; latency at low load did not fall.
*Why not the others:* A: each worker is a separate process with its own GIL; that is why processes scale. B: `load_in_use()` runs once per worker at start, never per request. C: four workers use about 1.2 GB on a server with plenty of memory; nothing swapped, and the steps were slower, not paused.

**5. B.** Theory part 5, with 'Drill: an LRU cache' (parts 1 and 6) and 'Online or batch?' (part 4). The formula says misses dominate: with h unknown, a cache's gain is unknown. Product pages may repeat (the same product for many shoppers of one area) or not (each weight and promise differs); a request log must say. And a cache in one worker's memory is not shared with the other three.
*Why not the others:* A: only hits are fast; misses still cost the model and the features. C: a cache without a limit grows without end, and still cannot answer a question it never saw. D: a cache stores any key and value; the drill cached probabilities.

**6. A.** Theory part 6. Nygard's parts (context, decision, status, consequences), plus the alternatives with numbers and the conditions to change, as in Orbit's format. The old record stays when a new one supersedes it, so the history of decisions can be read.
*Why not the others:* B: without the alternatives and consequences, nobody can tell whether the reasons still hold. C: the code is in git; the record says why. D: one-sided and rewritten loses exactly what an ADR is for.

**7. C.** Theory part 5, with 'Which model is the real one? A registry' (part 8), 'A prediction service' (part 4) and 'Online or batch?' (part 2). The alias moves at once in the registry, but the service asked only at start, and the table is written once a night. The stamp in every answer and every row shows which version made it.
*Why not the others:* A: the service reads the model once, in its lifespan, not per request (loading takes about a second). B: the code names the alias, never a version number; that is the point of an alias. D: nothing in the service watches the clock.

**8. D.** Theory part 3, with 'Track every experiment' (part 5) and 'One feature, two codes: training-serving skew' (part 4). A six-order gap in a stormy spring and a bug that weakened the distance both met a summer in which the promise mattered far more. Only a measurement on months not used for choosing can tell luck from a better model.
*Why not the others:* A: without weight the list fell from 76 to 68 on the exam; weight helped there. B: the exam was computed the same way for every run; its period is what made the difference. C: choosing on the exam is exactly what both findings warn against.

**9. C.** Theory part 4, with 'A prediction service' (parts 5 to 7). Each of these looks before changing: a number for "slow", a realistic load, the split by Server-Timing, a look at the client, p50 against p99, and cores busy or utilization for the full resource. Only then change one thing and measure again.
*Why not the others:* A: workers add room, not speed at low load (part 5), and they do not help if the slowness is in the client. B: that is a change before a measurement, and a second code. D: the thread pool answered 51 per second against 146: measured worse for this service.

**10. C.** Theory part 3, with 'Which model is the real one? A registry' (part 4), 'Tests for machine learning code' (part 6), 'Online or batch?' (part 2) and 'One feature, two codes: training-serving skew' (part 7). `(0.1 + 0.2) + 0.3` is `0.6000000000000001` and `0.1 + (0.2 + 0.3)` is `0.6`: the order of a sum moves the last digit. A tolerance far below any real difference lets the checks catch every skew and ignore this noise.
*Why not the others:* A: the model has no random step (split by date, `lbfgs` solver); three trainings got the same AUC and 76. B: an exact comparison is no slower than one with a tolerance. D: joblib stores the numbers as they are; rebuilt from the snapshot, version 1 had the same bytes, to the last bit ('Which model is the real one? A registry').

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud.

#### 1. Your model service is too slow. How do you find out why?

Say the method in one sentence, then walk it with examples: "I measure before I change anything, and I change one thing at a time."

- **Define slow.** Which number, for whom, since when, against which target? p50 or p99, requests per second, one endpoint or all. For the checkout: the slowest answers, because a shopper feels her own wait.
- **Reproduce with a realistic load.** Real users arrive at random moments, so I test with an open loop at the real rate, not one request after another: our service had p99 11.90 ms with equal gaps and 48.21 ms with random gaps at the same 100 per second. If it is slow only for some users, I find what those requests share.
- **Split the time, and check the client.** The service writes Server-Timing (features 4.1, model 1.7, answer 0.1 ms; FastAPI 0.3 ms; the rest outside). Before blaming the service I check the measuring side: our slowest request was the load script's own garbage collector, and at 400 per second our sending script, not the service, was the limit.
- **p50 against p99.** A slow p50 means too much work per request: here the feature step, 4 ms of pandas machinery for one row. A slow p99 with a good p50 means waiting: a queue near full utilization, a cold start (35 ms before we added a warm-up), the garbage collector, a resting processor (18 ms instead of 8), another program on the server.
- **The full resource.** Cores busy for each process (1.0 means it calculates all the time; our service holds the GIL, so one process does one order at a time), utilization against capacity (100 ÷ 151 = 0.66 for one worker), memory, connections, and anything it waits for.
- **One change, the same test, keep or undo.** Our examples: a warm-up (35 → 7.8 ms), `async def` instead of the thread pool (146 against 51 per second), one math thread per process (17.9 → 2.4 s of CPU time for the nightly job). Then I write the decision down with its numbers.
- **What I would not do first:** add threads, add hardware, or rewrite code by guess.

#### 2. The service must answer a hundred requests per second. What would you measure first, and what would you change?

- **Requirements:** average or busiest minute (Black Friday was more than five times a normal day), the p99 target, what happens without an answer (0.3 s, then no warning), how often questions repeat, which orders already exist.
- **Measured:** one worker takes at most 151 per second; at 100 random arrivals per second it is 66% busy, p99 48 ms; at 130, p99 101 ms; at 150 the line never ends. Two workers 287, four 509 per second.
- **Estimate:** N = λ ÷ (μ × ρ_target) = 100 ÷ (151 × 0.5) = 1.32, so 2 workers; for a peak of 200, 3, and I would run 4 (measured p99 36 ms at 200); 305 MB and a core each.
- **Bottleneck:** processor time per request in one process; two thirds of it the feature step.
- **Changes in order:** workers (cheap, measured, room not speed); the feature step made fast in the shared code (two thirds of the work; must pass the consistency check); `/predict/batch` for pages with many products; the nightly table for orders that exist; a cache only after a request log shows repeats. Not threads.
- **Check:** the same open-loop test before and after, three runs, a pass line written first. **Watch:** rate, p50, p99, timeouts, utilization per worker, the model version; a health-check timeout above the p99.

#### 3. Why can more worker processes not make one answer faster?

- **Throughput and latency are different numbers.** One request is computed by one worker, from start to end; a second worker does not help with it. Workers raise how many requests can be computed at the same time (151, 287, 509 per second with 1, 2, 4).
- **They shorten waiting, not work.** Near full utilization, a second worker removes the line, and the p99 falls. At low load there is no line to remove.
- **They can even make answers slower at low load:** on our server, four workers at 100 per second each rested most of the time, and the service's own time rose from 6.2 to 11.7 ms; the likely cause is the processor lowering its clock when idle.
- **To make one answer faster,** make the work smaller: the feature step for one order, in the shared code.

#### 4. What is an architecture decision record, and what would yours for this service say?

- **What:** a short, numbered record of one decision, kept with the code (Michael Nygard, 2011): context, decision, status, consequences; ours adds the alternatives, what was measured and what would change it. Never rewritten: a new record supersedes it.
- **Ours ([0004](../../docs/decisions/0004-late-delivery-service-on-raw-orders.md)):** one FastAPI service that takes raw orders and computes the inputs with the training code; `async def`; the champion loaded once with a local fallback; worker processes for more traffic; a nightly table for orders that exist.
- **Alternatives with numbers:** inputs from the caller or a fast second code (the skew lab: miles, meters, a radius, nothing crashed); the thread pool (51 against 146 per second); online for everything (20.3 s and 6,456 ms of CPU time per 1,000 against 0.009 s and 3.3 ms in batch).
- **Bad consequences:** the training code is two thirds of every request; workers do not make answers faster; 305 MB per worker; a new champion only at restart; `/health` waits behind the queue.
- **What would reopen it:** a p99 target the workers cannot meet; more than one machine; a request log with repeats; inputs that change by the minute.

#### 5. Walk me through what happens to one request, and where its time goes.

- The client sends the order as JSON over a kept connection; uvicorn reads the HTTP request; FastAPI finds `POST /predict` and Pydantic checks the order (types, ranges from the data limits, no unknown field): 0.02 ms, or a 422 with every problem.
- `item_rows()` looks up the map positions of the zip code areas (0.27 ms); the training code's `features_from_items()` computes distance, weight and promised days (3.55 ms in-process, 4.1 to 4.2 ms in the service); the pipeline fills, scales and scores (1.7 to 1.8 ms); the answer gets the probability, the inputs, notes and the stamp (0.12 ms).
- FastAPI turns it into JSON, the middleware adds Server-Timing, uvicorn writes it back: about 0.3 ms in FastAPI and 1.65 ms outside. One request after another: p50 8.10 ms, p99 9.65 ms.
- The model was loaded once, at start, from the registry or its local copy, SHA-256 checked, with a warm-up so the first customer does not pay 35 ms.

#### 6. What did not go as planned in this project?

- **Luck of the summer:** the spring winner of the sweep lost on the summer exam (68 against 76), and a bug (distance in miles) raised the summer AUC to 0.7740 while it lowered spring validation from 0.6604 to 0.6284; the product kept the course model, and I learned to distrust a better exam score.
- **The database is not a data version:** parallel sums gave three model files from three trainings with the same AUC; I added snapshots named by their hash and tolerances everywhere.
- **Measuring tools lie:** the slowest request was the load script's garbage collector; at 400 per second the sending script was the limit. And two things are still unexplained (the resting slowdown's cause, a slower prediction inside the console), and I say so.

<!-- nav:start -->
**Previous:** [126 · Code review: find the bugs](126-code-review-find-the-bugs.md) · **Next:** [128 · Grain, facts and dimensions](../phase-12-data-modeling/128-grain-facts-and-dimensions.md) · [Phase 11: Ship the first model](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 36 iterations)
<!-- nav:end -->
