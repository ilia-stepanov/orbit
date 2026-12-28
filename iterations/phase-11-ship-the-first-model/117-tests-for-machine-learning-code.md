# 117 · Tests for machine learning code

`Platform` · `Build` · [Phase 11: Ship the first model](README.md) · 30 minutes

**Goal:** give the late-delivery model the three kinds of test that work for a model, since the exact-answer tests of 'Test the pipeline' do not: tests on its **data** (measured on the real shop, with honest limits for the oddities it really has), tests on its **training code** (on made-up orders whose rule we know), and tests on the **behavior** of the finished model (which way its probability moves, what must not move it, and the lowest exam score we accept). Plant thirteen realistic bugs to prove the tests catch them, measure how long each group takes, and put them into the check that runs before every change.

**You will learn:** why a test that pins an exact output breaks on a model, measured; what a data test, a smoke test and a behavior test are, with our examples; how to choose a limit from a measurement instead of a guess (the share of impossible distances, the late share, the floor of the exam AUC from its bootstrap range); how made-up data with a known rule tests a training function, and why a model must learn nothing from shuffled labels; directional, invariance and minimum-functionality tests; what a flaky test is, and how fixed seeds, enough data and tolerances keep a test steady (the same rows in another order moved the weights by less than 0.000000000000001); mutation testing on a model: which of 13 planted bugs the older 112 tests missed; why a skipped test must not count as a passed one; and how the tests join the gate of 'The eval harness and the gate'.

**Words you need first:**

- **Terminal, uv:** the terminal is the text window where you type commands; **uv** is the tool that installs Python and the libraries the project needs, and `uv run ...` runs a command with them ('Setup and first LLM call'). All commands on this page run in the project folder, `~/orbit`.
- **Test, pytest, fixture:** a **test** is a small program that runs your code on an input whose right answer you know and complains if the answer differs; **pytest** is the tool that finds and runs them (`uv run pytest`); a **fixture** is a function marked `@pytest.fixture` that prepares something tests need ('Test the pipeline').
- **The late-delivery model, the exam, Leo's list:** a scikit-learn **pipeline** (fill the missing values with the training medians, put the three inputs on one scale, a logistic regression) trained on the 77,867 orders bought before 1 June 2018 and scored on the **exam**, the 18,603 orders of June to August 2018, 672 of them late ('The first model, end to end'). Its inputs are `distance_km` (seller to customer), `weight_kg` and `promised_days`. **Leo's list** is the riskiest 5% of the exam, 930 orders over 90 days; it holds 76 late ones ('The threshold is a business decision').
- **ROC-AUC, bootstrap:** ROC-AUC is the chance that a random late order gets a higher probability than a random on-time order: 0.5 is a coin, and the model scores 0.7343 ('ROC-AUC by hand'). A **bootstrap** draws many new exams of the same size from the exam itself, with replacement, to see how far a score moves by luck ('Is the difference real?').
- **Settings, train():** `Settings` holds every choice of a training run in one frozen dataclass; `train(settings, orders)` splits the orders by time and fits the pipeline; it takes the orders as an argument, so a test can pass made-up ones ('Python that other people can read').
- **Seed:** the starting number of a random number generator; the same seed gives the same "random" numbers ('Randomness you can repeat').

> **From Olu, engineer on call:** When a web server breaks, it crashes and I get an alarm. When a model breaks, nothing crashes: it keeps giving numbers between 0 and 1, and we find out weeks later that Leo's team called the wrong customers. Before the late-delivery model becomes a service, I want checks that fail loudly when its data or its training goes wrong, and I want them to run by themselves before every change, not when someone remembers.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read why exact tests fail on a model, the three kinds that work, and how they were checked | 5 min |
| [Practice](#practice) | Measure the real data, run and time the three groups, plant a bug, run the check | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Two come from 'Python that other people can read', whose functions the tests call; three from 'Test the pipeline' and two from 'The eval harness and the gate', the testing and the gate this page extends; one each from 'Leakage: when the answer hides in the data', 'Drill: metrics from a blank file' and 'ROC-AUC by hand'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 117` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **test** is a small program that checks another program; the **exam** is the 18,603 orders of June to August 2018 that the late-delivery model never saw while learning; **ROC-AUC** is the chance that a random late order gets a higher probability than a random on-time order.

**1.** *(review: 'Python that other people can read')* `train(settings, orders=None)` loads the orders from the database when `orders` is None, and otherwise uses the orders it is given. Why was it written that way?

- A. To make training faster on the real data
- B. So that a test can pass a few made-up orders and train the whole model without a database
- C. Because the database can only be read once
- D. So that two models can be trained at the same time

**Your answer:**

**2.** *(review: 'Python that other people can read')* `Settings(alpha=-1.0)` (a negative penalty) raises `ValueError: alpha must be 0 or more` at once. Where does that check live, and why there?

- A. In `__post_init__`, the method a dataclass calls right after filling its fields: a wrong value stops the run before any data is loaded, with a message that says why
- B. In scikit-learn, which checks every setting when the model is fitted
- C. In the database, which refuses negative numbers
- D. Nowhere: Python checks type hints by itself

**Your answer:**

**3.** *(review: 'Test the pipeline')* A fixture is written `@pytest.fixture(scope="module")`. What changes compared with the default?

- A. It runs before pytest itself starts
- B. It runs again for every test, but faster
- C. It runs once for the whole file and every test of the file shares what it returned: good for something slow and read-only, but tests can then disturb each other
- D. It can only be used in `conftest.py`

**Your answer:**

**4.** *(review: 'Test the pipeline')* That page compared the three kinds of pipeline test with a bicycle factory. Which kind is "inspect every bicycle that leaves the factory"?

- A. A unit test: one function on one small input
- B. An integration test: a whole run through the command line
- C. A data test: a rule checked on the real output after every run, which also catches what nobody thought of when writing the tests
- D. A type check: comparing calls with hints

**Your answer:**

**5.** *(review: 'Test the pipeline')* Why did that page prefer a test with **one reason to fail**?

- A. pytest runs only one assert per test
- B. Tests with one assert are always faster
- C. A test can only fail once per run
- D. When it goes red, its name tells you what broke without reading the code; a test that checks ten things fails for ten reasons and its name explains none

**Your answer:**

**6.** *(review: 'The eval harness and the gate')* The assistant words the same right answer differently from run to run. How do the code checks of the exam test such answers?

- A. They check properties, not exact text: does the answer contain the number, cite a label that was given, decline when it must, leak nothing; any wording that does those things passes
- B. They compare every answer with a saved answer, word for word
- C. They skip the answers that change
- D. They ask the model five times and keep the most common text

**Your answer:**

**7.** *(review: 'The eval harness and the gate')* The gate allows the grader's scores to fall by 2 cases of 50, but allows no new leak at all. Why the difference?

- A. Leaks are easier to measure than correctness
- B. The grader is always right, so it needs no slack
- C. Two cases of 50 is the most a gate can allow
- D. Slack goes where the measurement is noisy (the grader's marks move by luck); none where a single case is already a failure (one leaked secret is one too many)

**Your answer:**

**8.** *(review: 'Leakage: when the answer hides in the data')* Promised days alone, used as a score, gave ROC-AUC 0.2556 on the summer exam, which means 0.7444 read upside down, but only 0.4841 on the training orders. What did that page conclude?

- A. Promised days should be the only input of the model
- B. The exam was computed wrongly
- C. In the summer of 2018, short promises happened to be the best single sign of lateness; one good period is not a model
- D. An AUC below 0.5 always means a leak

**Your answer:**

**9.** *(review: 'Drill: metrics from a blank file')* That page checked its tests against ten planted bugs, one at a time (`>` instead of `>=`, no `np.asarray`, ranks without averaging, ...). What was the point?

- A. To make the tests run faster
- B. To prove that the tests catch real mistakes: each planted bug must make at least one test fail, or a test is missing
- C. To find bugs in scikit-learn
- D. To count how many bugs a candidate makes on average

**Your answer:**

**10.** *(review: 'ROC-AUC by hand')* Every probability of the late-delivery model is replaced by its square (0.3 becomes 0.09). What happens to the exam ROC-AUC?

- A. It falls, because the probabilities got smaller
- B. Nothing: squaring keeps the order of numbers between 0 and 1, and the AUC depends only on the order (who ranks above whom)
- C. It doubles
- D. It becomes 0.5

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Why tests that pin exact answers break on a model, the three kinds of test that work, how each limit was chosen from a measurement, what makes a test flaky, how the tests were checked by planting bugs, and how they joined the check before every change. Every new word is explained the first time it appears. The numbers come from runs on our server on 27 December 2026 (Python 3.12, scikit-learn 1.10, pandas 3); each command is in the practice or in [`labs/117-tests-for-machine-learning-code/`](../../labs/117-tests-for-machine-learning-code/).

### 1. Why exact answers do not work for a model

'Test the pipeline' tested Orbit's orders pipeline with **exact-output tests**: tests that compare an output with one fixed right value. Twenty good rows and one repeated row must give exactly `(21, 20, 1)`: 21 in, 20 good, 1 rejected. For a pipeline that is right, because every row has one right answer.

A model has none, for three reasons:

1. **No right answer per order.** The model gives a probability, not a verdict, and it is wrong about many orders on purpose: it puts 76 of the 672 late exam orders on Leo's list and misses the other 596. "The probability for this order must be 0.320" says nothing about whether the model is good.
2. **Harmless changes move every number.** We trained the model three ways that break nothing and scored each on the same exam (`flaky.py`, experiment 1):

| Training run | Exam AUC | Probability for the made-up order to Recife | Largest change of any exam probability |
|---|---|---|---|
| the model of the course | 0.734282 | 0.3198 (printed as 0.320) | 0 |
| exam cut one day earlier (31 May) | 0.734020 | 0.3190 (printed as 0.319) | 0.0011 |
| alpha 0 instead of 1.0 | 0.734308 | 0.3199 (printed as 0.320) | 0.0003 |

A test `assert auc == 0.734282` fails on the second line, and `assert round(recife, 3) == 0.320` too, although the model is as good as before. New orders every night, a new version of scikit-learn or a new setting would make such tests red all the time, and a test that is red for no reason gets switched off.
3. **The dangerous bugs are silent.** Train on labels that are shuffled against the rows, and the model still gives a probability between 0 and 1 for every order. Nothing crashes. Only its rule is gone.

Think of a weather forecast. You cannot test that tomorrow's forecast says exactly 23 °C. You can test that the thermometers work and report sensible values (the data), that the forecasting method finds the rule in a made-up world where you know the rule (the training code), and that the forecasts behave sensibly: more clouds give a higher chance of rain, the name of the town does not change the forecast, and over a season it beats "always say the average" (the behavior). Those are the three kinds of test of this page.

### 2. Three kinds of test, and where they live

| Kind | What it checks | Data it uses | File | Tests | Time (median of 5) |
|---|---|---|---|---|---|
| **Data test** | what comes in: columns and kinds of values, one row per order, labels 0 or 1, a believable late share, inputs inside physical limits, a split by time without overlap | the rules on made-up orders; the real shop | [`tests/test_delivery_checks.py`](../../tests/test_delivery_checks.py); first 2 tests of [`tests/test_delivery_data_and_behavior.py`](../../tests/test_delivery_data_and_behavior.py) | 18 + 2 | 1.51 s |
| **Training-code test** | that training runs, learns a rule that is there, learns nothing when there is none, gives the same model twice, saves and loads, stops loudly on wrong settings | made-up orders from a known rule | [`tests/test_delivery_training.py`](../../tests/test_delivery_training.py) | 14 | 1.69 s |
| **Behavior test** | what the finished model does: which way it moves, what must not move it, the lowest exam score accepted | the real shop and the real exam | the other 10 tests of [`tests/test_delivery_data_and_behavior.py`](../../tests/test_delivery_data_and_behavior.py) | 10 | 3.15 s for its 12 |

The first two files need no database and run anywhere. The third reads the shop (only reads) and is skipped when PostgreSQL cannot be reached, as every database test of the project is, unless the check before a change asks for it (part 8). The times are pytest's own, median of 5 runs; about 1.3 s of each is the start-up (importing pandas and scikit-learn: `pytest --collect-only` on the first file took 1.29 s). The tests themselves take a few tenths of a second; the slowest single step is loading the 96,470 real examples once for the third file, 1.48 s.

The rules and limits themselves are product code, in [`src/orbit/models/delivery/checks.py`](../../src/orbit/models/delivery/checks.py): a service or a nightly job can run the same rules on its own input later. Each function returns a **list of problems** (empty when all is well) instead of raising, as `check_output()` of 'Test the pipeline' did: a test asserts that the list is empty, a command prints it.

**No new marker.** pytest can **mark** tests (a label such as `@pytest.mark.gpu` that lets you run or leave out a group: `pyproject.toml` marks GPU tests and leaves them out by default). We measured instead of guessing: the slowest new file takes 3.15 s, so no test of this page is slow enough to deserve a `slow` marker, and `pyproject.toml` did not change.

### 3. Data tests: limits measured, oddities written down

`uv run python -m orbit.models.delivery.checks` measures the real examples and then runs every rule. What it measured:

| Number | Real shop | The rule's limit, and why |
|---|---|---|
| orders | 96,470 | at least 90,000: a broken join or filter loses thousands; the shop only grows |
| repeated `order_id` | 0 | none: one row per order |
| labels | 0 and 1 | only 0 or 1 |
| late share | 6.77% (months: 0.75% in October 2016 to 18.96% in March 2018) | between 3% and 12%: wide, because months vary that much; a flipped label (93%) or a label that is always 0 falls far outside |
| missing distance / weight / promised days | 476 / 16 / 0 | at most 1% of each |
| distance | 0 to 8,678 km; 4 orders above 4,500 km | physical limit 0 to 4,500 km |
| weight | 0 to 184.4 kg; 6 orders of 0 kg | physical limit 1 gram to 300 kg |
| promised days | 3 to 156 | 1 to 200 days |
| promised day before the purchase / delivered before bought | 0 / 0 | none |

**Physical limits.** The farthest points of Brazil, Monte Caburaí in the north and Chuí in the south, are 4,398 km apart by the haversine formula of `features.py` (`distance_km(5.27, -60.21, -33.75, -53.39)`). No order inside Brazil can be farther, so the limit is 4,500 km. A parcel weighs more than nothing, so the lower weight limit is 1 gram.

**The real oddities, and an honest limit.** The shop breaks both limits: 4 orders are farther than 4,500 km (8,678, 5,339, 5,339 and 4,792 km), and 6 weigh 0 kg. The far ones come from map positions: a zip code area's position is the average of its rows in `geolocation`, and 11 of the 19,015 areas have an average outside Brazil's box of latitude −34 to 6 and longitude −74 to −34 (we counted with one SQL query, `select count(*), sum((lat not between -34 and 6 or lng not between -74 and -34)::int) from (select geolocation_zip_code_prefix, avg(geolocation_lat) lat, avg(geolocation_lng) lng from geolocation group by 1) z`). What should a test do with them?

- "No order outside the limits" fails today, on data we cannot fix in a test. A test that is red from the first day is ignored.
- "Anything goes" misses the day a bug makes thousands of distances impossible.
- So the rule allows a small **measured** share: at most 0.01% of the orders outside the limits, per input. The real 4 of 96,470 is 0.004%, and 6 is 0.006%: both pass. Twice as many fails. The comment next to the limit says what was measured and why.

Two more date oddities are measured and printed but not checked: 165 orders were handed to the carrier before they were bought, and 23 were delivered before they were handed to the carrier. The model uses neither date, so no rule guards them; a rule that guards nothing the model uses is noise.

**A data test on the split.** `check_split()` checks that no order is in both parts, that no order is lost or added, and that every training order is older than every exam order: the exam is the future. The test of the training code (part 4) runs it on the parts that `train()` really used.

**The test that found a bug in the checks.** Each rule is tested on 2,000 made-up orders, first clean (no problem may be reported) and then with one problem planted at a time: 11 kinds, from repeated orders to dates left as text. The first run gave `1 failed, 17 passed`: with dates as text, `check_examples()` crashed with `AttributeError: Can only use .dt accessor with datetimelike values` instead of reporting. The rules after the kind check computed with values of the wrong kind. Now the function stops after the kind check when it found a problem.

### 4. Training-code tests: a made-up world with a known rule

The real orders cannot tell whether the training code is right, because nobody knows the rule behind them. **Synthetic data** can: data made up by a program from a rule we chose. [`synthetic.py`](../../src/orbit/models/delivery/synthetic.py) draws orders that look like the shop's (distance around 450 km, weight around 0.8 kg, 5 to 44 promised days, bought between January and August 2018) and decides each label with a known rule:

> logit = −4.2 + 1.2 × (distance ÷ 1,000) − 0.12 × (promised days − 24)
>
> probability of late = 1 ÷ (1 + e^(−logit))

Read it out loud: "the score starts at minus 4.2, rises by 1.2 for each thousand kilometers, and falls by 0.12 for each promised day above 24; the probability is one divided by one plus e to the minus score", the S-curve of 'Logistic regression by hand' (e ≈ 2.718). **Worked example:** an order of 450 km with 24 promised days: logit = −4.2 + 1.2 × 0.45 − 0 = −3.66, probability 1 ÷ (1 + e^3.66) = 1 ÷ 39.9 = 0.025. An order of 2,000 km with 10 promised days: −4.2 + 2.4 + 1.68 = −0.12, probability 0.47. About 7.4% of the made-up orders are late, near the shop's 6.8%. Weight plays no part in the rule, on purpose.

On that world the tests check (numbers from one seed each, the seed written in the test; `flaky.py`, experiment 5, prints them):

- **Smoke test.** A **smoke test** checks only that the code runs from start to end without an error and gives answers of the right shape, as an electrician switches a new circuit on and checks that nothing smokes. Ours trains on 500 made-up orders, with holes in distance and weight, and checks that every exam order gets a finite probability strictly between 0 and 1. It takes 0.08 s.
- **It learns what is there.** On 20,000 made-up orders (12,657 train, 7,343 exam, 522 late), the model's exam AUC is 0.8469, and the rule itself, the best any model could do, scores 0.8471. The test asks for more than 0.80 and within 0.01 of the rule; it also checks the signs of the weights (+0.74 for distance, −1.40 for promised days) and that weight stays near 0 (0.046).
- **It learns nothing when nothing is there.** Shuffle the labels against the rows: the exam AUC was 0.5181; with labels that ignore the inputs (`signal=False`), 0.5002. The test asks for 0.5 ± 0.05. A model that "learns" from shuffled labels has a leak: a column that carries the answer, or rows that share it.
- **The fill values come from the training orders only.** The medians that fill the holes must equal the medians of the training part, not of all orders; otherwise the exam leaks into training ('Leakage: when the answer hides in the data').
- **The exam stays in the future.** `check_split()` on the parts `train()` returned.
- **The settings are used.** alpha 1,000 instead of 1.0 shrank the sum of the weights from 2.11 to 0.16.
- **The same data and settings give the same model** (part 6 says how close is "the same"), and the made-up orders themselves repeat for a seed.
- **Saving and loading gives exactly the same predictions**, bit for bit, and keeps the names of the inputs.
- **Wrong input stops loudly:** an input the orders do not have raises `KeyError` naming it; a cut date after all the orders raises `ValueError: ... leaves one part empty`; training orders that are all on time raise scikit-learn's error about a single class.

### 5. Behavior tests: what the finished model must do

A **behavior test** checks what a trained model does, not how it was built. The CheckList paper (Ribeiro, Wu, Guestrin and Singh, ACL 2020) named three types for language models; they fit ours. Every size was measured by [`behavior.py`](../../labs/117-tests-for-machine-learning-code/behavior.py) on the 18,525 exam orders with a known distance, and every test asks for about a third of the measured size, so that a model trained on new data still passes and a model whose rule broke fails.

**Directional expectations:** change one input, and the probability must move one way.

> effect = probability after the change − probability before

| Change, for every exam order | Median effect | Smallest to largest | The test asks |
|---|---|---|---|
| 5 more promised days | −0.0190 | −0.0679 to −0.0015 | every order down, median below −0.006 |
| 5 fewer promised days | +0.0238 | +0.0020 to +0.0677 | every order up, median above +0.008 |
| 1,000 km farther | +0.0922 | +0.0051 to +0.2082 | every order up, median above +0.03 |
| 10 kg heavier | +0.0146 | +0.0012 to +0.0431 | (no test: see below) |

Worked example of the first line: an order with probability 0.100 gets 0.078 with five more promised days; the effect is 0.078 − 0.100 = −0.022, a little more than the median, because most exam orders start lower than 0.100 (the S-curve moves small probabilities less). We wrote tests only where Orbit knows which way the world goes: a longer promise gives the carrier more time, a longer trip takes more time. For weight we have no such knowledge (a heavy parcel may travel more slowly, or be handled with more care), so a test would pin the model's habit, not a truth. A directional test checks the model's rule, not the world: on the summer exam, short promises mattered so much that promised days alone beat the model ('Leakage: when the answer hides in the data'), and the model trained without distance scored 0.7410, more than with it.

**Invariances:** things that must not change the answer. Each was measured with a largest change of exactly 0, and is tested with a tolerance of 1e-12: other ids, customer and purchase time (the model must not read them; if it did, it could learn "this customer" instead of "this kind of order"); the columns in reverse order; the rows shuffled; one order alone instead of in a batch of 50 (what a service does). And one gram more moves the probability by less than 0.0001.

**Minimum functionality:** the lowest score we accept, written down before the run, as the gate of 'The eval harness and the gate' writes its rules. `checks.py` holds them as `FLOORS`:

- **The floor of the exam AUC is 0.70.** The model scores 0.7343. A bootstrap of the exam (1,000 new exams of 18,603 orders drawn with replacement, seed 0) gave a 95% range of 0.7178 to 0.7509, and the lowest draw 0.6971; 1 draw of 1,000 fell below 0.70. A floor inside the range (say 0.72) would fail on a perfectly normal new month; a floor far below (say 0.55) would let a broken model through. 0.70 sits a little below the range and far above a coin.
- **The floor of Leo's list is 50 late orders of 930.** Bootstrap range 60 to 92, lowest draw 50; a list chosen at random catches about 33.6 (930 × 672 ÷ 18,603).
- **And above a model that knows nothing:** AUC above 0.6 and a list that catches more than 1.5 times the random 33.6 (it catches 76, 2.26 times).

What the floor catches, and what not (`behavior.py`, the model trained without each input):

| Model | Exam AUC | Leo's list | The floor test |
|---|---|---|---|
| all three inputs | 0.7343 | 76 | passes |
| without promised days | 0.4140 | 44 | fails |
| without weight | 0.7309 | 68 | passes |
| without distance | 0.7410 | 128 | passes |

A floor is a blunt tool: it catches a model that lost its most important input, not one that lost a weak input. That is why the behavior tests also check that every input has a weight above 0.01 (part 7 shows that test catching a bug the floor missed).

### 6. Flaky tests, seeds and tolerances

A **flaky test** passes and fails on the same code. pytest's documentation calls a test flaky when it "exhibits intermittent or sporadic failure" and seems to behave differently from run to run for no reason. Its usual causes: randomness without a fixed seed, the clock, the order of rows or of tests, threads, the network, and, in pytest's words, "overly strict assertions" on decimal numbers. A flaky test is worse than none: people learn to press "run again", and then a real failure is pressed away too. Three experiments of `flaky.py` show where model tests get flaky, and the fix for each.

**Luck in a score: seeds and enough data.** "A model trained on shuffled labels scores 0.5" is true on average, but one run is one draw. We trained on shuffled labels for 300 seeds:

| Made-up orders | Spread of the exam AUC | Seeds outside 0.5 ± 0.02 | outside ± 0.05 | outside ± 0.10 |
|---|---|---|---|---|
| 2,000 | 0.0434 | 193 of 300 | 77 | 5 |
| 20,000 | 0.0125 | 35 of 300 | 0 | 0 |

With 2,000 orders and a band of ± 0.05, a test with a new random draw each time would fail about one run in four (77 of 300) on correct code. The rule of 'Batches, noise and bumpy ground' says how much more data helps:

> spread with n orders ≈ spread with one order ÷ √n

Read it as "the spread of a score shrinks with the square root of the number of orders". Ten times the orders should divide the spread by √10 = 3.16: 0.0434 ÷ 3.16 = 0.0137; we measured 0.0125. So our tests use 20,000 orders (still 0.04 s to train), a band of ± 0.05 that no seed of 300 left, **and** a fixed seed, so each test gives the same answer on every run. The seed makes the test repeatable; the band makes it right, so that a new seed, or a new version of NumPy that draws other numbers, would not make it fail.

**Decimal numbers: tolerances.** Trainings on the same rows in the same order gave bit-identical weights, also with the math libraries limited to one thread. The same rows in another order moved a weight by about 5e-16 (0.0000000000000005; 4.4e-16 to 6.1e-16 over our runs of the script, so even the size of the difference is not fixed): a computer adds decimal numbers with rounding, and the order of a sum changes the last digit. So "the same model" is tested with `np.testing.assert_allclose(..., rtol=1e-9, atol=1e-12)` (equal up to a billionth of the value, or 0.000000000001), not with `==`. A loader that one day forgot its `ORDER BY` would otherwise turn every determinism test red without any bug. The one exception is saving and loading, where we do want bit for bit: the file holds the same numbers.

**The clock: no timing asserts in tests.** In three runs of `flaky.py` (30 fits each), splitting and fitting the real model took 55 to 80 ms; in 'Python that other people can read' the same fit took 112 ms in one run and 162 ms in the next, because the server is shared. A test `assert fit_seconds < 0.1` would pass today and fail on a busy day. Speed is measured in labs and benchmarks, with medians of several runs, never asserted in the check before a change.

### 7. Do the tests catch bugs? Plant them

A test that never fails proves nothing. **Mutation testing** checks the tests by breaking the code on purpose ('Test the pipeline', 'Drill: metrics from a blank file'). [`mutants.py`](../../labs/117-tests-for-machine-learning-code/mutants.py) plants 13 realistic bugs in the model's code, one at a time, in a separate Python process (no file of the project changes), runs the model's tests, and lists the failed ones. A bug that no test notices **survives**. None of the 13 crashes the program.

| Planted bug | Data tests | Training-code tests | Behavior tests | The 112 older tests |
|---|---|---|---|---|
| label flipped (1 means on time) | late share 93% | | directions, beats nothing | 4 fail |
| weight in grams, named kg | weight limit | | | 2 fail |
| promised days backwards (negative) | promised limit | | directions | 1 fails |
| a join loses promised days (all missing) | missing share | | directions, floor, every input used | 3 fail |
| haversine on degrees, not radians | distance limit | | directions, floor | 5 fail |
| random split inside `train()` | | exam in the future | floor | **survives** |
| fitted on all orders, the exam included | | fill values from training only | | **survives** |
| labels shuffled against the rows | | learns the rule, determinism | directions, floor | **survives** |
| training on a random 90% without a seed | | determinism, fill values | | **survives** |
| scaling step forgotten | | learns the rule, penalty used | every input used | 1 fails |
| holes filled with 0, not the median | | fill values from training only | | 1 fails |
| alpha 10,000 by a typo | | learns the rule | directions, floor | **survives** |
| `[:, 0]` instead of `[:, 1]` (probability of on time) | | learns the rule | floor, beats nothing | 1 fails |

The 112 older tests caught 8 of the 13; the five they missed are all mistakes in **training**, the kind that never crashes. With the tests of this page, all 13 are caught. The first run also taught us something: the random split was caught only by accident (by tests about row order and cut dates), so we added the direct test "the exam stays in the future". Three more lessons from `behavior.py`, which measured two of the broken pipelines. The alpha typo dropped the exam AUC to 0.6287 and shrank the effect of five promised days from −0.0190 to −0.0023: the floor and the directional tests both saw it. The forgotten scaling step did almost no harm (AUC 0.7344, the same 76 on Leo's list); it was caught by "every input is used" only because the weight of distance is then counted per kilometer (0.00085, below the 0.01 the test expects for scaled inputs) and by two tests on made-up orders. A caught bug is not always a harmful one, and a test that pins a form (three steps, scaled inputs) says so in its name. And the leak "fitted on all orders" was caught by exactly one test: one test is enough, if it is the right one.

### 8. Into the check before every change

'The eval harness and the gate' built the check that runs before every change: `scripts/eval_gate.sh`, which a **pre-push hook** (a script git runs by itself before every `git push`, which stops the push when it ends with a status other than 0) can run. The model's tests join it in two pieces:

**[`scripts/check_model.sh`](../../scripts/check_model.sh)**, the model's own check:

1. It checks that the shop's database answers (0.2 s). If not, it stops with **exit status** (the number a program gives back when it ends) **2**, "cannot decide", as the gate does when the model server is down.
2. It runs ruff, the linter and formatter check, on the model's code and tests (0.07 s).
3. It runs every test of the model, `tests/test_delivery_*.py`, with `ORBIT_REQUIRE_DB=1`: 156 tests in 10.6 s (median of 5), the 112 older ones taking 8.4 s of it. Status **1** if any fails.

`ORBIT_REQUIRE_DB=1` matters. A database test that cannot reach the database is **skipped** (pytest marks it `s` and goes on), and a skipped test counts as "not failed". On a computer where the database is down, the check would say "passed" without running the data and behavior tests at all: a seat belt that is not buckled. With the variable set, the fixture of the database tests fails instead of skipping (pytest shows each such test as an error, `E`, and ends with status 1). `scripts/check_model.sh --no-db` runs without the database on purpose, and `-rs` makes pytest list every skipped test with its reason at the end, so a skip is never silent.

**`scripts/eval_gate.sh` runs it first.** One line was added before the gate checks the model server: `scripts/check_model.sh`. The model's check is cheap and needs no graphics card, so it goes before the exam of the assistant, which takes minutes; if it fails, the gate stops with its status (1 or 2) and the exam never starts. So the hook of 'The eval harness and the gate', `exec scripts/eval_gate.sh --quick`, now runs the model's tests before every push, with no change to the hook. A team without the model server running can use a hook that runs only `scripts/check_model.sh`. On a day when the database is stopped on purpose, `ORBIT_GATE_NO_DB=1 scripts/eval_gate.sh --quick` passes `--no-db` on to the model's check: the database tests are skipped and listed, and the exam of the assistant still runs. We did not install any hook; practice step 5 shows how, and you decide.

What runs where, as the team grows: the tests on made-up orders need nothing but Python, so they could run in a hosted CI service (continuous integration: a server that runs the checks on every change, 'The eval harness and the gate') with `--no-db`; the data and behavior tests need the shop's data, so they run on our own server, as the gate does.

### 9. What tools do the same job

The rules of `checks.py` are a small version of what data validation libraries offer: **Great Expectations** and **pandera** describe the expected columns, kinds of values and ranges of a table and check every batch of data against them; dbt's tests (`unique`, `not_null`, `accepted_values`) do it inside the warehouse ('Test the pipeline'). Google's paper *The ML Test Score* (Breck, Cai, Nielsen, Salib and Sculley, IEEE Big Data 2017) lists "28 specific tests and monitoring needs" for a model in production, in four groups: features and data, model development, infrastructure, monitoring. This page covers the first three for our model; monitoring the model in production comes when it is in production.

### Key terms

| Term | Meaning |
|---|---|
| **Exact-output test** | A test that compares an output with one fixed right value, such as `(21, 20, 1)`; it breaks on a model, whose numbers move with every harmless change |
| **Data test** | A rule about the data a model learns from or is fed, checked on the real data: columns and kinds of values, one row per order, labels 0 or 1, values inside physical limits |
| **Physical limit** | A value no real example can pass: no two places in Brazil are more than 4,398 km apart |
| **Synthetic data** | Data made up by a program from a rule we chose, so that we know the right answer |
| **Smoke test** | A test that checks only that the code runs from start to end and gives answers of the right shape |
| **Behavior test** | A test of what a trained model does: directional expectations, invariances, minimum functionality |
| **Directional expectation** | A behavior test: change one input, and the output must move one way (5 more promised days, lower probability) |
| **Invariance test** | A behavior test: a change that must not move the output (another order id) |
| **Minimum functionality** | A behavior test: the lowest score accepted, written down in advance (exam AUC at least 0.70) |
| **Floor** | The lowest accepted score; chosen below the score's bootstrap range and far above a coin |
| **Flaky test** | A test that passes and fails on the same code, by luck: randomness, the clock, the order of rows, threads |
| **Tolerance** | How far a value may be from the expected one and still pass, such as 1e-9 |
| **Mutation testing** | Checking the tests by planting bugs one at a time; a bug no test notices survives |
| **Skipped test** | A test pytest did not run, for example because the database is down; it is not a passed test |

### Common mistakes

- Pinning a model's exact numbers (`auc == 0.734282`, a probability to three decimals). The next harmless change turns the test red, and a red test that means nothing gets switched off.
- Only testing that the output "looks right" (probabilities between 0 and 1). A model trained on shuffled labels passes that too.
- Data limits guessed instead of measured, or so strict that the real data fails them on the first day. Measure, write the measured value next to the limit, and allow the known oddities by a share.
- Testing the training code only on the real data. Nobody knows the real rule; on made-up data with a known rule you can check that the code finds it, and finds nothing in noise.
- Randomness in a test without a fixed seed, or with a band that one seed in four leaves. Fix the seed, and make the band wide enough for any seed.
- Comparing decimal numbers with `==`. Use a tolerance, except where you really expect bit for bit (saving and loading).
- Asserting speed in a test on a shared server. Measure speed in a lab, with medians.
- A floor chosen inside the bootstrap range (fails on a normal month), or far below it (passes a broken model).
- Directional tests for inputs whose direction nobody knows: they pin the model's habit, not a truth.
- Counting skipped tests as passed. A gate must fail, or say "cannot decide", when its database tests cannot run.
- Never checking the tests themselves. Plant bugs; a test that never goes red proves nothing.

### Read more

- M. T. Ribeiro, T. Wu, C. Guestrin, S. Singh, [*Beyond Accuracy: Behavioral Testing of NLP Models with CheckList*](https://aclanthology.org/2020.acl-main.442/), ACL 2020: minimum functionality, invariance and directional expectation tests.
- E. Breck, S. Cai, E. Nielsen, M. Salib, D. Sculley, [*The ML Test Score: A Rubric for ML Production Readiness and Technical Debt Reduction*](https://research.google/pubs/the-ml-test-score-a-rubric-for-ml-production-readiness-and-technical-debt-reduction/), IEEE Big Data 2017: the 28 tests, by group.
- D. Sculley and others, [*Hidden Technical Debt in Machine Learning Systems*](https://papers.nips.cc/paper/2015/hash/86df7dcfd896fcaf2674f757a2463eba-Abstract.html), NeurIPS 2015, the paper of this phase: why the model is the small box in the middle.
- pytest documentation: [*Flaky tests*](https://docs.pytest.org/en/stable/explanation/flaky.html), [*How to use skip and xfail*](https://docs.pytest.org/en/stable/how-to/skipping.html) and [*How to mark test functions with attributes*](https://docs.pytest.org/en/stable/how-to/mark.html).
- [pandera](https://pandera.readthedocs.io/en/stable/) and [Great Expectations](https://docs.greatexpectations.io/docs/home/): data validation as a library.

## Practice

Everything runs in the **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. Steps 1 to 4 read the shop's database (PostgreSQL in the container `orbit-postgres`; nothing is written). No graphics card.

### 1. Measure the real data (1 min)

The data rules first, on the real shop (`checks.py` loads the 96,470 examples, prints what it measured, then the problems):

```bash
uv run python -m orbit.models.delivery.checks
echo "exit status: $?"
```

(`$?` holds the exit status of the last command.) What we got, about 3 seconds:

```text
orders                             96470
repeated order_id                  0
labels                             [0, 1]
late share                         0.0677
late share, lowest month           2016-10 0.0075
late share, highest month          2018-03 0.1896
distance_km missing                476
distance_km smallest               0.0
distance_km largest                8677.912
distance_km outside 0 to 4500      4
weight_kg missing                  16
weight_kg smallest                 0.0
weight_kg largest                  184.4
weight_kg outside 0.001 to 300     6
promised_days missing              0
promised_days smallest             3.0
promised_days largest              156.0
promised_days outside 1 to 200     0
handed to carrier before purchase  165
delivered before handed to carrier 23
no problems
exit status: 0
```

Find the two known oddities (4 distances, 6 weights) and open [`src/orbit/models/delivery/checks.py`](../../src/orbit/models/delivery/checks.py) at `class Limits`: every limit has the measured number next to it.

### 2. Run the three groups, and time them (2 min)

One file per kind (`-q`: one character per test; `--durations=3`: also list the three slowest steps):

```bash
uv run pytest -q tests/test_delivery_checks.py
uv run pytest -q tests/test_delivery_training.py --durations=3
uv run pytest -q tests/test_delivery_data_and_behavior.py --durations=3
```

We got `18 passed in 1.51s`, `14 passed in 1.69s` and `12 passed in 3.15s` (medians of 5 runs). In the third, the slowest step is the `setup` of the first test: the module fixture loading the real examples once (1.48 s); every other test reuses them. Open [`tests/test_delivery_training.py`](../../tests/test_delivery_training.py) and read `test_it_learns_nothing_from_shuffled_labels`: three lines, a fixed seed, a band of ± 0.05.

### 3. Plant a bug and watch the tests (3 min)

Plant two bugs of theory part 7, one at a time (each runs the model's tests with the bug in place, in its own Python process; no file changes):

```bash
uv run python labs/117-tests-for-machine-learning-code/mutants.py grams alpha_typo
```

What we got (shortened): the weights in grams fail 3 tests (the data rule on the real shop and two unit tests of the feature code); alpha 10,000 fails 5 (the made-up rule is no longer learned, the three directional tests, the floor). To run all 13 (about 2.5 minutes, written to `results.txt` next to the script), leave out the names. Then read the bug `fit_on_everything` in [`mutants.py`](../../labs/117-tests-for-machine-learning-code/mutants.py) and guess which single test catches it before you look at `results.txt`.

### 4. See where flakiness comes from (2 min)

```bash
uv run python labs/117-tests-for-machine-learning-code/flaky.py
```

About half a minute. It prints the harmless changes that break exact tests (theory part 1), the tiny difference of the row order (about 5e-16), the table of 300 seeds (part 6), 30 timings of the fit, and the made-up world of part 4. Your timings will differ from ours; the counts of the seeds will not (every draw has its seed).

### 5. The check before every change (2 min)

Run the model's check as the gate runs it:

```bash
scripts/check_model.sh
echo "exit status: $?"
```

It ends with `156 passed` and status 0 in about 11 seconds (later pages add their tests to the same files and folder, and the count with them). Now pretend the database is down, by pointing the check at a port where nothing listens (`ORBIT_DB_PORT` is read by `connect()`; nothing else changes):

```bash
ORBIT_DB_PORT=1 scripts/check_model.sh; echo "exit status: $?"
ORBIT_DB_PORT=1 scripts/check_model.sh --no-db | tail -3; echo "exit status: ${PIPESTATUS[0]}"
```

The first stops at once with `model check: the shop's database does not answer` and status 2. The second runs without the database and lists every skipped test with its reason (16 skipped when we ran it), ending with status 0: useful on a laptop, never as the gate.

Read [`scripts/eval_gate.sh`](../../scripts/eval_gate.sh): step 0 is the new line. If you installed the pre-push hook of 'The eval harness and the gate', it now runs the model's check too. To have git run only the model's check before every push (for days without the model server), install this hook yourself, only if you want it (`git push --no-verify` skips it):

```bash
# .git/hooks/pre-push: git runs it before every push and stops the push when it fails
cat > .git/hooks/pre-push <<'EOF'
#!/bin/sh
exec scripts/check_model.sh
EOF
chmod +x .git/hooks/pre-push   # git runs only hooks that are marked executable
```

### What you built

- [`src/orbit/models/delivery/checks.py`](../../src/orbit/models/delivery/checks.py): the data rules (`check_examples()`, `check_split()`) with limits measured on the real shop, `FLOORS` for the exam, `effect_of_change()` for behavior tests, and a command that measures.
- [`src/orbit/models/delivery/synthetic.py`](../../src/orbit/models/delivery/synthetic.py): made-up orders from a known rule, for tests without a database.
- 44 new tests in three files: data rules on made-up orders, the training code on made-up orders, and data and behavior on the real shop (skipped without a database, failed with `ORBIT_REQUIRE_DB=1`).
- [`scripts/check_model.sh`](../../scripts/check_model.sh), run first by [`scripts/eval_gate.sh`](../../scripts/eval_gate.sh): ruff and every test of the model, exit status 0, 1 or 2.
- [`labs/117-tests-for-machine-learning-code/`](../../labs/117-tests-for-machine-learning-code/): `mutants.py` (13 planted bugs, all caught; 5 survived the older tests), `flaky.py` (exact tests, row order, seeds, clock) and `behavior.py` (the sizes and floors), with their results files.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

A few words used below: a **data test** checks the data a model learns from; a **behavior test** checks what a trained model does; the **exam** is the 18,603 orders of June to August 2018; **ROC-AUC** is the chance that a random late order gets a higher probability than a random on-time order (0.5 is a coin).

**1.** Why does a test such as `assert auc == 0.734282` not work for the late-delivery model?

- A. scikit-learn cannot compute the AUC exactly
- B. Harmless changes move the number (the exam cut one day earlier gave 0.734020, and the Recife probability 0.319 instead of 0.320), so the test would be red without a bug; and a broken model can still give probabilities that look fine
- C. Equality tests are not allowed in pytest
- D. The AUC changes on every run of the same code

**Your answer:**

**2.** The real shop has 4 orders farther than 4,500 km (the farthest points of Brazil are 4,398 km apart). What does the data rule do with them?

- A. It allows a measured share, at most 0.01% of the orders outside the limits (the real 4 of 96,470 is 0.004%), and fails when there are about twice as many; the comment next to the limit says what was measured
- B. It fails today, until someone fixes the map positions
- C. It has no upper limit for distances
- D. It deletes the 4 orders before training

**Your answer:**

**3.** The test "a model trained on shuffled labels scores 0.5 ± 0.05" uses 20,000 made-up orders and a fixed seed. Why not 2,000 orders?

- A. 2,000 orders take too long to train
- B. With 2,000 orders the AUC is always exactly 0.5
- C. The seed only works with 20,000 orders
- D. With 2,000 orders, 77 of 300 seeds fell outside the band (spread 0.0434); with 20,000, none did (spread 0.0125), so the test is right for any seed, and the fixed seed makes it repeatable

**Your answer:**

**4.** The same orders in another row order moved a weight of the model by about 5e-16 (0.0000000000000005). What did the tests do about it?

- A. They sort the orders before every test
- B. Nothing: the tests compare weights with `==`
- C. They compare "the same model" with a tolerance (`rtol=1e-9, atol=1e-12`), because a computer adds decimal numbers with rounding and the order of a sum changes the last digit; only saving and loading is checked bit for bit
- D. They train with one thread only

**Your answer:**

**5.** Five more promised days lowered every exam order's probability, by a median of 0.019. Why does the directional test ask for "every order down, median below −0.006", not "median exactly −0.019"?

- A. About a third of the measured size lets a sensibly retrained model pass and still fails a model whose rule broke (alpha 10,000 by a typo gave a median of −0.0023 and failed)
- B. −0.006 is the smallest number pytest can compare
- C. The median is never exact
- D. So that the test passes even when the probability goes up

**Your answer:**

**6.** How was the floor of 0.70 for the exam AUC chosen?

- A. It is the AUC the model scored
- B. A little below the bootstrap 95% range of 0.7178 to 0.7509 (1 draw of 1,000 fell below it) and far above a coin, so a normal new month passes and a model without promised days (0.4140) fails
- C. It is scikit-learn's default
- D. Any number above 0.5 works the same

**Your answer:**

**7.** What does `ORBIT_REQUIRE_DB=1` change, and why does `scripts/check_model.sh` set it?

- A. It makes the tests write to the database
- B. A database test that cannot reach the database then fails instead of being skipped; without it, a check on a computer with the database down would say "passed" without running the data and behavior tests
- C. It makes the tests run faster
- D. It starts the database container

**Your answer:**

**8.** Thirteen bugs were planted one at a time. The 112 older tests of the model missed five of them. What did those five have in common?

- A. They all crashed the program
- B. They were all in the database queries
- C. They were all in the tests themselves
- D. They were all mistakes in training that crash nothing: a random split, fitting on the exam too, labels shuffled against the rows, a sample without a seed, alpha 10,000 by a typo

**Your answer:**

**9.** What does `scripts/eval_gate.sh` do now before it checks the model server, and what happens when the shop's database is down?

- A. Nothing new; the model's tests run only by hand
- B. It installs a git hook
- C. It starts the database
- D. It runs `scripts/check_model.sh` first; with the database down, that check stops with exit status 2 ("cannot decide") and the gate stops with the same status, before the slower exam

**Your answer:**

**10.** Why are the training-code tests run on made-up orders from a known rule instead of on the real orders?

- A. The real orders are too few
- B. Made-up orders train a better model
- C. Nobody knows the rule behind the real orders; with our own rule we can check that the code finds it (exam AUC 0.8469 against the rule's own 0.8471) and finds nothing in noise, without a database
- D. pytest cannot read real data

**Your answer:**

## Interview questions

Answer each one out loud, as in an interview, then compare with the model answers in [Answers: interview questions](#answers-interview-questions). A **data test** checks the data a model learns from or is fed; a **behavior test** checks what a trained model does; a **flaky test** passes and fails on the same code; **CI** (continuous integration) is a server that runs the checks on every change.

### Testing models

**1. How do you test machine learning code?**
Hint: three kinds (data, training code, behavior); what each catches; made-up data with a known rule; floors from measurements; checking the tests by planting bugs.

**2. Why can't you write exact-output tests for a model? What do you assert instead?**
Hint: no right answer per example, harmless changes move numbers, silent bugs; rules, directions, invariances, floors, tolerances.

**3. What data checks would you put in front of a training job, and how do you set their thresholds?**
Hint: schema, keys, labels, shares, physical ranges, missing values, the split; measure first; known oddities by a share.

**4. What is a flaky test? How do you keep tests of ML code from being flaky?**
Hint: luck, clock, order, threads, strict decimals; seeds, enough data, wide bands, tolerances, no timing asserts.

**5. What are behavior tests? Give one example of each type.**
Hint: minimum functionality, invariance, directional expectation; sizes from measurements; what a floor can and cannot catch.

**6. What does CI/CD look like for a model? What runs on every change, and what runs elsewhere?**
Hint: fast tests on made-up data, data and behavior tests with the data, the gate and its exit statuses, skipped is not passed; training and deployment come later.

### From the question banks

| Bank | Question | Where the answer is |
|---|---|---|
| ML 407 | CI/CD and tests for machine learning code and data: what do you test, and what runs automatically on every change? | Theory parts 2 to 8; interview questions 1 and 6 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 117 | [Tests for machine learning code](phase-11-ship-the-first-model/117-tests-for-machine-learning-code.md) | Build | 7/10 | 9/10 | 2027-05-04 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from steps 1, 2 and 5 of the practice (put the next free number in the first column):

```
| N | 117 · Tests for machine learning code | Data, training-code and behavior tests for the late-delivery model (44 new tests), run by scripts/check_model.sh from scripts/eval_gate.sh | real data passes every rule (known oddities: 4 distances > 4,500 km, 6 weights of 0 kg, under the 0.01% limit); exam AUC floor 0.70 (bootstrap 0.7178 to 0.7509), Leo's list floor 50 (bootstrap 60 to 92) | 13 planted bugs: 13 caught (5 survived the 112 older tests); groups 1.5 s / 1.7 s / 3.2 s; model check 156 tests in 10.6 s | `scripts/check_model.sh`; `uv run python labs/117-tests-for-machine-learning-code/mutants.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 117: tests for machine learning code"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'Python that other people can read', theory part 3: "`orders` can be passed in, so a test can run the whole life on forty made-up orders without a database". This page leans on it: every training-code test passes made-up orders to `train()`.
*Why not the others:* A: it is not about speed; loading takes about 1.5 s either way. C: the database can be read any number of times. D: training two models at once has nothing to do with the argument.

**2. A.** Taught in 'Python that other people can read', theory part 4: `__post_init__` is "a method a dataclass calls right after it has filled the fields", and it refuses a negative alpha "at once". This page tests what Settings cannot see by itself: an input name the orders do not have stops `train()` with a `KeyError`.
*Why not the others:* B: scikit-learn checks only when `fit()` runs, deep inside, after the data was loaded. C: the settings never reach the database. D: Python ignores type hints while running.

**3. C.** Taught in 'Test the pipeline', theory part 3: `scope="module"` runs the fixture once per file; "useful for something slow and read-only, such as loading a model, but then tests share it and can disturb each other". This page loads the real examples and trains the model once per file that way, and no test changes them (`effect_of_change()` works on a copy).
*Why not the others:* A: fixtures run while the tests run. B: that is the default scope, "function". D: a module fixture can sit in any test file.

**4. C.** Taught in 'Test the pipeline', theory part 1: "**Data test** | inspect every bicycle that leaves the factory | a check on the data the pipeline **stored**, after a real run". This page writes data tests for the model's input.
*Why not the others:* A: a unit test is "check each part alone". B: an integration test is "ride the whole bicycle on a test track". D: a type check was not part of the factory picture.

**5. D.** Taught in 'Test the pipeline', theory part 8: "When it goes red, you know what broke without reading the code. A test that checks ten things fails for ten reasons, and its name cannot say which." The planted bugs of this page show it: `test_the_fill_values_come_from_the_training_orders_only` going red says "leak" by itself.
*Why not the others:* A: pytest runs every assert of a test until one fails. B: speed is not the reason. C: a test fails at most once per run, but that is not why one reason is better.

**6. A.** Taught in 'The eval harness and the gate', theory part 8, habit 3: "Check properties, not exact text." This page does the same for a model: rules, directions and floors instead of exact numbers.
*Why not the others:* B: word-for-word comparison breaks on every new wording. C: skipping them would test nothing. D: that page measured noise with repeated runs, but the checks themselves test properties.

**7. D.** Taught in 'The eval harness and the gate', theory part 8, habit 4: "Allow slack where the noise is. The gate allows 2 cases of 50 on the grader's scores and 0 on leaks." This page's floors follow it: the AUC floor sits below the range luck produces.
*Why not the others:* A: both are measured; the difference is how noisy they are and how bad one case is. B: 'Can we trust the grader?' showed the grader is not always right. C: a gate can allow any slack its rules say.

**8. C.** Taught in 'Leakage: when the answer hides in the data', theory: "in the summer of 2018, short promises happened to be the best single sign of lateness ... One good period is not a model." This page meets it again: the model trained without distance scored 0.7410 on that exam, more than with it, so no test demands "beats promised days alone".
*Why not the others:* A: on the training orders, promised days alone scored 0.4841, almost nothing. B: the number was right; it was read upside down. D: an AUC below 0.5 means the score runs the other way, not a leak.

**9. B.** Taught in 'Drill: metrics from a blank file': the tests "were checked against ten planted bugs, one at a time ... Each one makes at least one test fail." This page does the same with 13 bugs in the model's code.
*Why not the others:* A: planting bugs makes nothing faster. C: the bugs were planted in the candidate's code, not in scikit-learn. D: it checks the tests, not the people.

**10. B.** Taught in 'ROC-AUC by hand': monotone transforms (changes that keep the order, such as a square of numbers between 0 and 1, or the logit) keep the AUC and change the log loss. That is why this page's invariance tests and floors talk about ranking, and why the AUC alone says nothing about how well the probabilities are calibrated.
*Why not the others:* A: smaller numbers in the same order rank the same. C: the AUC cannot pass 1. D: 0.5 needs random order, and the order did not change.

### Answers: quiz after

**1. B.** Theory part 1: the table of harmless changes (0.734020 with the cut one day earlier; the Recife probability printed 0.319), and "the dangerous bugs are silent": shuffled labels still give probabilities between 0 and 1.
*Why not the others:* A: scikit-learn computes the AUC exactly for given probabilities. C: pytest allows any assert. D: the same code on the same data gave the same AUC every time; it is a change of data or settings that moves it.

**2. A.** Theory part 3, "The real oddities, and an honest limit": "at most 0.01% of the orders outside the limits, per input. The real 4 of 96,470 is 0.004%, and 6 is 0.006%: both pass. Twice as many fails." The far distances come from 11 zip areas whose average position lies outside Brazil.
*Why not the others:* B: a test red from the first day is ignored. C: the limit is 4,500 km. D: tests only read; nothing is deleted.

**3. D.** Theory part 6, the table of 300 seeds: 77 of 300 outside ± 0.05 with 2,000 orders, 0 with 20,000; spread 0.0434 against 0.0125, about √10 = 3.16 times smaller, as the square-root rule says.
*Why not the others:* A: training on 20,000 made-up orders takes 0.04 s. B: on 2,000 orders it ranged from 0.353 to 0.622. C: a seed works with any amount of data.

**4. C.** Theory part 6, "Decimal numbers: tolerances": the same rows in the same order gave bit-identical weights; in another order, about 5e-16 apart. A forgotten `ORDER BY` would otherwise make every determinism test red without a bug.
*Why not the others:* A: sorting would hide a real problem of row order and still leave other rounding. B: `==` is exactly what would fail. D: one thread or all of them gave the same weights; the row order is what mattered.

**5. A.** Theory part 5: "every test asks for about a third of the measured size, so that a model trained on new data still passes and a model whose rule broke fails". The alpha typo shrank the median effect to −0.0023 and the three directional tests failed (part 7).
*Why not the others:* B: pytest compares any decimal number. C: the median of the same model on the same orders is exact, but it moves with every retraining, which is the point. D: "every order down" is part of the test.

**6. B.** Theory part 5, minimum functionality: bootstrap range 0.7178 to 0.7509, lowest draw 0.6971, 1 of 1,000 below 0.70; "a floor inside the range ... would fail on a perfectly normal new month; a floor far below ... would let a broken model through". Without promised days: 0.4140, fails.
*Why not the others:* A: a floor at the measured score would fail half of the normal months. C: scikit-learn has no floor. D: a floor of 0.55 would let the alpha typo through (AUC 0.6287, part 7), a model that is clearly broken.

**7. B.** Theory part 8: "a skipped test counts as 'not failed' ... With the variable set, the fixture of the database tests fails instead of skipping." The check stops with status 2 before that when the database does not answer at all.
*Why not the others:* A: the tests only read. C: it adds no speed. D: the check never starts or stops the container; it tells you to start it.

**8. D.** Theory part 7: "The 112 older tests caught 8 of the 13; the five they missed are all mistakes in training, the kind that never crashes."
*Why not the others:* A: none of the 13 crashes. B: the bugs in the loaders and features (grams, degrees, a lost column) were caught by the older tests too. C: every bug was planted in the product's code.

**9. D.** Theory part 8 and practice step 5: step 0 of `eval_gate.sh` runs `scripts/check_model.sh`; with `ORBIT_DB_PORT=1` the check said `the shop's database does not answer` and ended with status 2, and set -e makes the gate end with it.
*Why not the others:* A: the hook of 'The eval harness and the gate' runs the gate, and the gate now runs the model's check. B: no script installs a hook; you decide. C: the scripts never start the database.

**10. C.** Theory part 4: "The real orders cannot tell whether the training code is right, because nobody knows the rule behind them. Synthetic data can." On 20,000 made-up orders the model scored 0.8469 against the rule's 0.8471, and 0.5181 with shuffled labels.
*Why not the others:* A: 96,470 real orders are plenty. B: the made-up model is not used for anything; it only tests the code. D: pytest reads anything Python reads; the behavior tests use the real data.

### Answers: interview questions

#### 1. How do you test machine learning code?

- **Three kinds, because a model has no exact answers.**
  - **Data tests** on what comes in: schema and kinds of values, keys unique, labels in their set, a believable label share, inputs inside physical limits, missing shares, a time split without overlap. On Orbit's late-delivery model they run on the real 96,470 orders and on made-up orders with each problem planted.
  - **Training-code tests** on made-up data from a rule I wrote: a smoke test in a fraction of a second; the model finds the rule (AUC 0.8469 against the rule's 0.8471) and finds nothing in shuffled labels (0.5 ± 0.05); fill statistics come from the training part only; the same data gives the same model; save and load give the same predictions; wrong settings fail loudly.
  - **Behavior tests** on the trained model: directional expectations (5 more promised days lower every probability, median −0.019), invariances (the order id, the row order, a batch of one change nothing), minimum functionality (exam AUC at least 0.70, chosen below the bootstrap range 0.7178 to 0.7509).
- **Limits from measurements**, written next to each limit, with the known oddities allowed by a share.
- **Check the tests:** plant realistic bugs. Of 13 bugs, the older unit tests missed 5, all silent training bugs; the three kinds together caught all 13.
- **Run them automatically** before every change, failing (not skipping) when the data is missing.

#### 2. Why can't you write exact-output tests for a model? What do you assert instead?

- **No right answer per example:** a probability is not a verdict, and a good model is still wrong about many examples.
- **Harmless changes move every number:** the cut one day earlier moved our AUC from 0.734282 to 0.734020 and a printed probability from 0.320 to 0.319. A test pinned to those numbers is red without a bug, and a red test that means nothing gets switched off.
- **The worst bugs are silent:** shuffled labels or a leak still give valid-looking probabilities.
- **Assert instead:** properties of the data; that training finds a known rule and nothing in noise; directions and invariances with sizes from measurements (about a third of what was measured); floors below the luck range; equality of models with a tolerance, since the order of a sum changes the last digit (about 5e-16 in our case).

#### 3. What data checks would you put in front of a training job, and how do you set their thresholds?

- **Schema:** required columns and their kinds (text, time, whole numbers, decimals); stop there if they are wrong, because later checks compute with the values.
- **Keys:** one row per entity (no repeated `order_id`).
- **Labels:** only allowed values; a label share inside a band wide enough for real seasons (ours 3% to 12%; months ranged 0.75% to 18.96%).
- **Inputs:** missing share (at most 1%), physical limits (4,500 km, the size of Brazil; 1 gram to 300 kg).
- **Time:** dates in the right order; the training part older than the exam; no example in both.
- **Thresholds:** measure the real data first; set the limit from the measurement and the physical truth; allow known oddities by a share (4 impossible distances in 96,470 = 0.004%, limit 0.01%), so the check is green today and red when the oddities grow. Write the measured value next to each limit.
- **Tools:** the same rules exist in pandera, Great Expectations, dbt tests.

#### 4. What is a flaky test? How do you keep tests of ML code from being flaky?

- **Flaky:** passes and fails on the same code. Causes: randomness, the clock, the order of rows or tests, threads, the network, strict decimal comparisons. It trains people to press "rerun", and then real failures are pressed away.
- **Randomness:** fix the seed, and choose the data size and the band so that any seed passes. On shuffled labels, 2,000 orders left 77 of 300 seeds outside ± 0.05; 20,000 left none (the spread shrinks with √n).
- **Decimals:** compare with a tolerance (`assert_allclose`, `pytest.approx`); reordered rows moved our weights by about 5e-16. Bit for bit only where it must hold (a saved and loaded model).
- **Clock:** no timing asserts on a shared server (our fit took 60 ms in one session and 162 ms in another); measure speed in a benchmark.
- **Shared state:** module fixtures only for read-only things; functions that do not change their input.

#### 5. What are behavior tests? Give one example of each type.

- Tests of what a trained model does, from the CheckList paper (Ribeiro and others, 2020).
- **Minimum functionality:** a floor written in advance. Ours: exam AUC at least 0.70 and at least 50 late orders on the list of 930 (bootstrap ranges 0.7178 to 0.7509 and 60 to 92; random list 33.6).
- **Invariance:** a change that must not move the output: another order id or purchase time, columns or rows in another order, one order alone instead of in a batch; all measured at exactly 0 difference, tested to 1e-12.
- **Directional expectation:** a change that must move the output one way: 1,000 km farther raises every order's probability (median +0.092).
- **Limits:** a floor is blunt (without the weight input the AUC was 0.7309, still above 0.70), so add a test that every input is used; write directional tests only where the domain knows the direction.

#### 6. What does CI/CD look like for a model? What runs on every change, and what runs elsewhere?

- **On every change (before a push, and in CI):** the linter and formatter, unit tests, training-code tests on made-up data (seconds, no data needed, can run on a hosted CI server).
- **With the data (on our own server):** data tests on the real tables and behavior tests on the real exam; ours take about 3 s. Our `scripts/check_model.sh` runs all of it in about 11 s and is the first step of the gate, `scripts/eval_gate.sh`, which a pre-push hook runs.
- **Exit statuses:** 0 pass, 1 a check failed, 2 cannot decide (the database is down); a skipped data test must never count as passed (`ORBIT_REQUIRE_DB=1`).
- **Then the rest of the "CD" for a model:** record every training run, register the model with its data and code versions, and deploy only a version that passed the gate; later, monitor it in production. A pre-push hook is a seat belt anyone can skip; the lock is a required check on the shared server.

<!-- nav:start -->
**Previous:** [116 · Python that other people can read](116-python-that-other-people-can-read.md) · **Next:** [118 · Track every experiment](118-track-every-experiment.md) · [Phase 11: Ship the first model](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Orbit has a console, with three tabs to click.* (The Orbit console, in 4 iterations)
<!-- nav:end -->
