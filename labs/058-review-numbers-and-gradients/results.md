# Results: the mock ML coding round of 'Review: numbers and gradients'

The model answers of the three tasks, checked and timed by

```bash
uv run python labs/058-review-numbers-and-gradients/mock_round.py
```

on this server (2 × Intel Xeon E5-2698 v4, 80 logical processors, NumPy 2.5.5 with OpenBLAS), run three times on 2026-12-26 while other programs were busy too. Every number that is not a time was the same in all three runs. A time below is the median of the three runs' medians, with the range of the three medians in brackets.

## Task 1: row shares, 8,760 hours × 400 zones (3,504,000 cells, 5 empty hours)

| Way | Time |
|---|---|
| The given loop (median of 3 repeats per run) | 1,514 ms (1,490 to 1,570) |
| `row_shares()`, vectorized (median of 21 repeats per run) | 22.6 ms (22.3 to 22.8) |
| Vectorized faster by | 66 to 71 times |

- Same answer as the loop (largest difference 0.0); 8,755 rows add up to 1 and the 5 empty rows are all 0.
- **The wrong axis on a square table** (24 hours × 24 zones, seed 7): `counts / counts.sum(axis=1)` runs without an error, and 517 of the 576 cells are wrong (largest difference 0.038); its rows add up to anything from 0.725 to 1.305. On a 3 × 5 table the same line fails: `operands could not be broadcast together with shapes (3,5) (3,)`.
- **`np.where` does not prevent 0 / 0**: `np.where(totals > 0, counts / totals, 0.0)` gives the right numbers but warns `invalid value encountered in divide`.

## Task 2: the 10 most similar rows for 200 queries, table of 50,000 × 64 (seed 58)

| Way | Time |
|---|---|
| A loop over the 200 queries, a full stable sort for each | 1,394 ms (1,097 to 1,399) |
| One matrix product, a full stable sort per row (the model answer) | 860 ms (857 to 888) |
| One matrix product, a partition with the tie rule | 152 ms (151 to 166) |

- All three give exactly the same rows as scikit-learn's `NearestNeighbors(metric="cosine", algorithm="brute")`.
- The scores take 200 × 50,000 × 8 bytes = 80 MB.
- Ties: with 40 rows pointing the same way as the query, the stable sort and the partition with the tie rule give `[3, 4, 5, 6, 7]`; a bare `np.argpartition` gives `[3, 6, 5, 4, 7]`.

## Task 3: gradient descent on f(x, y) = x² + x·y + y² − 3x, from (0, 0), tolerance 1e-6

- The bottom: f(2, −1) = −3, gradient (0, 0) there.
- Gradient check at (0.7, −1.3): the right formula (2x + y − 3, x + 2y) has a relative error of 6.3e-12; with the x·y term forgotten, (2x − 3, 2y), 0.43. The walk with the wrong gradient converges quietly after 67 steps at (1.5, 0), where f = −2.25.

| Learning rate | Steps | Reason | Last point |
|---|---|---|---|
| 0.01 | 1,450 | converged | (1.9999993, −0.9999993) |
| 0.1 | 139 | converged | (1.9999993, −0.9999993) |
| 0.3 | 41 | converged | (1.9999993, −0.9999993) |
| 0.5 | 22 | converged | (1.9999995, −0.9999998) |
| 0.6 | 66 | converged | (1.9999998, −1.0000002) |
| 0.66 | 722 | converged | (1.9999998, −1.0000002) |
| 0.7 | 149 | diverged | (7.35e5, 7.35e5) |

- Along the line through the bottom where x and y move together, each coordinate of the gradient is 3 × s (s is the distance from the bottom in each coordinate), so a step multiplies s by 1 − 3η; along the line where x goes up and y down, it is 1 × s, so a step multiplies s by 1 − η.
