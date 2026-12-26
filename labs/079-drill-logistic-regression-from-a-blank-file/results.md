# Results: Drill: logistic regression from a blank file

Three runs of `blank_file.py` on this server on 2026-12-26: 2 × Intel Xeon E5-2698 v4 (40 cores, 80 logical processors), NumPy 2.5.5, SciPy 1.18.1, scikit-learn 1.10.0, Python 3.12, PostgreSQL 19 with the Olist shop. Other programs shared the server. Every time is a median of several timings inside one run (`time_call()` of `src/scratch/complexity/measure.py`); the page gives the median of the three runs. All numbers other than times were the same in every run.

```bash
uv run python labs/079-drill-logistic-regression-from-a-blank-file/blank_file.py     # about 12 s
uv run pytest gym/079-drill-logistic-regression-from-a-blank-file                   # 15 failed on the blank file
```

## Times (medians of the three runs)

| What | Run 1 | Run 2 | Run 3 | Median |
|---|---|---|---|---|
| training the model answer, 200 made-up rows, η = 1, tolerance 1e-6 (415 steps), median of 7 | 28.0 ms | 25.4 ms | 25.6 ms | **25.6 ms** |
| training scikit-learn `LogisticRegression(alpha=0)`, same rows, default tol, median of 7 | 2.6 ms | 2.7 ms | 2.6 ms | **2.6 ms** |
| one gradient, 10,000 rows × 3 inputs, Python loop over the rows, median of 3 | 77.3 ms | 70.2 ms | 73.5 ms | **73.5 ms** |
| one gradient with the loss, same rows, vectorized, median of 20 | 0.455 ms | 0.433 ms | 0.418 ms | **0.433 ms** |
| loop ÷ vectorized | 170 | 162 | 176 | **170** |
| training the model answer on 77,867 orders, η = 4 (95 steps), median of 5 | 269 ms | 258 ms | 253 ms | **258 ms** |
| training scikit-learn `LogisticRegression(alpha=0)`, same orders, median of 5 | 25 ms | 28 ms | 30 ms | **28 ms** |

## Main numbers (identical in every run)

| What | Value |
|---|---|
| 200 made-up rows (seed 79): scikit-learn alpha=0 | weights 1.80043, −2.46154, 0.88518; bias −0.38813 |
| model answer, η = 0.5 / 1 / 1 with tolerance 1e-6 / 1e-6 / 1e-8 | 835 / 415 / 602 steps; largest difference 3.2e-5 / 3.1e-5 / 3.1e-7 |
| with l2 = 0.05 against alpha = 2 × 200 × 0.05 = 20 | 0.69751, −0.95092, 0.35566 on both sides; difference 4.6e-8 |
| gradient check, 7 rows, l2 = 0 / 0.1 | relative error 2.4e-11 / 4.2e-11 |
| separable, 26 rows, after 100 / 1,000 / 10,000 steps | weights (3.91, 3.65) / (7.45, 7.58) / (11.97, 12.40); never converged; 26 of 26 right |
| one class, 30 rows, 1,000 steps | bias 6.14, smallest probability 0.9963, not converged |
| loop and vectorized gradient agree to | 5.0e-16 |
| bugs, 200 rows with 50 labels 1: the right answer | 648 steps, loss 0.2761, 4.4e-5 from scikit-learn |
| bug: sign | loss 0.693, 5.781, 27.606, 30.396 at steps 0, 10, 100, 1,000 |
| bug: no bias | loss 0.5154; average probability 0.505 for a share of 0.250; weights 1.02, −0.97, 0.19 (right: 1.81, −2.14, 0.33) |
| bug: no ÷ n, η = 0.5 | 4 rows: loss 0.000; 200 rows: 1.718, 2.557, 1.718 at steps 1,998 to 2,000; gradient check 0.995 |
| bug: no clip, separable, η = 4 | naive loss nan from step 5,262 (last number 5.02e-4); loss-change rule (1e-9) never fired in 20,000 steps; clipped loss 1.40e-4 |
| bug: y of shape (200, 1) | p − y of shape (200, 200); loss reads 1.1623 instead of 0.2761; the step crashes; 77,867² × 8 bytes = 48.5 GB |
| stopping rules, 77,867 orders, η = 4: gradient ≤ 1e-6 | 95 steps, test log loss 0.168915, 76 late in the top 5% |
| loss change ≤ 1e-9 | 68 steps, 0.168912, 76 |
| fixed 20 steps | 20 steps, 0.168606, 72 |
| early stopping (oldest 62,293 / newest 15,574, 6.23% late; patience 20, min_delta 1e-7) | kept step 108, 0.171411, 78 |
| model answer on 77,867 orders, η = 0.5 / 4 | 798 / 95 steps; 3.3e-5 / 3.1e-5 from scikit-learn; test log loss 0.168915; 76 of 672 late in the top 5% |

Without `min_delta`, the step kept by early stopping moved between runs (333 to 338), because the validation loss is so flat near its lowest point that the last digits of the sums decide; with `min_delta=1e-7` it is step 108 in every run.

## Run 2 in full

```
1. The model answer against scikit-learn, 200 made-up rows, 3 inputs
   94 of 200 labels are 1
   scikit-learn, alpha=0:   weights [1.80043, -2.46154, 0.88518], bias -0.38813
   ours, η = 0.5, tolerance 1e-06: 835 steps, largest difference 3.2e-05
   ours, η = 1.0, tolerance 1e-06: 415 steps, largest difference 3.1e-05
   ours, η = 1.0, tolerance 1e-08: 602 steps, largest difference 3.1e-07
   with l2 = 0.05 (scikit-learn alpha = 2 × n × l2 = 20): ours [0.69751, -0.95092, 0.35566], scikit-learn [0.69751, -0.95092, 0.35566]; largest difference 4.6e-08
   time to train (median of 7): ours (η = 1, tolerance 1e-6) 25.4 ms, scikit-learn (alpha=0, default tol) 2.7 ms

2. The tests an interviewer wants to hear
   gradient check, 7 rows, l2 = 0.0: relative error 2.4e-11
   gradient check, 7 rows, l2 = 0.1: relative error 4.2e-11
   the four orders at w = 0, b = 0: loss 0.6931, grad_w [-0.125], grad_b 0.0000   (by hand: 0.6931, [-0.125], 0.0)
   separable, 26 rows,    100 steps: converged False, weights [3.91, 3.65], training rows right 26 of 26
   separable, 26 rows,  1,000 steps: converged False, weights [7.45, 7.58], training rows right 26 of 26
   separable, 26 rows, 10,000 steps: converged False, weights [11.97, 12.4], training rows right 26 of 26
   one class (30 rows, all 1), 1,000 steps: converged False, bias 6.14, smallest probability 0.9963

3. The gradient as a loop over the rows against one vectorized line
   10,000 rows, 3 inputs: loop 70.2 ms, vectorized (with the loss) 0.433 ms, 162 times faster; they agree to 5.0e-16

4. Five classic bugs, planted one at a time, and the symptom of each
   200 rows, 50 labels are 1 (25.0%); the right answer: 648 steps, loss 0.2761, difference from scikit-learn 4.4e-05
   sign flipped: loss at steps 0, 10, 100, 1,000: 0.693, 5.781, 27.606, 30.396 (it grows)
   no bias: loss 0.5154 instead of 0.2761; average probability 0.505 for a share of 1s of 0.250; weights [1.02, -0.97, 0.19] instead of [1.81, -2.14, 0.33]
   no ÷ n, η = 0.5, 4 rows: loss at steps 1,998 to 2,000: 0.000, 0.000, 0.000
   no ÷ n, η = 0.5, 200 rows: loss at steps 1,998 to 2,000: 1.718, 2.557, 1.718
      gradient check: relative error 0.995 (1 − 1 ÷ 200 = 0.995)
   no clip, separable data, η = 4: the naive loss is nan from step 5,262 on (last number 5.02e-04); after 20,000 steps the clipped loss is 1.40e-04
      the rule 'stop when the loss changed by at most 1e-9' fired: never, in 20,000 steps
   y of shape (200, 1): p − y has shape (200, 200); the loss at the right weights reads 1.1623 instead of 0.2761, without any error
      and the step w − η × grad_w crashes: operands could not be broadcast together with shapes (3,) (3,200)
      for the 77,867 training orders, p − y would hold 6,063,269,689 numbers: 48.5 GB of float64

5. Four stopping rules on the late-delivery orders (standardized inputs, η = 4)
   early stopping trains on the oldest 62,293 training orders and watches the newest 15,574 (6.23% late)
   gradient length at most 1e-6      95 steps  test log loss 0.168915  top 5%: 76 late  scaled weights [-2.5965, 0.5004, 0.0865, -0.4497]
   loss change at most 1e-9          68 steps  test log loss 0.168912  top 5%: 76 late  scaled weights [-2.5964, 0.5001, 0.0865, -0.4493]
   fixed 20 steps                    20 steps  test log loss 0.168606  top 5%: 72 late  scaled weights [-2.5717, 0.4578, 0.0817, -0.3853]
   early stopping, patience 20      108 steps  test log loss 0.171411  top 5%: 78 late  scaled weights [-2.5229, 0.4469, 0.0894, -0.4247]

6. The model answer on the late-delivery orders, next to scikit-learn (alpha=0)
   ours, η = 0.5: 798 steps, largest difference from scikit-learn 3.3e-05, test log loss 0.168915, top 5%: 76 of 672 late
   ours, η = 4.0: 95 steps, largest difference from scikit-learn 3.1e-05, test log loss 0.168915, top 5%: 76 of 672 late
   time to train (median of 5): ours (η = 4) 258 ms, scikit-learn 28 ms
```
