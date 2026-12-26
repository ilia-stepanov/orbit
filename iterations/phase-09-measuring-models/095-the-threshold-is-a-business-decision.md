# 095 · The threshold is a business decision

`ML` · `Lab` · [Phase 09: Is the model any good?](README.md) · 30 minutes

**Goal:** stop choosing the line of the late-delivery model by habit (0.5), by a score (the best F1) or by the size of a team (930 calls), and choose it by money. Put a price in reais on each of the four boxes (a call costs R$ 5, a late parcel nobody warned about R$ 80, a warned one R$ 20), add up the cost of every possible threshold on the 18,603 exam orders, and find the cheapest. Derive the formula that gives the threshold in one line, 5 ÷ (5 + 60) = 0.0769, and see why it lands far from the cheapest line on the exam (0.1267): the formula trusts the probabilities, and ours are 2.5 times too high in the summer of 2018. Then do it honestly: choose on months set aside from the training period, look at the exam once, and watch a threshold chosen in a stormy spring lose R$ 28,880 in a calm summer, while Leo's limit of 930 calls keeps the damage away.

**You will learn:** why a probability is not yet a decision, and who chooses the line; what a cost matrix is, and how to set its prices with the people who own the money; the expected cost of a rule, read out loud and worked on Leo's list; how to try every distinct probability as a threshold with one sort and one pass (a sweep), and why a grid of 100 evenly spaced thresholds misses most of the action; the break-even formula for one order, (C_FP − C_TN) ÷ ((C_FP − C_TN) + (C_FN − C_TP)), and its short form C_FP ÷ (C_FP + C_FN) when right answers cost nothing; why only the differences between prices matter (regret); why the formula needs calibrated probabilities, shown on three sets of orders; why the threshold is chosen on a validation set and never on the exam, and what happens when the validation months do not look like the exam months; how the best threshold moves when a price changes (sensitivity); what a limit on the number of calls does, and why a limit must be kept as a count, not as a threshold number; how sure the saving is (a paired bootstrap); scikit-learn's `TunedThresholdClassifierCV`, which does the same job; and the answer to "how do you choose the decision threshold when the two kinds of mistake have different costs?".

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Probability, threshold:** the late-delivery model gives every order a probability of being late (a number from 0 to 1); a threshold turns it into yes or no ('The first model, end to end').
- **The four boxes:** caught (true positive, **TP**: late and called), false alarm (false positive, **FP**: on time and called), missed (false negative, **FN**: late and not called), correctly ignored (true negative, **TN**: on time and not called). **Precision** is TP ÷ (TP + FP), **recall** TP ÷ (TP + FN), and **F1** = 2 TP ÷ (2 TP + FP + FN) ('Precision and recall').
- **Leo's list:** the 930 riskiest exam orders (5%, one order in twenty): 76 late (TP), 854 on time (FP), with 596 late orders missed. The best F1 on the exam, 0.1472, is reached by calling the 4,640 riskiest orders (probability 0.1095 or more) ('Precision and recall').
- **Paired bootstrap:** a way to see how sure a difference between two versions is, when both were scored on the same cases: draw the cases again many times at random and look at the spread of the difference ('Is the difference real?').
- **Reais (R$):** the money of Brazil, where the shop's orders come from.
- **NumPy, scikit-learn, pytest:** NumPy is the Python library for fast math on arrays of numbers; scikit-learn is the well-known library of ready-made models and scores; pytest runs tests, small functions that check that code gives the right answers.

> **From Sam, finance:** Leo's team calls one customer in twenty about a late parcel, and the data team keeps changing which ones: 0.5 one month, "the best F1" the next. Each call costs us money, and so does every late parcel nobody warned about, much more. Leo and I have agreed on a price for each case; they are our best guesses, not facts. Choose the line by money: tell me which threshold costs least, how much it saves against not calling at all, and what changes if our prices are wrong.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Run the lab, read the helper, try your own prices | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Four come from 'Precision and recall', whose four boxes this page prices; one each from 'The first model, end to end' (what a probability means), 'From a business goal to an ML task' (what a warning costs) and 'Logistic regression by hand' (a threshold on the score). Three come from further back: the quantile loss of 'Losses: how a model is punished', which already put two prices on two kinds of mistake, the paired comparison of 'Is the difference real?' and the prior of 'Likelihood and priors'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 095` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **probability** is a number from 0 to 1 that says how likely something is; a **threshold** is the probability above which a model says yes; the **exam** (test set) is the 18,603 orders the late-delivery model never saw while learning, 672 of them late; **TP, FP, FN, TN** are the four boxes: caught, false alarm, missed, correctly ignored.

**1.** *(review: 'Precision and recall')* At the threshold 0.1 the late-delivery model called 6,279 exam orders late: TP 469, FP 5,810, FN 203, TN 12,121. What is its precision, TP ÷ (TP + FP)?

- A. 0.0252
- B. 0.0747
- C. 0.6768
- D. 0.6979

**Your answer:**

**2.** *(review: 'Precision and recall')* F1 can be written with the counts, F1 = 2 TP ÷ (2 TP + FP + FN). Which box does not appear in it at all?

- A. TP, the caught orders
- B. FP, the false alarms
- C. TN, the correctly ignored orders
- D. FN, the missed orders

**Your answer:**

**3.** *(review: 'Precision and recall')* The **lift** of a list is its precision divided by the base rate (the share of late orders). A list has precision 0.0722 on the exam, where the base rate is 0.0361. What is its lift?

- A. 2.0
- B. 2.26
- C. 3.61
- D. 7.22

**Your answer:**

**4.** *(review: 'Precision and recall')* Lowering the threshold from 0.15 to 0.12 took the list from 1,295 calls with 95 late (precision 0.0734) to 3,105 calls with 260 late (precision 0.0837). How can precision rise when the threshold goes down?

- A. A lower threshold always raises precision
- B. The 1,810 orders that joined the list hold 165 late ones, 9.1%, a larger share than the 7.3% of the list so far, so the share of late orders in the whole list goes up
- C. The probabilities were computed again at the new threshold
- D. Precision divides by all 672 late orders, which did not change

**Your answer:**

**5.** *(review: 'The first model, end to end')* That page explained a probability with a weather forecast: "70% chance of rain". If the forecast is good, what does that number promise?

- A. It will rain for 70% of the day
- B. It will rain on 70% of the area
- C. On the days it says 70%, it rains on about 7 days out of 10
- D. The forecaster is 70% sure of the temperature

**Your answer:**

**6.** *(review: 'From a business goal to an ML task')* Framing A, "warn early", has Leo's team warn the customer before the promised day passes. What did that page name as its catch?

- A. The label of a late order is not known for past orders
- B. Nobody knows what to do with the prediction
- C. The review arrives after the harm is done
- D. Warnings to orders that arrive on time annoy people

**Your answer:**

**7.** *(review: 'Logistic regression by hand')* `predict(x, threshold=t)` says yes when the probability is above t. The same rule on the score z is "yes when z is above ln(t ÷ (1 − t))", where ln is the natural logarithm. What is that score for t = 0.2?

- A. −1.609
- B. −1.386
- C. −0.223
- D. 1.386

**Your answer:**

**8.** *(review: 'Losses: how a model is punished')* Leo wants a delivery date that 19 parcels out of 20 beat. With the quantile loss (a parcel slower than the line costs τ per day, a faster one 1 − τ per day), which τ (tau), and why?

- A. τ = 0.05, because only one parcel in twenty may be late
- B. τ = 0.5, because the median is the safest line
- C. τ = 0.95: a parcel slower than the line costs 19 times as much as a faster one (0.95 against 0.05), and the pushes balance when 19 parcels are below the line for each one above
- D. τ = 19, the ratio of the two counts

**Your answer:**

**9.** *(review: 'Is the difference real?')* Two thresholds of the same model are scored on the same 18,603 exam orders, and you want a range for the difference of their costs. Why a paired bootstrap?

- A. Each draw picks the same orders for both thresholds, so the luck of which orders were drawn cancels in the difference, and the range is narrower and honest
- B. A paired bootstrap needs fewer draws, so it runs faster
- C. The two thresholds were scored on different orders
- D. An unpaired bootstrap cannot be computed on costs

**Your answer:**

**10.** *(review: 'Likelihood and priors')* Bayes' rule says posterior = likelihood × prior ÷ P(data). What is the **prior**?

- A. The probability of the data for given numbers of the model
- B. The belief after the data has been seen
- C. The number with the largest likelihood
- D. The belief about the numbers before the data, as a probability for every possible value

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

A probability and a decision, prices on the four boxes, the expected cost, the sweep, the formula, what the formula assumes, the honest choice on validation, sensitivity, a limit on calls, and what the money says. Every new word is explained the first time it appears. Every number about the shop comes from [`threshold_by_cost.py`](../../labs/095-the-threshold-is-a-business-decision/threshold_by_cost.py) (practice step 1), run on this server; its full output is in [`results.md`](../../labs/095-the-threshold-is-a-business-decision/results.md).

**The model of this phase**, as in 'Precision and recall': the first late-delivery model, trained exactly as [`train.py`](../../src/orbit/models/delivery/train.py) trains it (holes filled with the training medians, the three inputs distance, weight and promised days put on one scale, scikit-learn's logistic regression with its default settings), on the 77,867 orders bought before 1 June 2018. It gives a probability of "late" to each of the **18,603 exam orders** of June to August 2018: **672 late, 17,931 on time**.

### 1. A probability is not a decision

The model says "this order has a 13% chance of being late". Leo's team must do something or nothing: call the customer, or not. Between the two stands the **decision threshold**: the probability at or above which the team acts. In this lab an order is **called** when its probability is **at or above** the threshold, the rule of scikit-learn's threshold tools; `predict()` and 'Precision and recall' used "strictly above". The two differ only for an order whose probability equals the threshold exactly, which almost never happens with 18,572 different probabilities among 18,603 orders, but say which rule you use.

So far the course has met three ways of choosing the line, and none of them asked what anything costs:

- **0.5**, the default of `predict()`: call when late is more likely than not. On the exam it calls 3 orders.
- **The best F1**: 0.1095, 4,640 calls. F1 counts a false alarm and a miss as equally bad.
- **Leo's list**: the riskiest 930, because his team can call one order in twenty.

A threshold, together with what it gives (its four boxes, its precision and recall, its cost), is called an **operating point**: the point at which the model is operated. A model has one ranking and many possible operating points. Choosing one is not a statistics question. It is a question of what each kind of mistake costs and what the team can do, and the people who own those answers must be in the room. An everyday picture: a smoke alarm. How sensitive to set it is decided by what a missed fire costs against what a false alarm at every burnt toast costs; a kitchen alarm and a server-room alarm are set differently, with the same sensor.

### 2. Prices on the four boxes: the cost matrix

Each box gets a price per order. The table of four prices is the **cost matrix**; each price is a **cost of an error** (or of a right answer: right answers can cost money too). These are the prices Sam (finance) and Leo (support) agreed on, in reais per order. They are **assumptions**, not measurements: Orbit's shop has no data on calls or on customers who left. Writing them down is the point: anyone can change one and see what moves.

| Box | Price | Why (the assumption) |
|---|---|---|
| correctly ignored, TN | **R$ 0** | nothing happens: the baseline every other price is measured from |
| false alarm, FP | **R$ 5** | one call: about 5 minutes of an agent who costs about R$ 60 an hour with everything |
| missed, FN | **R$ 80** | two "where is my parcel?" contacts with support (R$ 10 each) + R$ 60 of expected lost profit: about 60% of late customers give 1 or 2 stars ('From a business goal to an ML task' measured 62.47%), and an angry customer is assumed to take R$ 100 of future profit away |
| caught, TP | **R$ 20** | the call (R$ 5) + R$ 15: the parcel is still late, but the customer knows the new date and does not write to support; Leo assumes about 15% of warned customers still get angry (15% × R$ 100) |

Read the table as the ticket said: a late parcel nobody warned about (R$ 80) costs 16 times as much as a needless call (R$ 5). The prices live in the product, as `PRICES` in [`src/orbit/models/delivery/threshold.py`](../../src/orbit/models/delivery/threshold.py), with these reasons in the comments.

Two habits when you set prices with a business: price **every** box, including the right answers (a caught late order still costs R$ 20), and ask "compared with what?": here, every price is compared with doing nothing for an on-time order.

### 3. The expected cost of a rule

A rule (a threshold, or "the 930 riskiest") puts every exam order into one box. Its total cost is each count times its price; divided by the number of orders, it is the **expected cost**, the average cost of one order under that rule:

> expected cost = (C_TP × TP + C_FP × FP + C_FN × FN + C_TN × TN) ÷ n

Read it as "the expected cost is the price of a catch times the catches, plus the price of a false alarm times the false alarms, plus the price of a miss times the misses, plus the price of an ignored order times those, all divided by the number of orders". C stands for cost, and n is the number of orders. Worked on **Leo's list** (TP 76, FP 854, FN 596, TN 17,077):

> (20 × 76 + 5 × 854 + 80 × 596 + 0 × 17,077) ÷ 18,603 = (1,520 + 4,270 + 47,680) ÷ 18,603 = 53,470 ÷ 18,603 = **R$ 2.874** per order

**Calling nobody** costs 80 × 672 = R$ 53,760, or **R$ 2.890** per order: every late parcel is missed. So Leo's list saves R$ 290 over the three months of the exam. The **saving** of a rule is the cost of calling nobody minus its cost. Every rule of part 1, priced (lab part 2):

| Rule on the exam | Called | TP | FP | FN | Total cost | Per order | Saving |
|---|---|---|---|---|---|---|---|
| call nobody | 0 | 0 | 0 | 672 | R$ 53,760 | 2.890 | 0 |
| call everybody | 18,603 | 672 | 17,931 | 0 | R$ 103,095 | 5.542 | **−49,335** |
| threshold 0.5 | 3 | 2 | 1 | 670 | R$ 53,645 | 2.884 | 115 |
| best F1, p ≥ 0.1095 | 4,640 | 391 | 4,249 | 281 | R$ 51,545 | 2.771 | 2,215 |
| Leo's list, top 930 | 930 | 76 | 854 | 596 | R$ 53,470 | 2.874 | 290 |
| the formula of part 5, p ≥ 0.0769 | 10,805 | 588 | 10,217 | 84 | R$ 69,565 | 3.739 | **−15,805** |
| cheapest line on the exam, p ≥ 0.1267 | 2,475 | 230 | 2,245 | 442 | R$ 51,185 | 2.751 | **2,575** |

Three things to see. The cheapest line saves R$ 2,575, under 5% of the bill: the first model is weak, and its precision on the exam (about 8%) is close to the point where a call pays for itself (part 5). The best F1 comes close to it, by luck: F1 knows nothing about the prices. And the formula, which part 5 derives and which is right in theory, **loses** R$ 15,805: part 6 explains why. (The last row looks at the exam's answers to find the cheapest line: it is **hindsight**, a number nobody could have had in advance. Part 7 does it honestly.)

### 4. Try every line: the sweep

How do you find the cheapest threshold? Not by trying 0.1, 0.2, 0.3: the cost changes only when the threshold passes an order's probability, so the only thresholds worth trying are the distinct probabilities themselves, plus "call nobody". On the exam there are **18,572** distinct probabilities. Trying them one by one, counting the boxes each time, is 18,572 passes over 18,603 orders. The **sweep** does it in one sort and one pass:

1. Sort the orders from the highest probability down.
2. Walk down the list keeping two running totals: late orders so far (TP if you called everything up to here) and on-time orders so far (FP). Then FN = 672 − TP and TN = 17,931 − FP.
3. Keep one row per distinct probability (orders with the same probability must be called together: no line can split them), price each row, take the smallest.

This is the walk of the best F1 in 'Precision and recall', with a price instead of F1. Sorting costs O(n log n) (the work grows a little faster than the number of orders), the walk O(n). On our server one sweep of the exam takes **2.4 ms** (median of 5 runs). The list of every line and its cost is the **cost curve**. Here is its shape, as the saving against calling nobody (lab part 3; # = R$ 200 saved, − = R$ 1,000 lost):

```
     3 calls  p >= 0.5882  saving R$      115
   100 calls  p >= 0.2897  saving R$      800  ####
   200 calls  p >= 0.2566  saving R$      885  ####
   500 calls  p >= 0.2068  saving R$      490  ##
   930 calls  p >= 0.1684  saving R$      290  #
 1,500 calls  p >= 0.1432  saving R$     -740
 2,000 calls  p >= 0.1323  saving R$      920  ####
 2,475 calls  p >= 0.1267  saving R$    2,575  ############
 3,000 calls  p >= 0.1211  saving R$    1,640  ########
 4,640 calls  p >= 0.1095  saving R$    2,215  ###########
 6,000 calls  p >= 0.1013  saving R$     -295
 8,000 calls  p >= 0.0910  saving R$   -5,095  -----
10,000 calls  p >= 0.0806  saving R$  -12,625  ------------
18,603 calls  p >= 0.0062  saving R$  -49,335  ----------------------------------------
```

The curve is bumpy: a band of orders between 0.13 and 0.14 holds few late ones and costs money, the next band pays again. Read the bumps as a warning: on one exam, the exact cheapest point is partly luck (part 9 measures how much).

**Why not a grid?** scikit-learn's `TunedThresholdClassifierCV` (the library's tool for choosing a threshold, part 7) tries `thresholds=100` by default: 100 thresholds evenly spaced from the lowest probability to the highest. On the validation months they run from 0.0003 to 0.6096 in steps of 0.0062, and only **33 of the 100** lie below 0.2, where **99.4%** of the orders are. On a model whose probabilities crowd near the bottom, an even grid spends most of its tries where nobody is. Here it still landed near the best (0.0618 against 0.0593, R$ 119,530 against R$ 118,975 on validation), but the sweep is exact and cheaper: given every distinct probability, the library found exactly our answer, in 53 seconds against our 2.4 ms per sweep.

### 5. The formula: one order, two choices

There is a shortcut, if the probabilities can be trusted. Take **one** order whose probability of being late is p. Leo can call or not:

> cost of calling = p × C_TP + (1 − p) × C_FP
> cost of not calling = p × C_FN + (1 − p) × C_TN

Read them as "if we call, with chance p the order is late and we pay the price of a catch, and with chance one minus p it is on time and we pay for a false alarm; if we do not call, we pay for a miss or for nothing". Worked with our prices for p = 0.10: calling costs 0.1 × 20 + 0.9 × 5 = 2 + 4.5 = **6.50**; not calling costs 0.1 × 80 + 0.9 × 0 = **8.00**: call. For p = 0.05: calling 1 + 4.75 = **5.75**, not calling **4.00**: do not call.

Calling is cheaper when the first line is below the second. Move the terms around and you get the **break-even probability** p*, where the two cost the same:

> p* = (C_FP − C_TN) ÷ ((C_FP − C_TN) + (C_FN − C_TP))

Read it as "p star is the extra cost of a false alarm, divided by that extra cost plus the extra cost of a miss". Each bracket is the price of a mistake minus the price of the right answer for the same order: what the mistake **adds**. That difference is called the **regret** of the mistake. Worked:

> p* = (5 − 0) ÷ ((5 − 0) + (80 − 20)) = 5 ÷ (5 + 60) = 5 ÷ 65 = **0.0769**

Call every order whose probability is above 7.69%. Check: at p = 0.0769, calling costs 0.0769 × 20 + 0.9231 × 5 = 6.15 and not calling 0.0769 × 80 = 6.15. Another reading of the same number: a call pays for itself when at least 1 called order in 13 is really late, a precision of 0.0769. That is why the model's precision of about 8% on the exam (part 3) saves so little.

**The short form.** When right answers cost nothing (C_TP = C_TN = 0), the formula becomes

> p* = C_FP ÷ (C_FP + C_FN)

Read it as "the price of a false alarm divided by the price of a false alarm plus the price of a miss". It is the form most books show. The trap: using it with our full prices gives 5 ÷ (5 + 80) = **0.0588**, which forgets that a caught order still costs R$ 20. Use the short form only with prices that are already regrets: miss **60**, false alarm **5**. Changing the prices that way (subtract R$ 20 from both boxes of the late orders, R$ 0 from both of the on-time ones) makes every possible rule cheaper by the same amount, 672 × 20 = R$ 13,440, so the cheapest threshold does not move: the lab checks it (part 9: R$ 51,185 against R$ 37,745, both at 0.1267). **Only the differences between prices decide the threshold.**

A ratio says the same: the miss's regret is 12 times the false alarm's (60 ÷ 5), and p* = 1 ÷ (1 + 12). The ratio is what you must get roughly right; the level of the prices only scales the bill.

**You met this balance before.** The quantile loss of 'Losses: how a model is punished' charged τ for a parcel slower than the line and 1 − τ for a faster one, and the line settled where τ × (share above) = (1 − τ) × (share below). Two prices for two kinds of mistake decide where a line goes, there for a date, here for a probability.

### 6. The formula trusts the probabilities

The formula treats p as a true chance: of the orders given 0.0769, about 7.69 in 100 really late. A probability that means what it says is called **calibrated** (the weather forecast of 'The first model, end to end': on the days it says 70%, it rains on about 7 in 10). If the probabilities are too high or too low, the formula draws the line in the wrong place. The lab compares the formula with the cheapest line on three sets of orders (lab part 4):

| Orders | Late share | Average probability | Cheapest line | Cost per order there | At the formula, 0.0769 | Orders with 0.07 ≤ p < 0.085: really late |
|---|---|---|---|---|---|---|
| training, the model's own 77,867 | 7.53% | 7.53% | **0.0740** | 5.310 | 5.327 | 7.8% |
| validation, March to May 2018 | 10.11% | 7.06% | **0.0593** | 5.790 | 6.541 | 10.9% |
| exam, June to August 2018 | 3.61% | 8.96% | **0.1267** | 2.751 | 3.739 | 1.6% |

(The validation rows are scored by a copy of the model trained only on the orders before March: part 7.)

Read the last column first: it looks at the orders whose probability is close to 0.0769 and asks how many were late. On the training orders, 7.8%: the probabilities are right there, and the formula and the sweep agree (0.0769 against 0.0740, costs within 2 centavos, hundredths of a real, per order). In the validation months, 10.9% of those orders were late: the probabilities are **too low**, and the cheapest line sits **below** the formula. On the exam, 1.6%: the probabilities are about 2.5 times **too high** (average 8.96% against 3.61% late), and the cheapest line sits **above** the formula. A logistic regression is calibrated on average on the data it learned from ('The first model, end to end' saw its probabilities average exactly 7.53% there), and nowhere else is that guaranteed.

So the rule is: **a threshold computed from probabilities assumes they are calibrated.** Check calibration before you use the formula, or repair the probabilities first. How to measure and repair it is the subject of 'Is 70% really 70%? Calibration'. When probabilities are not trusted, the sweep on fresh orders with known answers still works: it only needs the order of the scores and the prices.

### 7. Choose on validation, look at the exam once

The cheapest line of part 3, 0.1267, was found by looking at the exam's answers. Choosing anything on the exam turns it into training data: the score it gives afterwards is too good, because the choice was fitted to its luck. The honest way sets aside a **validation set**: orders from the training period, kept out of training, on which the choices (here the threshold) are made. The exam is used once, at the end, to report what the choice gives. ('An honest exam: validation' compares ways of building such sets.)

Our validation set is the last three months of the training period, as long as the exam: **20,550 orders bought from March to May 2018** (2,077 late, 10.11%). A copy of the same pipeline is trained on the **57,317 orders bought before March**, scores the validation orders, and the sweep picks the cheapest line there. Then the model of the phase (trained on all 77,867) uses that line on the exam. Results (lab part 5):

| Where the line was chosen | Threshold | Calls on the exam | Exam cost | Saving on the exam |
|---|---|---|---|---|
| validation, March to May | 0.0593 | 14,109 | R$ 82,640 | **−28,880** |
| the same line with the copy trained before March | 0.0593 | 13,199 | R$ 78,740 | −24,980 |
| hindsight, on the exam itself | 0.1267 | 2,475 | R$ 51,185 | +2,575 |

The honest choice **loses** R$ 28,880. Nothing is wrong with the method; the months are. March 2018 was the stormiest month of the data (18.96% of its orders late, 'Look before you model'), June 2018 the calmest (1.16%). In the validation months, about one order in ten was late, so a call to almost any customer paid for itself (above one in thirteen), and the sweep said "call two thirds of them". In the summer, one order in 28 was late, and the same line called 14,109 customers to catch 641 late parcels. The validation set did its job, it gave an honest answer to "what would this line have done in the spring?"; the spring was not the summer.

What this teaches:

- **Never choose on the exam.** The hindsight line is not a result. If you had chosen it on the exam and reported R$ 2,575, you would have promised Sam money that a fresh period might not deliver (part 9).
- **A threshold is tied to the period and to the share of late orders.** When the share of positives changes, the right threshold changes, even if the model ranks as well as before. This is called **prior shift** (the prior of 'Likelihood and priors' is the belief before the data, here the share of late orders); 'Rare classes' moves the threshold on purpose when it happens.
- **Keep watching.** A threshold in production must be checked against fresh orders with known answers, month by month: monitoring.

**scikit-learn's tool does the same.** `TunedThresholdClassifierCV` (in `sklearn.model_selection`, version 1.10, checked with `help()`) takes a model and a score to make as large as possible, chooses the threshold on validation splits, then trains the model again on everything (`refit=True`). Two of its defaults would not fit here: `cv=None` means 5-fold stratified cross-validation (the data cut at random into 5 parts with the same share of late orders, each part used once for validation), which mixes the months (we pass one time split instead, `cv=[(early_rows, validation_rows)]`), and `thresholds=100` is the even grid of part 4. Its threshold rule is "probability at or above". With our cost turned into a score (`make_scorer(cost, greater_is_better=False)`, so that it maximizes minus the cost) and every distinct validation probability as `thresholds`, it chose **0.0593**, exactly our sweep, with the same validation cost, R$ 118,975.

### 8. How sensitive is the choice?

The prices are guesses, and the least certain one is the price of a miss (the lost future profit). Keep the call at R$ 5 and a caught order at R$ 20, and change the miss (lab part 6):

| Miss | Regret ratio (miss ÷ false alarm) | Formula p* | Chosen on validation | Called there | That line's saving on the exam | Hindsight on the exam: line, calls, saving |
|---|---|---|---|---|---|---|
| R$ 30 | 2 | 0.3333 | 0.1844 | 1.0% | R$ −2,640 | 0.6368, 2, R$ 20 |
| R$ 40 | 4 | 0.2000 | 0.1079 | 7.7% | R$ −14,380 | 0.3187, 41, R$ 95 |
| R$ 50 | 6 | 0.1429 | 0.0897 | 12.9% | R$ −22,275 | 0.2921, 92, R$ 240 |
| R$ 60 | 8 | 0.1111 | 0.0659 | 52.0% | R$ −36,305 | 0.2921, 92, R$ 440 |
| **R$ 80** | **12** | **0.0769** | **0.0593** | **67.0%** | **R$ −28,880** | **0.1267, 2,475, R$ 2,575** |
| R$ 100 | 16 | 0.0588 | 0.0576 | 70.8% | R$ −16,965 | 0.1095, 4,640, R$ 10,035 |
| R$ 140 | 24 | 0.0400 | 0.0353 | 95.6% | R$ −3,450 | 0.0988, 6,497, R$ 28,140 |
| R$ 200 | 36 | 0.0270 | 0.0289 | 98.3% | R$ +34,275 | 0.0926, 7,677, R$ 60,035 |

Read it down the columns:

- **The pricier a miss, the lower the line.** The formula falls from 0.33 to 0.027 as the ratio goes from 2 to 36: p* = 1 ÷ (1 + ratio). The same direction in every column.
- **The decision is sensitive near our prices.** Between a miss of R$ 60 and R$ 100 the hindsight best goes from 92 calls to 4,640 calls. When the cost curve is flat and bumpy, a small change of a price moves the best point far. Show Sam this table, not one number.
- **A weak model only pays when misses are dear.** At R$ 30 the best possible line saves R$ 20. At R$ 200 even the stormy-spring line saves money on the exam, because calling almost everybody is cheap compared with missing.
- **The validation line loses at every price but the last**, for the reason of part 7. The prices are not the main risk here; the shift between the months is.

### 9. A limit on calls

Leo's team can call one order in twenty: **930** of the exam's 18,603 orders. (The exam covers 90 days, so that is about ten calls a day.) A limit like this is a **capacity constraint**: the cheapest line is looked for only among lines that call at most 930 orders. The product helper takes it as `max_called` (lab part 7):

| Rule | Calls on the exam | TP | FP | Exam cost | Saving |
|---|---|---|---|---|---|
| validation with the limit (at most 1,028 of 20,550): the number 0.1270, used on the exam | 2,449 | 226 | 2,223 | R$ 51,315 | 2,445 |
| **the operating point: the riskiest 930, never below 0.0593** | **930** | **76** | **854** | **R$ 53,470** | **290** |
| hindsight with at most 930 calls: p ≥ 0.2534 | 212 | 30 | 182 | R$ 52,870 | 890 |

Three lessons:

- **On validation the limit binds.** The cheapest line with at most 1,028 calls uses all 1,028 (more calls would still pay in the spring). So the honest choice under the limit is "call the riskiest 5%".
- **Keep a limit as a count, not as a threshold number.** The line that gave 1,028 calls in the spring, 0.1270, gives **2,449** calls in the summer, because the summer's probabilities run higher. A threshold number does not carry its share of calls into another period. The team can make 930 calls, so the product must take the riskiest orders until the calls run out (top k), and use the threshold only as a floor below which nobody is called even if calls are left. (This lab applies the limit to the whole exam at once; a real system applies it day by day.)
- **A limit is not an obligation.** With hindsight, the cheapest use of up to 930 calls makes only 212: below 0.25 the summer's bands do not pay. That again needs the exam's answers; it tells Sam where a better model or better calibration would earn money.

**The operating point we name:** call the riskiest 5% of the orders, never one below the probability 0.0593 chosen on validation. On the exam the 930th probability is 0.1684, so the floor never bites, and the operating point is Leo's list: TP 76, FP 854, FN 596, TN 17,077, precision 0.0817, recall 0.1131, R$ 53,470.

**How sure is the saving?** The lab draws the 18,603 exam orders again 2,000 times (seed 0), the same orders for both rules (a paired bootstrap, as in 'Is the difference real?'), and looks at the saving per order against calling nobody (lab part 8):

| Rule | Saving per order | 95% range | Over the exam |
|---|---|---|---|
| operating point (top 930) | +0.016 | −0.038 to +0.072 | R$ −710 to +1,340 |
| hindsight, p ≥ 0.1267 | +0.138 | +0.045 to +0.233 | R$ +830 to +4,331 |
| validation line, p ≥ 0.0593 | −1.552 | −1.719 to −1.387 | R$ −31,980 to −25,800 |

The operating point's range holds 0: on this exam it cannot be told apart from calling nobody. The hindsight range looks safely positive, but it is too kind: the line was chosen on these same orders, so the bootstrap measures the noise of the exam, not the luck of the choice. The validation line's loss is real.

### 10. What the money says

For Sam and Leo, in four sentences. With these prices a call pays when at least 1 called customer in 13 has a late parcel; the first model's riskiest list holds about 1 in 12 in a calm summer, so the calls barely pay (R$ 290 saved, within noise), while in a stormy spring almost any call paid. Do not raise the number of calls on the strength of a line chosen in other months: the line chosen in the spring would have lost R$ 28,880 in the summer, and the limit of 930 calls is what kept that from happening. The prices matter less than the shift between months, but the decision is sensitive: show the table of part 8. Two things would earn real money: probabilities that are calibrated, so that the formula can be used month by month ('Is 70% really 70%? Calibration'), and a model that ranks better (the trees and boosting of a later phase).

**Which metric when the two mistakes cost differently?** Not accuracy (it counts every mistake the same) and not F1 (it counts a false alarm and a miss the same and ignores the right answers). Use the **expected cost** with the agreed prices, at the operating point the business will use, next to the cost of doing nothing; report precision and recall beside it so people can see which mistakes it makes. **F-beta** ('Precision and recall') is a rough knob when no prices exist: a larger β weighs misses more, but β is not a price and F-beta still ignores the right answers. Curves that judge every threshold at once (ROC in 'ROC-AUC by hand', precision-recall curves in 'ROC or precision-recall?') judge the ranking; the prices choose the point on it.

**Where the code is.** The prices, the formula and the sweep are a small product helper, [`src/orbit/models/delivery/threshold.py`](../../src/orbit/models/delivery/threshold.py): `CostMatrix` (with `regret()`), `PRICES`, `CALL_SHARE`, `total_cost()`, `expected_cost()`, `break_even()`, `cost_curve()` and `best_threshold(..., max_called=...)`. It is in the product and not in the lab because every later model of late deliveries must be priced the same way, and because the service that serves the model will need its operating point. It holds the prices and the limit but no threshold number: the threshold belongs to a model and a period, and is chosen again on validation each time the model is trained.

### Key terms

| Term | Meaning |
|---|---|
| **Decision threshold** | The probability at or above which the business acts (here: Leo's team calls); chosen by people from costs and capacity, not by the model |
| **Operating point** | The threshold that is used, with what it gives: its four counts, precision, recall and cost (ours: the riskiest 930, never below 0.0593) |
| **Cost of an error** | What one false alarm or one miss costs the business, compared with doing nothing (a call R$ 5, an unwarned late parcel R$ 80) |
| **Cost matrix** | The table of four prices, one per box (TP R$ 20, FP R$ 5, FN R$ 80, TN R$ 0); assumptions agreed with the people who own the money |
| **Expected cost** | (C_TP × TP + C_FP × FP + C_FN × FN + C_TN × TN) ÷ n: the average cost of one order under a rule (Leo's list R$ 2.874, calling nobody R$ 2.890) |
| **Saving** | The cost of calling nobody minus the cost of a rule |
| **Break-even probability** | The probability at which acting and not acting cost the same: (C_FP − C_TN) ÷ ((C_FP − C_TN) + (C_FN − C_TP)) = 5 ÷ 65 = 0.0769; valid for calibrated probabilities |
| **Regret** | A mistake's price minus the price of the right answer for the same order (miss 80 − 20 = 60, false alarm 5 − 0 = 5); only regrets decide the threshold |
| **Sweep** | Trying every distinct probability as the threshold with one sort and running totals, instead of a grid |
| **Cost curve** | The cost (or saving) of every possible line, from calling nobody to calling everybody |
| **Calibrated probability** | A probability that means what it says: of the orders given 0.08, about 8 in 100 are late |
| **Validation set** | Data from the training period, kept out of training, on which choices such as the threshold are made, so that the exam stays unseen |
| **Hindsight** | Choosing with the answers of the very data you report on; its score is too good |
| **Prior shift** | A change in the share of positives between periods (10.11% late in the spring, 3.61% in the summer) that moves the right threshold |
| **Capacity constraint** | A limit on how many cases can be acted on (930 calls, 5%); keep it as a count (top k), with the threshold as a floor |
| **Sensitivity analysis** | Changing one assumption (here the price of a miss) and showing how the answer moves |

### Common mistakes

- Using 0.5 because it is the default. On the exam it calls 3 orders; the default knows nothing about prices or about how rare late orders are.
- Choosing the threshold with the best F1 and calling it a business decision. F1 treats a false alarm and a miss as equal; here it came close to the cheapest line only by chance.
- Pricing only the mistakes. A caught late order still costs R$ 20; the short formula with the full prices gives 0.0588 instead of 0.0769.
- Using the formula p* = regret of a false alarm ÷ (sum of both regrets) on probabilities that are not calibrated. On the exam it called 10,805 customers and lost R$ 15,805.
- Choosing the threshold on the exam (hindsight) and reporting the exam's saving as what the business will get.
- Trying a coarse grid of thresholds (0.1, 0.2, ...) or `TunedThresholdClassifierCV`'s default 100 even steps, when the probabilities crowd into a small range. Sweep the distinct probabilities.
- Using scikit-learn's default `cv=None` (5-fold stratified, mixed at random) for data with a time order. Pass a time split.
- Keeping a capacity limit as a threshold number. 0.1270 gave 1,028 calls in the spring and 2,449 in the summer; take the top k.
- Giving the business one number. The prices are guesses: show how the threshold and the saving move when they change, and the bootstrap range of the saving.
- Setting the threshold once and forgetting it. When the share of late orders moves, the right line moves; check it on fresh orders every month.

### Read more

- scikit-learn user guide, [*Tuning the decision threshold for class prediction*](https://scikit-learn.org/stable/modules/classification_threshold.html), and the documentation of [*TunedThresholdClassifierCV*](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TunedThresholdClassifierCV.html) (`scoring`, `thresholds`, `cv`, `refit`).
- scikit-learn example, [*Post-tuning the decision threshold for cost-sensitive learning*](https://scikit-learn.org/stable/auto_examples/model_selection/plot_cost_sensitive_learning.html): a cost matrix for credit decisions and for fraud, with the same tool.
- Charles Elkan, [*The Foundations of Cost-Sensitive Learning*](https://cseweb.ucsd.edu/~elkan/rescale.pdf) (IJCAI 2001): the break-even formula; why adding a constant to the prices of one true class, or multiplying every price by the same number, leaves the best decisions unchanged; and the advice to use the formula on good probability estimates or to adjust the threshold on data.
- Google's Machine Learning Crash Course, [*Thresholds and the confusion matrix*](https://developers.google.com/machine-learning/crash-course/classification/thresholding).
- The paper of this phase, Shachar Kaufman, Saharon Rosset, Claudia Perlich and Ori Stitelman, *Leakage in Data Mining: Formulation, Detection, and Avoidance* (ACM Transactions on Knowledge Discovery from Data, 2012). Choosing the threshold on the exam is a small leak of the same kind: the answers of the test reach a decision made before it.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. Steps 1 and 3 read the shop's database (the PostgreSQL container `orbit-postgres` must be running); nothing is written to it.

This is a **Lab**: you run an experiment and read its numbers. The experiment is in [`labs/095-the-threshold-is-a-business-decision/`](../../labs/095-the-threshold-is-a-business-decision/), and the reusable part, the prices and the sweep, is in the product: [`src/orbit/models/delivery/threshold.py`](../../src/orbit/models/delivery/threshold.py).

### 1. Run the lab (4 min)

[`threshold_by_cost.py`](../../labs/095-the-threshold-is-a-business-decision/threshold_by_cost.py) trains the model of the phase twice (once on all the training orders, once on the orders before March 2018 for the validation months), prices every rule, sweeps every line, compares the formula with the sweep, chooses on validation, varies the prices, applies the limit of 930 calls and bootstraps the saving. Open it while it runs: its top lists the ten parts and explains every word (**TP**: caught, **FP**: false alarm, **FN**: missed, **TN**: correctly ignored; **threshold**: the probability at or above which an order is called; **cost matrix**: the four prices). About 5 seconds:

```bash
uv run python labs/095-the-threshold-is-a-business-decision/threshold_by_cost.py
```

What it printed on our server (long lines are cut; the full output, with the `--slow` part, is in [`results.md`](../../labs/095-the-threshold-is-a-business-decision/results.md)):

```
0. The prices of the four boxes (R$ per order; assumptions agreed with Leo and Sam)
   caught TP 20  false alarm FP 5  missed FN 80  correctly ignored TN 0
   measured from the right answer: a miss costs 60 more, a false alarm 5
   break-even = 5 / (5 + 60) = 0.0769  (forgetting that a caught order costs 20 too: ...
   an order with p = 0.10: calling costs 6.50, not calling 8.00 -> call
   an order with p = 0.05: calling costs 5.75, not calling 4.00 -> do not call

1. The model of the phase, trained twice
   training (all, the model's own)  77,867 orders, 5,862 late (7.53%); average probability 7.53%
   validation (Mar-May 2018)        20,550 orders, 2,077 late (10.11%); average probability 7.06%
   exam (Jun-Aug 2018)              18,603 orders,   672 late (3.61%); average probability 8.96%

2. The cost on the exam (18,603 orders) of each rule
   call nobody                                called      0  TP    0  FP      0  FN  672 ... saving R$        0
   threshold 0.5 (predict())                  called      3  TP    2  FP      1  FN  670 ... saving R$      115
   best F1, p >= 0.1095                       called  4,640  TP  391  FP  4,249  FN  281 ... saving R$    2,215
   Leo's list, top 930                        called    930  TP   76  FP    854  FN  596 ... saving R$      290
   the formula, p >= 0.0769                   called 10,805  TP  588  FP 10,217  FN   84 ... saving R$  -15,805
   cheapest (hindsight), p >= 0.1267          called  2,475  TP  230  FP  2,245  FN  442 ... saving R$    2,575

5. Choose on validation, apply to the exam
   validation: cheapest p >= 0.0593, calls 13,768 of 20,550 (67.0%), saving R$ 47,185 there
   exam, model, p >= 0.0593                   called 14,109  TP  641  FP 13,468  FN   31 ... saving R$  -28,880
   TunedThresholdClassifierCV, 100 thresholds: p >= 0.0618, validation cost R$ 119,530 (0.4 s)

7. At most 5% of the orders called
   exam, the number p >= 0.1270               called  2,449  TP  226  FP  2,223  FN  446 ... saving R$    2,445
   exam, operating point: top 930             called    930  TP   76  FP    854  FN  596 ... saving R$      290
```

What to look at:

- **Part 2:** the formula loses money and the hindsight line saves R$ 2,575: the gap is calibration (part 4 of the output shows the three sets side by side).
- **Part 5:** the line chosen in the spring calls two thirds of the summer's customers. Find the line "saving R$ 47,185 there": in the spring the same rule paid.
- **Part 6:** the sensitivity table of theory part 8.
- **Part 7:** the same threshold number asks for 1,028 calls in the spring and 2,449 in the summer.

We ran it twice: both runs printed the same lines, except the time of one sweep (2.4 and 2.3 ms). The only random part, the bootstrap, uses the seed 0.

### 2. Read the helper and run its tests (2 min)

Open [`src/orbit/models/delivery/threshold.py`](../../src/orbit/models/delivery/threshold.py). Find `cost_curve()`: the sort (`np.argsort(-s, kind="stable")`, highest first, ties kept in their order), the two running totals (`np.cumsum`), and the line that keeps only the last order of each group of equal probabilities. Then `break_even()`, the formula of theory part 5 in three lines, and `best_threshold()`, which forbids the lines above `max_called` and takes the cheapest of the rest.

```bash
uv run pytest tests/test_delivery_threshold.py
```

[`tests/test_delivery_threshold.py`](../../tests/test_delivery_threshold.py) needs no database: on made-up labels and scores (with and without many equal scores) it compares the sweep with a slow loop that tries every threshold and counts the boxes with **scikit-learn's** `confusion_matrix`; checks the page's numbers (0.0769, R$ 53,470 for Leo's list), that the formula is where calling and not calling cost the same, that the limit on calls is kept, that regret prices choose the same threshold, a five-order case worked by hand, and that bad inputs are refused. On ours: `26 passed` in about 4 seconds.

### 3. Your own prices (3 min)

Change one price and see what moves. This snippet trains the model of the phase, as the lab does, and prices the exam with prices you choose (here a miss of R$ 120: the warning saves R$ 100):

```python
from orbit.models.delivery.data import LABEL, load_orders
from orbit.models.delivery.features import FEATURES, add_features, load_features
from orbit.models.delivery.split import split_by_time
from orbit.models.delivery.threshold import CostMatrix, best_threshold, break_even
from orbit.models.delivery.train import build_pipeline, late_probability

orders = add_features(load_orders(), load_features())  # the delivered orders and 3 inputs
train, test = split_by_time(orders)  # before / from 1 June 2018
model = build_pipeline().fit(train[FEATURES], train[LABEL])
y, p = test[LABEL].to_numpy(), late_probability(model, test)

mine = CostMatrix(tp=20, fp=5, fn=120, tn=0)  # your prices, R$ per order
print("formula:", round(break_even(mine), 4))  # 5 / (5 + 100) = 0.0476
print("cheapest:", best_threshold(y, p, mine))  # hindsight, on the exam
print("at most 930:", best_threshold(y, p, mine, max_called=930))
```

Save it as a file outside the project folder (for example `~/my_prices.py`) and run it with `uv run python ~/my_prices.py` from `~/orbit`, or paste it into `uv run python`. With a miss of R$ 120 it printed the formula 0.0476, the cheapest line at 0.0991 with 6,450 calls, and, with at most 930 calls, 927 calls: the 928th to 930th riskiest orders were on time, so calling them would only add R$ 15 (hindsight again). Look at three things: how far the cheapest line is from the formula (calibration again), how many calls it wants, and whether the limit binds.

### 4. scikit-learn tries every probability (1 min, optional)

```bash
uv run python labs/095-the-threshold-is-a-business-decision/threshold_by_cost.py --slow
```

Part 5 then also gives `TunedThresholdClassifierCV` every distinct probability of the validation months, 20,509 of them. It took **53.3 s** on our server and chose **0.0593**, with the validation cost **R$ 118,975**: exactly the sweep, which needs a few milliseconds.

### What you built

- A product helper that prices the four boxes and finds the cheapest threshold, with or without a limit on calls: `CostMatrix`, `PRICES`, `CALL_SHARE`, `total_cost()`, `expected_cost()`, `break_even()`, `cost_curve()`, `best_threshold()` in [`src/orbit/models/delivery/threshold.py`](../../src/orbit/models/delivery/threshold.py), with tests that need no database in [`tests/test_delivery_threshold.py`](../../tests/test_delivery_threshold.py)
- A lab that prices every rule on the exam, compares the formula with the sweep on three sets of orders, chooses on validation, varies the prices, applies the limit and bootstraps the saving: [`labs/095-the-threshold-is-a-business-decision/threshold_by_cost.py`](../../labs/095-the-threshold-is-a-business-decision/threshold_by_cost.py), with every number in [`results.md`](../../labs/095-the-threshold-is-a-business-decision/results.md)
- An answer for Sam: with the agreed prices a call pays above a 1-in-13 chance of late; the operating point is the riskiest 5% (never below 0.0593), which saved R$ 290 on the summer exam, within noise; a line chosen in the spring would have lost R$ 28,880; calibration and a better model are where the money is

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: **TP, FP, FN, TN** are the four boxes (caught, false alarm, missed, correctly ignored); the **cost matrix** is their four prices, here TP R$ 20, FP R$ 5, FN R$ 80, TN R$ 0; the **expected cost** is the average cost of one order under a rule; the **threshold** is the probability at or above which an order is called; **calibrated** probabilities mean what they say.

**1.** On the exam the cheapest line is 0.1267, while the formula gives 0.0769. Why are they so far apart?

- A. The exam's probabilities are too high (average 8.96% against 3.61% late; of the orders near 0.0769 only 1.6% were late), and the formula assumes calibrated probabilities
- B. The formula has a mistake: it should use the full price of a miss, 80
- C. The sweep tried too few thresholds
- D. The exam has more late orders than the training period

**Your answer:**

**2.** With the prices TP 20, FP 5, FN 80, TN 0, what is the break-even probability (C_FP − C_TN) ÷ ((C_FP − C_TN) + (C_FN − C_TP))?

- A. 0.0588
- B. 0.0625
- C. 0.0769
- D. 0.5

**Your answer:**

**3.** The lab subtracted R$ 20 from both prices of the late orders (TP 0, FN 60) and kept the rest. What happened?

- A. The cheapest threshold stayed 0.1267, and every rule became cheaper by the same 672 × 20 = R$ 13,440
- B. The cheapest threshold moved down, because a miss became cheaper
- C. The cheapest threshold moved up, because a catch became free
- D. Nothing could be compared, because the costs changed

**Your answer:**

**4.** The threshold chosen on the validation months (0.0593) lost R$ 28,880 on the exam. What is the right reading?

- A. Validation sets do not work; the threshold should be chosen on the exam
- B. The sweep has a bug on the validation orders
- C. The validation months were stormy (10.11% late) and the exam calm (3.61%): a call paid in the spring and not in the summer, so the threshold did not carry over; check it on fresh months and keep the limit of calls
- D. The prices were wrong, and nothing else

**Your answer:**

**5.** `TunedThresholdClassifierCV` with its default `thresholds=100` tried 100 thresholds from 0.0003 to 0.6096. Why is that a weak search on our model?

- A. 100 thresholds are too many and overfit the validation set
- B. The tool uses "strictly above" and misses ties
- C. The default only works for balanced classes
- D. The steps are even (0.0062 apart), but 99.4% of the orders lie below 0.2, where only 33 of the 100 thresholds fall: most tries land where almost nobody is

**Your answer:**

**6.** If a missed late parcel cost R$ 140 instead of R$ 80 (a call still R$ 5, a caught order R$ 20), what would the formula give?

- A. 0.0345
- B. 0.0400
- C. 0.0588
- D. 0.0769

**Your answer:**

**7.** The threshold 0.1270 gave 1,028 calls (5%) on the validation months and 2,449 calls on the exam. What follows for Leo's limit of 930 calls?

- A. Keep the limit as a count: take the riskiest orders until the calls run out, and use the threshold only as a floor, because a threshold number does not keep its share of calls when the probabilities shift
- B. Use 0.1270 on the exam, since it was chosen honestly
- C. Raise the limit to 2,449, because the model asks for it
- D. A limit on calls cannot be combined with a threshold

**Your answer:**

**8.** The best F1 line (p ≥ 0.1095) saved R$ 2,215 on the exam, close to the cheapest line. Why is it still not a way to choose the threshold by money?

- A. F1 cannot be computed for more than 930 calls
- B. F1 is always far from the cheapest line
- C. F1 counts a false alarm and a miss as equally bad and ignores the right answers; it knows nothing about the prices, so being close here was luck
- D. F1 uses the exam's answers, and the cost does not

**Your answer:**

**9.** The paired bootstrap gave the operating point (top 930) a saving per order of +0.016, with a 95% range of −0.038 to +0.072. What does that say?

- A. The operating point surely saves R$ 290 every three months
- B. The operating point loses money
- C. The bootstrap is wrong, because the saving is positive
- D. The range holds 0: on this exam the operating point cannot be told apart from calling nobody

**Your answer:**

**10.** Leo's list on the exam: TP 76, FP 854, FN 596, TN 17,077. What is its expected cost per order, (20 TP + 5 FP + 80 FN + 0 TN) ÷ 18,603?

- A. R$ 2.751
- B. R$ 2.874
- C. R$ 2.890
- D. R$ 5.542

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Threshold:** the probability at or above which the business acts. **Operating point:** the chosen threshold with its four counts and its cost.
- **Cost matrix:** a price for each of the four boxes (caught, false alarm, missed, correctly ignored). **Expected cost:** the average cost per case of a rule.
- **Calibrated:** probabilities that mean what they say (of the cases given 0.08, about 8 in 100 are positive).

### Machine learning engineering

**1. How do you choose the decision threshold when the two kinds of mistake have different costs?**

*Prices for the four boxes, the sweep on validation, the formula and its assumption, capacity, monitoring.*

**2. Derive the optimal threshold for a calibrated classifier.**

*One case, two choices, set the expected costs equal; what changes when correct answers cost something.*

**3. Which metric do you use when false positives and false negatives have very different costs?**

*Expected cost at the operating point, next to doing nothing; why not accuracy or F1; where F-beta and curves fit.*

**4. You tuned the threshold and it worked in validation, but in production it costs money. What happened, and what do you do?**

*Prior shift, calibration, hindsight; recheck on fresh labeled data, recalibrate, keep limits.*

**5. Your team can act on only 5% of the cases. How does that change the threshold?**

*A constrained optimum; a count, not a number; the threshold as a floor.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers one:

| Question | In our words | Where the answer is |
|---|---|---|
| ML 164 | Which metric, and which threshold, when the two kinds of mistake cost differently? | Theory parts 2 to 9 (the threshold) and part 10 (the metric), and the model answers of interview questions 1 to 3 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 095 | [The threshold is a business decision](phase-09-measuring-models/095-the-threshold-is-a-business-decision.md) | Lab | 7/10 | 9/10 | 2027-04-13 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 1 of the practice (put the next free number in the first column):

```
| N | 095 · The threshold is a business decision | The threshold of the first late-delivery model chosen by cost (TP R$ 20, FP R$ 5, FN R$ 80, TN R$ 0, assumed) on its exam: 18,603 orders from June to August 2018, 672 late | operating point (riskiest 930, floor 0.0593 chosen on March–May 2018): R$ 53,470, saving R$ 290 (95% range R$ −710 to +1,340); threshold chosen on validation alone: saving R$ −28,880 | calling nobody R$ 53,760; threshold 0.5: saving R$ 115; best F1 (0.1095): R$ 2,215; formula 0.0769: R$ −15,805; hindsight best 0.1267: R$ 2,575; TunedThresholdClassifierCV with every validation probability: the same threshold, 0.0593 | `uv run python labs/095-the-threshold-is-a-business-decision/threshold_by_cost.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 095: the threshold is a business decision"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'Precision and recall', theory parts 3 and 5: precision = TP ÷ (TP + FP) = 469 ÷ (469 + 5,810) = 469 ÷ 6,279 = 0.0747, the row "0.1" of its threshold table. This page asks what those 469 catches and 5,810 needless calls cost.
*Why not the others:* A: 469 ÷ 18,603 divides by all the exam orders. C: 0.6768 is the accuracy at that threshold. D: 0.6979 is the recall, 469 ÷ 672.

**2. C.** Taught in 'Precision and recall', theory part 6: "a false alarm and a miss weigh the same in it, and TN does not appear at all". The cost matrix of this page prices all four boxes, including the right answers.
*Why not the others:* A: TP appears twice, on top and at the bottom. B and D: FP and FN are both in the bottom, with the same weight, which is exactly why F1 cannot express different prices.

**3. A.** Taught in 'Precision and recall', theory part 3: lift = precision ÷ base rate = 0.0722 ÷ 0.0361 = 2.0: the list holds twice as many late orders as a random list of the same length. This page finds the precision at which a call pays for itself, 0.0769, about 2.1 times the summer's base rate.
*Why not the others:* B: 2.26 is the lift of Leo's list (0.0817 ÷ 0.0361). C: 3.61 is the base rate in percent. D: 7.22 is the precision in percent.

**4. B.** Taught in 'Precision and recall', theory part 5: precision "does not move steadily", because "a band of probabilities can hold more on-time orders than the band above it" (or, here, fewer). The orders added between 0.15 and 0.12 are 3,105 − 1,295 = 1,810, with 260 − 95 = 165 late, 9.1%, more than the list's 7.3% before, so the share rises. This page cares about exactly that share of the added orders: a band pays when more than 1 in 13 of its orders are late.
*Why not the others:* A: the same table shows precision falling from 0.0888 at 0.2 to 0.0734 at 0.15. C: the probabilities do not depend on the threshold. D: that is recall, whose bottom is fixed.

**5. C.** Taught in 'The first model, end to end', theory part 3: "A weather forecast that says '70% chance of rain' gives a probability: on the days it says that, it rains on about 7 out of 10." A probability that keeps this promise is calibrated, and the formula of this page needs it.
*Why not the others:* A and B: the share of the day or of the area is a different question. D: the forecast is about rain, not temperature.

**6. D.** Taught in 'From a business goal to an ML task', theory part 4: framing A's catch is "warnings to orders that arrive on time annoy people". This page puts a price on that catch: a false alarm costs R$ 5.
*Why not the others:* A: the label "late" is known for every past delivered order; that was a strength of framing A. B and C: those were the problems of framing C, "catch the anger".

**7. B.** Taught in 'Logistic regression by hand', theory part 6: the boundary at a threshold t is where the score equals ln(t ÷ (1 − t)). For t = 0.2: ln(0.2 ÷ 0.8) = ln(0.25) = −1.386. So a threshold on the probability is a threshold on the score; this page picks it from prices.
*Why not the others:* A: −1.609 is ln(0.2), without dividing by 1 − t. C: −0.223 is ln(0.8). D: 1.386 has the wrong sign: it is the score for t = 0.8.

**8. C.** Taught in 'Losses: how a model is punished', theory part 7: a parcel slower than the line costs τ, a faster one 1 − τ, and the line settles where τ × (share above) = (1 − τ) × (share below). With τ = 0.95: 0.95 × 1 = 0.05 × 19. Two prices for two kinds of mistake put the line; this page does the same for a threshold.
*Why not the others:* A: τ = 0.05 would make a slow parcel cheap, and the line would land near the fastest parcels. B: the median is beaten by only half the parcels. D: τ is a share between 0 and 1, not a ratio.

**9. A.** Taught in 'Is the difference real?', theory part 5: on the same cases, a paired bootstrap draws the same positions for both versions, so "a case that is easy for both stays easy for both" and the difference is not blurred by which cases were drawn. This page uses it for the saving of a threshold against calling nobody.
*Why not the others:* B: the number of draws is a free choice in both. C: both thresholds were scored on the same orders: that is what makes pairing possible. D: an unpaired bootstrap can be computed; it is wider, because it keeps the luck of the draw.

**10. D.** Taught in 'Likelihood and priors' (Key terms): the prior is "the belief about the numbers before the data, as a probability for every possible value". On this page the share of late orders plays the part of a prior: when it falls from 10.11% to 3.61% between two periods, the right threshold moves (prior shift).
*Why not the others:* A: that is the likelihood. B: that is the posterior. C: that is the maximum likelihood estimate.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** The formula is the break-even of one order whose p is a true chance. On the exam the probabilities average 8.96% while 3.61% of the orders were late, and of the 2,964 orders with probabilities from 0.07 to 0.085 only 1.6% were late, not about 7.7%. So at 0.0769 most calls go to orders whose real chance is far below the break-even, and the cheapest line moves up to 0.1267. On the training orders, where the probabilities are right on average, formula and sweep agree (0.0769 against 0.0740).
*Why not the others:* B: the full price would give 0.0588, the short form used wrongly; only regrets decide. C: the sweep tried all 18,572 distinct probabilities. D: the exam has fewer late orders (3.61% against 7.53%).

**2. C.** (5 − 0) ÷ ((5 − 0) + (80 − 20)) = 5 ÷ 65 = 0.0769: call when the chance of late is above about 1 in 13. At that p, calling and not calling both cost R$ 6.15.
*Why not the others:* A: 5 ÷ 85 forgets that a caught order costs R$ 20. B: 5 ÷ 80 is not the formula. D: 0.5 is the default of `predict()`, right only when both regrets are equal.

**3. A.** Subtracting a constant from both boxes of one row changes every rule's cost by the same amount, because every late order is in one of those two boxes whatever the threshold: 672 × 20 = R$ 13,440 less for all rules. The cheapest rule stays the cheapest: 0.1267, R$ 51,185 against R$ 37,745. Only regrets (60 and 5) decide the threshold.
*Why not the others:* B and C: the regret of a miss is 60 in both versions, so nothing moves. D: the comparison is exactly what the lab printed.

**4. C.** The validation set answered honestly what the line would have done in the spring (it saved R$ 47,185 there). But one order in ten was late in March to May and one in 28 in June to August; the break-even is one in 13, so calling most customers paid in the spring and lost in the summer. The threshold is tied to the share of late orders (prior shift); recheck it on fresh months, calibrate, and keep the limit of 930 calls, which kept the operating point safe.
*Why not the others:* A: choosing on the exam is hindsight; its saving is not a result. B: scikit-learn's tool chose the same 0.0593. D: the sensitivity table shows the validation line losing at almost every price; the shift is the main cause.

**5. D.** `thresholds=100` spaces 100 values evenly from the lowest to the highest probability. Ours crowd near the bottom: 99.4% of the validation orders are below 0.2, and only 33 thresholds fall there. Here it still landed near the best (0.0618 against 0.0593), but the sweep over every distinct probability is exact and costs milliseconds.
*Why not the others:* A: 100 is too few in the crowded part, not too many. B: the tool uses "at or above". C: the default grid has nothing to do with balanced classes.

**6. B.** The regret of a miss becomes 140 − 20 = 120, so p* = 5 ÷ (5 + 120) = 5 ÷ 125 = 0.0400, the row "R$ 140" of the sensitivity table. The pricier a miss, the lower the line.
*Why not the others:* A: 5 ÷ 145 uses the full price of a miss. C: 0.0588 is the formula for a miss of R$ 100. D: 0.0769 is the formula for our prices.

**7. A.** The summer's probabilities run higher, so the same number lets in more than twice as many orders. A team that can make 930 calls needs the riskiest 930 (top k), with the threshold chosen on validation (0.0593) as a floor below which nobody is called. That is the operating point.
*Why not the others:* B: used as a number, 0.1270 asks for 2,449 calls, which the team cannot make. C: the limit is the team's size, not the model's wish. D: the operating point combines them: a count with a floor.

**8. C.** F1 = 2 TP ÷ (2 TP + FP + FN) weighs a false alarm and a miss the same and has no TN; the prices (R$ 5 against R$ 60 of regret) do not appear in it. That its best line (0.1095) came near the cheapest (0.1267) is an accident of this exam and these prices; with a miss of R$ 30, the cheapest line calls 2 orders.
*Why not the others:* A: F1 can be computed for any list. B: here it was close; the point is that nothing guarantees it. D: both were computed with the exam's answers in part 2.

**9. D.** The range of the saving runs from −0.038 to +0.072 per order (R$ −710 to +1,340 over the exam): it holds 0, so the R$ 290 could be luck of which orders the summer brought. The 2,000 draws used the same orders for both rules (paired) and the seed 0.
*Why not the others:* A: one exam with a range across 0 promises nothing. B: the range holds positive values too. C: a positive average with a range across 0 is common; the range is the honest part.

**10. B.** (20 × 76 + 5 × 854 + 80 × 596 + 0) ÷ 18,603 = (1,520 + 4,270 + 47,680) ÷ 18,603 = 53,470 ÷ 18,603 = R$ 2.874 per order. Calling nobody costs R$ 2.890, so the list saves R$ 290 over the exam.
*Why not the others:* A: R$ 2.751 is the cheapest line in hindsight (p ≥ 0.1267). C: R$ 2.890 is calling nobody. D: R$ 5.542 is calling everybody.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. How do you choose the decision threshold when the two kinds of mistake have different costs?

- **Make the costs explicit** with the people who own them: a **cost matrix** with a price for TP, FP, FN and TN (right answers can cost too). Ours, assumed with support and finance: call R$ 5, warned late parcel R$ 20, unwarned R$ 80, ignored on-time order R$ 0. Only the **regrets** matter (miss 60, false alarm 5, ratio 12).
- **Sweep** every distinct score on a **validation set** (never the test set): sort once, cumulative TP and FP, **expected cost** per threshold, take the minimum. O(n log n). A coarse grid misses the dense region.
- **Closed form** if probabilities are **calibrated**: act when p > C_FP′ ÷ (C_FP′ + C_FN′) = 5 ÷ 65 = 0.0769. Check calibration first: on our exam the probabilities were 2.5 times too high and the formula's line lost R$ 15,805, while on the model's own training data formula and sweep agreed (0.0769 against 0.0740).
- **Constraints:** capacity (930 calls) → constrained minimum, enforced as **top k** with the threshold as a floor.
- **Report** the cost against doing nothing, with a **bootstrap** interval, and a **sensitivity** table over the uncertain prices. **Monitor**: re-choose when the base rate moves (our spring-chosen threshold lost R$ 28,880 in the summer). Tooling: scikit-learn's `TunedThresholdClassifierCV` with a cost scorer, a time-based `cv`, and explicit `thresholds`.

#### 2. Derive the optimal threshold for a calibrated classifier.

- For one case with probability p: E[cost | act] = p C_TP + (1 − p) C_FP; E[cost | don't] = p C_FN + (1 − p) C_TN.
- Act when the first is smaller: p (C_FN − C_TP) > (1 − p)(C_FP − C_TN), so **p* = (C_FP − C_TN) ÷ ((C_FP − C_TN) + (C_FN − C_TP))**. With C_TP = C_TN = 0: p* = C_FP ÷ (C_FP + C_FN).
- Worked: 5 ÷ (5 + 60) = 0.0769. Equivalently, act when the expected **precision** of the acted-on cases exceeds p*.
- **Assumptions:** calibrated p on the deployment distribution, independent decisions, no capacity limit, linear costs. Elkan (2001) gives the same rule, shows that shifting the costs of one true class or scaling all costs changes nothing, and shows how changing the share of negatives in training moves the threshold.

#### 3. Which metric do you use when false positives and false negatives have very different costs?

- **Expected cost** (or net value) per case at the **operating point**, with the agreed cost matrix, compared with the do-nothing baseline (ours: R$ 2.874 for the top-930 list against R$ 2.890 for calling nobody), plus its confidence interval.
- Report **precision and recall** (the four counts) beside it, so the kinds of mistakes stay visible.
- **Not accuracy** (equal costs, dominated by TN) and **not F1** (equal FP and FN, ignores TN). **F-beta** is a proxy when no prices exist (β > 1 weighs misses more), but β is not a cost.
- **Threshold-free** curves (ROC-AUC, PR curves) judge the **ranking**; the costs pick the point. Cost curves (cost against threshold, or against the cost ratio) show the whole trade-off.

#### 4. You tuned the threshold and it worked in validation, but in production it costs money. What happened, and what do you do?

- **Likely causes:** **prior shift** (the positive rate changed: 10.11% late in our validation months, 3.61% in the test months); **miscalibration** on the new period (our average probability 8.96% against 3.61%); **hindsight** if the threshold was tuned on the reported set; the cost curve was flat and noisy, so the optimum was fragile; prices changed.
- **Do:** re-estimate on recent labeled data (rolling validation windows); **recalibrate** (Platt or isotonic, or adjust for the new base rate); keep **capacity limits** and floors as guardrails (our 930-call limit kept the spring threshold from losing R$ 28,880); monitor the share flagged and realized precision against the break-even; report savings with intervals and a sensitivity table.

#### 5. Your team can act on only 5% of the cases. How does that change the threshold?

- It becomes a **constrained optimization**: the cheapest threshold among those that flag at most 5%. If the unconstrained optimum flags more, the limit binds and you take the **top k** (on our validation months the best within 1,028 calls used all 1,028).
- **Enforce it as a count**, not a threshold number: the same number (0.1270) flagged 5% in validation and 13% in the test months because the scores shifted. Use the cost threshold as a **floor**: never act below break-even even if capacity remains.
- A limit is not an obligation: with hindsight the cheapest use of up to 930 calls made only 212. The **shadow price** of capacity (what one more call would save) tells the business whether to hire.

---

<!-- nav:start -->
**Previous:** [094 · Precision and recall](094-precision-and-recall.md) · **Next:** [096 · ROC-AUC by hand](096-roc-auc-by-hand.md) · [Phase 09: Is the model any good?](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *You ask a question in plain English and get back a table.* (Text-to-SQL, version one, in 13 iterations)
<!-- nav:end -->
