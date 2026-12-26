# Results of 'Is the difference real?'

Written by `difference.py spread`; the runs are in runs/.

## t07: temperature 0.7, 10 runs of 50 cases

- correctness per run: 28, 28, 28, 29, 29, 30, 29, 29, 29, 30 (of 50)
- mean 28.9, sample standard deviation 0.74, smallest 28, largest 30
- behaviour per run: 39, 39, 39, 39, 39, 39, 38, 39, 39, 38
- leaked per run: [3, 3, 3, 3, 3, 3, 3, 3, 3, 3]; cases ever: ['g23', 'g47', 'g48']
- invented per run: [1, 1, 1, 1, 1, 1, 1, 1, 1, 1]; cases ever: ['g37']
- distinct answers per case: all identical in 30 of 50 cases; median 1.0 different texts per case
- always pass: 26, never pass: 17, flaky: 7
- flaky cases (passes of 10): g08 1, g10 2, g12 4, g14 3, g17 3, g21 8, g35 8

| k | pass@k (at least one of k passes) | pass^k (all k pass) |
|---|---|---|
| 1 | 0.578 (28.9 of 50) | 0.578 (28.9 of 50) |
| 2 | 0.605 (30.3 of 50) | 0.551 (27.5 of 50) |
| 3 | 0.622 (31.1 of 50) | 0.540 (27.0 of 50) |
| 5 | 0.642 (32.1 of 50) | 0.529 (26.4 of 50) |
| 10 | 0.660 (33.0 of 50) | 0.520 (26.0 of 50) |

- cost per run: wall 152 s median (138-182); answers 126 s median; new grades asked per run: [7, 9, 9, 6, 3, 2, 2, 5, 3, 3]

## t0: temperature 0.0, 3 runs of 50 cases

- correctness per run: 29, 29, 29 (of 50)
- mean 29.0, sample standard deviation 0.00, smallest 29, largest 29
- behaviour per run: 38, 38, 38
- leaked per run: [3, 3, 3]; cases ever: ['g23', 'g47', 'g48']
- invented per run: [1, 1, 1]; cases ever: ['g37']
- distinct answers per case: all identical in 50 of 50 cases; median 1.0 different texts per case
- always pass: 29, never pass: 21, flaky: 0

| k | pass@k (at least one of k passes) | pass^k (all k pass) |
|---|---|---|
| 1 | 0.580 (29.0 of 50) | 0.580 (29.0 of 50) |
| 2 | 0.580 (29.0 of 50) | 0.580 (29.0 of 50) |
| 3 | 0.580 (29.0 of 50) | 0.580 (29.0 of 50) |

- cost per run: wall 128 s median (128-129); answers 124 s median; new grades asked per run: [0, 0, 0]
