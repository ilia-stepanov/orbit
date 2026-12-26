# 071 · What a straight line assumes

`ML` · `Lab` · [Phase 07: Lines and curves: linear models by hand](README.md) · 30 minutes

**Goal:** find out where the delivery line of 'Linear regression in one formula' is wrong in a pattern, and not by chance. A straight line quietly assumes four things about its errors, and one more about its inputs. Break each one on purpose, on made-up data where the truth is known, and learn the picture it leaves in the residuals (what the line leaves over). Then put the real line through the same checks: it bends where the line is straight, its errors grow with the distance, they drift with the months, and they lean to one side. Measure one fix for each.

**You will learn:** what a residual is and how to read residuals in bins, as a printed table instead of a picture; the four assumptions about the errors (linearity, independent errors, normality, equal or constant variance: "LINE") and the one about the inputs (no multicollinearity), and which of them matter for the predictions and which only for how sure you can be of the weights; the textbook "plus or minus" of a weight, its formula, and when it lies (3.4 times too small for errors that follow each other in time, measured); the U of a curve read as a line and its fix, a transformed feature; the funnel of errors that grow, the band that covers 100% of the quiet rows and 79% of the noisy ones, and the weighted fit; the correlation of neighbouring residuals and the Durbin–Watson statistic; why bell-shaped errors are not needed for the weights but are for a band around one prediction; the variance inflation factor (VIF), computed by hand three ways, and the wobble of the weights it predicts (106 gave 10.5 times the spread, the square root of 106 is 10.3); and what each check says about Orbit's delivery line, with the fixes measured (a square root of the distance: test error 6.90 days instead of 6.98; learning from the last month only, chosen without looking at the test: 6.02).

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Linear regression, weight, bias:** a prediction made of each input times a number (its weight), added up, plus a starting number (the bias): ŷ = b + w₁ x₁ + w₂ x₂. The hat on ŷ means "predicted" ('Linear regression in one formula').
- **MSE and RMSE:** the mean squared error is the average of the squared differences between prediction and truth; the RMSE is its square root, in the units of the target (days) ('Linear regression in one formula').
- **Closed form, normal equation:** the best weights found in one go by solving (Xᵀ X) w = Xᵀ y, where X is the inputs with a column of ones in front ('Linear regression in one formula'). Every line on this page is fitted this way.
- **Condition number:** how many times a tiny change in the data can be blown up in the weights; large when two columns nearly repeat each other ('Linear regression in one formula').
- **Training set, test set, split by time:** the model learns from the orders bought before 1 June 2018 and is scored once on the newer ones ('Look before you model').
- **Mean, variance, standard deviation, seed:** the variance is the average squared distance of the values from their mean, the standard deviation its square root, in the values' own unit; a seed is the starting number of a random generator, so the same seed gives the same "random" numbers ('Randomness you can repeat').
- **NumPy, pandas:** NumPy is the Python library for fast math on arrays of numbers; pandas is the library of tables (DataFrames) with named columns.
- **pytest:** the tool that runs tests, small functions that check that code gives the right answers.

> **From Maya, head of data:** Priya wants the delivery line on the checkout page, and the line beats guessing the average, so on average it is fine. I do not trust "on average". I want to know where it is wrong in a pattern: for near or far parcels, in busy or quiet months, and whether the "plus or minus" we would print next to the date is honest. And if we add the shop's promised days as an input, can we still read its weights?

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Run the lab, read its tables, check one more column yourself | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Four come from 'Linear regression in one formula', whose line this page checks; one from 'Look before you model', whose bad months come back here; three from the phase 'Numbers, vectors and gradients' ('Broadcasting: math without loops', 'Randomness you can repeat', 'Vectors: lists of numbers with a direction'). Two come from further back: comparing a row with the one before it in 'Window functions: comparing rows in time', and error bars in 'How to read a paper'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 071` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: the **MSE** (mean squared error) is the average of (prediction − truth)², in days² ("days squared"); the **RMSE** is its square root, in days; the **baseline** is the prediction "every order takes the training average".

**1.** *(review: 'Linear regression in one formula')* On the 18,525 test orders, the delivery line predicted 13.18 days on average, while those parcels took 8.62 days on average. The test MSE was 48.70 days². How much of the 48.70 comes from that shift of the average alone?

- A. 4.56 days²
- B. 8.62 days²
- C. 20.8 days² (4.56 squared), about 43% of the test MSE
- D. All 48.70 days²

**Your answer:**

**2.** *(review: 'Linear regression in one formula')* On the test orders the line's MSE was 48.70 and the baseline's 57.39 (RMSE 6.98 and 7.58 days). What share of the baseline's MSE did the line remove?

- A. 0.6%
- B. 7.9%
- C. 8.7%
- D. 15.1%

**Your answer:**

**3.** *(review: 'Linear regression in one formula')* With `promised_days` (the number of days the shop promised at checkout) as a third input next to the distance and the weight, the test RMSE fell from 6.98 to 6.43 days. What does that say?

- A. More inputs always lower the test error by about 0.5 days each
- B. The promised days leak the answer: they are written after the delivery
- C. Nothing: 6.98 and 6.43 are the same within rounding
- D. The shop's own promise holds information about the route that the distance and the weight do not carry, and it is known at the purchase

**Your answer:**

**4.** *(review: 'Linear regression in one formula')* The inputs of the delivery line, with the column of ones, have a condition number (largest stretch ÷ smallest stretch of the table X) of about 1,300. About what is the condition number of Xᵀ X, the table the normal equation solves?

- A. About 1,300: it does not change
- B. About 1.7 million: forming Xᵀ X squares it
- C. About 2.2 billion: it is cubed
- D. About 10¹⁶: no correct digit is left

**Your answer:**

**5.** *(review: 'Look before you model')* Grouped by week of purchase, the late share of the orders had two bad periods. Which ones?

- A. Every December, because of Christmas
- B. The first months of the data, September to December 2016
- C. The week of Black Friday (24 November 2017, the busiest week) and the week after it, and five weeks in a row from mid-February to mid-March 2018, with up to one order in four late
- D. June to August 2018, the test months

**Your answer:**

**6.** *(review: 'Randomness you can repeat')* You ran an experiment with 30 seeds, so you got 30 scores. What should your report give?

- A. The best of the 30 scores: it shows what the method can do
- B. The score of seed 0, because it is the default
- C. Only the mean, because the spread is noise
- D. The mean, the standard deviation, the smallest and the largest score, and the seeds used; never only the best seed

**Your answer:**

**7.** *(review: 'Broadcasting: math without loops')* `w` is a NumPy array of shape (n,) (n numbers, one per row), and `X` a table of shape (n, 3). What does `w[:, None] * X` give?

- A. A table of shape (n, 3) in which every number of row i is multiplied by w[i]: `[:, None]` turns w into a column of shape (n, 1), which is stretched across the 3 columns
- B. An error, because (n,) and (n, 3) do not fit
- C. A table in which column j is multiplied by w[j]
- D. The matrix product, a vector of 3 numbers

**Your answer:**

**8.** *(review: 'Vectors: lists of numbers with a direction')* What is the dot product of (2, 1) and (1, −2), and what angle do the two vectors make?

- A. 4, and 0°: they point the same way
- B. 2, and 45°
- C. 0, and 90°: they stand at a right angle
- D. −4, and 180°: they point in opposite directions

**Your answer:**

**9.** *(review: 'Window functions: comparing rows in time')* A table has one row per day. What does `revenue - lag(revenue) OVER (ORDER BY day)` give on each row?

- A. The revenue of the day minus the average revenue of all days
- B. The change from the row before, in day order; NULL on the first row, which has no row before it
- C. The running total of the revenue up to that day
- D. The revenue of the next day

**Your answer:**

**10.** *(review: 'How to read a paper')* In the second pass, Keshav's method says to look hard at the figures and check for error bars. What do error bars show?

- A. How much a result varies from run to run, so you can see whether a difference between two results is bigger than luck
- B. Which results the authors think are wrong
- C. The largest and the smallest value of the axis
- D. The number of mistakes the method made

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a line leaves over, the five things it assumes, what each one protects, the picture each leaves when it is broken, what it costs, and what the delivery line of Orbit shows under the same checks. Every new word is explained the first time it appears.

### 1. What the line leaves over: residuals

For each order, the **residual** is the truth minus the prediction:

> eᵢ = yᵢ − ŷᵢ

Read it as "the residual of order i is its true value minus its predicted value". A positive residual means the parcel took **longer** than the line said; a negative one, that it came sooner. ('Linear regression in one formula' wrote the error the other way round, ŷ − y. For squared errors the sign does not matter; for the pictures of this page it does, so we use the textbook's convention, truth minus prediction.)

**Worked example**, the three orders of that page: they took 8, 12 and 13 days, and the line 6 + 2.5 x predicted 8.5, 11 and 13.5. The residuals are 8 − 8.5 = **−0.5**, 12 − 11 = **+1**, and 13 − 13.5 = **−0.5**.

On the training rows, the residuals of a least-squares line always add up to 0, and they stand at a right angle to every input column (dot product 0): the normal equation says exactly that. So "the residuals average zero" tells you nothing. What tells you something is **where** they are positive and where negative, and where they are big and where small.

**Look at them in groups.** The usual tool is a residual plot, a picture with one dot per row: residual up, prediction (or one input) across. With 77,453 orders and no plotting library, we print a table instead: sort the rows by one column, cut them into ten groups of equal size (**deciles**: each holds a tenth of the rows; the cut points are called **quantiles**), and for each group (a **bin**) print two numbers:

- the **mean** of its residuals: about 0 in every bin if the line has the right shape;
- the **spread** of its residuals (their standard deviation): about the same in every bin if the errors have the same size everywhere.

Next to the numbers the lab draws a small text picture: `|` marks zero and `*` the bin's mean, stretched so that the largest mean of the table reaches the edge; a bar of `#` is as long as the spread. The picture always stretches to fill its width, so read the numbers too: a perfect line still shows stars wandering by ±0.1.

An everyday picture: a suit can fit "on average" and still be tight at the shoulders and loose at the waist. A tailor checks it part by part. The bins are the parts.

### 2. Five assumptions, and what each one protects

A straight line fitted by least squares assumes four things about its errors. Statistics courses remember them as **LINE**:

| Assumption | In plain words | The picture when it is broken | What it harms |
|---|---|---|---|
| **L**inearity | The truth is a straight line in the inputs; the errors average 0 for every value of the inputs | The bin means make a shape: a U, or an upside-down U (∩) | The predictions: too high in some places, too low in others |
| **I**ndependent errors | Knowing one error tells you nothing about the next one | Neighbouring residuals (in time) are alike | How sure you can be: the textbook "plus or minus" is far too small |
| **N**ormality | The errors follow the bell curve | More big residuals on one side than the other | Only a band around one prediction, and exact ranges with few rows |
| **E**qual (constant) variance | The errors have the same size everywhere | The spreads grow from bin to bin: a funnel | A single "plus or minus" for every prediction; the weights are found less exactly than they could be |

And one about the inputs: **no multicollinearity**, no input that the others nearly repeat. It does not harm the predictions; it makes the single weights wobble (part 7).

**Two jobs of a line.** A line predicts, and it says how sure it is: each weight comes with a **standard error**, how much it would change if we drew another sample of data from the same world. Error bars, confidence ranges and the tests that say "this weight is not zero" are all built from it. Only linearity matters for the predictions themselves; the other assumptions matter for the standard errors and the bands. For a line with one input, the textbook formula is:

> se(w) = σ ÷ (√n × sd(x))

Read it as "the standard error of the weight is the size of a typical error, sigma, divided by the square root of the number of rows times the spread of the input". σ (sigma) is the RMSE of the residuals, n the number of rows, sd(x) the standard deviation of the input. More rows and a wider spread of x pin the slope down better; bigger errors make it shakier. **Worked example:** 1,000 rows, x spread evenly from 0 to 10 (a standard deviation of 10 ÷ √12 = 2.89), errors of size σ = 1: se = 1 ÷ (√1,000 × 2.89) = 1 ÷ (31.6 × 2.89) = **0.0110**. The formula assumes independent errors of one size (I and E).

**How the lab tests a formula like this.** On made-up data we know the true line, so we can draw 500 datasets with 500 seeds, fit a line to each, and measure how much the 500 slopes really spread. If the textbook "plus or minus" is honest, the two numbers agree. With bell-shaped, independent errors of one size and the numbers of the worked example, the lab measured a real spread of 0.0116 against a textbook 0.0109 (part 4 of the lab). Parts 3 to 7 below break one assumption at a time and compare again.

### 3. Linearity: a curve read as a line

The lab's made-up data follow a curve: y = 1 + 0.3 x² + noise (the noise has a spread of 1), for 1,000 values of x between 0 and 10. A straight line through them comes out as y = −4.23 + 3.06 x, with an RMSE of 2.42. Its residuals by tenth of x:

| Tenth of x | 0–1.1 | 1.1–2.1 | 2.1–3.0 | 3.0–3.9 | 3.9–4.9 | 4.9–6.0 | 6.1–7.2 | 7.2–8.1 | 8.1–9.1 | 9.1–10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Mean residual | +3.73 | +1.06 | −0.71 | −1.67 | −2.37 | −2.37 | −1.81 | −0.59 | +1.36 | +3.36 |

A **U**: the truth is above the line at both ends and below it in the middle. That is what a curve that bends upwards leaves behind a straight line. A curve that bends the other way (it climbs fast, then flattens) leaves an upside-down U, **∩**, which is what Orbit's line shows (part 8).

**The fix: a transformed feature.** Give the line a new column made from an old one, x², next to x. The model b + w₁ x + w₂ x² is still "linear regression": it is linear in its **weights**, each column times a number, added up, so the same normal equation fits it. The lab got y = 0.92 + 0.03 x + 0.298 x² (the truth: 1 + 0 x + 0.3 x²), an RMSE of 1.03 (the noise alone has 1.00), and bin means between −0.13 and +0.24: no shape left. Other transformed features: the logarithm or the square root of a column (for growth that slows down), or one column per range of values (a different number of days for 0–100 km, 100–500 km, ...). Choose by looking at the residuals again after the change: the wrong transformation leaves its own shape (part 8 shows one).

What a broken linearity costs: predictions that are wrong **in a pattern**, by up to 3.7 here for small and large x, while the overall average error is still 0. And the weight 3.06 "per unit of x" describes no real place on the curve.

### 4. Constant variance: the funnel

Errors of the same size everywhere have a long name, **homoscedasticity** ("same scatter"); errors whose size changes, **heteroscedasticity**. The lab makes y = 2 + 0.5 x + noise, where the noise has a spread of 0.2 + 0.3 x: 0.2 at x = 0, 3.2 at x = 10. The line comes out as y = 2.00 + 0.466 x, RMSE 1.92:

| Tenth of x | 0–1.1 | 1.1–2.0 | 2.0–2.9 | 2.9–4.1 | 4.1–5.0 | 5.0–6.1 | 6.1–6.9 | 6.9–8.1 | 8.1–9.1 | 9.1–10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Mean residual | −0.03 | +0.08 | +0.01 | −0.03 | −0.04 | +0.09 | −0.17 | +0.08 | +0.16 | −0.14 |
| Spread | 0.40 | 0.63 | 0.88 | 1.09 | 1.40 | 1.82 | 2.37 | 2.40 | 2.83 | 3.07 |

The means stay near 0: the shape is right. The spreads grow nearly eight times: a **funnel**, narrow at one end, wide at the other.

**Cost 1: a band that lies.** If you print "prediction ± 2 × RMSE" (± 3.83) next to every prediction, as Maya's checkout would, it holds 93.0% of the truths overall, but **100%** in the lowest tenth of x and only **79.0%** in the highest. One "plus or minus" is too wide where the errors are small and too narrow where they are big.

**Cost 2: wasted information.** Over 500 datasets, the ordinary line's slope averaged 0.4982 (the truth is 0.5: still right on average) with a real spread of 0.0215, while the textbook formula said 0.0209. Here the formula happens to be close; how wrong it is depends on where the noisy rows lie, and it can be badly off. But the quiet rows near x = 0 know the line much better than the noisy ones near x = 10, and the ordinary line trusts them all the same.

**The fix: a weighted fit.** Give each row a weight and make the line care more about rows with a big weight:

> minimize  Σ wᵢ × (yᵢ − ŷᵢ)²,  with  wᵢ = 1 ÷ σᵢ²

Read it as "make the sum, over all rows, of each row's weight times its squared residual as small as possible, where a row's weight is one over the variance of its error". (These weights wᵢ belong to the rows; they are not the weights of the line.) This is **weighted least squares**. **Worked example:** at x = 1 the noise has a spread of 0.2 + 0.3 = 0.5, so the row's weight is 1 ÷ 0.5² = 4; at x = 9 the spread is 2.9, and the weight 1 ÷ 2.9² = 0.12, about 34 times less. Multiplying each row of X and y by √wᵢ turns this into an ordinary least-squares problem, so the normal equation solves it (the lab's `weighted_fit()`). Over the same 500 datasets, the weighted slope averaged 0.4987 with a real spread of **0.0135** instead of 0.0215: 1.6 times more exact, from the same data. On made-up data we know each σᵢ; on real data it is estimated, for example from the spreads of the bins.

Other fixes: model the logarithm of the target when errors grow in proportion to the size (a 10% error is 1 day on 10 days and 5 days on 50); predict a range directly instead of one number with a band, with the quantile loss of 'Losses: how a model is punished'; and when you need standard errors, use the "robust" ones that statistics libraries compute without assuming one error size (heteroscedasticity-consistent standard errors).

### 5. Independent errors: when neighbours repeat each other

**Correlation.** To measure "neighbours are alike" we need the **correlation** of two lists of numbers, a and b: a number from −1 to 1 that says how closely they rise and fall together along a straight line (1: in perfect step; 0: no straight-line link; −1: one rises exactly when the other falls).

> r = Σ (aᵢ − ā)(bᵢ − b̄) ÷ √( Σ (aᵢ − ā)² × Σ (bᵢ − b̄)² )

Read it as "the correlation is the sum of the products of the two distances from the means, divided by the square root of the product of the two sums of squared distances". ā and b̄ ("a bar", "b bar") are the means. The top is big and positive when a is above its mean where b is above its mean; the bottom only scales the answer into −1 to 1.

**The lag-1 correlation** of residuals is the correlation of each residual with the next one, with the rows in time order: a = (e₁, …, eₙ₋₁) and b = (e₂, …, eₙ). It is the LAG of 'Window functions: comparing rows in time', turned into one number. **Worked example**, the residuals (1, 2, 1, −1, −2) of five days in a row: a = (1, 2, 1, −1), b = (2, 1, −1, −2); ā = 0.75, b̄ = 0. Distances of a: 0.25, 1.25, 0.25, −1.75; of b: 2, 1, −1, −2. Products: 0.5 + 1.25 − 0.25 + 3.5 = 5. Squares: 4.75 for a, 10 for b. r = 5 ÷ √(4.75 × 10) = 5 ÷ 6.89 = **0.73**: a big residual tends to follow a big one.

**The Durbin–Watson statistic** (James Durbin and Geoffrey Watson, 1950) measures the same thing from the differences of neighbours:

> DW = Σᵢ₌₂ⁿ (eᵢ − eᵢ₋₁)² ÷ Σᵢ₌₁ⁿ eᵢ²

Read it as "Durbin–Watson is the sum, from the second row to the last, of the squared difference between each residual and the one before it, divided by the sum of all squared residuals". **Worked example**, the same five residuals: the differences are 1, −1, −2, −1, their squares add up to 1 + 1 + 4 + 1 = 7; the squared residuals add up to 1 + 4 + 1 + 1 + 4 = 11; DW = 7 ÷ 11 = **0.64**. It runs from 0 to 4: **about 2** when neighbours are unrelated, **near 0** when each residual is close to the one before, near 4 when they flip sign from row to row. For a long series whose residuals average 0, DW ≈ 2 × (1 − r): the lab's r = 0.85 goes with DW = 0.30 (2 × 0.15).

**The experiment.** 730 made-up days. The input x drifts slowly (each day keeps 95% of yesterday's value, plus new noise: a busy season, then a quiet one), y = 5 + 2 x + error, and the error is made in two ways: independent, or keeping 90% of yesterday's error. 500 series of each:

| Errors | Lag-1 correlation | DW | Average slope (truth 2) | Real spread of the slope | Textbook ± | Real ÷ textbook |
|---|---|---|---|---|---|---|
| independent | −0.00 | 1.99 | 2.001 | 0.037 | 0.038 | 1.0 |
| each keeps 90% of yesterday's | **0.85** | **0.30** | 1.999 | **0.128** | 0.037 | **3.4** |

The slope is still right on average. But it is **3.4 times shakier** than the formula claims: an error bar drawn from the textbook formula would be far too short, and a weight could look "certainly not zero" when it is not.

**Why.** The formula counts 730 independent pieces of information. When each day's error mostly repeats yesterday's, the 730 days hold far fewer: like asking ten friends the same question 73 times each instead of asking 730 people. A second harm: yesterday's residual predicts today's, so something the line could use (the season, the recent average) is missing from its inputs. And a random split puts the neighbours of each test day into the training set, where they leak its answer ('Look before you model').

The fixes: add the missing input (a time, a season, a recent average); split, check and choose settings by time, never at random; train again on recent data ('When to train again'); use models made for time series ('Forecasting: next week's rides'); and, for standard errors, versions corrected for correlation in time.

### 6. Normality: what it matters for, and what it does not

The assumption is about the **errors**, not about the inputs and not about the target: a target with a long tail is fine if the line explains the tail. The lab draws errors of the same size (spread 1) in two shapes, 500 datasets each, y = 2 + 0.5 x + error: bell-shaped, or **skewed** (lopsided) from the exponential distribution minus 1 (many errors a little below 0, a few far above):

| Errors | Above +2σ | Below −2σ | Average slope (truth 0.5) | Real spread | Textbook ± |
|---|---|---|---|---|---|
| bell-shaped | 2.26% | 2.27% | 0.5005 | 0.0116 | 0.0109 |
| skewed | **5.01%** | **0.00%** | 0.5005 | 0.0113 | 0.0110 |

(σ is the RMSE of each dataset's residuals; a bell curve puts 2.28% beyond each side.)

**What it does not matter for:** the weights. With 1,000 rows the skewed errors gave the same average slope and an honest textbook "plus or minus". Each weight is a weighted sum of many errors, and a sum of many independent errors becomes bell-shaped whatever the shape of each one ('Averages become bell-shaped' shows why). Least squares itself never needed the bell curve.

**What it matters for:**

- **A band around one prediction.** One parcel's error does not average out. With skewed errors, "± 2σ" missed 5.01% of the truths above and none below: a symmetric band is the wrong shape.
- **Few rows.** With, say, 10 rows the weighted sum has too few errors to become bell-shaped, and the exact ranges of the textbook rely on the errors themselves being bell-shaped.
- **Why squared errors.** The squared error is the best loss exactly when the errors are bell-shaped ('Likelihood and priors' shows why). With a long tail, a few wild rows pull the line hard; 'Losses: how a model is punished' compares losses that resist them.

### 7. Multicollinearity and the variance inflation factor

'Linear regression in one formula' put the distance in km and in miles side by side: the predictions stayed the same while the two weights blew up and flipped sign. Inputs that move together are called **multicollinear**. The condition number warned about the whole table; the **variance inflation factor** (VIF) says which input is the problem, and by how much.

**R², the share explained.** First a number for how well a line explains a column:

> R² = 1 − MSE ÷ variance of y

Read it as "R squared is one minus the line's mean squared error divided by the variance of the target". The variance is the MSE of always predicting the average, so R² is the share of the baseline's MSE that the line removes: 0 = no better than the average, 1 = perfect. **Worked example**, the delivery line on its training orders: MSE 84.20, variance 100.25, R² = 1 − 84.20 ÷ 100.25 = 1 − 0.840 = **0.160**.

**The VIF of input j.** Fit a line that predicts column j from all the **other** inputs, take its R² (call it R²ⱼ), and:

> VIFⱼ = 1 ÷ (1 − R²ⱼ)

Read it as "the variance inflation factor of input j is one divided by one minus the R squared of input j explained by the other inputs". 1 = the input is unrelated to the others; 10 = the others explain 90% of it; it grows without limit as the input becomes a copy of the others. **Worked example**, the delivery inputs with the promised days: distance and promised days have a correlation of 0.533. With one other column, R² is the correlation squared, 0.284, so the VIF would be 1 ÷ (1 − 0.284) = 1 ÷ 0.716 = **1.40**. With both other inputs (weight and promised days), the lab measured 1.401.

**What the number means.** It is in the name: the variance of the weight (the square of its standard error) is VIFⱼ times what it would be if input j were unrelated to the others. For several inputs, the formula of part 2 becomes:

> se(wⱼ) = σ ÷ (√n × sd(xⱼ)) × √VIFⱼ

Read it as "the standard error of weight j is the one-input formula times the square root of the VIF of input j".

**The experiment.** Three made-up inputs: x1; x2 = x1 + a little noise (spread 0.1), a near-copy; x3 unrelated. The truth is y = 1 + x1 + x2 + x3 + noise. The correlation of x1 and x2 is 0.9953. The lab computes the VIF three ways and gets the same numbers to the last printed digit:

| Way | VIF of x1 | VIF of x2 | VIF of x3 |
|---|---|---|---|
| by hand: 1 ÷ (1 − R²), with our closed-form line | 106.069 | 106.069 | 1.000 |
| the diagonal of the inverse of the correlation table (a known identity) | 106.069 | 106.069 | 1.000 |
| scikit-learn's `LinearRegression` and its R² | 106.069 | 106.069 | 1.000 |

(statsmodels, a statistics library with a ready-made VIF function, is not installed in the project; a one-off run with it gave the same numbers, see the lab's results file.)

Over 500 datasets, learning on 800 rows and scoring on 200: with x2 a near-copy, the weight of x1 averaged 1.009 (the truth is 1) but spread by **0.353**, from −0.13 to 2.35 (a negative weight for an input whose true effect is +1); with x2 unrelated, the spread was **0.034**. The ratio is **10.5**, and √106 = **10.3**: the VIF predicted it. The formula gives the same: 1 ÷ (√800 × 1) × 10.3 = 0.364. The test RMSE was 0.999 against 1.003: the predictions did not suffer at all.

**Reading a VIF.** Common rules of thumb call a VIF above 5, or above 10, a problem worth acting on. The fixes are those of 'Linear regression in one formula': drop one of the inputs or combine them into one; add a price for large weights ('Regularization: L1 and L2'); get more data; or, if only the predictions matter and the inputs will keep moving together in new data, accept the shaky weights and do not read them.

### 8. Orbit's delivery line under the same checks

The line of 'Linear regression in one formula', days = 9.0849 + 0.006664 × km + 0.13914 × kg, fitted on 77,453 training orders (RMSE 9.18 days; test RMSE 6.979). Its training residuals by tenth of the distance (lab part 6a):

| Distance (km) | 0–39 | 39–129 | 129–289 | 289–353 | 353–444 | 444–539 | 539–704 | 704–882 | 882–1,462 | 1,462–5,339 |
|---|---|---|---|---|---|---|---|---|---|---|
| Mean residual (days) | −3.12 | −2.01 | +0.10 | +1.37 | +1.20 | +0.87 | +1.81 | +0.57 | +0.72 | −1.51 |
| Spread (days) | 5.54 | 7.01 | 7.59 | 9.40 | 8.89 | 8.50 | 9.25 | 9.34 | 10.23 | 12.78 |

By tenth of the predicted days (6b), the pattern is the same: −3.24 at the bottom, up to +1.83, −1.50 at the top, and spreads from 5.16 to 12.84. Four problems show, and one does not:

**Linearity: an upside-down U.** The line predicts 3.1 days too many for parcels that travel less than 39 km and 1.5 days too many for the farthest tenth, and up to 1.8 days too few in between. Real delivery time climbs fast over the first few hundred km (a parcel leaves the seller's city) and more slowly after. **Fix, measured (6c):** the square root of the distance instead of the distance. Test RMSE **6.899** instead of 6.979, and the bin means shrink to between −0.7 and +0.9. The logarithm of (1 + km) bends too much: it leaves a U (+2.0 at the nearest tenth, +2.8 at the farthest) and a test RMSE of 6.999.

**Constant variance: a funnel.** The spread grows from 5.54 to 12.78 days. A band of "prediction ± 2 × RMSE" (± 18.4 days) holds 96.1% of the training orders, but **99.2%** of the nearest tenth and **93.5%** of the farthest: too wide for near parcels, too narrow for far ones. **What to do:** print a range that depends on the parcel instead of one "plus or minus", with the quantile loss of 'Losses: how a model is punished' (a prediction of the day by which nine parcels out of ten arrive); or a weighted fit with weights estimated from the bins; or model the logarithm of the days.

**Independent errors: the months.** The mean residual by month of purchase (6d), with the training line, swings with the seasons and then falls off a cliff:

| Month | 2017-05 | 2017-08 | 2017-11 | 2017-12 | 2018-02 | 2018-03 | 2018-04 | 2018-05 | 2018-06 (test) | 2018-07 (test) | 2018-08 (test) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Mean residual (days) | −2.38 | −2.50 | +1.66 | +2.03 | +3.42 | +2.89 | −1.78 | −1.72 | −4.05 | −4.57 | −5.04 |

The parcels of Black Friday's November and of the bad weeks of February and March took longer than the line predicts; those of the test months, 4 to 5 days less. Neighbouring orders, in purchase order, are only weakly alike (lag-1 correlation 0.072, Durbin–Watson 1.86), because one parcel's luck is mostly its own. But the **average residual per day** (508 days with at least 20 orders) has a lag-1 correlation of **0.83** between neighbouring days, and the same residuals shuffled into a random order give −0.005: the errors follow each other in time. **Fix, measured (6e):** choose how many recent months to learn from, by time and without the test. The lab learns on the orders before May 2018 and checks on May, the last training month: all months gave a May RMSE of 7.26, the last 6 months 7.70, the last 3 months 7.73, **the last month 7.06**. So the choice is "the last month". Refitted on May 2018 alone (6,716 orders), it scores a test RMSE of **6.02** days with an average error of +2.85 days, against 6.98 and +4.56 for all months. (The 6- and 3-month windows, which hold the slow winter, would have scored 7.67 and 7.05 on the test.) Keeping a model fresh as the world moves is the subject of 'When to train again'.

**Normality: a long right tail.** The residuals have a **skewness** (a measure of lopsidedness, 0 for a bell curve) of 4.37: 3.83% of the orders took more than 2σ longer than predicted, only 0.10% more than 2σ less (a bell curve: 2.28% each). The largest residual is +197.3 days, the smallest −25.9, the median −2.12: a parcel can be months late, but never more than a few weeks early. With 77,453 rows, the weights do not care; a symmetric band around one parcel's date does (above), and so does the squared loss, which the far-out parcels pull hard ('Losses: how a model is punished').

**Multicollinearity: not a problem.** The VIFs of distance and weight are both 1.0001 (correlation −0.009). With the promised days added: 1.401 for the distance, 1.009 for the weight, 1.409 for the promised days, far below 5: their weights can be read. For comparison, the km and the miles of 'Linear regression in one formula' (noise 0.05 miles) have a VIF of 54,701,821 each.

| What the check found | What to do | Where in the course |
|---|---|---|
| ∩ in the residuals by distance | transformed feature: square root of km (test RMSE 6.90) | this page |
| funnel: spread 5.5 to 12.8 days | a range per parcel (quantile loss); weighted fit; logarithm of the days | 'Losses: how a model is punished' |
| residuals drift by month; days alike (0.83) | choose the training window by time (test RMSE 6.02); train again on fresh data; split and validate by time | 'When to train again', 'An honest exam: validation' |
| long right tail (skewness 4.37) | no symmetric band; a loss that resists wild values | 'Losses: how a model is punished' |
| VIF 1.4 with the promised days | nothing: the weights can be read; if a VIF were large, drop, combine or regularize | 'Regularization: L1 and L2' |

### Key terms

| Term | Meaning |
|---|---|
| **Residual** | Truth minus prediction for one row, eᵢ = yᵢ − ŷᵢ: positive means the parcel took longer than predicted |
| **Binned residuals** | The rows cut into groups of equal size by one column (deciles), with the mean and the spread of the residuals in each: a residual plot as a table |
| **Linearity** | The assumption that the truth is a straight line in the inputs, so the errors average 0 for every input value; broken, it leaves a U or ∩ in the bin means |
| **Transformed feature** | A new input made from an old one, such as x², √km or log(km), so that a model linear in its weights can follow a curve |
| **Constant variance (homoscedasticity)** | The assumption that the errors have the same size everywhere; broken (heteroscedasticity), it leaves a funnel in the spreads |
| **Weighted least squares** | A fit that minimizes Σ wᵢ (yᵢ − ŷᵢ)², usually with wᵢ = 1 ÷ the variance of row i's error, so quiet rows count more |
| **Independent errors** | The assumption that one error says nothing about the next one; broken, neighbouring residuals in time are alike |
| **Correlation** | A number from −1 to 1 that says how closely two lists rise and fall together along a straight line |
| **Lag-1 correlation** | The correlation of each residual with the next one, in time order |
| **Durbin–Watson statistic** | Σ (eᵢ − eᵢ₋₁)² ÷ Σ eᵢ²: about 2 when neighbouring residuals are unrelated, near 0 when they follow each other |
| **Normality of errors** | The assumption that the errors follow the bell curve; needed for a band around one prediction and for exact ranges with few rows, not for the weights |
| **Skewness** | How lopsided a set of numbers is: 0 for a bell curve, positive for a long tail of big values |
| **Standard error** | How much a weight would change from one sample of data to another; the textbook formula assumes independent errors of one size |
| **R²** | 1 − MSE ÷ variance of the target: the share of the baseline's MSE that a line removes |
| **Multicollinearity** | Inputs that move together, so that the others nearly repeat one of them; the predictions are fine, the single weights wobble |
| **Variance inflation factor (VIF)** | 1 ÷ (1 − R²ⱼ), with R²ⱼ from explaining input j by the other inputs: how many times the variance of its weight is inflated |

### Common mistakes

- Concluding "the residuals average zero, so the line is fine". On the training rows they always do. The delivery line's average is 0 and it still predicts 3.1 days too many for near parcels.
- Writing the residual one way in the code and reading it the other way on the page. Truth minus prediction: positive means slower than predicted. With the other sign, a U becomes a ∩.
- Checking whether the **target** or the inputs are bell-shaped. The assumption is about the errors: a long-tailed target is fine if the line explains its tail.
- Dropping a model because its errors are not bell-shaped. With 1,000 rows the skewed errors gave the same slope and an honest "plus or minus"; only the band around one prediction was wrong.
- Trusting the textbook "plus or minus" of a weight on data in time order. With errors that follow each other, the real spread was 3.4 times bigger.
- Printing one "± days" for every parcel when the errors grow. It held 99.2% of the near parcels and 93.5% of the far ones.
- Looking at one residual per row in time order and seeing nothing. The neighbouring orders had a lag-1 correlation of 0.072; the daily averages, 0.83. Average first, then compare neighbours.
- Choosing the training window, or any setting, by its test score. The lab chose "the last month" on May 2018, inside the training period, and opened the test once.
- Reading weights when the VIF is large. With a VIF of 106, a weight whose truth is +1 came out anywhere from −0.13 to 2.35, while the test error did not move.
- Fixing a curve with the first transformation that comes to mind. log(1 + km) over-bent the delivery line into a U; the square root fitted. Check the residuals again after every change.

### Read more

- Gareth James, Daniela Witten, Trevor Hastie, Robert Tibshirani and Jonathan Taylor, [*An Introduction to Statistical Learning*](https://www.statlearning.com/) (free from the authors' site), chapter 3, section "Potential Problems": non-linearity, correlated errors, non-constant variance and collinearity, with residual plots and the VIF.
- Wikipedia, [*Durbin–Watson statistic*](https://en.wikipedia.org/wiki/Durbin%E2%80%93Watson_statistic), [*Variance inflation factor*](https://en.wikipedia.org/wiki/Variance_inflation_factor), [*Homoscedasticity and heteroscedasticity*](https://en.wikipedia.org/wiki/Homoscedasticity_and_heteroscedasticity) and [*Weighted least squares*](https://en.wikipedia.org/wiki/Weighted_least_squares).
- statsmodels documentation, [*variance_inflation_factor*](https://www.statsmodels.org/stable/generated/statsmodels.stats.outliers_influence.variance_inflation_factor.html): the ready-made VIF of the best-known statistics library for Python (not installed in this project).
- The paper of this phase, Robert Tibshirani, *Regression Shrinkage and Selection via the Lasso* (Journal of the Royal Statistical Society, Series B, 1996). Its first complaint about the plain line, weights that move wildly when inputs are related, is the VIF of part 7.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. Step 3 reads the shop's database (the PostgreSQL container `orbit-postgres` must be running); nothing is written to it.

This is a **Lab**: you run an experiment and read what it shows. The script is [`labs/071-what-a-straight-line-assumes/assumptions.py`](../../labs/071-what-a-straight-line-assumes/assumptions.py); its top lists its six parts and explains every word. It fits every line with the closed formula of [`src/scratch/linear/linear_regression.py`](../../src/scratch/linear/linear_regression.py) (`src/scratch/` is the project's library of ideas built by hand) and reads the orders with [`src/orbit/models/delivery/duration.py`](../../src/orbit/models/delivery/duration.py), both from 'Linear regression in one formula'.

### 1. Break the assumptions on made-up data (2 min)

A **residual** is truth minus prediction; a **bin** is one of ten equal-size groups of rows; the **spread** is the standard deviation of the residuals in a bin. Run parts 1 to 5, which need no database and print the same numbers on every run (fixed seeds):

```bash
uv run python labs/071-what-a-straight-line-assumes/assumptions.py made-up
```

What it printed on our server:

```
1. Linearity: the truth is y = 1 + 0.3 x² + noise, the line is y = b + w x
   straight line: y = -4.23 + 3.06 x, RMSE 2.42
   residuals (truth - line) by tenth of x:
     bin of x                 rows    mean  (0 = |)               spread
     0.0 to 1.1                100   +3.73            |         *   1.12 ##################
     1.1 to 2.1                100   +1.06            |  *          1.26 ####################
     2.1 to 3.0                100   -0.71          * |             1.06 #################
     3.0 to 3.9                100   -1.67        *   |             1.11 ##################
     3.9 to 4.9                100   -2.37      *     |             1.09 #################
     4.9 to 6.0                100   -2.37      *     |             1.07 #################
     6.1 to 7.2                100   -1.81       *    |             1.23 ####################
     7.2 to 8.1                100   -0.59          * |             1.04 ################
     8.1 to 9.1                100   +1.36            |   *         1.03 ################
     9.1 to 10.0               100   +3.36            |        *    1.12 ##################
   with x² as a second input: y = 0.92 + 0.03 x + 0.298 x²
   RMSE 1.03 (the noise has spread 1.00); residuals by tenth of x:
     bin of x                 rows    mean  (0 = |)               spread
     0.0 to 1.1                100   +0.12            |    *        0.95 ################
     1.1 to 2.1                100   -0.07         *  |             0.98 ################
     2.1 to 3.0                100   -0.13       *    |             0.93 ###############
     3.0 to 3.9                100   +0.02            |*            1.07 ##################
     3.9 to 4.9                100   -0.03           *|             1.10 ##################
     4.9 to 6.0                100   +0.05            | *           1.06 #################
     6.1 to 7.2                100   -0.00            *             1.21 ####################
     7.2 to 8.1                100   -0.08         *  |             0.99 ################
     8.1 to 9.1                100   +0.24            |         *   0.91 ###############
     9.1 to 10.0               100   -0.12       *    |             1.00 ################

2. Constant variance: y = 2 + 0.5 x + noise, the noise grows from 0.2 to 3.2
   line: y = 2.00 + 0.466 x, RMSE 1.92
   residuals by tenth of x (the spread column is the funnel):
     bin of x                 rows    mean  (0 = |)               spread
     0.0 to 1.1                100   -0.03          * |             0.40 ###
     1.1 to 2.0                100   +0.08            |    *        0.63 ####
     2.0 to 2.9                100   +0.01            *             0.88 ######
     2.9 to 4.1                100   -0.03          * |             1.09 #######
     4.1 to 5.0                100   -0.04          * |             1.40 #########
     5.0 to 6.1                100   +0.09            |    *        1.82 ############
     6.1 to 6.9                100   -0.17  *         |             2.37 ###############
     6.9 to 8.1                100   +0.08            |   *         2.40 ################
     8.1 to 9.1                100   +0.16            |        *    2.83 ##################
     9.1 to 10.0               100   -0.14    *       |             3.07 ####################
   share of truths inside 'prediction ± 2 x RMSE' (± 3.83):
     all rows 93.0%; lowest tenth of x 100.0%, highest tenth 79.0%
   500 datasets, true slope 0.5:
     ordinary line: average slope 0.4982, real spread 0.0215, textbook ± 0.0209
     weighted line: average slope 0.4987, real spread 0.0135

3. Independent errors: 730 days; y = 5 + 2 x + error; x drifts slowly (0.95)
   lag-1 corr = correlation of each residual with the next; DW = Durbin-Watson
   errors                             lag-1 corr     DW  avg slope  real spread  textbook ±  ratio
   independent (phi 0)                     -0.00   1.99      2.001        0.037       0.038    1.0
   each keeps 90% of yesterday's            0.85   0.30      1.999        0.128       0.037    3.4

4. Normality: y = 2 + 0.5 x + error, the error bell-shaped or skewed (spread 1)
   errors                               above +2σ below -2σ  avg slope  real spread  textbook ±
   bell-shaped (normal)                     2.26%     2.27%     0.5005       0.0116      0.0109
   skewed (exponential - 1)                 5.01%     0.00%     0.5005       0.0113      0.0110
   (a bell curve puts 2.28% of the errors above +2σ and 2.28% below -2σ)

5. Multicollinearity: x2 = x1 + noise (spread 0.1), x3 unrelated; y = 1 + x1 + x2 + x3
   correlation of x1 and x2: 0.9953
   VIF by hand (1 / (1 - R²) of each column on the others): [106.069, 106.069, 1.000]
   VIF from the inverse of the correlation matrix:          [106.069, 106.069, 1.000]
   VIF with scikit-learn's LinearRegression and R²:         [106.069, 106.069, 1.000]
   statsmodels is not installed: that check is skipped
   500 datasets, true weight of x1 = 1:
     x2 a near-copy of x1: weight of x1 averages 1.009, spread 0.353, smallest -0.13, largest 2.35; test RMSE 0.999
     x2 unrelated to x1:   weight of x1 averages 1.000, spread 0.034; test RMSE 1.003
     spread ratio 10.5; square root of the VIF of x1: 10.3
```

### 2. Read the five pictures (3 min)

Open the script next to the output. For each part, find the line that makes the data, and the line that measures the cost:

- **Part 1:** the stars draw a U, and every spread is about 1: the shape is wrong, the size of the errors is not. After `np.column_stack([x, x**2])` the means are within ±0.24 (the stars still wander, because the picture stretches the largest mean, 0.24, to the edge: read the numbers).
- **Part 2:** the means stay near 0, the `#` bars grow: the funnel. Then the band: 100.0% against 79.0%. Find `weighted_fit(xs, ys, 1 / ss**2)`: the weight of each row is 1 over the variance of its noise. Its slope spread is 0.0135 against 0.0215.
- **Part 3:** the function `ar1()` makes a series in which each number keeps a share phi of the one before. With phi 0.9, the lag-1 correlation is 0.85, Durbin–Watson 0.30, and the last column, the real spread divided by the textbook "plus or minus", is 3.4.
- **Part 4:** 5.01% far above the line, 0.00% far below; the slope columns of the two rows are the same.
- **Part 5:** three ways to the same VIF, 106.069. The spread ratio of the weight, 10.5, sits next to √106 = 10.3; the test RMSE did not change.

The whole script, parts 1 to 6, takes about 5 seconds; we ran it three times, and every number was the same each time.

### 3. Put the delivery line through the checks (3 min)

```bash
uv run python labs/071-what-a-straight-line-assumes/assumptions.py shop
```

What it printed on our server:

```
6. The delivery line: days = b + w1 x distance_km + w2 x weight_kg
   77,453 training orders: days = 9.0849 + 0.006664 km + 0.13914 kg; RMSE 9.18; test RMSE 6.979

   6a. Training residuals by tenth of the distance (linearity and the funnel):
     bin of km                rows    mean  (0 = |)               spread
     0 to 39                 7,748   -3.12  *         |             5.54 #########
     39 to 129               7,743   -2.01      *     |             7.01 ###########
     129 to 289              7,745   +0.10            *             7.59 ############
     289 to 353              7,745   +1.37            |   *         9.40 ###############
     353 to 444              7,746   +1.20            |   *         8.89 ##############
     444 to 539              7,745   +0.87            |  *          8.50 #############
     539 to 704              7,745   +1.81            |     *       9.25 ##############
     704 to 882              7,745   +0.57            | *           9.34 ###############
     882 to 1,462            7,745   +0.72            | *          10.23 ################
     1,462 to 5,339          7,746   -1.51       *    |            12.78 ####################

   6b. Training residuals by tenth of the predicted days:
     bin of predicted days    rows    mean  (0 = |)               spread
     9.1 to 9.6              7,746   -3.24  *         |             5.16 ########
     9.6 to 10.3             7,745   -1.86      *     |             6.71 ##########
     10.3 to 11.3            7,745   +0.37            |*            7.43 ############
     11.3 to 11.7            7,745   +1.26            |   *         9.29 ##############
     11.7 to 12.4            7,746   +0.93            |  *          8.67 #############
     12.4 to 13.1            7,745   +1.08            |  *          8.87 ##############
     13.1 to 14.2            7,745   +1.83            |     *       9.68 ###############
     14.2 to 15.4            7,745   +0.53            | *           9.37 ###############
     15.4 to 19.1            7,745   +0.59            | *          10.24 ################
     19.1 to 44.9            7,746   -1.50       *    |            12.84 ####################
   share inside 'prediction ± 2 x RMSE' (± 18.4 days): all 96.1%; shortest tenth of the distance 99.2%, longest tenth 93.5%

   6c. The fix for the bend: a transformed distance (test RMSE, training residuals)
     km (the line of 069)   test RMSE 6.979; mean residual by tenth of km: -3.1 -2.0 +0.1 +1.4 +1.2 +0.9 +1.8 +0.6 +0.7 -1.5
     square root of km      test RMSE 6.899; mean residual by tenth of km: -0.5 -0.7 +0.2 +0.9 +0.5 -0.0 +0.8 -0.5 -0.1 -0.4
     log of (1 + km)        test RMSE 6.999; mean residual by tenth of km: +2.0 -1.1 -1.1 -0.4 -0.7 -1.1 +0.0 -0.8 +0.5 +2.8

   6d. Time: mean residual by month of purchase (training line on every month)
     2016-10 train    265 orders   +5.86            |         *
     2017-01 train    749 orders   -0.96          * |          
     2017-02 train  1,653 orders   -0.63           *|          
     2017-03 train  2,533 orders   -0.78           *|          
     2017-04 train  2,283 orders   +0.93            | *        
     2017-05 train  3,527 orders   -2.38        *   |          
     2017-06 train  3,112 orders   -1.35          * |          
     2017-07 train  3,851 orders   -1.99         *  |          
     2017-08 train  4,168 orders   -2.50        *   |          
     2017-09 train  4,125 orders   -1.88         *  |          
     2017-10 train  4,450 orders   -1.87         *  |          
     2017-11 train  7,252 orders   +1.66            |  *       
     2017-12 train  5,483 orders   +2.03            |  *       
     2018-01 train  7,036 orders   +0.68            |*         
     2018-02 train  6,516 orders   +3.42            |     *    
     2018-03 train  6,969 orders   +2.89            |    *     
     2018-04 train  6,763 orders   -1.78         *  |          
     2018-05 train  6,716 orders   -1.72         *  |          
     2018-06 test   6,068 orders   -4.05     *      |          
     2018-07 test   6,134 orders   -4.57    *       |          
     2018-08 test   6,323 orders   -5.04   *        |          
   neighbouring training orders (purchase order): lag-1 corr 0.072, Durbin-Watson 1.86
   average residual per day (508 days with 20+ orders): lag-1 corr of neighbouring days 0.83
   the same residuals in a random order: lag-1 corr -0.005

   6e. The fix for time: choose how many recent months to learn from, on May 2018
     all months     May check RMSE 7.26; refit up to June (77,453 orders): test RMSE 6.98, average error +4.56 days
     last 6 months  May check RMSE 7.70; refit up to June (39,483 orders): test RMSE 7.67, average error +5.41 days
     last 3 months  May check RMSE 7.73; refit up to June (20,448 orders): test RMSE 7.05, average error +4.40 days
     last 1 month   May check RMSE 7.06; refit up to June (6,716 orders): test RMSE 6.02, average error +2.85 days

   6f. The shape of the errors (normality)
     skewness 4.37 (0 for a bell curve); above +2σ 3.83%, below -2σ 0.10% (a bell curve: 2.28% each)
     largest residual +197.3 days, smallest -25.9; median -2.12

   6g. Multicollinearity: the VIF of the inputs (training orders)
     ['distance_km', 'weight_kg']: [1.0001, 1.0001]
     ['distance_km', 'weight_kg', 'promised_days']: [1.401, 1.009, 1.409]
     correlation of distance_km and promised_days: 0.533
     ['distance_km', 'miles (noise 0.05)', 'weight_kg']: [54,701,820.9, 54,701,820.9, 1.0]
```

What to look at:

- **6a and 6b:** the stars make a ∩ and the bars grow: two problems in one table. The numbers are big: 3.1 days at the near end, and spreads from 5.5 to 12.8 days.
- **6c:** the square root flattens the ∩ and lowers the test error; the logarithm turns it into a U. The test was used here only to report the two shapes; the residual tables on the training orders are what chose the square root.
- **6d:** the months swing with the seasons, and the three test months sit 4 to 5 days below the line (those parcels arrived sooner than predicted). October 2016 (265 orders, the first weeks of the shop) is an outlier of its own. One order next to the next says little (0.072); one day next to the next says a lot (0.83).
- **6e:** the window is chosen on May, a month of the training period. "Last 1 month" wins there, and only then is the test opened, once.
- **6f and 6g:** the long tail is on the late side only; the VIFs are tiny next to the 54.7 million of the km-and-miles pair.

### 4. One more column, yourself (1 min)

Do the residuals of the delivery line show a pattern by **weight**? Paste this into the terminal; it uses the lab's own functions:

```bash
uv run python -c "
import sys; sys.path.insert(0, 'labs/071-what-a-straight-line-assumes')
import assumptions as a
from orbit.models.delivery.duration import load_delivery_times, split_delivery_times, to_arrays
from scratch.linear.linear_regression import LinearRegression
train, _ = split_delivery_times(load_delivery_times())   # the training orders only
x, y = to_arrays(train)                                    # inputs (km, kg) and days
line = LinearRegression().fit(x, y)                        # the line of the page
res = a.residuals_of(line, x, y)                           # truth minus prediction
a.print_bins(a.binned(x[:, 1], res), 'kg', '{:.2f}')       # bins of the weight, column 1
"
```

On our server:

```
     bin of kg                rows    mean  (0 = |)               spread
     0.00 to 0.17            7,754   -0.36     *      |             8.48 ################
     0.18 to 0.25            8,374   -0.54  *         |             8.00 ################
     0.25 to 0.38            7,200   +0.27            |    *        8.98 #################
     0.38 to 0.53            7,654   -0.12          * |             9.40 ##################
     0.53 to 0.80            8,861   -0.20        *   |             8.73 #################
     0.80 to 1.18            6,653   +0.02            *             9.05 ##################
     1.18 to 1.70            8,053   +0.38            |      *      9.32 ##################
     1.72 to 2.90            7,433   +0.14            |  *          9.72 ###################
     2.90 to 6.79            7,726   +0.26            |    *        9.64 ###################
     6.80 to 184.40          7,745   +0.23            |   *        10.32 ####################
```

The stars look busy, but the means stay within ±0.54 days: the picture stretches the largest mean to the edge. By weight, the line has the right shape, and the spread grows only from 8.0 to 10.3. (The bins hold slightly different numbers of rows because many parcels share the same weight.) Try `train["promised_days"].to_numpy()` in place of `x[:, 1]` to bin by the promised days.

### 5. The tests (1 min)

```bash
uv run pytest tests/test_lab_071_assumptions.py
```

[`tests/test_lab_071_assumptions.py`](../../tests/test_lab_071_assumptions.py) checks the lab's tools without the database: the residuals of the three orders (−0.5, +1, −0.5); the bins on numbers worked by hand; the text pictures; the lag-1 correlation; Durbin–Watson on the page's example (7 ÷ 11) and about 2 on independent noise; R² against scikit-learn's `r2_score`; the VIF by hand against the inverse of the correlation table and scikit-learn; the weighted fit against scikit-learn's `LinearRegression` with `sample_weight` (its setting for a weight per row); the standard error against σ² (Xᵀ X)⁻¹; and that a series made by `ar1()` with phi 0.9 has a lag-1 correlation of 0.9. On ours: `10 passed` in about 1.3 seconds.

### What you built

- A lab that breaks each assumption of a straight line on made-up data with a known truth, shows its picture in binned residuals and measures its cost over 500 datasets, then checks Orbit's delivery line: [`labs/071-what-a-straight-line-assumes/assumptions.py`](../../labs/071-what-a-straight-line-assumes/assumptions.py), with every number and its command in [`results.md`](../../labs/071-what-a-straight-line-assumes/results.md)
- Small tools you can reuse on any line: `binned()`, `lag1_correlation()`, `durbin_watson()`, `r_squared()`, `vif()`, `weighted_fit()`, `slope_standard_error()`, tested in [`tests/test_lab_071_assumptions.py`](../../tests/test_lab_071_assumptions.py)
- An answer for Maya: the line is wrong in four patterns. It predicts 3 days too many for near parcels (fix: the square root of the distance, test RMSE 6.90 instead of 6.98); its errors grow with the distance, so one "plus or minus" is dishonest (99.2% of near parcels inside the band, 93.5% of far ones: print a range per parcel instead); its errors drift with the months, and learning from the last month only, chosen on May, brings the test RMSE to 6.02 days; and its errors have a long slow tail, so the band must not be symmetric. Adding the promised days is safe for reading the weights: VIF 1.4.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **residual** is truth minus prediction, y − ŷ; **binned residuals** are the residuals cut into ten equal-size groups by one column, with the mean and the spread (standard deviation) of each group; the **VIF** (variance inflation factor) of an input is 1 ÷ (1 − R²), where R² is the share of that input explained by the other inputs.

**1.** A parcel was predicted to take 12 days and took 15. What is its residual on this page, and what does its sign say?

- A. −3: the line predicted too many days
- B. +3: the parcel took 3 days longer than the line said
- C. 9: the squared error
- D. 0: residuals always add up to zero

**Your answer:**

**2.** A line's residuals, averaged by tenth of x, are +3.7, +1.1, −0.7, −1.7, −2.4, −2.4, −1.8, −0.6, +1.4, +3.4, and every spread is about 1. What is broken, and what is the fix?

- A. Constant variance: use a weighted fit
- B. Independent errors: split by time
- C. Linearity: the truth bends upwards; add a transformed feature such as x², which the same formula can fit because the model stays linear in its weights
- D. Nothing: the mean of all residuals is 0

**Your answer:**

**3.** On made-up data whose noise grows with x, the band "prediction ± 2 × RMSE" held 93.0% of the truths overall, 100% in the lowest tenth of x and 79.0% in the highest. What does that show?

- A. The line has the wrong shape
- B. The errors follow each other in time
- C. The band is fine, because 93% is close to 95%
- D. The errors do not have a constant variance (a funnel): one "plus or minus" is too wide where the errors are small and too narrow where they are big

**Your answer:**

**4.** Four residuals in time order are 2, 1, −1, −2. What is their Durbin–Watson statistic, Σ (eᵢ − eᵢ₋₁)² ÷ Σ eᵢ² (the sum of the squared differences of neighbours, divided by the sum of the squared residuals)?

- A. 0.3
- B. 0.5
- C. 0.6
- D. 2.0

**Your answer:**

**5.** On 730 made-up days whose errors keep 90% of yesterday's error, the slope averaged 1.999 (the truth is 2), its real spread over 500 series was 0.128, and the textbook "plus or minus" said 0.037. What is the right reading?

- A. The slope is right on average, but 3.4 times shakier than the formula claims: neighbouring days repeat each other, so the 730 days hold far less information than 730 independent rows
- B. The slope is wrong: it should be 0.128
- C. The formula is right and the 500 series were unlucky
- D. Correlated errors make the slope too large on average

**Your answer:**

**6.** With skewed errors (many a little below the line, a few far above), the slope averaged 0.5005 with a real spread of 0.0113 and a textbook 0.0110, but 5.01% of the truths were more than 2σ above the line and none more than 2σ below. What does normality of the errors matter for?

- A. For the weights: with skewed errors they are wrong
- B. For a band around one prediction (it must not be symmetric here) and for exact ranges with few rows; not for the weights with many rows
- C. For nothing at all
- D. For the inputs: they must be bell-shaped

**Your answer:**

**7.** The distance, explained by the weight and the promised days, has an R² of 0.286. What is its VIF, 1 ÷ (1 − R²)?

- A. 1.40
- B. 3.50
- C. 28.6
- D. 106

**Your answer:**

**8.** x1 had a VIF of 106. Over 500 datasets its weight (truth 1) spread by 0.353, from −0.13 to 2.35, against 0.034 when x2 was unrelated; the test RMSE was 0.999 against 1.003. What does that show?

- A. A large VIF makes the predictions much worse
- B. The weight wobbles about √VIF ≈ 10.3 times more (measured 10.5), while the predictions stay as good: do not read single weights when the VIF is large
- C. The VIF is wrong: the ratio should be 106
- D. x1 has no effect on y

**Your answer:**

**9.** The delivery line's training residuals by tenth of the distance go from −3.12 (under 39 km) up to +1.81, and back to −1.51 for the farthest tenth. What did the lab find?

- A. The line has a constant variance
- B. The far parcels are faster than the near ones
- C. The logarithm of (1 + km) fixed it best
- D. An upside-down U: the days climb fast over the first few hundred km and more slowly after; the square root of the distance flattened it and lowered the test RMSE from 6.979 to 6.899

**Your answer:**

**10.** The mean residual of the delivery line swings by month (+3.42 in February 2018, −4.05 to −5.04 in the test months), and the average residuals of neighbouring days have a lag-1 correlation of 0.83. What fix did the lab measure, and how was it chosen?

- A. The months with the highest error were deleted from the training set
- B. The window with the lowest test RMSE was picked after trying all of them on the test
- C. The window was chosen by time inside the training period: learn on orders before May 2018, check on May; "the last month" won (7.06), and refitted on May it scored a test RMSE of 6.02 against 6.98
- D. Nothing can be done: errors in time cannot be fixed

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Linear regression:** predicts a number as a bias plus each input times its weight, fitted by least squares (the smallest sum of squared errors).
- **Residual:** truth minus prediction for one row.
- **Standard error:** how much a weight would change from one sample of data to another; error bars and "this weight is not zero" are built from it.
- **VIF:** variance inflation factor, 1 ÷ (1 − R²) of one input explained by the others.

### Machine learning engineering

**1. What are the assumptions of linear regression, and how do you check them?**

*Four letters for the errors, one for the inputs. For each: the picture in the residuals and what it harms. Which ones matter for predictions and which for inference.*

**2. What is multicollinearity, how do you detect it, and what do you do about it?**

*Predictions versus weights. The VIF formula and what the number means. Thresholds and fixes.*

**3. Your residuals fan out as the prediction grows. What does it mean, and what do you do?**

*The name, what stays right and what breaks. Three fixes.*

**4. Do the errors of a linear regression need to be normally distributed?**

*For which purpose? Many rows against few. One prediction against the weights.*

**5. How do you check whether the errors of a model are independent, and why does it matter?**

*Order by time. Lag-1 correlation and Durbin–Watson, with their values. What it does to the standard errors and to validation.*

**6. Your delivery-time model predicts too few days in some months and too many in others. What do you do?**

*What the pattern means, what you add or change, and how you choose without touching the test.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers one:

| Question | In our words | Where the answer is |
|---|---|---|
| ML 129 | What are the assumptions of linear regression, and what is multicollinearity? | Theory parts 2 to 7 (the five assumptions, their pictures and costs, the VIF), part 8 (the checks on a real model), and the model answers of interview questions 1 and 2 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 071 | [What a straight line assumes](phase-07-linear-models/071-what-a-straight-line-assumes.md) | Lab | 7/10 | 9/10 | 2027-03-04 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column):

```
| N | 071 · What a straight line assumes | Delivery days, closed-form line, trained on the 77,453 orders before June 2018, tested on the 18,525 after; fixes found by checking the residuals | square root of km instead of km: test RMSE 6.90 days; training window "last month" chosen on May 2018: test RMSE 6.02 days | the line of 069 (km, kg, all months): test RMSE 6.98 days | `uv run python labs/071-what-a-straight-line-assumes/assumptions.py shop` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 071: what a straight line assumes"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'Linear regression in one formula', theory part 6: the predictions averaged 13.18 days and the truth 8.62, a shift of 4.56 days. Squared, 4.56 × 4.56 = 20.8 days², which is 43% of the test MSE of 48.70; the other 27.9 is the spread of the errors around their average. This page finds the same shift month by month in the residuals.
*Why not the others:* A: 4.56 is the shift in days; the MSE is made of squares, so it must be squared. B: 8.62 is the average delivery time of the test orders, not an error. D: the errors also scatter around their average, and that scatter is the larger part, 27.9.

**2. D.** Taught in 'Linear regression in one formula', theory part 6: 1 − 48.70 ÷ 57.39 = 1 − 0.849 = 0.151, so 15.1% of the baseline's MSE is removed. This page calls that number R² (on the training orders it is 16.0%).
*Why not the others:* A: 0.6 is the difference of the two RMSEs in days, 7.58 − 6.98, read as a percentage. B: 7.9% compares the RMSEs, 0.6 ÷ 7.58, not the MSEs. C: 8.7 is the difference of the MSEs, 57.39 − 48.70, in days², not a share.

**3. D.** Taught in 'Linear regression in one formula', theory part 6: the promised days, known at checkout, carry what the shop knows about the route (a far city with a slow carrier gets a longer promise), and they brought the test RMSE from 6.98 to 6.43 days. This page measures whether they make the weights hard to read: their VIF with the distance is only 1.4.
*Why not the others:* A: a column that carries no new information lowers nothing; the miles column of that page left the test RMSE at 6.979. B: the promised date is set at the purchase, before the delivery; the delivery date is what may never be an input. C: 0.55 days of RMSE on 18,525 orders is far beyond rounding.

**4. B.** Taught in 'Linear regression in one formula', theory part 7: forming Xᵀ X squares the condition number, 1,300² ≈ 1.7 million (measured 1.68 million). That is why `lstsq`, which works on X itself, loses about half as many digits.
*Why not the others:* A: Xᵀ X is a different table, and its stretches are the squares of those of X. C: the power is 2, not 3. D: about 10¹⁶ came only with an exact copy of a column.

**5. C.** Taught in 'Look before you model', theory part 5: the worst weeks were the week of Black Friday 2017 (17.3% late) and the week after it, and five weeks from mid-February to mid-March 2018 (up to 26.3%). This page sees the same months in the residuals of the delivery line: +1.66 days in November 2017, +3.42 in February 2018, +2.89 in March.
*Why not the others:* A: December 2017 was 7.46%, no worse than many months, and the data holds only one full December. B: the first months had only 1, 265 and 1 orders, too few to mean anything. D: June 2018 had the lowest late share of all, 1.16%.

**6. D.** Taught in 'Randomness you can repeat', theory part 8: run several seeds and report the mean, the standard deviation, the smallest and the largest score, with the seeds, so others can repeat it; picking the best seed is luck dressed up as a result. This page draws 500 seeds for each "what it costs" number and reports the spread of the results.
*Why not the others:* A: the best of 30 is the luckiest, not the typical result. B: seed 0 is as lucky or unlucky as any other. C: the spread says whether a difference is bigger than luck; without it the mean cannot be judged.

**7. A.** Taught in 'Broadcasting: math without loops', theory parts 3 and 4: `[:, None]` adds a direction of size 1, so w becomes a column (n, 1); broadcasting stretches it across the 3 columns of X, and each number of row i is multiplied by w[i]. The weighted fit of this page uses exactly this line, `add_bias_column(x) * root[:, None]`, to multiply each row by the square root of its weight.
*Why not the others:* B: (n, 1) and (n, 3) fit, because a size of 1 can be stretched. C: multiplying each column by its own number needs a row, shape (3,) or (1, 3). D: `*` multiplies number by number; the matrix product is `@`.

**8. C.** Taught in 'Vectors: lists of numbers with a direction', theory parts 5 and 6: 2 × 1 + 1 × (−2) = 2 − 2 = 0, and a dot product of 0 means a right angle. 'Linear regression in one formula' showed that the residuals of a least-squares line stand at such a right angle to every input column on the training rows: that is why this page looks at residuals in bins instead of their overall sum.
*Why not the others:* A: 4 comes from forgetting the minus sign, 2 + 2; and 0° needs the two to point the same way, which (1, −2) does not. B: an angle below 90° goes with a positive dot product, not 0. D: opposite directions would be (2, 1) and (−2, −1), dot product −5.

**9. B.** Taught in 'Window functions: comparing rows in time', theory part 1: `lag(revenue)` gives the value of the row before in the order of `ORDER BY day`; the first row has none and gets NULL. The difference is the change from the day before. The lag-1 correlation of this page is the same idea for residuals: each one next to the one before it.
*Why not the others:* A: the average of all days would need `avg(revenue) OVER ()`. C: a running total is `sum(revenue) OVER (ORDER BY day)`. D: the next row is `lead()`.

**10. A.** Taught in 'How to read a paper', theory part 2: error bars show how much a result varies from run to run, and Keshav says missing error bars separate rushed work from excellent work. This page measures the "error bar" of a weight in two ways, the textbook standard error and the real spread over 500 datasets, and shows when the first one lies.
*Why not the others:* B: error bars say nothing about which results the authors doubt. C: the ends of an axis are its range, not error bars. D: mistakes are counted in the results, not drawn as bars.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. B.** The residual is truth minus prediction: 15 − 12 = +3. Positive means the parcel took longer than the line said. (With the other sign, used for the error in 'Linear regression in one formula', it would be −3; for squared errors it does not matter, for reading the bins it does.)
*Why not the others:* A: −3 is prediction minus truth, the sign this page does not use; and the line did not predict too many days: it said 12 for a 15-day parcel, too few. C: 9 is the squared residual, the piece of the MSE. D: residuals add up to zero over all training rows, not for one row.

**2. C.** A U in the bin means with an even spread is the picture of a curve read as a line: the truth is above the line at both ends and below it in the middle. On the lab's data (truth 1 + 0.3 x²), adding x² as an input brought the RMSE from 2.42 to 1.03 and the bin means within ±0.24.
*Why not the others:* A: a funnel shows in the spreads, which are all about 1 here. B: correlated errors show when neighbours in time are compared, not in bins of x. D: the overall mean is always 0 on the training rows; the shape is what matters.

**3. D.** The bins of x had spreads from 0.40 to 3.07: errors that grow, heteroscedasticity. A single band of ± 3.83 covers all the quiet rows and only 79.0% of the noisy ones. The fixes: a range per prediction, a weighted fit (which also gave a slope spread of 0.0135 instead of 0.0215), or a transformed target.
*Why not the others:* A: the bin means were all within ±0.17: the shape was right. B: these errors were independent; the problem is their size. C: 93% overall hides 100% and 79%: the band is wrong almost everywhere, in opposite directions.

**4. C.** The differences of neighbours are 1 − 2 = −1, −1 − 1 = −2 and −2 − (−1) = −1; their squares add up to 1 + 4 + 1 = 6. The squared residuals add up to 4 + 1 + 1 + 4 = 10. DW = 6 ÷ 10 = 0.6: well below 2, so each residual is close to the one before it, a positive correlation of neighbours.
*Why not the others:* A: 0.3 halves the answer; it is what the lab's long series with a lag-1 correlation of 0.85 gave. B: 0.5 would need a top of 5. D: 2 is the value for unrelated neighbours, which these residuals, sliding steadily from 2 down to −2, are not.

**5. A.** The average of 500 slopes, 1.999, sits on the truth: the line is not biased. But its real spread, 0.128, is 3.4 times the textbook 0.037, because the formula counts 730 independent pieces of information and the days nearly repeat each other. With independent errors, the same experiment gave 0.037 against 0.038.
*Why not the others:* B: 0.128 is the spread of the slope, not its value; the slope averaged 1.999. C: 500 series are plenty; the independent row, made the same way, matched the formula. D: the average slope was 1.999, not too large.

**6. B.** The weights did not care: the same average slope, 0.5005, and an honest textbook "plus or minus", because each weight is a weighted sum of 1,000 errors, and such sums become bell-shaped. One prediction has one error, which does not average out: a symmetric "± 2σ" missed 5.01% above and none below. With few rows, the exact textbook ranges need bell-shaped errors too.
*Why not the others:* A: the slope averaged 0.5005 for both shapes. C: the band around one prediction was clearly wrong. D: the assumption is about the errors, never about the inputs.

**7. A.** VIF = 1 ÷ (1 − 0.286) = 1 ÷ 0.714 = 1.40, the 1.401 the lab measured for the distance with the weight and the promised days. Far below 5: the weight of the distance can still be read.
*Why not the others:* B: 3.50 is 1 ÷ 0.286, which forgets the "1 −". C: 28.6 is the R² written as a percentage. D: 106 was the VIF of the made-up near-copy x1.

**8. B.** The variance of a weight is inflated VIF times, so its spread (the square root of the variance) √VIF times: √106 = 10.3, measured 10.5. The predictions use x1 and x2 together, and their sum is well pinned down, so the test RMSE stayed at 0.999. A weight that can come out negative for an input whose true effect is +1 must not be read.
*Why not the others:* A: the test RMSE was 0.999 against 1.003, no worse. C: the VIF inflates the variance; the spread grows with its square root. D: x1's true weight is 1; its effect is shared with its near-copy, and only the split between them is shaky.

**9. D.** Negative means at both ends and positive in the middle make an upside-down U: the line predicts too many days for near parcels and for the farthest, too few in between, because delivery time climbs fast at first and then flattens. A curve that flattens is followed by the square root of the distance: test RMSE 6.899 instead of 6.979, bin means within −0.7 and +0.9.
*Why not the others:* A: the spreads grow from 5.54 to 12.78 days in the same table: a funnel. B: the far parcels take longer; the line overestimates them, which is a different thing. C: log(1 + km) bent too much: it left a U (+2.0 and +2.8 at the ends) and a test RMSE of 6.999.

**10. C.** Errors that drift with time call for a choice made by time. The lab learned on the orders before May 2018 and checked on May, inside the training period: all months 7.26, the last 6 months 7.70, the last 3 months 7.73, the last month 7.06. Only after that choice was the test opened, once: 6.02 days, with an average error of +2.85 instead of +4.56.
*Why not the others:* A: deleting the months the line fits worst hides the problem and invents a calmer world. B: picking by the test score tunes on the exam, and that score then means nothing. D: adding inputs about time, choosing the window by time and training again are all fixes; one of them was measured here.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. What are the assumptions of linear regression, and how do you check them?

- **LINE**, about the errors: **L**inearity (the expected value of the error is 0 for every input value: the model has the right shape), **I**ndependence of the errors, **N**ormality of the errors, **E**qual variance (**homoscedasticity**). Plus, about the inputs, no strong **multicollinearity** (and, for the weights to mean causes, no missing input that drives both an input and the target).
- **How to check: look at the residuals** (truth minus prediction), not at the overall score. Plot them, or with many rows bin them, against the prediction and against each input: a U or ∩ in the means breaks linearity, a growing spread is a funnel (heteroscedasticity). Order them by time and compute the **lag-1 autocorrelation** or the **Durbin–Watson** statistic (about 2 is fine). Look at their shape: skewness, the share beyond ±2σ on each side, or a **Q-Q plot** (the residuals' quantiles against those of a bell curve). Compute the **VIF** of every input.
- **What each one protects:** only linearity matters for the predictions themselves. Independence and equal variance matter for the **standard errors**, **confidence intervals** (the range a weight probably lies in) and **p-values** (how likely a weight this far from zero would be by chance if the truth were zero): on our made-up data, errors that followed each other made the slope 3.4 times shakier than the formula said. Normality matters for **prediction intervals** of single rows and for exact inference with small samples, not for the weights with many rows.
- **On a real model** (Orbit's delivery line): an upside-down U by distance (fixed with √km, test RMSE 6.98 → 6.90), a funnel (spread 5.5 → 12.8 days), residuals that drift by month (fixed by a training window chosen on a validation month, 6.98 → 6.02), a long right tail (skewness 4.4), and VIFs of 1.0 to 1.4.

#### 2. What is multicollinearity, how do you detect it, and what do you do about it?

- **What:** inputs that are strongly explained by other inputs. The model can still predict well, because the combination of the related weights is well determined, but the single weights become unstable: large standard errors, signs that flip with the sample.
- **Detect:** the **variance inflation factor**, VIFⱼ = 1 ÷ (1 − R²ⱼ), from regressing input j on all the other inputs; equivalently the diagonal of the inverse of the correlation matrix. The variance of weight j is VIFⱼ times what it would be with an unrelated input, so its standard error √VIFⱼ times. Common thresholds: 5 or 10. Also the **condition number** of X for the table as a whole, and pairwise correlations (which miss a column explained by several others together).
- **Measured:** a near-copy with correlation 0.995 had a VIF of 106 (by hand, from the inverse correlations and from scikit-learn: the same); its weight spread 10.5 times more than with an unrelated input (√106 = 10.3), from −0.13 to 2.35 around a truth of 1, while the test RMSE did not change.
- **Fixes:** drop one input or combine them (their average, or the one direction along which they move together, which principal component analysis finds); **regularization** (ridge shares the weight between them and stabilizes it; lasso tends to keep one); more data; or, if only predictions matter and the inputs will stay related, keep them and do not interpret their weights.

#### 3. Your residuals fan out as the prediction grows. What does it mean, and what do you do?

- **Heteroscedasticity:** the size of the errors changes with the prediction. The weights stay unbiased, but ordinary least squares is no longer the most exact way to find them, the textbook standard errors can be wrong, and one "± k" for every prediction is too wide for small ones and too narrow for large ones (on our made-up data the ± 2·RMSE band held 100% of the quiet rows and 79% of the noisy ones; on the delivery line, 99.2% of near parcels and 93.5% of far ones).
- **Fixes:** **weighted least squares**, with weights 1 ÷ the estimated variance of each row (on made-up data it made the slope 1.6 times more exact); a **transformation of the target**, often the logarithm, when errors grow in proportion to the size; **heteroscedasticity-consistent ("robust") standard errors** if you only need honest inference; and to report uncertainty, predict **quantiles** directly (quantile regression) so that each row gets its own range.

#### 4. Do the errors of a linear regression need to be normally distributed?

- **Not for the weights or the predictions.** Least squares gives unbiased weights without it, and with many rows the weights are close to normally distributed anyway (the central limit theorem: they are weighted sums of many errors). On 1,000 rows with skewed errors, the slope's average and its standard error were as right as with bell-shaped errors.
- **Yes for:** exact confidence intervals and **t-tests** (the textbook test of whether a weight differs from zero) with **small samples**; and **prediction intervals** for single rows, because one row's error does not average out: with skewed errors a symmetric ± 2σ missed 5% above and 0% below.
- **Also:** least squares is the maximum-likelihood fit exactly when the errors are normal; with heavy tails, a few wild rows pull it, and a robust loss (absolute error, Huber) may fit better. And the assumption is about the **errors**, not about the target or the inputs.

#### 5. How do you check whether the errors of a model are independent, and why does it matter?

- **Check:** sort the residuals by time (or by space or group, where neighbours could share something) and compute the **lag-1 autocorrelation**, the correlation of each residual with the next, or the **Durbin–Watson** statistic, Σ (eₜ − eₜ₋₁)² ÷ Σ eₜ², which is about 2 × (1 − r): about 2 is fine, near 0 is positive correlation. Also aggregate: on the delivery line, single neighbouring orders had a correlation of only 0.07 (Durbin–Watson 1.86), but the daily average residuals 0.83 from one day to the next.
- **Why it matters:** the standard errors assume n independent pieces of information. With errors that follow each other they are far too small: in our simulation (errors keeping 90% of yesterday's), the real spread of the slope was 3.4 times the textbook one, so error bars lie and weights look significant when they are not. It also means the model misses a time-related input, and that a **random split leaks**: neighbours of each test row are in training.
- **Fixes:** add time-related features, split and validate by time, retrain regularly, use time-series models, or correct the standard errors for autocorrelation.

#### 6. Your delivery-time model predicts too few days in some months and too many in others. What do you do?

- **Read it as a missing input or a moving world:** the residuals by month (+3.4 days in February 2018, −4 to −5 in the test months) say the world changed and the line does not know when. Check whether a known event explains it (Black Friday, a carrier's bad weeks), and whether recent data looks different from the old.
- **Options:** add inputs that carry the time (season, a recent average delivery time per route or carrier); learn from a recent window, or weight recent orders more; retrain on a schedule and monitor the residuals by week.
- **Choose by time, never on the test:** we learned on orders before May 2018 and checked on May; the last month won (May RMSE 7.06 against 7.26 for all months), and only then the test: 6.02 days against 6.98, with the average error down from +4.56 to +2.85. The remaining +2.85 days says the world kept moving after May, which is why retraining on a schedule ('When to train again') is part of the answer.

<!-- nav:start -->
**Previous:** [070 · Linear regression by gradient descent](070-linear-regression-by-gradient-descent.md) · **Next:** [072 · Losses: how a model is punished](072-losses-how-a-model-is-punished.md) · [Phase 07: Lines and curves: linear models by hand](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, in 21 iterations)
<!-- nav:end -->
