# Results: Online or batch?

Every number on the page of 'Online or batch?' comes from the runs below, made on this server
on 2026-12-27: Python 3.12.16, FastAPI 0.168.3, Pydantic 2.14.4, uvicorn 0.58.0, httpx 0.29.0,
scikit-learn 1.10.0, pandas 3.1.2, NumPy 2.5.5 (OpenBLAS 0.3.34, 64 threads by default),
psycopg 3.3.11, PostgreSQL 19.0; 80 logical CPUs, shared with other programs. No graphics card.

The model is the champion of the registry (late-delivery version 1, run 0a7fbad3...), loaded
with `load_in_use()` from a tracking server (MLFLOW_TRACKING_URI set). The scripts that write
(`batch`, `nightly_cost.py` for the size "night", `failures.py`) wrote into a copy of the shop's
database; on the owner's computer they write `ml.late_delivery_predictions` into `orbit`
(remove it with `DROP SCHEMA ml CASCADE;`).

The night is 2018-06-01: the orders open at midnight after that day (placed, not canceled or
unavailable, not yet delivered, placed in the last 60 days): 2,604 orders, 2,973 items.

## The nightly job

```bash
uv run python -m orbit.models.delivery.batch --day 2018-06-01 --show 5
```

```text
day 2018-06-01 (orders open at 2018-06-02 00:00 shop time): 2,604 orders, 2,973 items
model late-delivery version 1 (run 0a7fbad3), from the registry
seconds: model 1.190, query 0.243, score 0.059, write 0.129
ml.late_delivery_predictions: day 2018-06-01 replaced (0 deleted, 2,604 inserted)
the 5 likeliest to be late:
  d064d4d070d914984df25775004fce96  0.335  distance 2,956 km, promised 29 days
  560d3fab356e794f6cae1c03cff6466e  0.332  distance 2,828 km, promised 24 days
  714f94b6231908bda17ea75f8f9e7c11  0.323  distance 3,359 km, promised 33 days
  c1d7c344beb7643af2f26a7b7cbecd5e  0.317  distance 3,136 km, promised 30 days
  0753ba0519dd531e78e0abdedb16be35  0.308  distance 2,367 km, promised 19 days
```

## The same predictions two ways

```bash
uv run python labs/122-online-or-batch/two_ways.py       # starts its own service on port 8122
```

Two runs of the script, each with 3 repeats per way (medians; the second run also prints
every repeat):

| Way | Wall time (s) | Per second | Service CPU per 1,000 (ms) | Client CPU per 1,000 (ms) |
|---|---|---|---|---|
| batch, one call (in-process, warm) | 0.009 [0.041, 0.009, 0.008]; first run of the script 0.009 | 300,220 (284,374) | 3.3 (3.5) | |
| online, one per request | 20.325 [20.246, 20.430, 20.325]; first run 21.499 | 128 (121) | 6,455.5 (7,012.3) | 1,572.5 (1,457.4) |
| online, 1,000 per request (`/predict/batch`) | 0.398 [0.405, 0.285, 0.398]; first run 0.441 | 6,545 (5,911) | 134.4 (149.8) | 16.7 (18.3) |

(The first run's numbers in brackets in the "per second" and CPU columns.) The service's
memory: 305 MB when ready, 311 MB after the runs, peak 311 MB (both runs). Largest difference
between the probabilities of the batch and of the service, over all 2,604 orders: 2.8e-16
(first run) and 2.2e-16 (second run), for both online ways. The first batch repeat of each run
is slower (0.041 s): scikit-learn's first `predict_proba` in a fresh program.

## What a night costs

```bash
uv run python labs/122-online-or-batch/nightly_cost.py               # 3 runs per size
uv run python labs/122-online-or-batch/nightly_cost.py --one-thread  # OPENBLAS_NUM_THREADS=1, OMP_NUM_THREADS=1
```

Medians of 3 fresh programs per size. "Whole" is from the start of Python to its end, as
cron sees it.

| Size | Orders | Whole (s) | CPU (s) | Memory peak (MB) | Imports (s) | Load model (s) | Query (s) | Features (s) | Model (s) | Write (s) | Scoring per s | Scoring CPU per 1,000 (ms) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| night | 2,604 | 3.08 | 17.90 | 302 | 1.267 | 0.993 | 0.184 | 0.008 | 0.029 | 0.065 | 70,358 | 14.2 |
| all | 96,470 | 3.80 | 18.34 | 408 | 1.256 | 0.988 | 0.923 | 0.155 | 0.040 | | 493,319 | 2.0 |
| ten | 964,700 | 5.66 | 21.60 | 945 | 1.258 | 0.993 | 0.895 (+ copy 0.102) | 1.600 | 0.093 | | 570,128 | 3.5 |
| night, one thread | 2,604 | 3.11 | 2.44 | 302 | 1.144 | 0.996 | 0.194 | 0.013 | 0.037 | 0.072 | 52,563 | 19.0 |
| all, one thread | 96,470 | 3.66 | 2.77 | 408 | 1.105 | 0.973 | 0.932 | 0.166 | 0.046 | | 455,741 | 2.2 |
| ten, one thread | 964,700 | 5.46 | 4.50 | 944 | 1.120 | 0.982 | 0.899 (+ copy 0.102) | 1.757 | 0.085 | | 523,954 | 1.9 |

CPU time of the imports: 16.68 s (default) against 1.14 s (one thread); of the model step for
"ten": 1.726 s against 0.085 s, for a wall time of 0.093 s against 0.085 s. The same imports
alone, measured with `/usr/bin/time` (one run each): `import numpy` 0.13 s wall and 6.82 s of
user CPU, 0.06 s with `OPENBLAS_NUM_THREADS=1`; `import sklearn.linear_model` 1.21 s wall and
16.54 s user CPU, 0.91 s with one thread.

## Freshness

```bash
uv run python labs/122-online-or-batch/freshness.py
```

The same every run (it only counts):

```text
nights 2018-06-01 to 2018-07-31 (61 nights)
  orders open at midnight: median 2,118 (from 995 to 2,789)
  new orders during the next day, in no list until the following night: median 198 (from 91 to 316)
orders placed in the period: 12,378
  hours from the purchase to the first nightly prediction: median 10.4, p90 16.8, longest 26.0 (online: 0, at the purchase)
  share of the promised time gone by then: median 1.9%, p90 4.4%; delivered before their first nightly prediction: 0
  late orders: 359; days from the first prediction to the promised date: online median 18.4, batch median 17.9 (shortest: online 2.0, batch 1.9)
checkout: could a nightly job have the answer ready before the order exists?
  new orders whose every (customer area, seller area) pair an earlier order had: 928 of 12,378 (7.5%)
  pairs seen in the whole history: 93,496; customer areas x seller areas: 14,964 x 2,224 = 33,279,936
```

## Failures and the hybrid

```bash
uv run python labs/122-online-or-batch/failures.py      # starts its own service on port 8122
```

Three runs:

| | Run 1 | Run 2 | Run 3 |
|---|---|---|---|
| no service on the port: ConnectError after (median of 20, `httpx.post`) | 6.38 ms | 6.73 ms | 6.31 ms |
| hung service, timeout 0.3 s: ReadTimeout after (median of 5) | 311 ms | 308 ms | 307 ms |
| hung service, httpx's default timeout: ReadTimeout after | 5,022 ms | 5,022 ms | 5,017 ms |
| crash after 1,000 of 2,604 rows: rows and fingerprint before / after / after a re-run | 2,604, same | 2,604, same | 2,604, same |
| a. normal morning: table (2,604 orders), median | 0.30 ms | 0.28 ms | 0.29 ms |
| a. normal morning: service (142 new orders), median | 8.82 ms | 8.39 ms | 8.44 ms |
| b. no night run: service (2,746 orders), median | 8.86 ms | 8.86 ms | 8.74 ms |
| c. service down: table (2,604), median | 0.27 ms | 0.29 ms | 0.29 ms |
| c. service down: no answer (142), median | 1.26 ms | 0.76 ms | 1.32 ms |

The fingerprint is the same before the crash, after it and after the re-run, inside each run;
it differs from one run of the script to the next (cb3c454f7565, dd693d435669, d4445cf85ba8),
because each run reads the zip positions again and PostgreSQL's parallel sums can change their
last digits ('Which model is the real one? A registry').
