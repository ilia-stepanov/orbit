# Results: A prediction service

Every number on the page of 'A prediction service' comes from the runs below, made on this
server on 2026-12-27: Python 3.12.16, FastAPI 0.168.3, Pydantic 2.14.4, uvicorn 0.58.0,
httpx 0.29.0, scikit-learn 1.10.0, pandas 3.1.2, NumPy 2.5.5; 80 logical CPUs (Intel Xeon
E5-2698 v4, clock 1.2 to 3.6 GHz, frequency setting `schedutil`), shared with other programs.
No graphics card. Each script only reads the shop's database (the zip map, once at start).

The service ran with the champion from the registry (version 1, run
0a7fbad35f0b45e7ad00ce86c0c52c43, model file SHA-256 8381ae64...):

```bash
export MLFLOW_TRACKING_URI=http://127.0.0.1:5050     # the tracking server of 'Which model is the real one? A registry'
uv run uvicorn orbit.serving.delivery_service:app --port 8120
```

Every load-test row is the median of three runs; the three values are in brackets. Times in
milliseconds (ms). "First" is the first request of a run, reported apart; the percentiles are
over the other requests (1,999 of 2,000, or 499 of 500). The parts come from the service's
Server-Timing header: "ours" = features + model + answer, "FastAPI" = app - ours, "outside" =
what the client measured - app.

## One request at a time

```bash
uv run python labs/120-a-prediction-service/load_test.py                     # POST /predict
uv run python labs/120-a-prediction-service/load_test.py --path /health
uv run python labs/120-a-prediction-service/load_test.py --new-connections   # httpx.post, new client each time
uv run python labs/120-a-prediction-service/load_test.py --stdlib            # http.client instead of httpx
uv run python labs/120-a-prediction-service/load_test.py --path /health --stdlib
```

| Run | p50 | p90 | p99 | Slowest | Per second | Features | Model | Answer | FastAPI | Outside |
|---|---|---|---|---|---|---|---|---|---|---|
| `/predict` | 8.10 [8.10, 8.10, 8.10] | 8.40 | 9.65 [10.79, 9.65, 9.60] | 49.16 [49.16, 50.04, 47.98] | 121 | 4.22 | 1.79 | 0.12 | 0.30 | 1.65 |
| `/health` | 2.24 [2.25, 2.24, 1.56] | 2.27 | 2.72 | 36.18 [37.55, 36.18, 16.00] | 478 | | | | 0.22 | 2.01 |
| `/predict`, new connections | 13.18 [26.95, 13.18, 13.17] | 17.08 | 21.36 | 49.62 | 70 | 4.23 | 1.80 | 0.12 | 0.23 | 6.79 |
| `/predict`, http.client | 7.18 [7.18, 7.21, 6.86] | 7.41 | 8.36 [10.86, 8.36, 8.03] | 16.44 | 137 | 4.22 | 1.81 | 0.12 | 0.23 | 0.79 |
| `/health`, http.client | 0.99 [1.07, 0.99, 0.76] | 1.14 | 1.24 | 3.33 | 969 | | | | 0.14 | 0.85 |

`/predict`, mean 8.22 ms. The first request of each run: 21.31, 21.95, 23.94 ms.

The slowest request of every httpx run with 2,000 requests held one collection of generation 2 of
the load script's own garbage collector: `/predict` at request 685, 685, 683 (41.05, 41.92,
39.85 ms of it); `/health` at request 689 or so (35.37, 34.27, 14.41 ms). The next slowest were
requests 1 to 4 in every `/predict` run (14.3 to 17.6 ms, every step of ours slower), and once
request 395 (17.18 ms). No http.client run had a generation 2 collection.

## A rest before each request

```bash
uv run python labs/120-a-prediction-service/load_test.py --requests 500 --pause 0    # and 5, 20, 50
```

| Rest (ms) | p50 | p99 | Slowest | Features | Model | Answer | FastAPI | Outside |
|---|---|---|---|---|---|---|---|---|
| 0 | 8.16 [8.16, 8.16, 8.13] | 10.93 [10.93, 13.42, 9.52] | 13.34 | 4.24 | 1.81 | 0.12 | 0.30 | 1.66 |
| 5 | 12.11 [8.01, 12.11, 12.58] | 14.60 [11.11, 14.85, 14.60] | 18.32 | 6.72 [4.11, 6.72, 6.98] | 2.87 | 0.20 | 0.48 | 1.72 |
| 20 | 18.11 [18.11, 18.11, 17.91] | 22.11 [22.16, 21.52, 22.11] | 27.03 | 10.43 | 4.47 | 0.31 | 0.58 | 2.30 |
| 50 | 18.12 [18.12, 18.13, 18.12] | 23.40 [23.40, 22.52, 26.84] | 27.28 | 10.43 | 4.47 | 0.31 | 0.58 | 2.32 |

The rest is not part of the timed request. The likely cause, the processor lowering its clock
and sleeping while idle, was not measured directly.

## Many requests at once

```bash
uv run python labs/120-a-prediction-service/load_test.py --concurrency 8      # and 32
# the other two ways, from the lab's copy of the service:
uv run uvicorn variants:app --app-dir labs/120-a-prediction-service --port 8120
uv run python labs/120-a-prediction-service/load_test.py --path /predict-def               # and --concurrency 8
uv run python labs/120-a-prediction-service/load_test.py --path /predict-def-one-at-a-time --concurrency 8
```

| `/predict` as | At once | p50 | p99 | Slowest | Per second | Features | Model | FastAPI | Outside |
|---|---|---|---|---|---|---|---|---|---|
| `async def` | 8 | 54.14 [54.14, 54.32, 53.92] | 58.55 | 118.71 | 146 [146, 146, 147] | 4.29 | 1.78 | 0.23 | 47.72 |
| `async def` | 32 | 215.37 [215.69, 215.28, 215.37] | 223.75 | 248.71 | 148 | 4.21 | 1.78 | 0.23 | 208.98 |
| `def` | 1 | 9.58 [9.58, 9.42, 9.59] | 12.68 | 34.36 | 103 | 4.12 | 1.76 | 1.39 | 2.22 |
| `def` | 8 | 154.12 [155.34, 154.12, 140.57] | 285.67 [285.67, 298.96, 245.53] | 345.47 | 51 [51, 51, 57] | 31.96 [32.06, 31.96, 25.81] | 6.32 | 78.15 | 14.60 |
| `def` + lock | 8 | 138.93 [155.01, 136.94, 138.93] | 225.86 | 278.12 | 57 [52, 58, 57] | 11.20 | 4.64 | 97.18 | 22.08 |

With several requests at once, "outside" also holds the time a request waits in line before the
app starts on it.

`/health` while 8 clients kept `/predict` busy (8 clients with 4,000 requests; `/health` with 500
requests, started 2 s later, one at a time):

| `/predict` as | `/health` p50 | `/health` p99 | `/predict` per second meanwhile |
|---|---|---|---|
| `async def` | 54.60 [54.56, 54.66, 54.60] | 58.71 | 145 |
| `def` | 20.20 [18.85, 21.45, 20.20] | 80.67 [93.10, 80.67, 78.32] | 54 |

## The cold start

```bash
uv run python labs/120-a-prediction-service/cold_start.py
```

Three fresh starts each way (port 8122, requests with http.client):

| | Ready after | First `/predict` | Of it, the model | New modules in it | Second `/predict` |
|---|---|---|---|---|---|
| without warm-up | 2.60 s [2.66, 2.58, 2.60] | 35.02 ms [35.46, 34.44, 35.02] | 28.3 ms [28.29, 27.74, 28.42] | 32 | 7.28 ms |
| with warm-up | 2.63 s [2.74, 2.63, 2.60] | 7.82 ms [8.82, 7.82, 7.72] | 1.9 ms [2.10, 1.91, 1.85] | 0 | 7.26 ms |

The champion from the registry loaded in 0.77 to 1.07 s; the zip map (19,015 areas) in 0.24 s.

## The steps inside, without HTTP

```bash
uv run python labs/120-a-prediction-service/steps.py
```

Part 1, each step 2,000 times; the median of each run, and the median of the three:

| Step | Runs | Median |
|---|---|---|
| a. JSON text to dicts | 0.002, 0.002, 0.002 | 0.002 |
| b. check against `Order` | 0.023, 0.023, 0.025 | 0.023 |
| c. one thread pool hop (not used: `/predict` is `async def`) | 0.082, 0.064, 0.064 | 0.064 |
| d. `item_rows()` | 0.269, 0.278, 0.270 | 0.270 |
| e. `features_from_items()` | 3.521, 3.781, 3.547 | 3.547 |
| f. the model | 1.709, 1.782, 1.718 | 1.718 |
| g. the answer objects | 0.114, 0.116, 0.116 | 0.116 |
| h. check the answer, to JSON text | 0.007, 0.008, 0.007 | 0.007 |
| sum of b and d to h | 5.643, 5.989, 5.683 | 5.683 |
| `score()` as a whole | 5.768, 6.142, 5.805 | 5.805 |

Part 2, the whole path 10,000 times in a row: p50 5.89 [5.87, 6.24, 5.89], p99 6.14 [6.12,
8.57, 6.14], p99.9 6.91 [6.91, 9.07, 6.83], slowest 9.06 [9.06, 10.79, 8.92]. Collections of the
garbage collector in every run: 17 of generation 0, 2 of generation 1, none of generation 2, the
longest 0.07 to 0.10 ms; none in the 20 slowest runs.

## The tests

```bash
uv run pytest -q tests/test_delivery_service.py
```

28 passed with the shop's database (about 9 s); 27 passed and 1 skipped without it.
