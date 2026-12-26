# 072 · Losses: how a model is punished

`ML` · `Lab` · [Phase 07: Lines and curves: linear models by hand](README.md) · 30 minutes

**Goal:** see that the loss, the number a model makes as small as possible, decides what the model cares about. Train the same straight line with three losses (the mean squared error, the mean absolute error and the Huber loss) on made-up data with five wild values, and watch the line move: the squared error doubles the slope, the other two hardly notice. Then train Orbit's delivery line with each loss and find out that one predicts the average delivery time and another the middle one. Last, predict not the middle but the day that nine deliveries out of ten will beat, with the quantile loss, and check that promise on orders the model has never seen.

**You will learn:** what a loss is and why it is a choice; the squared error, the absolute error and the Huber loss as formulas, read out loud and worked by hand; the slope of each loss, the "push" each row gives the line, and why the push of the absolute error never shrinks, so that a walk downhill must shrink its own steps; why the squared error predicts the mean and the absolute error the median, shown on ten delivery fees (one wrong fee moves the mean from 15.66 to 32.42 reais and the median not at all); what Huber's δ trades, measured on 200 made-up datasets (the absolute error wobbles 22% more on clean data, Huber 2%); what each loss does to the delivery line (test RMSE 6.98 days with the squared error, 5.86 with the absolute error, and why that win is partly the calendar, not the loss); the quantile loss and quantile regression, the P90 line, its coverage (90.0% of the training orders, 98.1% of the newer test orders) and what the gap means; how to check all of it against scikit-learn's `QuantileRegressor` and `HuberRegressor` to the last printed digit, and the two defaults of `QuantileRegressor` that would have spoiled the check; and, in one short part, log loss, the loss for yes-or-no predictions.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Linear regression, weight, bias:** a prediction made of each input times a number (its weight), added up, plus a starting number (the bias): ŷ = b + w₁ x₁ + w₂ x₂. The hat on ŷ means "predicted" ('Linear regression in one formula').
- **Residual:** truth minus prediction for one row, e = y − ŷ: positive means the parcel took longer than predicted ('What a straight line assumes').
- **MSE and RMSE:** the mean squared error is the average of the squared residuals; the RMSE is its square root, in days ('Linear regression in one formula').
- **Gradient descent, learning rate, gradient:** walking downhill on a loss by steps of −η × gradient, where η (eta) is the learning rate and the gradient is the list of slopes, one per weight ('Gradient descent by hand'). On standardized columns (each column turned into (value − average) ÷ spread), a walk on the MSE of a line reaches the bottom in a few steps ('Linear regression by gradient descent').
- **Median, percentile:** the median is the middle value after sorting; the 90th percentile is the value that 90% of the values stay at or below ('Messy data in SQL').
- **Training set, test set, split by time:** the model learns from the orders bought before 1 June 2018 and is scored once on the newer ones ('Look before you model').
- **NumPy, scikit-learn, pytest:** NumPy is the Python library for fast math on arrays of numbers; scikit-learn is the well-known library of ready-made models; pytest is the tool that runs tests, small functions that check that code gives the right answers.

> **From Leo, head of customer support:** At checkout we tell customers a delivery date, and every day my agents take calls from people whose parcel is past that date. If the date is the typical delivery time, half the parcels will be later than it, and half the customers will call. I would rather show a date that nine parcels out of ten beat, and know that it really holds. And Priya says a few parcels that were lost for months spoil her line: can the model stop listening to them?

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Run the lab, read the losses in the code, fit your own quantile | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Six come from the phase so far ('Linear regression in one formula', 'Linear regression by gradient descent', 'What a straight line assumes'), whose line and walk this page reuses; two from 'Gradient descent by hand' and 'Batches, noise and bumpy ground', whose steps come back here; two from further back: percentiles in 'Messy data in SQL' and the cost of a mistake in 'From a business goal to an ML task'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 072` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: the **MSE** (mean squared error) is the average of the squared differences between prediction and truth; a **residual** is truth minus prediction; the **learning rate** η is the number the gradient is multiplied by to make one step.

**1.** *(review: 'Linear regression in one formula')* The baseline of the delivery line predicts the same number of days for every order. Which number is best under the MSE, and what is its MSE on the 77,453 training orders?

- A. The training average, 13.49 days; its MSE is the variance of the days, 100.25 days²
- B. The most common delivery time; its MSE is 0
- C. The test average, 8.62 days; its MSE is 48.70 days²
- D. Zero days; its MSE is the average of the days, 13.49

**Your answer:**

**2.** *(review: 'Linear regression by gradient descent')* The gradient of the MSE of a line is (2 ÷ n) × Xᵀ (X w − y), where X is the table of inputs with a column of ones in front and X w − y are the errors. What does Xᵀ times the errors compute?

- A. For every column of X, the sum over the rows of each row's error times that row's value in the column: one dot product per column
- B. The sum of the squared errors
- C. The predictions of the line
- D. The inverse of X, needed to solve the normal equation

**Your answer:**

**3.** *(review: 'Linear regression by gradient descent')* A walk downhill stopped and reported `stopped_because = "max_steps"`: it used all its allowed steps without reaching flat ground. What does that page say to try first?

- A. Raise the learning rate far above 1 ÷ the steepness of the steepest direction
- B. Lower the learning rate by ten times
- C. Standardize the inputs, then raise the learning rate towards its limit, and only then allow more steps
- D. Nothing: "max_steps" means it converged

**Your answer:**

**4.** *(review: 'What a straight line assumes')* The residuals of the delivery line had a skewness (a measure of lopsidedness, 0 for a bell curve) of 4.37: 3.83% of the orders were more than 2σ above the line, 0.10% more than 2σ below, the largest residual was +197.3 days and the smallest −25.9. What does it say?

- A. The line is wrong for every order
- B. The errors are bell-shaped
- C. The inputs, not the errors, are lopsided
- D. The errors have a long right tail: a parcel can be months later than predicted, but never more than a few weeks earlier

**Your answer:**

**5.** *(review: 'What a straight line assumes')* With the training line, the mean residual (truth minus prediction) of the three test months was −4.05, −4.57 and −5.04 days. What does the sign say?

- A. The parcels of those months arrived 4 to 5 days sooner than the line predicted: the world got faster after the training period
- B. Those parcels arrived 4 to 5 days later than predicted
- C. The line is right on average in the test months
- D. The test months had 4 to 5 times fewer orders

**Your answer:**

**6.** *(review: 'What a straight line assumes')* A weighted fit minimizes Σ wᵢ × (yᵢ − ŷᵢ)², the sum over the rows of each row's weight times its squared residual, with wᵢ = 1 ÷ σᵢ² (one over the variance of that row's noise). A row at x = 1 has noise of spread 0.5. What is its weight, and what did the weighted fit buy?

- A. 0.5; nothing, the slope was the same
- B. 1 ÷ 0.5² = 4; the quiet rows count more, and the slope came out 1.6 times more exact (spread 0.0135 instead of 0.0215 over 500 datasets)
- C. 2; the line ignored the noisy rows completely
- D. 0.25; the slope became biased

**Your answer:**

**7.** *(review: 'Gradient descent by hand')* On the bowl (x − 3)² from x = 0 with η = 0.1, the moves were +0.6, +0.48, +0.384, …: they shrank, although η stayed 0.1. Why?

- A. The loop lowers the learning rate after every step
- B. The walk was about to diverge
- C. The tolerance shrinks with every step
- D. Near the bottom the ground is flatter: the slope 2 × (x − 3) shrinks, and the move is η times the slope

**Your answer:**

**8.** *(review: 'Batches, noise and bumpy ground')* For SGD (one point per step), lowering η from 0.1 to 0.001 shrank the wobble near the bottom from 0.27 to 0.0008, but the first good line came after 1,746 examples instead of 36. What did that page call the usual fix?

- A. Use only the full batch
- B. Start with a larger learning rate and shrink it during training
- C. Stop shuffling the points
- D. Keep η = 0.1 and average the last two steps

**Your answer:**

**9.** *(review: 'Messy data in SQL')* `percentile_cont(0.9) WITHIN GROUP (ORDER BY x)` over the values 10, 20, 30 and 40 places the percentile at 0.9 × (4 − 1) = 2.7, counting the sorted values from place 0. What does it return?

- A. 30
- B. 34
- C. 37
- D. 40

**Your answer:**

**10.** *(review: 'From a business goal to an ML task')* The first of the seven steps of a design answer, Requirements, asks who uses the prediction, when, how many and how fast. What else does it ask?

- A. Which library to train the model with
- B. What a mistake costs (for example, a missed late order against a false warning)
- C. How many layers the model has
- D. Nothing else: the rest is the model's job

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a loss is, three losses for numbers and the push each one gives, what each predicts, what wild values do to them and what resisting costs, the same on Orbit's delivery line, the quantile loss and the P90 line, and a short word on the loss for yes-or-no answers. Every new word is explained the first time it appears. Every number comes from [`losses.py`](../../labs/072-losses-how-a-model-is-punished/losses.py) (practice steps 1 and 3), run on this server, and is collected in [`results.md`](../../labs/072-losses-how-a-model-is-punished/results.md).

### 1. A loss is a choice

Training a model means making one number as small as possible: the **loss**, the average over the rows of how bad each prediction is. The pages so far always used the squared error, and 'Linear regression in one formula' gave its reasons: errors of both signs cannot cancel, big errors count much more, and the bowl has one bottom with a formula. But nothing forces that choice. The loss is the model's idea of what a mistake costs, and the model will do whatever makes **that** cost small, nothing else.

An everyday picture: a teacher who takes off points in proportion to the square of how far off an answer is makes students terrified of one big blunder; a teacher who takes off one point per unit of error makes them care about being close most of the time; a teacher who takes off nine points for answering too low and one point for answering too high makes them aim high. Same students, three behaviours. The first is the squared error, the second the absolute error, the third the quantile loss of part 7.

On this page every residual is e = y − ŷ, truth minus prediction, as in 'What a straight line assumes': e = 3 means the parcel took 3 days longer than predicted, e = −3 that it came 3 days sooner.

### 2. Three losses for a number

**Squared error.** The loss of one row and its average:

> squared loss = e²        MSE = (e₁² + e₂² + … + eₙ²) ÷ n

Read them as "the squared loss of a row is its residual times itself; the MSE is the sum of the squared residuals divided by the number of rows".

**Absolute error.** Drop the sign instead of squaring:

> absolute loss = |e|        MAE = (|e₁| + |e₂| + … + |eₙ|) ÷ n

Read them as "the absolute loss is the size of the residual without its sign; the **mean absolute error** (MAE) is their average". |e| ("the absolute value of e") is e with the minus sign removed: |3| = |−3| = 3.

**Huber loss** (Peter Huber, 1964): a square for small residuals, a straight line for large ones. It has a setting δ (delta), the size where it switches:

> Huber loss = ½ e²  if |e| ≤ δ,  otherwise  δ × |e| − ½ δ²

Read it as "if the residual is at most delta in size, the Huber loss is half its square; otherwise it is delta times its size, minus half of delta squared". The −½ δ² makes the two pieces meet: at |e| = δ both give ½ δ², and both rise at the same rate δ there, so the curve has no step and no corner. (The ½ in front of e² is a convention that makes the slope simpler; it does not change which line is best.)

**Worked example**, three parcels, δ = 1:

| Residual e | Squared e² | Absolute \|e\| | Huber, δ = 1 |
|---|---|---|---|
| 0.5 (half a day late) | 0.25 | 0.5 | ½ × 0.25 = **0.125** |
| 3 | 9 | 3 | 1 × 3 − 0.5 = **2.5** |
| 30 (lost for a month) | 900 | 30 | 1 × 30 − 0.5 = **29.5** |

Under the squared error, the parcel lost for a month costs as much as 100 parcels 3 days late (900 against 9). Under the absolute error and Huber it costs 10 times as much as one 3-day parcel, no more. That is the whole difference, and part 5 shows what it does to a line.

### 3. The push: the slope of each loss

Gradient descent needs the slope of the loss. Take the slope of one row's loss with respect to its own prediction ŷ: how much the loss grows when the prediction moves up a tiny bit. Call it the row's **push**: a negative push means "raise the prediction", a positive one "lower it". Since e = y − ŷ, raising ŷ lowers e by the same amount, so the push is minus the slope with respect to e:

> squared: −2e        absolute: −sign(e)        Huber: −e clipped to the range −δ … δ

Read them as "the push of the squared loss is minus two times the residual; of the absolute loss, minus the sign of the residual (+1 for a positive residual, −1 for a negative one); of the Huber loss, minus the residual, but never more than delta in size". **Worked example**, a parcel with e = 3: the squared loss pushes −6, the absolute loss −1, Huber with δ = 1 also −1. With e = 30: −60, −1, −1. **The squared loss pushes ten times harder on a ten times bigger error; the other two push the same.** That is why one parcel lost for a month can drag a squared-error line and not the other two.

**From pushes to the gradient.** A row's loss depends on the weights only through its prediction ŷᵢ = xᵢ · w, and ŷᵢ grows by xᵢⱼ when the weight wⱼ grows by 1. By the chain rule of 'Slopes: the derivative' (the slope of a chain of steps is the product of the slopes of its links), the slope of the average loss along wⱼ is the average of push × x:

> ∂L/∂wⱼ = (1 ÷ n) × Σᵢ sᵢ × xᵢⱼ        in NumPy:  X.T @ s / n

Read it as "the slope of the average loss along weight j is one over n times the sum over the rows of each row's push s times its value in column j". For the squared loss, s = −2e = 2(ŷ − y), and this is exactly (2 ÷ n) Xᵀ (X w − y) of 'Linear regression by gradient descent'. **Worked example**, the three orders of that page (distances 1, 2, 3 thousand km, days 8, 12, 13) at the line w = (bias 6, weight 2): predictions 8, 10, 12, residuals 0, 2, 1. Absolute pushes: 0, −1, −1. Slope along the bias: (0 − 1 − 1) ÷ 3 = **−0.667**; along the distance weight: (0 × 1 − 1 × 2 − 1 × 3) ÷ 3 = **−1.667**. Both negative: raise both. (The squared loss gives (−2, −4.667) at the same point.) One function, `loss_gradient()` in the lab, serves every loss; only the push changes. The lab's tests check every push and every gradient against the slope measured by nudging.

**A corner at the bottom.** |e| has a sharp corner at e = 0: the slope jumps from −1 to +1. At exactly 0 any number between −1 and 1 is a valid slope (a **subgradient**); the lab takes 0. The trouble is not the one point, it is what the corner does to the walk. On a smooth bowl, 'Gradient descent by hand' showed the moves shrinking by themselves, because the slope shrinks near the bottom. The push of the absolute loss is ±1 however close the line is, so the gradient does not shrink, and a walk with a fixed learning rate hops across the bottom for ever, the same wobble as the noisy steps of 'Batches, noise and bumpy ground'. The fix is the one that page named: shrink the learning rate. The lab's `fit_line()` walks in **rounds** of at most 500 steps and halves η after every round that did not reach flat ground: from η = 2.0 down to 2 ÷ 2¹⁵ ≈ 0.00006 after 16 rounds, 8,000 steps in all. (A big start is safe here: each row's push is at most 1, so a step cannot grow without end.) A smooth loss reaches flat ground in the first round: on the delivery data the MSE walk stopped after **4** steps, Huber with δ = 5 after 63, the MAE ran all **8,000**. Shrinking η on a plan is the subject of 'Learning-rate schedules'.

### 4. What each loss predicts: the mean, the median, or between

Take the simplest model, one number c for every row, and ask which c is best. The ten delivery fees of 'Gradient descent by hand' (reais): seven buyers paid 13.08, two paid 20.02, one paid 24.98. The lab tries every c from the smallest fee to the largest in steps of 0.001 and keeps the best:

| Loss | Best c, ten fees | Add one fee typed as 200 instead of 20.0 |
|---|---|---|
| squared (MSE) | **15.658**, the mean | **32.416** |
| absolute (MAE) | **13.080**, the median | **13.080** |
| Huber, δ = 1 | 13.509 | 13.651 |
| Huber, δ = 5 | 15.178 | 15.733 |

**Why the mean.** At the best c the pushes add up to zero: Σ −2(fᵢ − c) = 0, so c is the sum of the fees divided by their number, the mean. Every fee pulls with a force equal to its distance, so the wrong fee of 200, about 184 reais away, pulls about 18 times harder than a fee 10 reais away, and the mean jumps to 32.42, more than any honest buyer paid.

**Why the median.** Each fee pushes with force 1 towards itself, whatever its distance. The pushes balance when as many fees lie above c as below: the median. The fee of 200 is one more fee above, exactly like a fee of 20.03 would be, so with eleven fees the median is still the sixth, 13.08.

**Huber, worked by hand.** With δ = 1, put c a little above 13.08, at 13.08 + t with t below 1. The seven fees of 13.08 are within δ: each pushes down with force t (the clipped residual), 7t in all. The three higher fees are more than δ away: each pushes up with force δ = 1, 3 in all. Balance: 7t = 3, t = 0.429, **c = 13.509**. With the fee of 200, four fees push up: 7t = 4, c = 13.651. The wild fee counts like any other far fee: once.

So **the loss chooses what you predict**: the squared error predicts the mean, the absolute error the median, Huber something between that leans to the median as δ shrinks. For a line, the same holds row by row: the MSE line predicts the mean delivery time **for orders like this one** (this distance, this weight), the MAE line the median.

### 5. Wild values: watch the line move, and what resisting costs

The lab makes 100 clean points y = 2 + 0.5 x + noise (spread 1, x from 0 to 10, seed 72), then adds 5 wild points at x = 8 to 10, each 30 above the true line: parcels that were lost for a month. Each line is fitted by gradient descent on the standardized column; "clean RMSE" is its RMSE on the 100 clean points (the true line scores 1.033 there, the noise itself), "off the truth" its RMSE against the true line:

| Loss | Bias | Slope | Clean RMSE | Off the truth |
|---|---|---|---|---|
| the truth | 2.000 | 0.500 | 1.033 | 0 |
| **MSE** | 0.371 | **1.081** | 2.476 | 2.153 |
| **MAE** | 2.171 | **0.480** | 1.032 | 0.091 |
| **Huber, δ = 1** | 2.154 | **0.482** | 1.032 | 0.082 |

Five points out of 105 more than **doubled** the MSE slope and lifted the right end of the line, so it is wrong for the clean points as well (clean RMSE 2.48 instead of 1.03). The MAE and Huber lines stayed within 0.02 of the true slope. The MSE walk agrees with the closed formula of 'Linear regression in one formula' to the printed digits (0.371 and 1.081).

**What δ trades.** Huber's lines for δ from small to large:

| δ | 0.1 | 0.5 | 1 | 1.345 | 2 | 5 | 10 | 20 | 40 |
|---|---|---|---|---|---|---|---|---|---|
| Slope | 0.475 | 0.481 | 0.482 | 0.487 | 0.505 | 0.579 | 0.696 | 0.930 | 1.081 |
| Clean RMSE | 1.031 | 1.031 | 1.032 | 1.034 | 1.041 | 1.112 | 1.333 | 1.987 | 2.476 |
| Rows on the square part | 10% | 46% | 73% | 76% | 88% | 95% | 95% | 95% | 100% |

A small δ makes nearly every row a "straight-line" row: Huber behaves like the MAE. As δ grows, the wild points slowly get their squared pull back, and from δ = 40, bigger than every residual, all rows are on the square part and Huber **is** the MSE line. δ says, in the units of the target, "from what size on is an error suspicious?".

**The price of resisting.** Why not always use the MAE? Because it ignores how far a point is, and on clean data that is information thrown away. The lab drew 200 datasets (seeds 1000 to 1199), fitted each loss with and without the 5 wild points, and measured how much the slope wobbles from one dataset to the next (its spread, the standard deviation of the 200 slopes):

| Loss | Clean data: average slope | Spread | Spread ÷ MSE's | With 5 wild: average slope | Spread |
|---|---|---|---|---|---|
| MSE | 0.4994 | 0.0336 | 1.00 | 1.1305 | 0.0767 |
| Huber, δ = 1.345 | 0.4996 | 0.0344 | **1.02** | 0.5396 | 0.0339 |
| Huber, δ = 1 | 0.4999 | 0.0351 | 1.04 | 0.5358 | 0.0344 |
| MAE | 0.5014 | 0.0411 | **1.22** | 0.5310 | 0.0397 |

On clean, bell-shaped noise every loss finds the true slope on average, but the MAE's slope wobbles **22%** more than the MSE's (theory says √(π ÷ 2) = 1.25 for bell-shaped noise). Huber with δ = 1.345 (in units of the noise's spread) pays only **2%**, and still resists the wild points almost as well as the MAE. That is why 1.345 × the noise's spread is the textbook δ; scikit-learn's documentation advises its `epsilon` of 1.35 "to achieve 95% statistical efficiency". One more honest detail: with the wild points, even the MAE averages 0.531, not 0.5. All five wild points sit on one side, and each still pushes with force 1: a robust loss limits the pull of a wild value, it does not delete it.

**Checked against scikit-learn.** `HuberRegressor` (scikit-learn 1.10, parameters checked with `help()`) learns a scale σ together with the weights, and treats a residual as "large" when it is above `epsilon` × σ; for a fixed σ its loss is our Huber loss with δ = epsilon × σ, times 2 ÷ σ, which does not move the best line. It also adds a price on the weights by default (`alpha=0.0001`). With `alpha=0` it found σ = 0.5769 on the seed-72 data, so δ = 1.35 × 0.5769 = 0.7788; our walk with that δ gave bias 2.152306 and slope 0.480781 against its 2.152305 and 0.480781 (largest difference **4.8e-7**). `SGDRegressor(loss="huber", epsilon=1, penalty=None)` uses our Huber loss as it is (its other losses are `"squared_error"`, `"epsilon_insensitive"` and `"squared_epsilon_insensitive"`, and its default `penalty="l2"` adds a price on the weights) and walks one row at a time: bias 2.154 and slope 0.482, ours 2.154 and 0.482.

### 6. Orbit's delivery line with each loss

The line of 'Linear regression in one formula', days = bias + w₁ × km + w₂ × kg, on the same 77,453 training orders and 18,525 test orders. The days have a long right tail ('What a straight line assumes': skewness 4.37): their mean is **13.49** days and their median **11.18**; on the test orders, 8.62 and 7.35. "Below" is the share of orders that took no longer than the line says:

| Line | Bias | Per km | Per kg | Train RMSE | Train MAE | Avg prediction | Below | Test RMSE | Test MAE |
|---|---|---|---|---|---|---|---|---|---|
| always the training mean | 13.489 | | | 10.012 | 6.739 | 13.49 | 62.1% | 7.576 | 6.446 |
| always the training median | 11.178 | | | 10.276 | 6.462 | 11.18 | 50.0% | 6.344 | 4.944 |
| **MSE** | 9.085 | 0.006664 | 0.1391 | **9.176** | 5.891 | 13.49 | 63.2% | 6.979 | 5.816 |
| Huber, δ = 20 | 8.849 | 0.006405 | 0.1259 | 9.188 | 5.796 | 13.06 | 60.9% | 6.689 | 5.506 |
| Huber, δ = 5 | 7.496 | 0.006578 | 0.1165 | 9.333 | 5.612 | 11.79 | 53.0% | 6.004 | 4.620 |
| Huber, δ = 1 | 6.912 | 0.006893 | 0.1228 | 9.409 | 5.597 | 11.42 | 50.2% | 5.869 | 4.381 |
| **MAE** | 6.874 | 0.006903 | 0.1228 | 9.416 | **5.597** | 11.38 | **50.0%** | **5.857** | **4.362** |

Read it in three steps.

1. **Each loss wins its own score on the data it learned from.** The MSE line has the lowest training RMSE (9.176), the MAE line the lowest training MAE (5.597). Neither is "better"; they answer different questions. The MSE line's weights equal the closed formula's (9.085, 0.006664, 0.1391): the walk found the same bottom.
2. **The mean against the median.** The MSE line's predictions average 13.49 days, the mean, and 63.2% of the parcels arrive before its date. The MAE line's average 11.38, and exactly **50.0%** arrive before: it predicts the median for each kind of parcel. Huber walks from one to the other as δ shrinks: with δ = 1 day, far below the typical error of 9 days, it is the MAE line in all but name. For Leo, a "typical" date from the MAE line means half the customers wait longer than they were told.
3. **The test score, honestly.** On the test orders the MAE line wins both scores, even the RMSE (5.857 against 6.979), and even the plain training **median** (6.344) beats the MSE line. That is not because the absolute error is a better loss for RMSE. The test months were much faster (mean 8.62 days against 13.49), so any line that predicts less wins. To separate the loss from the calendar, the lab learned on the orders before May 2018 and scored May, a month inside the training period: MSE line RMSE 7.257, Huber (δ = 5) 7.009, MAE 7.011, with May's mean at 11.42 and the MSE line averaging 13.30. May was faster than the months before it too, so the same shift shows. The honest summary: the long tail makes the mean higher than the typical parcel, the world kept getting faster, and both favour the lower lines here. Which loss to train with is decided by the question asked (a mean, for planning totals; a median, for a typical date), not by one test score.

### 7. The quantile loss: predict a P90

Leo wants neither the mean nor the median but the day that nine parcels out of ten beat: the 90th percentile, called **P90** (P50 is the median). Predicting a percentile instead of a mean is **quantile regression** (Roger Koenker and Gilbert Bassett, 1978). A **quantile** is a cut point of sorted values: the 0.9 quantile is the P90. Its loss is the **quantile loss**, also called the **pinball loss** (its graph is a tilted V, like the path of a ball in a pinball machine), with a setting τ (tau), the share of rows that should end up below the line:

> quantile loss = τ × e  if e ≥ 0,  otherwise  (1 − τ) × |e|

Read it as "if the parcel took longer than predicted, the loss is tau times the residual; if it came sooner, one minus tau times the size of the residual". **Worked example**, τ = 0.9: a parcel 3 days slower than predicted costs 0.9 × 3 = **2.7**; a parcel 3 days faster costs 0.1 × 3 = **0.3**. Predicting too early costs nine times more than predicting too late, so the model aims late. With τ = 0.5 both sides cost 0.5 × |e|: half the absolute loss, with the same best line, the median. **P50 is the MAE line** (the lab's P50 line has the same three numbers as its MAE line, 6.874, 0.006903 and 0.1228).

**Why the line lands on the 90th percentile.** The push of the quantile loss is −τ for a row above the line and 1 − τ for a row below: each row above pushes the line up with force 0.9, each row below pushes it down with force 0.1. The pushes balance when

> τ × (share of rows above) = (1 − τ) × (share of rows below)

Read it as "tau times the share above equals one minus tau times the share below". With τ = 0.9: 0.9 × 0.1 = 0.1 × 0.9. The balance is reached when 90% of the rows are below and 10% above, **nine below for every one above**. The ten fees show it: from 20.02 to 24.98, nine fees are below (push 9 × 0.1 = 0.9 down) and one above (push 1 × 0.9 = 0.9 up), so every c in that range is equally good, and the lab's grid reports the first, 20.02. Add the fee of 200: eleven fees, and only c = 24.98 balances them (the lab prints 24.980). The quantile loss has the same corner as the MAE, so the walk uses the same halving rounds.

**A range instead of one number.** Fit τ = 0.1 and τ = 0.9 and you get a band that should hold 80% of the parcels, a different width for each parcel. This is the fix for the funnel of 'What a straight line assumes', where one "plus or minus" was too wide for near parcels and too narrow for far ones.

### 8. Orbit's P90 line

On the training orders, with distance and weight:

| Line | Bias | Per km | Per kg | Training coverage | Test coverage | Avg test prediction |
|---|---|---|---|---|---|---|
| P50 | 6.874 | 0.006903 | 0.1228 | 50.0% | 79.7% | 11.07 days |
| **P90** | 15.677 | 0.010769 | 0.2969 | **90.0%** | **98.1%** | 22.45 days |

The **coverage** is the share of orders delivered within the predicted time. **Worked example**, a 1 kg parcel: at 100 km the P50 line says 6.874 + 0.006903 × 100 + 0.1228 = **7.69** days and the P90 line 15.677 + 1.077 + 0.297 = **17.05** days; at 2,000 km, P50 **20.80** and P90 **37.51**. The P90 lies 9.4 days above the median for the near parcel and 16.7 days above it for the far one: the P90 line's weight per km is 1.56 times the P50's, because far parcels spread more. One fixed margin cannot do that: the MSE line plus the 90% point of its residuals (+9.46 days for every parcel) covered 97% of the nearest tenth of the training orders and 87% of the farthest, the P90 line 96% and 93%. (Neither is flat in the middle, where the line's ∩ shape of 'What a straight line assumes' shows again: 87% to 90%.)

**The test, honestly.** On the data it learned from, the P90 line covers **90.0%**, as the loss promises. On the test orders it covers **98.1%**, in every tenth of the distance (97% to 99%). That is not a better model; it is a wrong one in the safe direction. The parcels of June to August 2018 were faster than any month the model learned from: their own 90% point, known only afterwards, is **14.92** days, while the line's predictions average 22.45. A P90 that covers 98% gives dates a week later than needed, and customers who see a late date may not buy. Learning on May 2018 alone, the window chosen inside the training period in 'What a straight line assumes', helps a little: test coverage 97.3%, predictions averaging 20.10 days (by month: 96.9%, 96.4%, 98.5%). The lesson: **a quantile is only as honest as the period it learned from.** Check its coverage on the newest data you have, by segment and by week, and refresh it as the world moves ('When to train again').

**Against the shop's promise.** The shop's promised days average 25.07 in the training period and kept their promise for **92.5%** of the orders; in the test period, 21.43 days and **96.4%**. So the shop already promises something like a P92 to P96 date, and pays for it with long promises. Our P90 line is not shorter: on the test orders it averages **22.45** days against the promise's **21.43**, and it is earlier than the promised day for only **39.9%** of the test orders. The distance and the weight know less about a route than the shop's own estimate does. With the promised days as a third input (known at checkout, 'Linear regression in one formula'), the P90 line covers 90.0% of the training orders and 97.4% of the test orders, with predictions averaging **20.54** days, and its mean quantile loss on the test falls from 1.545 to **1.379**. The quantile loss itself is the score for a quantile model: lower is better, and coverage alone can be gamed (a date of 200 days covers 100%).

**Checked against scikit-learn.** `QuantileRegressor` solves the same problem exactly, as a **linear program** (a problem made only of straight-line pieces, which the solver library HiGHS solves to the last digit). Two of its defaults in version 1.10 (checked with `help()`) would have spoiled the check: `alpha=1.0` adds an L1 price on the weights (the lasso price of 'Regularization: L1 and L2'), so the plain line needs `alpha=0`; and `solver="highs"` let HiGHS choose its method, which took about **175 s** for the P90 line on our 77,453 orders (median of three runs), while `solver="highs-ipm"` (its interior-point method, another way through the same problem) gave the same line in about **11 s**. With `alpha=0`, our walk and scikit-learn agree to every printed digit: P90 bias 15.6766, 0.010769 per km, 0.2969 per kg; P50 6.8741, 0.006903, 0.1228; and the mean quantile loss is the same to about 1e-14 of its value. Our walk took about 9 to 13 s per line. (All times are from a shared server and move with its load; [`results.md`](../../labs/072-losses-how-a-model-is-punished/results.md) lists every run.)

### 9. Log loss: the loss for yes or no

For a yes-or-no question ("will this order be late?") the model gives a probability p between 0 and 1, and the truth y is 1 (yes) or 0 (no). The standard loss is **log loss**, also called cross-entropy:

> log loss = −(y × ln p + (1 − y) × ln(1 − p))

Read it as "minus the natural logarithm of the probability the model gave to what really happened": ln is the natural logarithm, and for a late parcel (y = 1) only −ln p is left, for an on-time one only −ln(1 − p). **Worked example**, a parcel that was late: if the model said p = 0.9, the loss is −ln 0.9 = **0.105**; if it said p = 0.1, the loss is −ln 0.1 = **2.303**, 22 times more; and as p goes to 0 the loss grows without limit. It punishes a model for being **confidently wrong**, which the squared error of a probability, at most 1 per row, barely does. Why the logarithm, and how a straight line becomes a probability, is 'Logistic regression by hand'.

### 10. Choosing a loss

| The question you are asked | The loss | What it predicts |
|---|---|---|
| The average, for planning totals (how many delivery days per month in all) | squared error (MSE) | the mean for each kind of row |
| A typical value; a few wild rows should not steer the model | absolute error (MAE), or Huber with a δ near the typical error | the median, or close to it |
| Mostly the mean, but protected from rare wild rows | Huber, δ ≈ 1.35 × the spread of the normal noise | between the two |
| A date or a limit that holds nine times out of ten | quantile loss, τ = 0.9 | the P90 |
| A probability for yes or no | log loss | a probability ('Logistic regression by hand') |

The loss you train with and the score you report can differ, but they should agree on what matters: a P90 model is judged by its coverage and its quantile loss on new data, not by its RMSE.

### Key terms

| Term | Meaning |
|---|---|
| **Loss** | The number a model makes as small as possible: the average over the rows of how bad each prediction is; it decides what the model cares about |
| **Mean absolute error (MAE)** | The average size of the residuals without their sign, (\|e₁\| + … + \|eₙ\|) ÷ n; minimizing it predicts the median |
| **Huber loss** | ½ e² for residuals up to δ in size, δ\|e\| − ½ δ² beyond: a square near zero, a straight line far out |
| **δ (delta) of the Huber loss** | The residual size where the Huber loss switches from the square to the line; small δ acts like MAE, large δ like MSE; 1.345 × the noise's spread is the textbook choice |
| **Push (slope with respect to the prediction)** | How much one row's loss changes when its prediction moves up: −2e for the squared loss, −sign(e) for the absolute loss, −e clipped to ±δ for Huber |
| **Subgradient** | A valid slope at a corner, where the ordinary slope does not exist; for \|e\| at 0, any number from −1 to 1 |
| **Robust loss** | A loss whose push is limited, so that a few wild rows cannot drag the model (MAE, Huber); it limits their pull, it does not remove it |
| **Quantile** | A cut point of sorted values: the 0.9 quantile has 90% of the values at or below it |
| **P90, P50** | The 90th and the 50th percentile: the time 90% (50%) of the parcels beat; P50 is the median |
| **Quantile (pinball) loss** | τ × e when the truth is above the prediction, (1 − τ) × \|e\| when it is below; its best line has a share τ of the rows below it |
| **Quantile regression** | Fitting a model with the quantile loss, to predict a percentile for each row instead of the mean |
| **Coverage** | The share of rows whose truth is at or below the predicted quantile; for a P90, about 90% on the data it learned from |
| **Log loss (cross-entropy)** | −ln of the probability a model gave to what happened; the loss for yes-or-no predictions |
| **Linear program** | A problem made only of straight-line pieces; quantile regression can be solved exactly as one (scikit-learn's `QuantileRegressor`) |

### Common mistakes

- Treating the squared error as "the" loss. It is a choice that predicts the mean and lets wild rows steer: five wild points out of 105 doubled the slope.
- Calling a lower test RMSE proof that a loss is better. The MAE line's test RMSE of 5.86 against 6.98 came largely from the test months being faster; on the training orders the MSE line had the lower RMSE.
- Promising a typical date and expecting few complaints. The MAE line's date is missed by 50.0% of the parcels, the MSE line's by 36.8%; a date that should hold nine times out of ten needs the quantile loss.
- Adding one fixed margin to a mean prediction to get a P90. The margin of 9.46 days covered 97% of near parcels and 87% of far ones; the P90 line gives each parcel its own width.
- Trusting the coverage on the training data. It was 90.0% by construction; on the newer orders, 98.1%. Check it on the newest data, per segment and per week.
- Judging a quantile model by coverage alone. A date of 200 days covers everything; compare models with the quantile loss on new data.
- Walking an MAE or quantile loss with a fixed learning rate and waiting for the gradient to vanish. It never does: shrink the learning rate, or use a solver made for the problem.
- Comparing with scikit-learn's defaults. `QuantileRegressor` adds an L1 price (`alpha=1.0`), `HuberRegressor` and `SGDRegressor` an L2 price (`alpha=0.0001`); set them to zero for the plain model. And the default `solver="highs"` took about 175 s where `"highs-ipm"` took about 11 s.
- Choosing Huber's δ without looking at the units. δ is in days: δ = 1 day on errors of 9 days is the MAE in all but name.

### Read more

- scikit-learn user guide, [*Linear Models*](https://scikit-learn.org/stable/modules/linear_model.html), sections [*Huber Regression*](https://scikit-learn.org/stable/modules/linear_model.html#huber-regression) (the loss with its scale σ, and "epsilon to 1.35 to achieve 95% statistical efficiency") and [*Quantile Regression*](https://scikit-learn.org/stable/modules/linear_model.html#quantile-regression) (the pinball loss and the L1 price).
- scikit-learn documentation, [*QuantileRegressor*](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.QuantileRegressor.html) (defaults `alpha=1.0`, `solver="highs"`) and the example [*Quantile regression*](https://scikit-learn.org/stable/auto_examples/linear_model/plot_quantile_regression.html).
- Peter J. Huber, *Robust Estimation of a Location Parameter* (The Annals of Mathematical Statistics, 1964): the Huber loss, for one number, as in part 4.
- Roger Koenker and Gilbert Bassett, *Regression Quantiles* (Econometrica, 1978): quantile regression, and the linear program behind it.
- Wikipedia, [*Huber loss*](https://en.wikipedia.org/wiki/Huber_loss) and [*Quantile regression*](https://en.wikipedia.org/wiki/Quantile_regression).
- The paper of this phase, Robert Tibshirani, *Regression Shrinkage and Selection via the Lasso* (Journal of the Royal Statistical Society, Series B, 1996). The lasso is the price `QuantileRegressor` adds by default, met in 'Regularization: L1 and L2'.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. Steps 3 and 4 read the shop's database (the PostgreSQL container `orbit-postgres` must be running); nothing is written to it.

This is a **Lab**: you run an experiment and read what it shows. The script is [`labs/072-losses-how-a-model-is-punished/losses.py`](../../labs/072-losses-how-a-model-is-punished/losses.py); its top lists its four parts and explains every word. It finds every line by gradient descent with the `Standardizer` of [`src/scratch/linear/linear_regression_gd.py`](../../src/scratch/linear/linear_regression_gd.py) and the loop `gradient_descent()` of [`src/scratch/numbers/gradient_descent.py`](../../src/scratch/numbers/gradient_descent.py) (`src/scratch/` is the project's library of ideas built by hand); only the loss and its push are new.

### 1. Wild values on made-up data (2 min)

A **loss** is the number the model makes small; a **residual** is truth minus prediction; **Huber's δ** is the residual size where its loss turns from a square into a straight line. Run parts 0 and 1, which need no database and print the same numbers on every run (fixed seeds; about 30 seconds, most of it the 200 datasets of part 1c):

```bash
uv run python labs/072-losses-how-a-model-is-punished/losses.py made-up
```

What it printed on our server:

```
0. One number for ten delivery fees ('Gradient descent by hand')
   loss              best c, ten fees   with a fee of 200 added
   MSE                         15.658                    32.416
   MAE                         13.080                    13.080
   Huber δ=1                   13.509                    13.651
   Huber δ=5                   15.178                    15.733
   quantile τ=0.9              20.020                    24.980
   mean 15.658 -> 32.416; median 13.080 -> 13.080

1. Made-up data: y = 2 + 0.5 x + noise (spread 1), 100 clean points,
   plus 5 wild points at x = 8 to 10, 30 above the truth (seed 72)
   1a. One line per loss (error on clean points = RMSE against their y; the truth scores
       1.033 there, the noise)
       loss                  bias   slope  clean RMSE  off the truth  steps
       truth                2.000   0.500       1.033          0.000
       MSE                  0.371   1.081       2.476          2.153      1
       MAE                  2.171   0.480       1.032          0.091   8000
       Huber δ=1            2.154   0.482       1.032          0.082     42
       closed formula, all points: bias 0.371, slope 1.081 (the MSE line)
       closed formula, clean points only: bias 2.176, slope 0.462
   1b. Huber's δ, from small to large
            δ   slope  clean RMSE  rows on the square part
          0.1   0.475       1.031                     10%
          0.5   0.481       1.031                     46%
            1   0.482       1.032                     73%
        1.345   0.487       1.034                     76%
            2   0.505       1.041                     88%
            5   0.579       1.112                     95%
           10   0.696       1.333                     95%
           20   0.930       1.987                     95%
           40   1.081       2.476                    100%
   1c. 200 datasets (seeds 1000-1199): average and spread of the slope (truth 0.5)
       loss               clean data: avg  spread  with 5 wild: avg  spread
       MSE                         0.4994  0.0336            1.1305  0.0767   spread on clean data ÷ MSE's: 1.00
       Huber δ=1.345               0.4996  0.0344            0.5396  0.0339   spread on clean data ÷ MSE's: 1.02
       Huber δ=1                   0.4999  0.0351            0.5358  0.0344   spread on clean data ÷ MSE's: 1.04
       MAE                         0.5014  0.0411            0.5310  0.0397   spread on clean data ÷ MSE's: 1.22
   1d. scikit-learn: HuberRegressor(epsilon=1.35, alpha=0) found scale 0.5769, so δ = 0.7788
       HuberRegressor: bias 2.152305, slope 0.480781
       ours, δ = 0.7788:  bias 2.152306, slope 0.480781  (largest difference 4.8e-07)
       SGDRegressor(loss='huber', epsilon=1, penalty=None): bias 2.154, slope 0.482; ours, δ = 1: bias 2.154, slope 0.482
```

What to look at:

- **Part 0:** the MSE's number jumps with one wrong fee, the MAE's does not move, and Huber moves a little (part 4 of the theory works 13.509 out by hand: 7t = 3).
- **1a:** the MSE line's slope is 1.081, more than twice the truth; the MSE walk took 1 step (one standardized column: a round bowl, as in 'Linear regression by gradient descent'), the MAE walk all 8,000 (16 rounds of 500 steps with a halving learning rate).
- **1b:** read the slope row from left to right: from MAE-like to MSE-like. The clean RMSE starts to grow once δ passes about 2.
- **1c:** the last column is the price of resisting on clean data: 1.02 for Huber with δ = 1.345, 1.22 for the MAE.

### 2. Read the losses in the code (2 min)

Open the script. The four losses and their pushes are short functions near the top; here are the pushes (`e` is an array of residuals, one per row):

```python
def squared_slope(e):
    return -2.0 * e  # the push grows with the error


def absolute_slope(e):
    return -np.sign(e)  # -1, 0 or +1: the same push for every size


def huber_slope(e, delta):
    return -np.clip(e, -delta, delta)  # like the square, capped at δ


def pinball_slope(e, tau):
    return np.where(e > 0, -tau, np.where(e < 0, 1.0 - tau, 0.0))  # up τ, down 1 − τ
```

`np.sign` gives −1, 0 or +1; `np.clip(e, -delta, delta)` keeps every value inside −δ … δ; `np.where(condition, a, b)` takes a where the condition is true and b elsewhere. Then find `loss_gradient()`, one line, `z.T @ loss.slope(y - z @ w) / len(y)`: the formula of theory part 3, the same for every loss. And in `fit_line()`, find the loop over the rounds and the line `rate /= 2`: the halving learning rate.

### 3. Run it on the shop (4 min)

```bash
uv run python labs/072-losses-how-a-model-is-punished/losses.py shop
```

It takes about 70 seconds; most of it is the eight walks of 8,000 steps over 77,453 orders and the two runs of scikit-learn's `QuantileRegressor`. What it printed on our server:

```
2. The delivery line, days = bias + w1 x km + w2 x kg, with each loss
   77,453 training orders: days mean 13.49, median 11.18; 18,525 test orders: mean 8.62, median 7.35
   line              bias    per km  per kg steps | train RMSE    MAE avg pred  below | test RMSE    MAE  below
   train mean      13.489                         |     10.012  6.739    13.49  62.1% |     7.576  6.446  86.7%
   train median    11.178                         |     10.276  6.462    11.18  50.0% |     6.344  4.944  77.8%
   MSE              9.085  0.006664  0.1391     4 |      9.176  5.891    13.49  63.2% |     6.979  5.816  88.4%
   Huber δ=20       8.849  0.006405  0.1259    26 |      9.188  5.796    13.06  60.9% |     6.689  5.506  87.2%
   Huber δ=5        7.496  0.006578  0.1165    63 |      9.333  5.612    11.79  53.0% |     6.004  4.620  82.2%
   Huber δ=1        6.912  0.006893  0.1228   285 |      9.409  5.597    11.42  50.2% |     5.869  4.381  80.0%
   MAE              6.874  0.006903  0.1228  8000 |      9.416  5.597    11.38  50.0% |     5.857  4.362  79.7%
   closed formula (the MSE reference): bias 9.085, per km 0.006664, per kg 0.1391
   check inside the training period: learn on 70,737 orders before May 2018, score on 6,716 of May
     MSE            May RMSE 7.257, May MAE 5.655, avg prediction 13.30 (May truth: mean 11.42, median 9.14)
     Huber δ=5      May RMSE 7.009, May MAE 5.077, avg prediction 11.56 (May truth: mean 11.42, median 9.14)
     MAE            May RMSE 7.011, May MAE 4.963, avg prediction 11.15 (May truth: mean 11.42, median 9.14)

3. Quantile regression: P50 and P90 lines (days from km and kg)
   line                bias    per km  per kg  train cover  test cover  avg test pred  steps
   P50                6.874  0.006903  0.1228       50.0%       79.7%          11.07   8000
   P90               15.677  0.010769  0.2969       90.0%       98.1%          22.45   8000
   (our walks took 12.8 s and 8.9 s)
   P90 of the training days as one number (no inputs): 24.54 days; it covers 98.1% of the test orders
   (the test orders' own 90% point, known only afterwards: 14.92 days)
   training: promised days average 25.07, promise kept 92.5%; P90 line average 22.97 days, covers 90.0%
       test: promised days average 21.43, promise kept 96.4%; P90 line average 22.45 days, covers 98.1%
   test orders whose P90 is earlier than the promised day: 39.9%
   P90 with promised_days as a third input: bias 5.643, per km 0.007662, per kg 0.1657, per promised day 0.4745
     train cover 90.0%, test cover 97.4%, average test prediction 20.54 days, mean pinball loss on the test 1.379 (two inputs: 1.545)
   coverage by tenth of the distance (training orders):
     P90 line            96%   94%   90%   87%   87%   87%   87%   89%   90%   93%
     MSE line + 9.46     97%   96%   92%   89%   89%   88%   87%   89%   87%   87%
   the same on the test orders:
     P90 line            99%   97%   98%   98%   98%   98%   98%   98%   98%   99%
     MSE line + 9.46     99%   98%   99%   98%   98%   98%   98%   98%   98%   97%
   P90 learned on May 2018 only (6,716 orders): bias 14.358, per km 0.009092, per kg 0.2624
     test coverage 97.3%, average test prediction 20.10 days; by tenth of km: 98% 97% 98% 97% 97% 97% 98% 97% 97% 97%
     2018-06: all-months P90 covers 97.9%, May-only P90 96.9%
     2018-07: all-months P90 covers 97.3%, May-only P90 96.4%
     2018-08: all-months P90 covers 99.1%, May-only P90 98.5%
   check with scikit-learn's QuantileRegressor(alpha=0, solver='highs-ipm') on the same training orders
     τ=0.5: scikit-learn bias 6.8741, per km 0.006903, per kg 0.1228 (15.0 s)
            ours         bias 6.8741, per km 0.006903, per kg 0.1228
            mean pinball loss: ours 2.79868637, scikit-learn 2.79868637 (difference 5.6e-15 of it)
     τ=0.9: scikit-learn bias 15.6766, per km 0.010769, per kg 0.2969 (8.4 s)
            ours         bias 15.6766, per km 0.010769, per kg 0.2969
            mean pinball loss: ours 1.95100272, scikit-learn 1.95100272 (difference 9.4e-15 of it)
```

What to look at:

- **Part 2, the "below" column on the training side:** 63.2% for the MSE line, 50.0% for the MAE line: the mean against the median. Then the test side, where everything lower wins, and the May check, where the same shift shows inside the training period.
- **Part 3, the two coverage columns** (the **coverage** is the share of orders delivered within the predicted time): 90.0% on the training orders, 98.1% on the test. Then the line "the test orders' own 90% point": 14.92 days against predictions averaging 22.45.
- **The coverage by tenth:** the P90 line holds 93% of the farthest tenth, the fixed margin 87%.
- **The check:** the same three numbers as scikit-learn, and the same loss to about 1e-14 of its value. The seconds in brackets vary with the load of the shared server: the lab's [results file](../../labs/072-losses-how-a-model-is-punished/results.md) gives medians of three runs, and the time of the default solver (`losses.py solvers`, about 3 minutes).

### 4. Your own quantile (1 min)

Fit other quantiles of the delivery time yourself; this uses the lab's functions:

```bash
uv run python -c "
import sys; sys.path.insert(0, 'labs/072-losses-how-a-model-is-punished')
import losses as L
from orbit.models.delivery.duration import load_delivery_times, split_delivery_times, to_arrays
train, test = split_delivery_times(load_delivery_times())   # the same orders and cut
x, y = to_arrays(train); xt, yt = to_arrays(test)            # km and kg, and the days
for tau in (0.1, 0.75, 0.95):                                # the quantiles to fit
    line = L.fit_line(x, y, L.quantile(tau))                 # the walk with the quantile loss
    print(f'tau {tau}: days = {line.bias:.3f} + {line.weights[0]:.6f} km + {line.weights[1]:.4f} kg; '
          f'train cover {L.coverage(y, line.predict(x)):.1%}, test cover {L.coverage(yt, line.predict(xt)):.1%}')
"
```

On our server (about 30 seconds):

```
tau 0.1: days = 3.056 + 0.004457 km + 0.0440 kg; train cover 10.0%, test cover 24.7%
tau 0.75: days = 10.489 + 0.008613 km + 0.2037 kg; train cover 75.0%, test cover 93.5%
tau 0.95: days = 20.843 + 0.011904 km + 0.3651 kg; train cover 95.0%, test cover 99.2%
```

Every line covers its τ on the training orders. Read the weight per km as τ grows: 0.0045 (P10), 0.0069 (P50), 0.0086 (P75), 0.0108 (P90), 0.0119 (P95). The lines fan out with the distance: the funnel of 'What a straight line assumes', now written in the weights. And every line covers more of the test orders than its τ: the faster test months again.

### 5. The tests (1 min)

```bash
uv run pytest tests/test_lab_072_losses.py
```

[`tests/test_lab_072_losses.py`](../../tests/test_lab_072_losses.py) checks the lab's tools without the database: the worked numbers of this page (2.5, 2.7, 0.3, …); that the Huber pieces meet at |e| = δ; every push against the slope measured by nudging ('Slopes: the derivative'); `loss_gradient()` against the gradient measured by nudging, for four losses; that the best single number is the mean for the MSE and the median for the MAE, even with the fee of 200; that the MSE walk lands on the closed formula; that the Huber walk matches `HuberRegressor`; and that the quantile walk matches `QuantileRegressor(alpha=0)` on 2,000 made-up rows with a long tail (the same quantile loss to 1e-5 of its value, the weights to 0.002) and covers its τ. On ours: `16 passed` in about 4 seconds.

### What you built

- A lab that trains one straight line with four losses, on made-up data with wild values and on Orbit's delivery data, and fits the P50 and P90 lines with the quantile loss: [`labs/072-losses-how-a-model-is-punished/losses.py`](../../labs/072-losses-how-a-model-is-punished/losses.py), with every number and its command in [`results.md`](../../labs/072-losses-how-a-model-is-punished/results.md)
- `fit_line()`: gradient descent with any loss on standardized columns, with rounds of a halving learning rate for losses with a corner, checked against the closed formula, `HuberRegressor` and `QuantileRegressor`, in [`tests/test_lab_072_losses.py`](../../tests/test_lab_072_losses.py)
- An answer for Leo and Priya: the date to show is a P90, from the quantile loss, and on the period it learned from it holds for 90.0% of the parcels; on the newer orders it held for 98.1%, a week too cautious, because the parcels got faster, so it must be checked and refreshed on recent orders before it goes on the checkout page (the shop's own promise is a third input worth adding: predictions 2 days shorter on average, a lower quantile loss). For Priya: the absolute error or Huber stops a few lost parcels from steering the line (5 wild points out of 105 doubled the squared-error slope and moved the MAE and Huber slopes by 0.02 at most), at the price of predicting the median, not the mean.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **residual** is e = truth − prediction; the **MSE** and **MAE** are the averages of e² and of |e| (e without its sign); the **Huber loss** is ½ e² for residuals up to δ in size and a straight line beyond; the **quantile loss** is τ × e when the parcel took longer than predicted and (1 − τ) × |e| when it came sooner; the **coverage** of a P90 is the share of parcels delivered within it.

**1.** With the quantile loss for τ = 0.9, what do a parcel 3 days slower and a parcel 3 days faster than predicted cost?

- A. 0.3 and 2.7
- B. 2.7 and 0.3
- C. 2.7 and 2.7
- D. 9 and 9

**Your answer:**

**2.** One wrong fee of 200 reais was added to the ten delivery fees. The best single number under the MSE moved from 15.658 to 32.416; under the MAE it stayed at 13.080. Why?

- A. Under the MSE each fee pulls in proportion to its distance, so the wild fee pulls hardest and drags the mean; under the MAE each fee pushes with the same force, so the wild fee is one more fee above, and the median does not move
- B. The MAE ignores every value above 100
- C. The MAE walk did not converge
- D. The MSE is in reais², so its number comes out larger

**Your answer:**

**3.** On the made-up data with five wild points, the Huber slope was 0.475 with δ = 0.1, 0.482 with δ = 1, 0.579 with δ = 5, 0.930 with δ = 20 and 1.081 with δ = 40, the MSE line's slope (the truth is 0.5). What does δ do?

- A. A larger δ always gives a better line
- B. δ is the learning rate of the walk
- C. Residuals up to δ in size are punished as squares, bigger ones as a straight line: a small δ acts like the MAE and resists the wild points; a δ bigger than every residual turns Huber into the MSE
- D. δ is the share of rows the model throws away

**Your answer:**

**4.** Over 200 made-up datasets with clean bell-shaped noise and no wild points, the slope spread by 0.0336 with the MSE, 0.0344 with Huber (δ = 1.345) and 0.0411 with the MAE. What does that show?

- A. The MAE is biased on clean data
- B. Resisting wild values has a price: on clean data the MAE wobbles 22% more, because it ignores how far each point is; Huber with δ ≈ 1.35 × the noise's spread pays only 2%
- C. The MSE is always the best loss
- D. The differences are luck: the three losses are equally exact

**Your answer:**

**5.** On the 77,453 training orders, the MSE line's predictions average 13.49 days and 63.2% of the parcels arrive within them; the MAE line's average 11.38 days and exactly 50.0% arrive within them. Why?

- A. The MAE walk stopped too early
- B. The MSE line has a bug in its bias
- C. The MSE line predicts the mean, which the parcels lost for months pull up; the MAE line predicts the median, with half the parcels on each side
- D. The two lines use different inputs

**Your answer:**

**6.** The MAE line had a lower test RMSE (5.857 days) than the MSE line (6.979), though the MSE line is the one that makes squared errors smallest. What is the honest reading?

- A. The test months were faster (mean 8.62 days against 13.49 in training), so a line that predicts less wins; on the training orders the MSE line has the lower RMSE (9.176 against 9.416). Much of the win is the calendar, not the loss
- B. The MAE is always better than the MSE, even for the RMSE
- C. The MSE line is broken
- D. RMSE cannot compare two lines trained with different losses

**Your answer:**

**7.** The MSE walk on the delivery data stopped by itself after 4 steps; the MAE and quantile walks ran all 16 rounds of 500 steps, with the learning rate halved after every round. Why?

- A. The MAE needs more data than the MSE
- B. The MAE walk diverged and had to be restarted
- C. The MAE has no lowest point
- D. The push of |e| is ±1 whatever the size of the error, so the gradient does not shrink near the bottom: with a fixed learning rate the walk hops across it; halving the learning rate makes the hops shrink until they no longer matter

**Your answer:**

**8.** The P90 line covered 90.0% of the training orders but 98.1% of the test orders. What is the right reading?

- A. The line is broken: a P90 must cover 90% everywhere
- B. 18,525 test orders are too few to judge
- C. 98.1% is better than 90%, so the line beats its promise
- D. The line is right for the period it learned from; the parcels of June to August 2018 were faster than any training month (their own P90: 14.92 days, against predictions averaging 22.45), so its dates are too cautious; a quantile must be checked on the newest data and refreshed

**Your answer:**

**9.** Why does the quantile loss with τ = 0.9 put the line where 90% of the rows are below it?

- A. It squares the errors of the rows above the line
- B. It ignores the rows below the line
- C. Each row above pushes the line up with force 0.9, each row below pushes it down with force 0.1; the pushes balance when there are nine rows below for every row above
- D. The walk starts at the 90th percentile and never moves

**Your answer:**

**10.** To check the P90 line with scikit-learn's `QuantileRegressor` (version 1.10), what had to be set, and why?

- A. Nothing: its defaults give the plain quantile line
- B. `alpha=0`, because by default it adds an L1 price on the weights (`alpha=1.0`); and `solver="highs-ipm"`, because the default `solver="highs"` took about 175 s per line here against about 11 s, for the same line
- C. `quantile=90`, because it takes percentages
- D. A learning rate of 2.0, as in our walk

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Loss:** the number a model makes as small as possible, the average over the rows of how bad each prediction is.
- **Residual:** truth minus prediction for one row.
- **MSE, MAE:** the mean of the squared residuals, and the mean of their sizes without the sign.
- **Quantile, P90:** a cut point of sorted values; the P90 is the value 90% of them stay at or below.

### Machine learning engineering

**1. Compare MSE, MAE and Huber loss. When would you use each?**

*What each one punishes, what each one predicts, wild values, the price on clean data, and the trouble MAE gives gradient descent.*

**2. How would you predict the 90th percentile of delivery time?**

*The loss, why it lands on the 90th percentile, how you fit it, and how you check it on new data.*

**3. Your target has a long right tail: a few parcels take months. What do you do?**

*First ask what the number is for. Then the loss, a transformation of the target, and what not to do with the tail.*

**4. Why does a model trained with MSE predict the mean, and one trained with MAE the median?**

*The balance of the pushes at the best value. One example.*

**5. What is log loss, and why is it used for yes-or-no predictions?**

*The formula, one number, and what it punishes that the squared error does not.*

**6. Your P90 model covers 98% of new orders instead of 90%. What happened, and what do you do?**

*Training against new data, what changed, how to check by segment and by week, and the fixes.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers two:

| Question | In our words | Where the answer is |
|---|---|---|
| ML 140 | Compare the MSE, the MAE and the Huber loss; and what is log loss? | Theory parts 2 to 6 (the three losses, their pushes, the mean against the median, wild values and the price of resisting, the delivery line), part 9 (log loss), part 10 (choosing), and the model answers of interview questions 1, 4 and 5 |
| ML 141 | How would you predict the 90th percentile (P90) of delivery time? | Theory parts 7 and 8 (the quantile loss, why it lands on the 90th percentile, Orbit's P90 line, its coverage on training and test orders, the check with scikit-learn), practice steps 3 and 4, and the model answers of interview questions 2 and 6 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 072 | [Losses: how a model is punished](phase-07-linear-models/072-losses-how-a-model-is-punished.md) | Lab | 7/10 | 9/10 | 2027-03-05 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column):

```
| N | 072 · Losses: how a model is punished | Delivery days from km and kg, lines trained on the 77,453 orders before June 2018 with four losses, tested on the 18,525 after | P90 line (quantile loss): covers 90.0% of the training orders, 98.1% of the test orders (the test months were faster); MAE line: test RMSE 5.86 days; our quantile walk equals scikit-learn's QuantileRegressor(alpha=0) to every printed digit | MSE line: test RMSE 6.98 days, 63.2% of training parcels within its prediction | `uv run python labs/072-losses-how-a-model-is-punished/losses.py shop` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 072: losses, how a model is punished"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'Linear regression in one formula', theory part 2: the average is the best single number under the MSE, and its MSE is the average squared distance from the mean, the variance: 100.25 days² (an RMSE of 10.01 days). This page asks the same question for other losses: under the absolute error the best single number is the median, 11.18 days.
*Why not the others:* B: no single number has an MSE of 0 on days that differ from order to order. C: the test average may not be used to build a training baseline, and 48.70 is the line's test MSE. D: zero days is the worst sensible guess; its MSE is the average of the squared days, not of the days.

**2. A.** Taught in 'Linear regression by gradient descent', theory part 2: Xᵀ has the columns of X as its rows, so Xᵀ times the errors is one dot product per column: for each column, the sum of every row's error times that row's value in the column. This page keeps that line and changes only what is multiplied: each row's push instead of its error, `X.T @ s / n`.
*Why not the others:* B: the sum of squared errors is (X w − y) · (X w − y), one number, not one per column. C: the predictions are X w. D: no inverse appears in the gradient; even the normal equation is solved, not inverted.

**3. C.** Taught in 'Linear regression by gradient descent', theory part 7: "max_steps" means the walk is crawling; first standardize (it turned millions of steps into 4), then raise the learning rate towards its limit, and only then allow more steps. This page meets a different reason for a long walk: a loss with a corner, whose gradient never becomes small.
*Why not the others:* A: above the limit the walk diverges. B: a smaller rate makes a crawling walk even slower; dividing by ten is the advice for "diverged". D: "max_steps" is the opposite of converged: the ground was not flat when the steps ran out.

**4. D.** Taught in 'What a straight line assumes', theory part 8: the residuals lean to one side; 3.83% of the parcels were more than 2σ later than predicted and only 0.10% more than 2σ earlier, and the largest residual was +197.3 days. This page shows what such a tail does to the squared error, which lets those parcels pull the line up, and to the mean, which is 13.49 days while the median is 11.18.
*Why not the others:* A: a lopsided shape says nothing about every order being wrong. B: a bell curve has a skewness of 0 and 2.28% beyond each side. C: the skewness was computed on the residuals, the errors themselves.

**5. A.** Taught in 'What a straight line assumes', theory part 8: a residual is truth minus prediction, so a negative mean means the parcels took less time than predicted, 4 to 5 days less in the test months. On this page the same shift makes the P90 line cover 98.1% of the test orders instead of 90%.
*Why not the others:* B: later than predicted would be a positive residual. C: right on average would be a mean residual near 0. D: the test months held 6,068 to 6,323 orders each, as many as the busy training months.

**6. B.** Taught in 'What a straight line assumes', theory part 4: the weight of a row is 1 ÷ 0.5² = 1 ÷ 0.25 = 4 (a row at x = 9, with noise 2.9, gets 0.12), and over 500 datasets the weighted slope had a spread of 0.0135 against 0.0215. A loss can change how much each row counts; this page's robust losses do it by the size of each residual instead of by a weight known in advance.
*Why not the others:* A: 0.5 is the spread, not one over its square, and the slope did become more exact. C: 2 is one over the spread, not over the variance, and no row is ignored. D: 0.25 is the variance itself; the slope stayed unbiased (0.4987).

**7. D.** Taught in 'Gradient descent by hand', theory part 2: the move is −η × slope, and the slope of (x − 3)² is 2 × (x − 3), which shrinks as x nears 3; so the moves shrink with it. This page meets losses whose slope does not shrink near the bottom (the absolute error and the quantile loss), and so must shrink the learning rate instead.
*Why not the others:* A: η stayed 0.1 for the whole walk. B: a diverging walk's moves grow, not shrink. C: the tolerance is a fixed stopping threshold, 1e-6.

**8. B.** Taught in 'Batches, noise and bumpy ground', theory part 4: a smaller rate gives a smaller wobble and a slower start, and the usual fix takes both: start with a larger rate and shrink it during training ('Learning-rate schedules'). This page's walk on the absolute error does exactly that: rounds of 500 steps, η halved after each.
*Why not the others:* A: the full batch has no sampling noise but is slow per example; it is not the page's fix for the wobble. C: never shuffling gave a badly biased line on that page. D: averaging two steps does not remove the wobble of a fixed rate.

**9. C.** Taught in 'Messy data in SQL', theory part 7: place 2.7 lies seven tenths of the way from the value at place 2 (30) to the value at place 3 (40): 30 + 0.7 × 10 = 37. This page predicts a 90th percentile of delivery time for each parcel, with a line instead of a query.
*Why not the others:* A: 30 is the value at place 2, where the step towards 40 only starts. B: 34 would be four tenths of the way. D: 40 is what the discrete `percentile_disc(0.9)` gives (always a real value); the continuous percentile lies between 30 and 40.

**10. B.** Taught in 'From a business goal to an ML task', theory part 7: the Requirements step asks who uses the prediction, when, how many, how fast, and what a mistake costs. This page turns such a cost into a loss: with the quantile loss for τ = 0.9, a date that is too early costs nine times more than one that is too late.
*Why not the others:* A: the library is a detail of building, not a requirement. C: the model's shape comes in step 5. D: the cost of mistakes is a business decision that the model cannot make.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. B.** τ × e = 0.9 × 3 = 2.7 for the parcel 3 days slower (e = +3); (1 − τ) × |e| = 0.1 × 3 = 0.3 for the parcel 3 days faster (e = −3). Too early a date costs nine times more, so the model aims late, at the P90.
*Why not the others:* A: the two costs are swapped. C: equal costs would be the absolute loss (times 0.9), whose line is the median. D: 9 is the squared loss of a 3-day error.

**2. A.** At the best c the pushes balance. The squared loss pushes in proportion to each distance, so the fee of 200, about 184 reais above the mean of the others, outweighs them and lifts the mean to 32.416. The absolute loss pushes with force 1 whatever the distance, so the wild fee counts as one fee above, like a fee of 20.03 would, and the median of eleven fees is still 13.080.
*Why not the others:* B: no value is ignored; a fee of 200 pushes exactly as hard as a fee of 21. C: part 0 does not walk at all: it tries every c on a grid. D: the units do not move the best c; 32.416 is in reais.

**3. C.** δ is the size, in the units of the target, from which an error counts as suspicious. With δ = 0.1, 90% of the rows are on the straight-line part and Huber behaves like the MAE (slope 0.475); from δ = 40, above every residual, all rows are on the square part and Huber is the MSE line (1.081). In between it trades one for the other.
*Why not the others:* A: the slopes move away from the truth as δ grows past 2. B: the learning rate is η, a setting of the walk, not of the loss. D: no row is thrown away; the rows beyond δ are punished linearly.

**4. B.** On clean data every loss finds 0.5 on average, so the difference is in the wobble: 0.0411 ÷ 0.0336 = 1.22 for the MAE (theory says 1.25 for bell-shaped noise), 1.02 for Huber with δ = 1.345. The MAE throws away how far each point is; Huber keeps it for the normal errors and limits only the wild ones.
*Why not the others:* A: the MAE's average slope on clean data was 0.5014, on the truth. C: with the five wild points the MSE's slope averaged 1.13. D: 200 datasets measure a spread well; the ratio 1.22 matches the theory.

**5. C.** The pushes of the squared loss balance at the mean for each kind of parcel, and the long right tail (parcels months late) lifts the mean above the typical parcel: 63.2% arrive within it. The absolute loss balances where half the parcels are on each side: 50.0%.
*Why not the others:* A: the MAE walk agrees with scikit-learn's exact `QuantileRegressor` for τ = 0.5 to every printed digit. B: the MSE line equals the closed formula. D: both use the distance and the weight.

**6. A.** Each loss wins its own score on the data it learned from: the MSE line has the lowest training RMSE. On the test, the parcels came 4 to 5 days sooner than the training period would suggest, so every lower line scores better, even the plain training median (6.344 against 6.979). The May check, inside the training period, showed the same shift (MSE 7.257, MAE 7.011).
*Why not the others:* B: on the training orders the MAE line's RMSE was worse, 9.416 against 9.176. C: the MSE line equals the closed formula of 'Linear regression in one formula'. D: the RMSE compares any two sets of predictions; it only measures what the MSE cares about.

**7. D.** On a smooth bowl the slope shrinks as the walk nears the bottom, so the steps shrink by themselves and the gradient falls below the tolerance. The push of the absolute loss is −1 or +1 whatever the size of the error, so the gradient stays large right up to the corner, and a fixed learning rate hops across it. Halving η after every round makes the hops shrink: after 16 rounds η is about 0.00006, and the lines matched scikit-learn to every printed digit.
*Why not the others:* A: both walks used the same 77,453 orders. B: no walk diverged; a push of at most 1 cannot make the steps grow without end. C: the MAE has a lowest point, the median line; the trouble is the corner there.

**8. D.** The quantile loss guarantees 90% on the data it learned from, and got exactly 90.0%. A guarantee about the past is not one about the future: the test months were faster than any training month, so the line's dates were a week later than the test's own P90 (22.45 against 14.92 days on average). Learning on May alone still gave 97.3%. Checking coverage on new data, by segment and by week, and refreshing the model are part of shipping a quantile.
*Why not the others:* A: the line covered exactly 90.0% where the loss promised it. B: 18,525 orders measure a share to within a fraction of a percent. C: a P90 that covers 98% is a P98 in disguise: dates too late, customers who may not buy.

**9. C.** The push of the quantile loss is −τ for a row above the line and 1 − τ for a row below. The line stops moving when τ × (share above) = (1 − τ) × (share below): 0.9 × 0.1 = 0.1 × 0.9, nine rows below for every one above. On the training orders the P90 line covered exactly 90.0%.
*Why not the others:* A: nothing is squared; both sides are straight lines with different slopes. B: the rows below push with force 0.1; without them the line would rise without end. D: the walk starts at the flat line 0 and climbs to its place.

**10. B.** scikit-learn 1.10's `QuantileRegressor` has `alpha=1.0` by default, an L1 price on the weights, so its line is not the plain quantile line; and its default `solver="highs"` took about 175 s for the P90 line on 77,453 orders, while `"highs-ipm"` took about 11 s. With `alpha=0` both solvers give the same line as our walk.
*Why not the others:* A: the default L1 price changes the line. C: `quantile` takes a share between 0 and 1, here 0.9. D: `QuantileRegressor` does not walk; it solves a linear program.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Compare MSE, MAE and Huber loss. When would you use each?

- **MSE** (squared error): punishes large errors quadratically (in proportion to their square); smooth, with a closed form for linear regression; its minimizer is the **conditional mean** (the mean for rows with these inputs); very **sensitive to outliers** (5 wild points out of 105 doubled our slope, 0.5 → 1.08). It is the maximum-likelihood loss for bell-shaped (Gaussian) noise.
- **MAE** (absolute error): punishes linearly; its minimizer is the **conditional median** (the median for rows with these inputs); **robust** (our slope stayed at 0.48); but less **efficient** (its weights wobble more from one sample to the next) on clean Gaussian noise (our slope wobbled 22% more; theory 25%), and **not differentiable at 0**: its gradient does not shrink near the optimum, so gradient descent needs a decaying learning rate (or a linear-programming solver).
- **Huber**: quadratic for |e| ≤ δ, linear beyond; smooth (continuous gradient); behaves like MSE for small errors and like MAE for large ones; with δ ≈ 1.35 × the noise's scale it keeps about 95% of the MSE's efficiency (we measured a spread only 2% larger) while resisting outliers. δ must be chosen in the target's units, or learned with a scale, as scikit-learn's `HuberRegressor` does.
- **When:** MSE when you need the mean (totals, planning) and errors are roughly Gaussian; MAE when the business wants a typical value or the data has heavy tails; Huber when you want mostly MSE but protection from rare wild rows. Judge the result on the metric the business cares about, and remember a robust loss limits the pull of outliers on one side, it does not remove it (our MAE slope with the wild points averaged 0.531).
- **Log loss** belongs to classification: −ln of the probability given to the true class (question 5).

#### 2. How would you predict the 90th percentile of delivery time?

- **Quantile regression** with the **pinball (quantile) loss**, τ = 0.9: τ × e when the truth is above the prediction, (1 − τ) × |e| below. Its gradient pushes each row above up with weight 0.9 and each row below down with weight 0.1, so the optimum has 90% of the rows below: the **conditional 90th percentile** for each kind of order.
- **Fit:** as a linear program (scikit-learn `QuantileRegressor(quantile=0.9, alpha=0)`, mind its default L1 `alpha=1.0` and that `solver="highs-ipm"` took about 11 s against about 175 s for the default on our data), or by (sub)gradient descent with a decaying learning rate, or in gradient-boosted trees (many small decision trees, each fixing the mistakes of the ones before) with a quantile objective (LightGBM, a library of such trees, has `objective="quantile"`; met in later phases). Our linear P90: 15.68 + 0.0108 × km + 0.297 × kg days, equal to scikit-learn to every printed digit.
- **Check:** **coverage** (share of orders delivered within the P90) on held-out, later data, overall and per segment (we checked per tenth of distance) and per week; the **mean pinball loss** to compare models (coverage alone can be gamed by huge predictions). Ours covered 90.0% of the training orders and 98.1% of the later test orders: the delivery times had shifted, so the quantile must be recalibrated or retrained on recent data.
- **Alternatives:** a mean model plus a fixed margin (one width for all, which our data showed is wrong: 97% coverage for near parcels, 87% for far), or a model of the whole distribution; for a guaranteed coverage on new data, **conformal prediction** calibrates the width on recent held-out orders (it widens or narrows the band by the quantile of the errors on orders the model did not learn from).

#### 3. Your target has a long right tail: a few parcels take months. What do you do?

- **Ask what the number is for.** Planning total courier days needs the mean: keep the MSE, the tail is real cost. A date for the customer needs a percentile: quantile loss. A "typical" value: MAE or Huber.
- **Check the tail is real**, not a data error (a lost parcel is real; a wrong date is a bug to fix in the data, not to hide in the loss).
- **Options:** a robust loss (Huber, MAE); predict the **logarithm** of the target (errors become relative, and the tail shrinks; remember that exp of the mean of the log is not the mean); quantile regression for ranges; a separate model for "will this be very late?".
- **Do not** delete the tail from the training data to make the score look better: the model then promises a world without lost parcels. Report the metric that matches the business question, on a later period.

#### 4. Why does a model trained with MSE predict the mean, and one trained with MAE the median?

- At the best prediction the slopes ("pushes") of all rows add up to zero. Under MSE each row pushes with −2 × its residual, so Σ (yᵢ − c) = 0, which gives c = the mean. Under MAE each row pushes with −sign(residual), ±1, so the best c has as many rows above as below: the median.
- **Example:** fees 13.08 (seven times), 20.02 (twice) and 24.98: MSE gives 15.658, MAE 13.08; add one wrong fee of 200 and the MSE's answer jumps to 32.416, the MAE's stays at 13.08.
- For a model with inputs the same holds for each kind of row: MSE gives the conditional mean, MAE the conditional median, the pinball loss the conditional τ-quantile. On our delivery data the MSE line's predictions were beaten by 63.2% of the parcels, the MAE line's by exactly 50.0%.

#### 5. What is log loss, and why is it used for yes-or-no predictions?

- **Log loss (binary cross-entropy):** −(y ln p + (1 − y) ln(1 − p)) averaged over the rows, where p is the predicted probability of "yes" and y the truth (1 or 0): minus the log of the probability given to what really happened.
- **Example:** a late parcel predicted with p = 0.9 costs −ln 0.9 = 0.105; with p = 0.1, 2.303; as p → 0 the cost goes to infinity. It punishes **confident mistakes** hard, which the squared error of a probability (at most 1 per row) does not.
- It is the **negative log-likelihood** of a **Bernoulli** model (a coin that comes up yes with probability p), so minimizing it gives the probabilities that make the observed answers most likely; with a **sigmoid** output (the S-shaped function that squeezes any number into 0 to 1) it gives a **convex** loss (a bowl with one bottom) with a simple gradient, Xᵀ(p − y) ÷ n, built in 'Logistic regression by hand'. It is also the loss for many classes (cross-entropy with softmax).

#### 6. Your P90 model covers 98% of new orders instead of 90%. What happened, and what do you do?

- **Check it on the training period first:** if it covers 90% there (ours: 90.0%), the fit is right and the world moved: here, deliveries got faster (test median 7.35 days against 11.18 in training; the test's own P90 was 14.92 days against predictions averaging 22.45).
- **Look by segment and by time:** coverage per distance band (ours: 97% to 99% everywhere, so a general shift, not one region) and per week, to see when it started.
- **Fix:** retrain on a recent window (May only: 97.3%, still too high, because the shift continued), retrain more often, add inputs that track the current state (the shop's promised days: 97.4% and a lower pinball loss), or **recalibrate**: shift the predictions by the quantile of recent residuals (the idea of conformal prediction). Monitor coverage as a live metric with an alert.
- **Why it matters:** too-high coverage is not "safe": it means dates a week too late on the checkout page, which may cost sales. Too-low coverage means broken promises and calls to Leo's team.

<!-- nav:start -->
**Previous:** [071 · What a straight line assumes](071-what-a-straight-line-assumes.md) · **Next:** [073 · Logistic regression by hand](073-logistic-regression-by-hand.md) · [Phase 07: Lines and curves: linear models by hand](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, in 20 iterations)
<!-- nav:end -->
