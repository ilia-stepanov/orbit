# 123 · One feature, two codes: training-serving skew

`Platform` · `Lab` · [Phase 11: Ship the first model](README.md) · 30 minutes

**Goal:** break the one path of the prediction service on purpose, in a lab copy: let the service compute the distance with a second, hand-written code that differs from training in one small way (another radius of the Earth, a rounding, miles instead of kilometers, latitude and longitude swapped, ...). Send all 18,603 exam orders through it: every answer comes back with status 200, and the model quietly becomes a different model. Measure how much the exam scores move for each kind of difference, find out why some differences cannot be seen in any score and why some even look like an improvement, and then remove the cause: one source of truth for the feature logic, a guard test that keeps it so, and a consistency check that compares training inputs and served inputs for the same orders.

**You will learn:** what training-serving skew is, its three sources (two codes, data that changed between training and serving, feedback loops), and why nothing crashes; how a second code tempts (290 times faster for one order); how much each kind of difference costs on the exam (AUC, Leo's list of 76, calibration) and why the size of the damage depends on the kind: a shift that is the same for every order, a factor, random noise, a change on a few orders; how to compute the effect of a wrong input on one order's probability with the model's weight; why a small skew is invisible in every score and a large one can raise a score by luck (and how the validation months unmask it); which checks notice what (the service's notes, the data limits, averages, a row-by-row comparison); single source of truth and the guard test; the consistency check with its tolerance; and, as ideas for later, logging the features at serving time and training from that log, and a feature store.

**Words you need first:**

- **Terminal, uv:** the terminal is the text window where you type commands; **uv** is the tool that installs Python and the project's libraries, and `uv run ...` runs a command with them ('Setup and first LLM call'). All commands run in the project folder, `~/orbit`.
- **The late-delivery model:** a scikit-learn **pipeline** of three steps (fill a missing value with the median of the training orders, put the inputs on one scale, a logistic regression) that gives the probability that an order arrives late. Its three inputs, also called **features**: **distance_km** (from the farthest seller to the customer), **weight_kg** (the whole parcel) and **promised_days** (from the day of the purchase to the promised day) ('The first model, end to end').
- **Exam, ROC-AUC, Leo's list, ECE:** the **exam** is the 18,603 orders bought from 1 June 2018, never seen in training (672 of them late); **ROC-AUC** is the chance that a random late order gets a higher probability than a random on-time order (0.5 is a coin); **Leo's list** is the 930 riskiest exam orders (5%), of which the model's list holds 76 late ones; the **ECE** (expected calibration error) says how far the probabilities are from the real share of late orders, 0.0535 for our model ('ROC-AUC by hand', 'The threshold is a business decision', 'Is 70% really 70%? Calibration').
- **The prediction service:** the program of 'A prediction service' (`src/orbit/serving/delivery_service.py`) that takes the raw facts of an order (zip code areas, purchase time, promised date, item weights), computes the three inputs with the training code, and answers with a probability; **FastAPI** is the library it is written with, **uvicorn** the program that runs it on a port.
- **Haversine, zip map:** the **haversine** formula gives the distance between two map positions along the curve of the Earth ('Broadcasting: math without loops'); the **zip map** holds one map position (latitude, longitude) per zip code area, the average of the area's points in the table `geolocation`.

> **From Maya, head of data:** The web team wants to compute the distance of an order at checkout with their own few lines of code, because ours takes 4 milliseconds and theirs takes almost nothing. I have seen this before: two teams, one number, two meanings, and a year later nobody knows which one the model learned. Before anyone writes a second version, show me what happens to the predictions when the distance is computed slightly differently, and make sure that it cannot happen to us without someone noticing.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read what training-serving skew is, what it cost, and how to prevent it | 5 min |
| [Practice](#practice) | Run the check, the lab and a skewed service, and watch the guard fail | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Three come from 'A prediction service', whose one path this page breaks and then guards; two from 'Tests for machine learning code', whose checks this page extends; two from 'The first model, end to end' (what travels inside the pipeline, and what the scale step does with a distance); and three from further back: 'Broadcasting: math without loops' (why degrees are not kilometers), 'Leakage: when the answer hides in the data' and 'Is 70% really 70%? Calibration'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 123` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: the **service** is the program that answers requests with predictions; an **input** (or feature) is a number the model reads; the **pipeline** is the chain of steps that makes up the late-delivery model; **SQL** is the language of the database.

**1.** *(review: 'A prediction service')* One input is computed twice: the promised days, by the training query in SQL and, for a new order, by `promised_days()` in Python. What did that page do about this twin?

- A. Nothing: two codes for one input cannot drift apart when they are written on the same day
- B. A test sends all 96,470 real delivered orders through the service's path and checks that the inputs equal the training inputs (weights and promised days exactly, distances to within one part in a billion)
- C. It deleted the SQL version, so that only Python counts the days
- D. It rounds both results to whole weeks, so that small differences disappear

**Your answer:**

**2.** *(review: 'A prediction service')* That page moved the part of the training query that averages the map points of each zip code area into its own constant, `ZIP_POSITION_SQL`, used by the training query and by the service's `load_zip_positions()`. Why?

- A. A constant makes the query run faster in PostgreSQL
- B. The service is not allowed to read the table `geolocation`
- C. So that training and the service place every area at exactly the same spot: one text of SQL for both, not two that could summarize the points differently
- D. To hide the query from the tests

**Your answer:**

**3.** *(review: 'A prediction service')* The service's ranges (weights up to 300 kg, promises of 1 to 200 days) are not written in the service's file. Where do they come from, and why?

- A. From FastAPI's defaults for numbers
- B. From the web team's checkout page
- C. From the model file, which stores the largest value it saw
- D. From `LIMITS` in `checks.py`, the limits that 'Tests for machine learning code' measured on the real shop: written once, so that if the data checks change them, the service follows

**Your answer:**

**4.** *(review: 'The first model, end to end')* A brand-new order reaches the trained pipeline. Where do the median used to fill a hole and the average and spread used to scale each input come from?

- A. From the new order itself
- B. From all 96,470 orders, the exam included
- C. From the training orders: `fit` learned them, they travel inside the pipeline object, and every later prediction reuses them, so a new order gets exactly the treatment the training orders got
- D. From the orders scored in the same batch

**Your answer:**

**5.** *(review: 'Broadcasting: math without loops')* Why is √((Δlat)² + (Δlng)²) × 111.2, the straight line between two pairs of degrees turned into km, not the distance in kilometers?

- A. A degree of latitude is 111.2 km everywhere, but a degree of longitude shrinks away from the equator by the factor cos(latitude) (94.1 km at our southernmost area), so no single number turns degrees into kilometers
- B. Because 111.2 km is the size of a degree of longitude, not of latitude
- C. Because the Earth's radius is 111.2 km
- D. It is the exact distance; the haversine formula only makes it faster

**Your answer:**

**6.** *(review: 'Tests for machine learning code')* On the summer exam, the model trained without the distance scored an AUC of 0.7410, more than the full model's 0.7343. What did that page take from it?

- A. That the distance is a leak and must be removed
- B. That the exam was computed wrongly
- C. That the floor of 0.70 should be raised to 0.74
- D. That a directional test ("a longer distance raises the probability") checks the model's rule, not the world: on the summer exam, short promises mattered so much that the distance added little; and that the floor is a blunt tool that does not catch a model losing a weak input

**Your answer:**

**7.** *(review: 'Tests for machine learning code')* `uv run python -m orbit.models.delivery.checks` prints what it measured, then "no problems" or one line per problem. Why does it also end with an exit status of 0 or 1?

- A. Python requires every program to return 1 when it prints something
- B. So that a script or a git hook (a script git runs before a step such as a push) can act on the result without reading the text: 0 means success, anything else stops the step
- C. To tell the database to roll back
- D. The exit status counts the orders that were checked

**Your answer:**

**8.** *(review: 'The first model, end to end')* The pipeline's scale step turns the 2,130 km of the order to Recife into (2,130 − 608.58) ÷ 591.79 = 2.57. What does 2.57 say?

- A. The distance is 2.57 typical spreads above the average distance of the training orders: a long trip
- B. The order is 2.57 times as likely to be late
- C. The distance is 2.57 times the average
- D. 2.57% of the training orders were longer

**Your answer:**

**9.** *(review: 'Leakage: when the answer hides in the data')* What makes an input **target leakage**?

- A. It has many missing values
- B. It is computed in SQL instead of Python
- C. It changes from month to month
- D. Its value is filled in after the moment of the prediction, or is a consequence of the answer itself, such as the day the review form was sent

**Your answer:**

**10.** *(review: 'Is 70% really 70%? Calibration')* How is the expected calibration error (ECE) of the late-delivery model computed?

- A. Sort the orders by probability into 10 bins of the same size; in each bin take |share really late − mean probability|; add these up, each weighted by the bin's share of the orders
- B. The share of orders called right at the threshold 0.5
- C. The average of the squared differences between the label and the probability, over all orders
- D. The difference between the AUC on training and on the exam

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What training-serving skew is, what it did to our model when we produced it on purpose, why the damage depends on the kind of difference, and how the product prevents it and checks for it. Every new word is explained the first time it appears. The numbers come from runs on our server (Python 3.12.16, scikit-learn 1.10.0, pandas 3.1.2, FastAPI 0.168.3; 80 logical CPUs, shared with other programs) on 27 December 2026, with the scripts of [`labs/123-one-feature-two-codes/`](../../labs/123-one-feature-two-codes/); [`results.md`](../../labs/123-one-feature-two-codes/results.md) there has every output, and each command is in the practice. The quality numbers do not change from run to run: the model has no randomness.

### 1. One feature, two codes

A model learns a rule from inputs that one piece of code computed. When it serves (answers requests from other programs), the inputs of each new order are computed again, often by another piece of code. **Training-serving skew** is a difference between the inputs (and so the performance) the model gets in training and the ones it gets when it serves. Martin Zinkevich's *Rules of Machine Learning* (Google) names three sources:

1. **Two codes.** The training pipeline and the serving pipeline handle the data differently: another formula, another unit, another rounding, another fill for a missing value. This page produces this one.
2. **The data changed between training and serving.** A table joined at training time is not the same table at serving time: for example a zip map rebuilt from a newer `geolocation` table places some areas elsewhere.
3. **A feedback loop.** The model's own answers change the data it later learns from (a recommender that only shows what it already ranks high). A later phase meets it.

An everyday picture: a recipe tested in one kitchen where "a cup" is 250 ml, cooked in another kitchen where "a cup" is a mug of 350 ml. Every step is followed, nothing burns, and the cake is not the cake that was tested. **Nothing crashes**: the model accepts any three numbers, and a wrong number looks exactly like a right one. That is why skew must be prevented by design and caught by a check, not noticed by luck.

The product has no skew today. 'A prediction service' built **one path**: the service takes raw facts, builds the same item rows as the training query, and calls the same function, `features_from_items()` of [`features.py`](../../src/orbit/models/delivery/features.py). This page breaks that path in a lab copy, never in the product.

### 2. The temptation: a second code is 290 times faster

That page measured the price of one path: the training code is written for whole columns of 96,470 orders, and on one order it takes about 4 ms. The lab's [`second_code.py`](../../labs/123-one-feature-two-codes/second_code.py) is what a colleague in a hurry writes instead: the same rules for one order, in plain Python, without pandas (the library of tables). Medians of 2,000 calls, three runs:

| Code for one order (2.5 kg, São Paulo to Recife) | Time |
|---|---|
| the training code, `order_features()` of the service | 4.06 ms |
| the second code, giving a table | 0.24 ms |
| the second code, giving plain numbers | 0.014 ms |

4.06 ÷ 0.014 = 290 times faster, and with its default settings it computes the same inputs as training (2,132.351188 km, 2.5 kg, 15 days). That is the temptation. Then the lab changes **one** small thing at a time, each a mistake that real teams make. These are the **variants** of the second code:

| Variant | What it imitates |
|---|---|
| hand-written twin | the same rules, written again by hand |
| radius 6378.137 km | the Earth's radius at the equator in WGS 84 (the standard model of the Earth's shape that GPS uses), the default of some map libraries, instead of the average radius 6,371 km |
| whole km | the distance rounded to whole kilometers, for a cache keyed by km |
| rounded to 50 km | the distance from a price table in steps of 50 km |
| flat map | Pythagoras on the degrees × 111.19 km, forgetting that a degree of longitude shrinks away from the equator |
| median map point | each zip code area placed at the median of its map points, not their average |
| first seller | the distance of the first item's seller, not the farthest seller's |
| unknown area = 0 km | an area without a position filled with 0 km instead of left unknown |
| miles | the distance in miles (× 0.621371), from a library whose default unit is the mile |
| latitude and longitude swapped | positions read in the order of GeoJSON (a common map file format, whose standard writes [longitude, latitude]) |
| meters | the distance in meters |
| promised days from hours | another input, for comparison: `(promised − purchase).days`, which counts whole 24-hour periods, so 10:15 on 2 June to 17 June gives 14 days instead of the 15 calendar days of training |

### 3. Nothing crashes, and almost nothing notices

The lab's [`skewed_service.py`](../../labs/123-one-feature-two-codes/skewed_service.py) starts the real service with the second code in place of the training code, in that one program only. [`over_http.py`](../../labs/123-one-feature-two-codes/over_http.py) sends all 18,603 exam orders to it, 1,000 per request, and scores the answers against what really happened:

| Second code inside the service | Status of the 19 requests | Answers with a note | AUC | Leo's list | ECE |
|---|---|---|---|---|---|
| none (the service's own path) | all 200 | 79 | 0.7343 | 76 | 0.0535 |
| radius 6378.137 km | all 200 | 79 | 0.7342 | 76 | 0.0535 |
| miles | all 200 | 79 | 0.7740 | 149 | 0.0402 |
| meters | all 200 | 18,444 | 0.4180 | 5 | 0.9549 |

Every request got status 200 (OK). The service's **notes** (its remarks about unusual inputs: an unknown value, a distance outside 0 to 4,500 km) stayed at 79 for miles: a distance in miles is a believable number of kilometers. Only meters, a thousand times too long, set off the notes.

Which checks would have noticed? [`measure_damage.py`](../../labs/123-one-feature-two-codes/measure_damage.py) asks four, for every variant: the service's notes; the **data limits** of 'Tests for machine learning code' (more than 0.01% of the orders outside an input's physical limits); a **dashboard of averages** (an input's average off by more than 5%); and a **row-by-row comparison** of the same orders, training inputs against served inputs (part 7). Only what the served inputs add counts (the exam already holds one order farther than 4,500 km, a known oddity of the map data):

| Variant | Notes | Limits | Averages | Row by row |
|---|---|---|---|---|
| hand-written twin | - | - | - | no difference |
| radius, whole km, 50 km, flat map, median map point, first seller, unknown = 0, promised days from hours | - | - | - | caught |
| miles | - | - | distance −38% | caught |
| latitude and longitude swapped | - | - | distance −14% | caught |
| meters | 18,365 more | distance | distance +99,900% | caught |

Checks of ranges and averages see only the gross mistakes. The row-by-row comparison sees every one, because it looks at the same order on both sides: 812.4 km in training and 813.3 km in serving is a difference, even if both numbers are perfectly normal distances.

### 4. The damage, measured on the exam

The same 18,603 exam orders, the model of the course, the distance computed eleven ways (part 1 of `measure_damage.py`). **Differ** is the number of exam orders whose input changed; **typical** the median size of the change where both values are known; **moved** how many orders of Leo's list of 930 are not on the clean list:

| Variant | Differ | Typical | AUC | Leo's list | Moved | ECE | Mean probability |
|---|---|---|---|---|---|---|---|
| the service's path (one code) | 0 | | 0.7343 | 76 | 0 | 0.0535 | 0.0896 |
| hand-written twin | 0 | | 0.7343 | 76 | 0 | 0.0535 | 0.0896 |
| radius 6378.137 km | 18,521 | 0.45 km | 0.7342 | 76 | 1 | 0.0535 | 0.0897 |
| whole km | 18,521 | 0.25 km | 0.7343 | 76 | 0 | 0.0535 | 0.0896 |
| median map point | 18,521 | 0.13 km | 0.7341 | 76 | 3 | 0.0535 | 0.0896 |
| first seller | 138 | 162 km | 0.7349 | 77 | 5 | 0.0534 | 0.0895 |
| unknown area = 0 km | 78 | | 0.7328 | 76 | 0 | 0.0534 | 0.0895 |
| rounded to 50 km | 18,521 | 12.4 km | 0.7344 | 78 | 10 | 0.0534 | 0.0896 |
| flat map | 18,521 | 12 km | 0.7312 | 72 | 15 | 0.0547 | 0.0908 |
| latitude and longitude swapped | 18,521 | 31 km | 0.7525 | 81 | 227 | 0.0469 | 0.0830 |
| miles | 18,521 | 151 km | 0.7740 | 149 | 442 | 0.0402 | 0.0745 |
| meters | 18,521 | 400,000 km | 0.4180 | 5 | 928 | 0.9549 | 0.9910 |
| promised days from hours | 18,603 | 1 day | 0.7343 | 76 | 0 | 0.0580 | 0.0941 |

(18,521 and not 18,603: 78 exam orders have no distance on either side, and 4 have 0 km, which no factor changes.)

**Three lessons, and one surprise.**

- **Small skews are invisible in every score.** The radius, the rounding to whole km, the median map point, the first seller and the unknown area filled with 0 km move the AUC by at most 0.0015 and Leo's list by at most 1. 'Tests for machine learning code' bootstrapped the exam (1,000 new exams drawn from it with replacement): its own AUC wanders between 0.7178 and 0.7509 (95% range), its list between 60 and 92. A change of 0.0001 is a thousand times smaller than that wandering. No monitor of scores can see it; only the row-by-row comparison can. They are still bugs: each changed the probability of real orders (78 customers in areas without a position were told "next door", which the model never heard in training).
- **Medium skews cost a little, and still hide.** The flat map cost 0.0031 of AUC and 4 late orders on Leo's list: inside the exam's wandering, and nobody would ever trace it back to a formula.
- **Large skews change the model.** Meters makes nearly every probability 1.0: AUC 0.4180, worse than a coin, and the calibration error 18 times larger.
- **The surprise: miles and the swap raised the exam scores.** Miles gave AUC 0.7740 and 149 late orders on Leo's list instead of 76. Is a bug a better model? The honest test is the one of 'Track every experiment': a model trained on the orders before March 2018 and scored on March to May, months the exam never touches (part 1b of the lab; 20,550 orders, 2,077 late, a list of 1,028):

| Variant, on the validation months | AUC | List | ECE |
|---|---|---|---|
| the service's path | 0.6604 | 265 | 0.0352 |
| miles | 0.6284 | 248 | 0.0421 |
| latitude and longitude swapped | 0.6596 | 254 | 0.0373 |
| flat map | 0.6641 | 265 | 0.0348 |

In the spring, miles cost 0.032 of AUC and 17 late orders, and the flat map, which lost on the exam, won a little. **The direction of the damage depends on the month.** The summer exam is a special period: 'Tests for machine learning code' found that a model without the distance scored more on it (0.7410), and the lab fitted the same pipeline on the exam months themselves, only as a diagnosis: there the weight of the promised days is −1.64 per spread and the distance's +0.62, against −0.45 and +0.50 in training. In the summer, the promise mattered about 3.6 times more (1.64 ÷ 0.45). Anything that shrinks the distance's voice (miles divide it by 1.6) happened to fit the summer. A skew is a change of the model that nobody chose, validated nowhere, and registered nowhere: the model in the registry is not the model that answers. If a weaker distance is truly better, train it so, validate it, and register it.

### 5. Why the size depends on the kind: one formula

The model turns the three inputs into a **score** z, and the score into a probability with the S-shaped sigmoid ('Logistic regression by hand'):

> z = b + w₁ × (x₁ − μ₁) ÷ σ₁ + w₂ × (x₂ − μ₂) ÷ σ₂ + w₃ × (x₃ − μ₃) ÷ σ₃

Read it as: "the score is the starting number b, plus, for each input, its weight w times how many spreads the input lies above its training average": x is the input, μ (mu) its training average, σ (sigma) its training spread. Our model (part 3 of the lab): b = −2.5965; for the distance μ = 608.58 km, σ = 591.79 km, w = +0.5002; for the promised days μ = 25.07, σ = 8.16, w = −0.4491. If the service sends a wrong value x + Δ instead of x (Δ, delta, is the error), only one term changes, and the score moves by

> Δz = (w ÷ σ) × Δ

"the weight per unit of the input, times the error". For the distance, w ÷ σ = 0.5002 ÷ 591.79 = 0.000845 per km; for the promised days, −0.4491 ÷ 8.157 = −0.0551 per day. A change of the score multiplies the **odds** (the probability divided by its opposite, p ÷ (1 − p), from 'What the weights mean') by e^Δz. Three worked examples on the order to Recife (2,132.35 km, 15 days, p = 0.3201, odds 0.3201 ÷ 0.6799 = 0.4708):

- **Radius 6378.137 km:** the distance becomes 2,134.74 km, Δ = 2.39 km, Δz = 0.000845 × 2.39 = 0.0020, odds × e^0.0020 = × 1.002: p = 0.3206. Nobody can see that.
- **Miles:** 1,324.98 "km", Δ = −807.37 km, Δz = 0.000845 × (−807.37) = −0.682, odds × e^−0.682 = 0.4708 × 0.5055 = 0.2380, p = 0.2380 ÷ 1.2380 = **0.1922** instead of 0.3201.
- **Promised days from hours:** 14 days instead of 15, Δ = −1, Δz = −0.0551 × (−1) = +0.0551, odds × 1.0566 = 0.4974, p = **0.3322**.

The formula sorts the kinds of skew by what they do:

| Kind | Example | What happens to the scores | Ranking (AUC, Leo's list) | Calibration |
|---|---|---|---|---|
| the same shift for every order | promised days −1 | every score moves by the same Δz | unchanged: 0.7343, 76 (the order of the orders cannot change) | moves: ECE 0.0535 → 0.0580 |
| a factor k | radius (× 1.0011), miles (× 0.62), meters (× 1,000) | Δz grows with the distance, so long trips move more than short ones: the balance between distance and promise changes | moves, more the farther k is from 1 | moves |
| random noise | rounding, the median map point | each order moves a little, up or down | blurred a little | almost unchanged |
| a big change on a few orders | first seller (138), unknown area = 0 km (78) | those orders move a lot (0 km instead of the median 444 km: Δz = 0.000845 × (−444) = −0.375, odds × 0.69) | hardly moves in total | hardly moves |

The dose (part 2 of the lab): the served distance multiplied by a factor, or given random noise with a fixed seed, on the exam:

| Change of the distance | AUC | Leo's list | ECE |
|---|---|---|---|
| × 1.0011 (the radius) | 0.7342 | 76 | 0.0535 |
| × 1.01 | 0.7331 | 75 | 0.0540 |
| × 1.1 | 0.7227 | 69 | 0.0583 |
| × 2 | 0.6336 | 54 | 0.1163 |
| × 10 | 0.4421 | 49 | 0.5401 |
| noise of spread 50 km | 0.7345 | 75 | 0.0537 |
| noise of spread 300 km | 0.7246 | 77 | 0.0569 |
| noise of spread 1,000 km | 0.6587 | 64 | 0.0831 |

The damage grows smoothly with the size of the difference, and the score cannot tell a small difference from no difference. (On this summer exam, factors below 1 raise the AUC, × 0.5 to 0.7800, for the reason of part 4.)

### 6. Remove the cause: one source of truth

The cure is not a better second code. It is **no second code**: one **source of truth** for the **feature logic** (the rules that turn raw facts into inputs), used by both sides. The product already works this way, since 'A prediction service':

```text
training:  SQL (ITEM_ROWS_SQL, with ZIP_POSITION_SQL) ─┐
                                                      ├─> features_from_items() ─> the model
serving:   request ─> zip map (ZIP_POSITION_SQL) ─> item_rows() ─┘
```

- **Raw facts in**: the caller sends zip code areas, times and weights, never the inputs.
- **One function** for both sides, `features_from_items()`, and **one SQL text** for the zip map.
- **A twin that cannot be avoided is guarded**: the promised days are counted in SQL for training and in Python (`promised_days()`) for a new order, and a test sends all 96,470 orders through the service's path.

What keeps it so tomorrow, when someone wants 4 ms back? A **guard test**, new in [`tests/test_delivery_consistency.py`](../../tests/test_delivery_consistency.py):

- `test_the_service_calls_the_training_functions`: the service's `features_from_items`, `promised_days` and `load_zip_positions` are the very same function objects as those of `features.py` (Python's `is`), not copies.
- `test_feature_logic_lives_only_in_features_py`: it reads every Python file of `src/orbit/` except `features.py` with Python's `ast` module (which turns code into a tree of its parts) and looks for signs of feature logic: the trigonometry of a distance (`arcsin`, `asin`, `radians`, `deg2rad`, `hypot`, `haversine_distances`), a radius of the Earth (6371, 6378.137), SQL that reads `geolocation`, or the SQL that counts promised days. One known line is written down as an exception with its reason: the safe SQL tool of 'A safe SQL tool' shows its row limit with `SELECT * FROM geolocation`, which computes no input. Apart from it, the scan finds nothing. A file with a hand-written haversine makes it fail, naming the file and the line (practice step 5).

The test runs with the other tests of the model, so `scripts/check_model.sh`, the check before every change, runs it too. The price of one code stays 4 ms per order, out of the 18 ms that a resting service takes per request ('A prediction service'). If the speed is ever needed, the cure is to make the **shared** code fast for one order, so both sides get the faster code.

### 7. The consistency check

Prevention is not proof. The **consistency check** compares, for the **same orders**, the inputs training computed with the inputs serving computes, row by row. It is two new pieces:

- In [`checks.py`](../../src/orbit/models/delivery/checks.py) (added, nothing old changed): `feature_differences(training, served)` gives one row per input (orders compared, orders that differ, orders known on one side only, the largest difference, one example), and `check_same_features(training, served)` turns it into the list of problems, empty when all is well, in the style of `check_examples()`. A value missing on both sides counts as the same; known on one side only is a difference (the "unknown area = 0 km" case).
- [`src/orbit/serving/delivery_consistency.py`](../../src/orbit/serving/delivery_consistency.py), a command: it reads the raw facts of every delivered order, checks each against the service's schema (a real order the service refuses is a problem too), sends them through the service's own path, loads the training inputs with `load_features()`, and compares. It prints a table and "no skew" (exit status 0) or the problems (exit status 1).

**The tolerance.** Two numbers count as the same when

> |training − served| ≤ 1e-9 + 1e-9 × |training|

"the gap is at most one billionth, plus one billionth of the value". For 812.4 km: 1e-9 + 812.4e-9 ≈ 0.0000008 km, less than a millimeter. Why not exact equality? Two reads of the zip map differ by about 0.00000000001 km (1e-11), because PostgreSQL adds the map points in a different order each time ('Which model is the real one? A registry'). The radius skew changes 812.4 km by 0.9 km, a million times more than the tolerance.

On the product: all 96,470 orders compared in about 4 s (8.6 s with loading the data), 0 refused, the largest distance difference 1e-11 km, weights and promised days equal: "no skew". Given a skewed path, for example the radius, on the exam orders, it reports `distance_km: 18,521 of 18,603 orders differ, largest difference ...` with an example order. Every variant of part 4 is caught, and the hand-written twin passes: a twin can be right today, and the check is how you would know.

Where to run it: in the check before every change (the new tests run it on a random 3,000 real orders and confirm that a planted skew of 0.11% is caught), after every new version of the service, and on a schedule. Each run takes seconds.

### 8. Beyond this page: log what the model saw

Our check recomputes the serving side from the raw facts in the database. A stronger design is **feature logging**: the service writes down the exact inputs it gave the model, with the request's id and time, and training reads its inputs **from that log**. Then training uses, by construction, what the model saw when it served: no second code can sneak in, and data that changed between training and serving (source 2 of part 1) changes nothing either. Zinkevich's Rule #29 says it: save the features used at serving time and use them for training. It costs storage, and a new input can only be trained on once the log has collected enough of it. The late-delivery model does not need it yet; 'The same features in training and in serving' does it for a ranker with hundreds of features. A **feature store** (one shared system that computes each feature once and serves the same values to training and to serving) is the same idea at the size of a company: the phase 'The feature platform' builds one.

### Key terms

| Term | Meaning |
|---|---|
| **Training-serving skew** | A difference between the inputs (and so the performance) a model gets in training and the ones it gets when it serves; nothing crashes |
| **Feature logic** | The rules that turn raw facts (zip code areas, times, weights) into the model's inputs |
| **Single source of truth** | One place where a rule is written, used by every side that needs it, so it cannot mean two things |
| **Second code** | Another implementation of the same feature logic, for example a fast hand-written one for serving |
| **Consistency check** | A comparison of the inputs training computed and the inputs serving computed for the same orders, row by row |
| **Guard test** | A test that fails when the design it protects is broken, here when feature logic appears outside `features.py` |
| **Tolerance** | How far two numbers may be apart and still count as equal: here one billionth plus one billionth of the value |
| **Constant shift** | The same error on every order: moves every score equally, so the ranking stays and the calibration moves |
| **Feature logging** | Writing down the exact inputs the model got when it served, to train later from that record |
| **Feature store** | A shared system that computes each feature once and gives the same values to training and serving |

### Common mistakes

- Writing a second, faster code for an input "because it is the same formula". It is the same today; every later change must be made twice, and one of the two will be forgotten.
- Watching only the scores. The radius skew moved the AUC by 0.0001, a thousand times less than the exam's own wandering.
- Watching only ranges and averages. Miles stayed inside every limit; only a row-by-row comparison of the same orders sees every skew.
- Taking a better score as proof that a change is right. Miles raised the summer AUC to 0.7740 and lowered the spring AUC to 0.6284.
- Comparing with `==`. The database moves the last digits; compare with a tolerance far below any real difference.
- Treating "unknown on one side, known on the other" as a small difference. Filling an unknown area with 0 km tells the model "next door".
- Letting callers send the inputs. Take raw facts and compute the inputs in the service, with the training code.
- Forgetting the time of day: `(promised − purchase).days` counts 24-hour periods, not calendar days.
- Fixing the skew by retraining on the skewed inputs without saying so. Then the "fix" is a new model, and it must be validated and registered like one.

### Read more

- Martin Zinkevich, [*Rules of Machine Learning: Best Practices for ML Engineering*](https://developers.google.com/machine-learning/guides/rules-of-ml) (Google): the definition and three sources of training-serving skew, Rule #29 (log the features at serving time), #31 (a joined table may change), #32 (reuse code between training and serving), #37 (measure the skew).
- D. Sculley and others, [*Hidden Technical Debt in Machine Learning Systems*](https://papers.nips.cc/paper_files/paper/2015/hash/86df7dcfd896fcaf2674f757a2463eba-Abstract.html), NeurIPS 2015, the paper of this phase: glue code (code that only connects pieces) and pipeline jungles (tangles of data-preparation steps), the places where second codes grow.
- TensorFlow Data Validation, [*Training-Serving Skew Detection*](https://www.tensorflow.org/tfx/guide/tfdv): a tool that compares training data and serving data automatically.
- IETF, [*RFC 7946: The GeoJSON Format*](https://datatracker.ietf.org/doc/html/rfc7946), section 3.1.1: "The first two elements are longitude and latitude", the order behind our swap variant.
- [*World Geodetic System*](https://en.wikipedia.org/wiki/World_Geodetic_System) (Wikipedia): WGS 84's equatorial radius of 6,378,137 m, the radius behind our first variant.

## Practice

Everything runs in the **terminal**, in the project folder: `cd ~/orbit`. You need **two terminals** for step 4. The scripts read the shop's database (PostgreSQL, in the container `orbit-postgres`) and never write to it. No graphics card. The scripts of the lab are in [`labs/123-one-feature-two-codes/`](../../labs/123-one-feature-two-codes/); each one explains itself at the top.

### 1. Check the product for skew (1 min)

The **consistency check** compares, for every real delivered order, the inputs that training computed with the inputs the service computes from the raw facts:

```bash
uv run python -m orbit.serving.delivery_consistency
echo "exit status: $?"
```

```text
compared 96,470 orders in 4.0 s: training inputs (load_features) against served inputs (the service's path)
  refused by the service's checks: 0
  input             differ   largest difference
  distance_km            0             1.03e-11
  weight_kg              0                    0
  promised_days          0                    0
no skew
exit status: 0
```

(`$?` holds the exit status of the last command.) The largest distance difference changes from run to run in its last digits (we saw 5.29e-12 and 1.03e-11): the database's sums. `--sample 5000` checks a random 5,000 orders in 0.2 s.

### 2. Time the two codes (1 min)

```bash
uv run python labs/123-one-feature-two-codes/second_code.py
```

```text
one order, São Paulo to Recife, median of 2,000 runs:
  training code (order_features)  4.059 ms
  second code, as a DataFrame     0.238 ms
  second code, plain tuples       0.014 ms
  inputs, training code: [2132.351188, 2.5, 15.0]
  inputs, second code:   [2132.3511883606566, 2.5, 15.0]
```

Open [`second_code.py`](../../labs/123-one-feature-two-codes/second_code.py): the frozen dataclass `How` holds every choice of the second code, with the training choices as defaults, and `VARIANTS` changes one choice at a time.

### 3. Measure the damage (3 min)

```bash
uv run python labs/123-one-feature-two-codes/measure_damage.py   # about 15 s
```

It trains the model of the course, reads the raw facts of the 18,603 exam orders (all pass the service's schema), and prints four parts: part 1, every variant on the exam, with the checks that noticed it (the first table below); part 1b, the same on the validation months; part 2, the dose; part 3, the model's learned numbers and the order to Recife under every variant. The beginning:

```text
trained on 77,867 orders; exam 18,603 orders, 672 late (3.61%)
raw exam orders checked by the service's schema: 18,603 valid, 0 refused

part 1: the same exam orders, the distance computed in different ways
how the service computes it      differ   typical      AUC  list  moved     ECE  mean p  noticed by: notes | limits | average | rows
the service's path (one code)         0         -   0.7343    76      0  0.0535  0.0896  - | - | - | no
hand-written twin                     0         -   0.7343    76      0  0.0535  0.0896  - | - | - | no
radius 6378.137 km               18,521     0.448   0.7342    76      1  0.0535  0.0897  - | - | - | yes
...
miles                            18,521       151   0.7740   149    442  0.0402  0.0745  - | - | distance_km -38% | yes
```

Find in the output: the row "promised days from hours" (AUC and list unchanged, ECE up: theory part 5), miles on the validation months (part 1b), and the line "the same pipeline fitted on the exam months" (theory part 4).

### 4. Nothing crashes: the skewed service (3 min)

In the **second terminal**, start the real service with the second code in miles inside it (`SKEW` is an environment variable, a named setting the terminal hands to the program; `--app-dir` tells uvicorn in which folder to find `skewed_service.py`):

```bash
SKEW=miles uv run uvicorn skewed_service:app --app-dir labs/123-one-feature-two-codes --port 8120
```

In the **first terminal**, send it all exam orders and score the answers:

```bash
uv run python labs/123-one-feature-two-codes/over_http.py
```

```text
model late-delivery version 1 (local copy (registry unreachable))
18,603 exam orders in 19 requests: status {200: 19}
answers with a note: 79
AUC 0.7740   Leo's list 149 of 930   ECE 0.0402   mean probability 0.0745
```

(With the tracking server of 'Which model is the real one? A registry' running and `MLFLOW_TRACKING_URI` set, the first line says "registry" instead.) Stop the service with **Ctrl+C**, start it again with `SKEW=none` (the service's own path) and `SKEW=meters`, and run `over_http.py` each time: the table of theory part 3. Stop the service at the end.

### 5. Run the tests, and watch the guard fail (2 min)

```bash
uv run pytest -q tests/test_delivery_consistency.py
```

We got `19 passed` in about 5 s (`17 passed, 2 skipped` without the database). Now plant a second code in the product, run the guard, and remove it again:

```bash
printf 'import math\n\nEARTH_KM = 6371.0\n\n\ndef km(a, b):\n    return 2 * EARTH_KM * math.asin(math.sqrt(a + b))\n' > src/orbit/serving/fast_path.py
uv run pytest -q tests/test_delivery_consistency.py -k lives_only
rm src/orbit/serving/fast_path.py
```

```text
E       AssertionError: assert ['serving/fas...h.py:7: asin'] == []
E         Left contains 2 more items, first extra item: 'serving/fast_path.py:3: 6371.0'
1 failed, 18 deselected in 2.07s
```

The guard names the file and the lines. Check with `git status` that `fast_path.py` is gone.

### What you built

- [`labs/123-one-feature-two-codes/`](../../labs/123-one-feature-two-codes/): `second_code.py` (the hand-written second code with twelve variants, and its timing), `measure_damage.py` (the damage on the exam and the validation months, the dose, the reasons), `skewed_service.py` and `over_http.py` (the real service with a second code inside, and all exam orders over HTTP), `results.md` (every output).
- In [`src/orbit/models/delivery/checks.py`](../../src/orbit/models/delivery/checks.py), added: `feature_differences()` and `check_same_features()`, with the tolerance `SAME_RTOL`, `SAME_ATOL`.
- [`src/orbit/serving/delivery_consistency.py`](../../src/orbit/serving/delivery_consistency.py): the consistency check as a command (`python -m orbit.serving.delivery_consistency [--sample N]`, exit status 0 or 1).
- [`tests/test_delivery_consistency.py`](../../tests/test_delivery_consistency.py): 19 tests: the check catches every kind of skew and lets the last digits pass; the guard keeps the feature logic in `features.py`; the command with fakes; on the real shop, 3,000 orders without skew and a planted skew of 0.11% caught.
- An answer for Maya: what a second code does (nothing crashes; small skews are invisible in every score, large ones change the model in a direction that depends on the month), and the two things that keep it from happening unnoticed: one source of truth with its guard test, and the consistency check.

## Quiz after

These questions are about what you did and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

A few words used below: **training-serving skew** is a difference between the inputs a model gets in training and when it serves; an **input** is a number the model reads; the **exam** is the 18,603 orders from June 2018 on; **AUC** measures how well the model ranks late orders above on-time ones; **Leo's list** is the 930 riskiest exam orders; the **ECE** measures how far the probabilities are from the real share of late orders.

**1.** The service with a second code that computed the distance in miles judged all 18,603 exam orders over HTTP. What happened?

- A. All 19 requests got status 200, the number of answers with a note stayed at 79, and the probabilities were quietly those of a different model (AUC 0.7740 instead of 0.7343)
- B. The service refused the orders with 422, because the distances were outside the limits
- C. The service crashed with 500 on the first request
- D. The notes warned about every order

**Your answer:**

**2.** With the Earth's radius at the equator (6,378.137 km) instead of 6,371 km, 18,521 exam distances changed by a median of 0.45 km, and the AUC went from 0.7343 to 0.7342 with the same 76 on Leo's list. What is the right reading?

- A. The bug does no harm, so it can stay
- B. The exam was too small to see it; with a bigger exam the AUC would show it clearly
- C. The data limits caught it
- D. The change is a thousand times smaller than the exam's own wandering (bootstrap range 0.7178 to 0.7509), so no score can see it, and only a row-by-row comparison catches it; it is still a bug that changes real probabilities

**Your answer:**

**3.** Miles raised the exam AUC to 0.7740 and Leo's list to 149 late orders. What did the lab conclude?

- A. Miles are the better unit, and the product should switch to them
- B. The exam is broken
- C. Luck of the summer: on the validation months (trained before March, scored on March to May) the same skew lowered the AUC from 0.6604 to 0.6284 and the list from 265 to 248; in the summer the promise mattered far more than the distance, so shrinking the distance happened to fit; a skew is an untested change of the model
- D. Any change of a model raises its score once

**Your answer:**

**4.** Counting the promised days from hours made every exam order's promise one day shorter. The AUC stayed 0.7343 and Leo's list 76, while the ECE rose from 0.0535 to 0.0580. Why?

- A. The model ignores the promised days
- B. Only a few orders were affected
- C. The same error on every order moves every score by the same amount (−0.0551 per day × −1 = +0.0551), so the order of the orders, which is all the AUC and the list look at, cannot change; the probabilities all rise a little, which is a calibration problem
- D. The ECE does not depend on the probabilities

**Your answer:**

**5.** The model's weight per unit of distance is w ÷ σ = 0.000845 per km. Miles turned the 2,132.35 km of the order to Recife into 1,324.98. What happens to its score and probability?

- A. The score does not change, because the scale step corrects units
- B. The probability doubles
- C. The score moves by 0.000845 × 0.621371 = 0.0005
- D. The score moves by 0.000845 × (1,324.98 − 2,132.35) = −0.682, the odds are multiplied by e^−0.682 = 0.51, and the probability falls from 0.3201 to 0.1922

**Your answer:**

**6.** Which checks noticed the variant "radius 6378.137 km"?

- A. The service's notes, the data limits and the dashboard of averages, all three
- B. Only the row-by-row consistency check; the notes, the data limits and the averages saw nothing, because a distance 0.11% too long is a perfectly normal distance
- C. None at all
- D. Only the dashboard of averages

**Your answer:**

**7.** The consistency check counts two values as the same when |training − served| ≤ 1e-9 + 1e-9 × |training|. Why not exact equality?

- A. Exact equality is slower to compute
- B. pandas cannot compare decimal numbers exactly
- C. Two reads of the zip map differ by about 1e-11 km, because PostgreSQL adds the map points in a different order each time; the tolerance (under a millimeter for 812 km) lets that noise pass and still catches a real skew such as the radius (0.9 km, a million times more)
- D. Distances are only known to the nearest kilometer

**Your answer:**

**8.** The hand-written twin computed the same inputs as training (it passed the consistency check) and was 290 times faster for one order. Why does the product still keep one code?

- A. The twin is wrong for orders with several sellers
- B. Passing today proves nothing about tomorrow: every later change of the feature logic would have to be made twice, and a forgotten one is a skew that no score shows; the price of one code is 4 ms of an 18 ms request, and if speed is needed, the shared code is made faster
- C. Python forbids two functions with the same result
- D. The twin cannot read the zip map

**Your answer:**

**9.** What does `test_feature_logic_lives_only_in_features_py` look for, and where?

- A. In every Python file of `src/orbit/` except `features.py`: the trigonometry of a distance (`arcsin`, `radians`, `hypot`, ...), a radius of the Earth (6371, 6378.137), SQL that reads `geolocation` or counts promised days; a planted `fast_path.py` made it fail with the file and the lines
- B. In the lab folder, for any copy of the service
- C. In the database, for new tables
- D. In the model file, for changed weights

**Your answer:**

**10.** The idea of feature logging: the service writes down the exact inputs it gave the model, and training reads its inputs from that record. What does it give, and what does it cost?

- A. It makes the model faster at serving, at no cost
- B. Training uses by construction what the model saw when serving, so no second code and no table that changed in between can cause skew; it costs storage, and a new input can be trained on only after the log has collected it
- C. It replaces the need for an exam
- D. It removes the need for the training code

**Your answer:**

## Interview questions

Answer each one out loud, as in an interview, then compare with the model answers in [Answers: interview questions](#answers-interview-questions). **Training-serving skew** is a difference between the inputs a model gets in training and the ones it gets when it serves (answers requests); a **feature** is an input of the model.

### Skew

**1. What is training-serving skew, and how do you prevent it?**
Hint: the definition and its three sources; why nothing crashes; one source of truth for feature logic; raw facts in; guard the twins; a consistency check; logging features at serving time.

**2. How do you detect skew in a system that is already running?**
Hint: compare the same requests on both sides, row by row; with a tolerance; why ranges, averages and scores are not enough (our numbers); where and how often to run it.

**3. A model scores well offline and worse in production. How do you find out why?**
Hint: skew, drift (the world changed since training), leakage in the offline numbers, a feedback loop, a threshold chosen for another period; which comparison tells each apart.

**4. A colleague wants a fast hand-written feature path for serving. What do you say?**
Hint: measure first (4 ms against 0.014 ms, out of 18 ms); what a second code costs over time; making the shared code fast; if a second code is unavoidable, the check that guards it.

**5. A bug made your metric better. What do you do?**
Hint: a metric on one period is one draw; check another period (validation months); why the summer rewarded it; fix the bug, and make the better idea a real, validated model.

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The plan gives this iteration one:

| Bank | Question | Where the answer is |
|---|---|---|
| ML 400 | What is training-serving skew? (How do you prevent and detect it?) | [Interview question 1](#1-what-is-training-serving-skew-and-how-do-you-prevent-it) and 2; theory parts 1, 6, 7 and 8 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 123 | [One feature, two codes: training-serving skew](phase-11-ship-the-first-model/123-one-feature-two-codes-training-serving-skew.md) | Lab | 7/10 | 9/10 | 2027-05-10 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md) (put the next free number in the first column):

```
| N | 123 · One feature, two codes: training-serving skew | The late-delivery model served with a second, hand-written code for its inputs (lab copy), 18,603 exam orders | radius 6378.137 km: AUC 0.7343 → 0.7342, list 76 → 76 (invisible); flat map 0.7312, 72; miles 0.7740, 149 on the exam but 0.6604 → 0.6284 on the validation months; meters 0.4180, 5; promised days −1: AUC unchanged, ECE 0.0535 → 0.0580 | all 19 requests status 200 with every skew; only the row-by-row consistency check caught every variant; second code 0.014 ms against 4.06 ms per order; consistency check of all 96,470 orders in about 4 s, no skew | `uv run python labs/123-one-feature-two-codes/measure_damage.py`; `uv run python -m orbit.serving.delivery_consistency` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 123: training-serving skew, measured and guarded"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'A prediction service', theory part 3: "One twin is left, and it is guarded." The test sends every real order through the service's path, checks that none is refused, and compares the inputs with the training inputs: weights and promised days exactly, distances to one part in a billion (the database's sums move the last digits). This page turns that comparison into a command and a reusable check.
*Why not the others:* A: two codes drift apart over time, when one is changed and the other is not. C: training needs the SQL to build its table, and the service needs Python for orders that are not in the database. D: nothing is rounded; rounding would itself be a difference.

**2. C.** Taught in 'A prediction service', theory part 3: the training query and the service's zip map both use `ZIP_POSITION_SQL`, so both place an area at exactly the same spot. The "median map point" variant of this page shows what a different summary of the same points does: 18,521 exam distances changed by a median of 0.13 km.
*Why not the others:* A: a constant in Python changes nothing in PostgreSQL. B: the service reads `geolocation` once, at start. D: the tests use the same constant.

**3. D.** Taught in 'A prediction service', theory part 2: "The ranges are not written twice: the service reads them from `LIMITS`." It is the same idea as this page's single source of truth, applied to limits instead of feature logic.
*Why not the others:* A: FastAPI has no such defaults; the ranges are ours. B: the checkout page is the caller, whose requests are checked. C: the model file holds a pipeline (medians, averages, spreads, weights), not limits.

**4. C.** Taught in 'The first model, end to end', theory part 5: "A new order gets exactly the same treatment. The fill values and the scaling travel inside the model. Training code and prediction code cannot drift apart." That page already named the drift training-serving skew and pointed to this page.
*Why not the others:* A: one order has no spread to scale by. B: computing them on all orders would leak the exam into the model. D: one order's answer would then depend on the other orders in the batch.

**5. A.** Taught in 'Broadcasting: math without loops', theory part 2: a degree of longitude is 111.2 km only at the equator, 111.0 km at our northernmost area and 94.1 km at our southernmost; one "degree of straight line" was anything from 94.6 to 111.2 km. This page's "flat map" variant makes exactly this mistake and changes the exam distances by a median of 12 km.
*Why not the others:* B: 111.2 km is a degree of latitude (and of longitude only at the equator). C: the radius is 6,371 km. D: it is not the distance; haversine follows the curve of the Earth.

**6. D.** Taught in 'Tests for machine learning code', theory part 5: "A directional test checks the model's rule, not the world: on the summer exam, short promises mattered so much that promised days alone beat the model, and the model trained without distance scored 0.7410"; and the floor "catches a model that lost its most important input, not one that lost a weak input". This page meets the same summer: skews that shrink the distance raised the exam scores.
*Why not the others:* A: the distance is known at the purchase; it is no leak. B: the exam was computed the same way for every model. C: a floor inside the exam's normal wandering would fail on a normal month.

**7. B.** Taught in 'Tests for machine learning code', theory part 8: the check prints for people and returns an exit status for programs, so that `scripts/check_model.sh` and a git hook can stop a step. This page's `delivery_consistency` command does the same: "no skew" and 0, or the problems and 1.
*Why not the others:* A: Python has no such rule; 0 is success by convention. C: the check only reads. D: the exit status is a verdict, not a count.

**8. A.** Taught in 'The first model, end to end', theory part 5: scaled value = (value − average) ÷ spread, so 2.57 means 2.57 standard deviations (typical spreads) above the average training distance of 608.58 km. This page uses the same numbers: a wrong distance changes the score by its weight per spread times the error measured in spreads.
*Why not the others:* B: the scaled value is not a probability or a ratio of probabilities. C: 2,130 ÷ 608.58 = 3.5, a different number. D: a share of orders would come from sorting, not from this formula.

**9. D.** Taught in 'Leakage: when the answer hides in the data', theory part 1: target leakage is "an input filled in after the event, or a consequence of the answer", like `review_days`. Leakage and skew both make the inputs of training differ from the inputs at the moment of the prediction; leakage gives training something the service can never have, skew gives the service something training never had.
*Why not the others:* A: missing values are a data problem, not a leak. B: the language of the code does not make a leak. C: change over time is drift.

**10. A.** Taught in 'Is 70% really 70%? Calibration': the ECE sorts the orders into bins (ours: 10 bins with the same number of orders), compares in each bin the share really late with the mean probability, and adds the gaps weighted by each bin's share. This page uses it to show that a constant shift of the promised days leaves the ranking and moves the calibration (0.0535 → 0.0580).
*Why not the others:* B: that is accuracy. C: that is the Brier score. D: that is a gap between training and exam, not calibration.

### Answers: quiz after

**1. A.** Theory part 3: every request of `over_http.py` got 200, and the notes stayed at 79, because a distance in miles is a believable number of kilometers. The model got numbers it was not trained on and answered with the probabilities of another model.
*Why not the others:* B: miles stay inside the limits (0 to 4,500), so nothing is refused. C: nothing crashed with any variant. D: only meters set off the notes (18,444 answers with a note).

**2. D.** Theory part 4: the bootstrap of 'Tests for machine learning code' gives the exam's own AUC a 95% range of 0.7178 to 0.7509; a change of 0.0001 disappears in it. The row-by-row check reported all 18,521 changed distances. The order to Recife went from 0.3201 to 0.3206: small, but a model that is not the registered one.
*Why not the others:* A: a skew is a bug even when it is small, and the next one may be large. B: even a much bigger exam would leave the AUC moving by 0.0001; the change itself is that small. C: the limits saw nothing.

**3. C.** Theory part 4: on the spring months, miles cost 0.032 of AUC and 17 late orders; the flat map, which lost on the exam, won a little in spring. The pipeline fitted on the summer itself (diagnosis only) weighted the promise −1.64 per spread against −0.45 in training. A skew is a change of the model nobody chose; a better idea is trained, validated and registered on purpose.
*Why not the others:* A: on the validation months miles lose. B: the exam is fine; it is a different season. D: most skews in the table lowered or did not change the score.

**4. C.** Theory part 5: Δz = (w ÷ σ) × Δ = −0.0551 × (−1) = +0.0551 for every order. Adding the same number to every score keeps their order, and the AUC and Leo's list depend only on the order; the probabilities all rise (mean 0.0896 → 0.0941), which the ECE measures.
*Why not the others:* A: the promised days are one of the model's two strong inputs (−0.45 per spread). B: all 18,603 orders changed. D: the ECE compares probabilities with what happened.

**5. D.** Theory part 5: Δz = 0.000845 × (−807.37) = −0.682; odds 0.4708 × e^−0.682 = 0.4708 × 0.5055 = 0.2380; p = 0.2380 ÷ 1.2380 = 0.1922, as the lab printed.
*Why not the others:* A: the scale step uses the training average and spread; it cannot know that the unit changed. B: the probability falls. C: the error is a difference in km (−807), not the factor 0.621.

**6. B.** Theory part 3: a distance 0.11% too long stays inside 0 to 4,500 km and moves the average by 0.11%, far below 5%. Only the comparison of the same order on both sides sees it.
*Why not the others:* A, D: those checks saw only meters (and the averages also miles and the swap). C: the row-by-row check caught it.

**7. C.** Theory part 7: two honest reads differ by about 1e-11 km; the tolerance for 812.4 km is about 8e-7 km, under a millimeter; the radius skew moves it by 0.9 km. A tolerance must be far above the noise and far below any real difference.
*Why not the others:* A: speed is not the reason. B: pandas can compare exactly; the numbers themselves differ. D: the distances have many decimals; rounding them would hide skews.

**8. B.** Theory parts 2 and 6: the twin is right today; the danger is the day one side changes. A second code is a promise to change two places forever, and a forgotten change gives a skew that no score shows (part 4). One code costs 4 ms per order, about a fifth of what a resting service takes per request.
*Why not the others:* A: the twin takes the farthest seller, as training does (it passed the check on all exam orders). C: Python has no such rule. D: the twin uses the same zip map.

**9. A.** Theory part 6 and practice step 5: the test reads the code as a tree with `ast`, not as text, so a comment does not trigger it; the planted file failed with `serving/fast_path.py:3: 6371.0` and `:7: asin`. The lab folder is not scanned on purpose: it holds the broken copy.
*Why not the others:* B: labs may break the path; the product may not. C, D: the test reads Python files only.

**10. B.** Theory part 8, and Zinkevich's Rule #29: training reads what serving gave the model, so code differences and tables that changed in between cannot cause skew. The cost is storage and waiting for the log to fill; 'The same features in training and in serving' builds it for a ranker.
*Why not the others:* A: logging adds a little work at serving. C: the model still needs an honest exam. D: the code that computes the inputs is still needed, once, at serving.

### Answers: interview questions

#### 1. What is training-serving skew, and how do you prevent it?

- **Definition:** a difference between the inputs (and so the performance) a model sees in training and when it serves. Three sources (Zinkevich, *Rules of ML*): two codes that handle the data differently; data that changed between training and serving (a joined table updated); a feedback loop from the model's own answers.
- **Why it is dangerous:** nothing crashes. In our lab, a service with distances in miles answered all 18,603 exam orders with status 200; a radius of 6,378.137 km instead of 6,371 changed every distance by about 0.45 km and moved the AUC by 0.0001, invisible in any score.
- **Prevent it by design:**
  1. **One source of truth** for the feature logic: one function used by training and serving (ours: `features_from_items()`; one SQL text for the zip map).
  2. **Raw facts in:** callers send what they know; the service computes the inputs.
  3. **Fitted values inside the model:** medians and scaling travel in the pipeline.
  4. **Guard the design:** a test that fails when feature logic appears elsewhere; a test on every real order for any twin that cannot be avoided (our promised days, SQL and Python).
- **Detect what slips through:** a consistency check that compares training inputs and served inputs for the same rows, with a tolerance (ours: 96,470 orders in about 4 s, run before every change and on a schedule).
- **The strongest form:** log the features at serving time and train from the log (Rule #29), or a feature store that serves the same values to both.

#### 2. How do you detect skew in a system that is already running?

- **Compare the same requests on both sides, row by row.** Recompute the training-side features for requests the service answered (or for real records), and compare with what the service computed or logged. Report per feature: rows compared, rows that differ, known on one side only, the largest difference, an example.
- **With a tolerance** above the noise (our database moves the last digits by 1e-11 km) and far below any real skew (0.11% = 0.9 km on 812 km).
- **Not with ranges, averages or scores alone:** in our lab, the data limits caught only meters, the averages caught three of eleven variants, the scores could not see the small ones (the exam's own AUC wanders between 0.7178 and 0.7509); the row-by-row comparison caught all eleven.
- **Distribution checks still help** for data that changes over time (drift) and for requests that have no training-side twin.
- **Where:** in the check before every change, after each deployment, and daily on yesterday's traffic; alert on any difference.

#### 3. A model scores well offline and worse in production. How do you find out why?

- **Skew:** recompute the inputs of production requests with the training code and compare row by row (part 7). Any difference is a bug to fix first.
- **Drift:** the world changed (our summer: fewer late orders, the promise mattering more). Compare the input and label distributions of production with training, and score the model on recent labeled data.
- **Leakage in the offline numbers:** the offline score was too good to be true (an input not known at prediction time, a random split). Re-run the offline evaluation as the orders looked at the moment of prediction.
- **A threshold or calibration for another period**, or a **feedback loop** from the model's own decisions.
- **Order of work:** skew is cheapest to rule out and the most common; then leakage; then drift. Fix the biggest measured cause and measure again.

#### 4. A colleague wants a fast hand-written feature path for serving. What do you say?

- **Measure the need:** our shared code takes 4.06 ms per order, the hand-written one 0.014 ms, but a resting service takes about 18 ms per request; the gain may not matter to the user.
- **Say what it costs:** every later change of the feature logic must be made twice, forever; a forgotten one is a skew that no score shows (ours: AUC moved by 0.0001 for a different radius; by luck up or down for larger ones).
- **Offer the better cure:** make the shared code fast for one row, so both sides get it; or precompute (batch) where freshness allows.
- **If a second path is unavoidable** (another language on a device, for example): generate both from one definition, or guard it with a consistency check on real traffic in the check before every change, with a tolerance.

#### 5. A bug made your metric better. What do you do?

- **Do not believe one period.** A metric on one exam is one draw; ours rose from 0.7343 to 0.7740 with distances in miles.
- **Check another period** that the change never saw: on the validation months the same bug lowered the AUC from 0.6604 to 0.6284.
- **Explain it:** the summer rewarded the promise much more than training had (weights −1.64 against −0.45 per spread, fitted on the summer as a diagnosis), so anything that weakened the distance fit the summer by accident.
- **Fix the bug**, and turn the insight into a real experiment: a model trained for it (other weights, a seasonal input, retraining more often), validated honestly, recorded and registered. A skew is a model change nobody chose; a model change must be chosen.

<!-- nav:start -->
**Previous:** [122 · Online or batch?](122-online-or-batch.md) · **Next:** [124 · Threads, processes and async](124-threads-processes-and-async.md) · [Phase 11: Ship the first model](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 40 iterations)
<!-- nav:end -->
