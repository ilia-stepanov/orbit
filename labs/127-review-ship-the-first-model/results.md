# Results: Review: ship the first model

The numbers of the design exercise on the page of 'Review: ship the first model', measured on
this server on 2026-12-27 (Python 3.12.16, FastAPI 0.168.3, uvicorn 0.58.0, httpx 0.29.0,
scikit-learn 1.10.0; 80 logical CPUs, shared with other programs, but quiet during these runs:
load average about 0.1 before the first run). No graphics card.

**The service** was the late-delivery service of 'A prediction service', unchanged, built by
its own `create_app()` with the champion loaded by `load_in_use()` from a local copy (the
registry's file of version 1, run 0a7fbad35f0b45e7ad00ce86c0c52c43, SHA-256 8381ae643db5ad21...,
the same file as on that page); the zip map was read once at start from the shop's database
(only reading). These runs used port 8127; on your computer the page uses port 8120 and the
service as you start it:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run uvicorn orbit.serving.delivery_service:app --port 8120 --workers 1   # then 2, then 4
```

`OPENBLAS_NUM_THREADS=1` and `OMP_NUM_THREADS=1` keep each worker process from starting 64 math
threads ('Online or batch?'). With `--workers N`, uvicorn starts N worker processes (with the
spawn start method: each imports the code and loads the model and the zip map itself).

Each row below is the median of three runs (the three p99 values are in brackets).

## How many requests per second at most (closed loop)

The load script of 'A prediction service', 16 requests on their way at once, 2,000 requests:

```bash
uv run python labs/120-a-prediction-service/load_test.py --concurrency 16
```

| Worker processes | Requests per second (3 runs) | Median |
|---|---|---|
| 1 | 150, 152, 151 | **151** |
| 2 | 287, 287, 257 | **287** |
| 4 | 509, 520, 477 | **509** |

Inside the service, the steps stayed the same as on that page: features 4.1 to 4.3 ms, the model
1.7 to 1.8 ms per request.

## At a fixed rate (open loop)

```bash
uv run python labs/127-review-ship-the-first-model/at_a_rate.py --rate 100
uv run python labs/127-review-ship-the-first-model/at_a_rate.py --rate 100 --even
```

20 seconds per run, random gaps between requests (a Poisson process, seed 127) unless "equal
gaps"; the first 100 requests are left out of the percentiles; the latency is timed from each
request's planned moment. "app" is the median of the service's own time per request
(Server-Timing). "Client" is how busy the sending script kept its own processor.

| Workers | Rate (per second) | p50 (ms) | p90 (ms) | p99 (ms) [3 runs] | Mean (ms) | Slower than 50 ms | app (ms) | Client |
|---|---|---|---|---|---|---|---|---|
| 1 | 100, equal gaps | 8.86 | 9.43 | 11.90 [11.88, 11.90, 14.88] | 8.97 | 0.0% | 6.42 | 0.16 |
| 1 | 50 | 18.71 | 36.30 | 54.92 [54.55, 54.92, 56.56] | 22.44 | 1.9% | **10.03** | 0.19 |
| 1 | 100 | 16.03 | 30.85 | **48.21** [50.22, 44.61, 48.21] | 18.76 | 0.9% | 6.20 | 0.37 |
| 1 | 130 | 30.47 | 66.19 | **100.74** [100.90, 100.74, 98.28] | 36.39 | 23.8% | 6.26 | 0.45 |
| 1 | 150 | 389.28 | 490.01 | 754.85 [561.73, 754.85, 1,034.01] | 348.15 | 98.3% | 6.32 | 0.36 |
| 2 | 100 | 16.75 | 25.12 | 39.83 [39.38, 45.46, 39.83] | 17.82 | 0.6% | 7.69 | 0.38 |
| 2 | 200 | 25.72 | 38.92 | 55.91 [55.91, 62.57, 47.24] | 26.39 | 2.4% | 6.38 | 0.44 |
| 2 | 250 | 17.77 | 56.89 | 78.07 [79.01, 60.38, 78.07] | 26.36 | 14.6% | 6.30 | 0.46 |
| 4 | 100 | 19.29 | 27.02 | 41.06 [44.68, 41.06, 37.32] | 20.50 | 0.6% | **11.72** | 0.39 |
| 4 | 100, a new connection per request | 22.46 | 34.30 | 54.34 [57.76, 54.34, 49.11] | 24.13 | 1.6% | 13.76 | 0.46 |
| 4 | 200 | 13.10 | 21.46 | 35.55 [30.43, 39.29, 35.55] | 14.67 | 0.2% | 6.62 | 0.49 |

What the rows say:

- **Random arrivals cost more than the work.** At 100 per second on one worker, equal gaps
  gave p99 11.90 ms and random gaps 48.21 ms: the same work, but requests that arrive in little
  crowds wait in line for each other.
- **Near the limit, the line explodes.** One worker takes at most about 151 per second. At 130
  per second (86% of it) the p99 was about 101 ms and one answer in four took longer than 50
  ms; at 150 per second the line grew for the whole run (p50 389 ms).
- **A resting worker is slower.** At 50 per second the service's own time was 10.03 ms against
  6.20 ms at 100 per second, and with four workers at 100 per second (about 25 per second
  each) 11.72 ms: the effect 'A prediction service' found when the service rested between
  requests (the likely cause is the processor lowering its clock; not proven here either). So
  more workers did not make answers faster at 100 per second (p99 48, 40 and 41 ms with 1, 2
  and 4 workers); they made room for more requests (4 workers at 200 per second: p99 36 ms).
- **New connections did not help.** With four workers, opening a new connection for every
  request (as many different shoppers would) was slower than reusing kept connections (p99
  54 against 41 ms), and the four workers shared the work (17 to 31 s of processor time each
  during those runs), so the kept connections were not piling the requests onto one worker.

## A run that measured the client, not the service

The same script at 400 per second with four workers (one run, stopped during the second):

```text
8,000 requests to /predict at 400 per second (random gaps), 20 s
  sent at 387.5 per second; status not 200: 0
  after the first 100: p50 39500.67 ms, p90 67534.32 ms, p99 76425.36 ms, max 81343.81 ms (mean 36002.76 ms)
  answers slower than 50 ms: 7,766 of 7,900 (98.3%)
  the service's own time (app), median: 34.57 ms
  this script: lag p99 409.17 ms, worst 449.86 ms, cores busy 1.00 (near 1.0 would mean the client is the bottleneck)
```

The script kept its one processor busy all the time (cores busy 1.00) and sent its requests up
to 450 ms late: one Python program with httpx cannot send 400 requests per second. The number
is the client's limit, so it is not on the page as a fact about the service. A test at that
rate needs several sending processes or a load tool built for it ('Load test and capacity').
