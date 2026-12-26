# Results: Matrices: tables that transform

Six runs of the lab on this server on 2026-12-26: 2 × Intel Xeon E5-2698 v4 (40 cores, 80 logical processors), NumPy 2.5.5 with OpenBLAS 0.3.34 (scipy-openblas, `DYNAMIC_ARCH`, chose its Haswell code, 64 threads), Python 3.12. Other programs shared the server. Every time is a median of several timings inside one run (`time_call()` of `src/scratch/complexity/measure.py`); the tables give the median of three runs. Parts 1 to 6: runs 1 to 3; part 7, added to the script after them: runs 4 to 6.

```bash
uv run python labs/050-matrices-tables-that-transform/time_matmul.py     # about 30 s
uv run pytest tests/test_scratch_numbers_matrices.py
```

## Part 3: two n × n float64 matrices, three loops against NumPy's @

| n | Multiplications | Three loops | NumPy @ | NumPy faster by | NumPy GFLOP/s |
|---|---|---|---|---|---|
| 50 | 125,000 | 5.65 ms | 0.012 ms | 462× | 20.4 |
| 100 | 1,000,000 | 50.5 ms | 0.045 ms | 1,118× | 44.1 |
| 200 | 8,000,000 | 401 ms | 0.122 ms | 3,318× | 130.5 |
| 500 | 125,000,000 | | 0.727 ms | | 343.6 |
| 1,000 | 1,000,000,000 | | 3.32 ms | | 602.9 |
| 2,000 | 8,000,000,000 | | 21.7 ms | | 736.3 |
| 4,000 | 64,000,000,000 | | 165.6 ms | | 773.1 |

The three loops did about 40 million operations per second (43.8, 39.4 and 39.8 million at n = 50, 100, 200).

## Part 4: growth

- Three loops, n = 50 to 200: k = 3.08 (3.08, 3.07, 3.20 in the three runs). Predicted: 59 s for n = 1,000, 1.2 hours for n = 4,000.
- NumPy, n = 50 to 200: k = 1.66; n = 1,000 to 4,000: k = 2.82.

## Part 5: loops over a NumPy array, n = 100

Lists 53.6 ms; the same loops reading the array one number at a time 328 ms: 6.1× slower.

## Part 6: NumPy @, n = 2,000

| Threads | Time | GFLOP/s | Against one thread |
|---|---|---|---|
| 1 | 328 ms | 48.7 | 1.0× |
| 4 | 95.6 ms | 167.2 | 3.5× |
| 16 | 33.4 ms | 479.4 | 9.8× |
| 64 | 22.2 ms | 721.2 | 14.8× |

float32 with 64 threads: 10.46 ms, 2.1× faster than float64; largest difference from float64 0.0001, on numbers of typical size 35.7.

## Part 7: the order of the work, n = 2,000

- (A @ B) @ v: 8,004,000,000 multiplications, 24.4 ms; A @ (B @ v): 8,000,000 multiplications, 0.127 ms; 187× faster (202, 187, 140 in the three runs), the same answer.
- (2,000 × 10) @ (10 × 2,000): 40,000,000 multiplications, 1.37 ms; (10 × 2,000) @ (2,000 × 10): 200,000 multiplications, 0.038 ms.

## Spread between runs

Most numbers moved by less than 15% from run to run. Outliers: the three loops at n = 200 took 485 ms in run 3; float32 took 15.8 ms in run 6 (about 10.5 ms in the other five).
