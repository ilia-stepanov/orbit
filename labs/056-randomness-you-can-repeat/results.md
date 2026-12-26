# Results: Randomness you can repeat

Runs of the lab on this server (PostgreSQL 19.0 in the container `orbit-postgres`, the Olist shop loaded by `python -m orbit.data.shop_db`; Python 3.12.16, NumPy 2.5.5, pandas 3.1.2, scikit-learn 1.10.0, PyTorch 2.14.1+cu126 for the one-line seed check), on 2026-12-26. No graphics card was used.

```bash
uv run python labs/056-randomness-you-can-repeat/seeds.py     # the whole lab, 30 seeds
uv run pytest tests/test_scratch_numbers_randomness.py        # the finished module against NumPy
```

**Every score below was the same, to the last digit, in four runs of the script**: every random choice in it starts from a fixed seed. Only the times changed.

Time: the script printed `total time` 15.7, 14.8, 11.7 and 11.8 s (median 13.3 s); the whole command, with starting Python and importing the libraries, took 13.2 to 17.6 s in three timed runs. Loading the orders from the database takes about 2 s of it; each experiment of 31 trainings took 0.6 to 6.7 s.

## Summary: how much the score moves when only the seed changes

The score is the one of 'The first model, end to end': the late orders among the riskiest 5% of the exam orders, as a count and as a share of all late exam orders. 30 seeds (0 to 29) per experiment; std is the sample standard deviation (divide by n − 1), computed with `summarize()` of `src/scratch/numbers/randomness.py`.

| Experiment | What the seed changes | Caught: mean | std | min | max | Share caught: mean | std | min | max |
|---|---|---|---|---|---|---|---|---|---|
| first model, split by time (no seed) | nothing | 76 | 0 | 76 | 76 | 11.31% | 0 | 11.31% | 11.31% |
| A: random split | which orders are the exam (1,203 to 1,326 late) | 142.80 | 8.11 | 129 | 160 | 11.29% | 0.60% | 10.23% | 12.53% |
| B: 10,000 random training orders | which orders the model learns from | 72.97 | 4.01 | 65 | 80 | 10.86% | 0.60% | 9.67% | 11.90% |
| C: SGD, all training orders | the order in which SGD visits the orders | 81.00 | 25.57 | 63 | 168 | 12.05% | 3.80% | 9.38% | 25.00% |
| D: SGD with `average=True` | the same | 70.67 | 1.18 | 69 | 73 | 10.52% | 0.18% | 10.27% | 10.86% |

What it shows:

- A model with no randomness (scikit-learn's `LogisticRegression` with its default solver) gives the same 76 every time.
- Change only the seed of the split, or of the sample of training rows, and the share caught moves by a standard deviation of 0.60 percentage points; the worst and best seed are 2.3 points apart.
- SGD that stops after 8 to 10 epochs (over the 30 seeds) moves the most: from 63 to 168 caught, with almost the same loss on the training orders (0.2600 and 0.2638, against 0.2595 for the first model). Seed 21 alone would look 2.2 times better than the first model; seed 22 alone 17% worse. Picking the best seed by its exam score would be tuning on the exam.
- Averaging SGD's weights over its steps (`average=True`) shrinks the standard deviation from 25.57 to 1.18 caught.

## The output of one run

```
=== Part 1: same seed, same numbers ===
toy generator, seed 7: [6, 1, 8, 11, 10, 5, 12, 15]
toy generator, seed 7: [6, 1, 8, 11, 10, 5, 12, 15]
toy generator, seed 8: [11, 10, 5, 12, 15, 14, 9, 0]
np.random.default_rng(56).random(3): [0.72612605 0.01690281 0.98080107]
np.random.default_rng(56).random(3): [0.72612605 0.01690281 0.98080107]
np.random.default_rng(57).random(3): [0.6841667  0.46831197 0.84123367]
sum of the same 1,000,000 float32 numbers: in order 499960.25, shuffled 499960.22, in float64 499960.2306

=== Part 2: why the sample variance divides by n - 1 ===
true variance of one die: 35/12 = 2.9167
average of 200,000 sample variances, divide by n = 3    : 1.9426
average of 200,000 sample variances, divide by n - 1 = 2: 2.9138

orders 96,470; split by time: train 77,867, exam 18,603

=== Part 3: the first model, no randomness, trained twice ===
run 1: caught 76 of 672 late exam orders (11.31%)
run 2: caught 76 of 672 late exam orders (11.31%)
weights (distance, weight, promised days) +0.50, +0.09, -0.45; training log loss 0.2595

=== Part 4: experiment A: random split, seed of train_test_split ===
caught per seed: [140, 146, 160, 149, 129, 144, 144, 143, 135, 132, 148, 146, 142, 146, 133, 157, 139, 147, 134, 133, 136, 141, 157, 148, 141, 137, 154, 131, 150, 142]
late exam orders per seed: 1,203 to 1,326
      caught: mean 142.80, std 8.11, min 129.00, max 160.00  (30 seeds)
share caught: mean 11.29%, std 0.60%, min 10.23%, max 12.53%  (30 seeds)
seed 0 run a second time: 140 caught, the same as the first time: True
time: 2.4 s

=== Part 5: experiment B: split by time, 10,000 training orders picked with the seed ===
caught per seed: [67, 67, 77, 80, 69, 70, 69, 69, 65, 75, 72, 76, 69, 72, 70, 78, 69, 75, 75, 75, 72, 77, 76, 75, 72, 72, 76, 78, 80, 72]
late exam orders per seed: 672 to 672
      caught: mean 72.97, std 4.01, min 65.00, max 80.00  (30 seeds)
share caught: mean 10.86%, std 0.60%, min 9.67%, max 11.90%  (30 seeds)
seed 0 run a second time: 67 caught, the same as the first time: True
time: 0.7 s

=== Part 6: experiment C: split by time, all training orders, SGD with the seed ===
caught per seed: [64, 67, 68, 73, 145, 74, 73, 90, 127, 65, 75, 64, 77, 76, 64, 87, 78, 91, 68, 65, 75, 168, 63, 119, 70, 69, 63, 75, 73, 64]
late exam orders per seed: 672 to 672
      caught: mean 81.00, std 25.57, min 63.00, max 168.00  (30 seeds)
share caught: mean 12.05%, std 3.80%, min 9.38%, max 25.00%  (30 seeds)
seed 0 run a second time: 64 caught, the same as the first time: True
time: 3.2 s

=== Part 7: experiment D: as C, with average=True (the average of the weights over all steps) ===
caught per seed: [70, 72, 73, 70, 70, 71, 70, 71, 71, 69, 70, 70, 73, 70, 70, 70, 70, 70, 70, 71, 70, 71, 71, 73, 70, 69, 69, 71, 72, 73]
late exam orders per seed: 672 to 672
      caught: mean 70.67, std 1.18, min 69.00, max 73.00  (30 seeds)
share caught: mean 10.52%, std 0.18%, min 10.27%, max 10.86%  (30 seeds)
seed 0 run a second time: 70 caught, the same as the first time: True
time: 3.2 s

=== Part 8: experiment C, the seeds with the lowest and the highest score ===
seed 22: caught 63, stopped after 10 epochs
  weights (distance, weight, promised days) +0.51, +0.06, -0.35; training log loss 0.2600
seed 21: caught 168, stopped after 9 epochs
  weights (distance, weight, promised days) +0.31, +0.04, -0.61; training log loss 0.2638

total time: 11.8 s
```

## Two checks outside the script

Python's hash randomization: the same line printed a set of five words in a different order in each of three runs, and in the same order twice with `PYTHONHASHSEED=0`:

```bash
uv run python -c "print(list({'refund','parcel','kettle','late','seller'}))"   # three runs:
# ['refund', 'kettle', 'seller', 'parcel', 'late']
# ['refund', 'late', 'parcel', 'kettle', 'seller']
# ['kettle', 'refund', 'late', 'parcel', 'seller']
PYTHONHASHSEED=0 uv run python -c "print(list({'refund','parcel','kettle','late','seller'}))"  # twice:
# ['refund', 'kettle', 'parcel', 'seller', 'late']
```

PyTorch's seed, on the processor:

```bash
uv run python -c "import torch; torch.manual_seed(0); print(torch.rand(3)); torch.manual_seed(0); print(torch.rand(3)); print(torch.rand(3))"
# tensor([0.4963, 0.7682, 0.0885])
# tensor([0.4963, 0.7682, 0.0885])
# tensor([0.1320, 0.3074, 0.6341])
```
