# 0004: Serve the late-delivery model from one FastAPI service that takes raw orders, with worker processes for more traffic and a nightly table for known orders

**Date:** 2026-12-27 · **Status:** accepted · **Iteration:** [Review: ship the first model](../../iterations/phase-11-ship-the-first-model/127-review-ship-the-first-model.md)

## Context

The late-delivery model (scikit-learn: fill holes with the training medians, scale, logistic regression on three inputs: distance, weight, promised days; a 2,042-byte file) is used in two ways. Priya's checkout page must warn a shopper while she pays, so it needs an answer within milliseconds for an order that exists only at that moment. Leo's support team needs, every morning, the open orders most likely to be late. Every answer must say which model version made it, the inputs must be computed exactly as in training, and the service must start even when the model registry (MLflow, 'Which model is the real one? A registry') is down.

Today's traffic is small: a median of 198 new orders a day in the summer of 2018 ('Online or batch?'). Priya now plans to show the warning on product pages while shoppers browse, and asked what it would take to answer **100 requests per second**. The work of one request is calculation in Python, which holds the GIL (global interpreter lock: one thread of a Python process runs Python code at a time), so one process calculates one order at a time ('Threads, processes and async').

## Options

1. **Who computes the three inputs:** the caller sends the three numbers; or the service takes raw facts (zip code areas, purchase time, promised date, item weights) and computes the inputs with the training code; or the service has its own fast code for one order.
2. **How a request runs inside the service:** `async def` (in the event loop, one order after another), or plain `def` (FastAPI's pool of 40 threads).
3. **How to serve more requests per second:** more threads; more worker processes (`uvicorn --workers N`); a faster path for one order; a batch endpoint; a cache of answers; answers computed at night for orders that already exist.
4. **Where the model comes from at start:** refuse to start without the registry; a model file built into the service; the champion from the registry with a local copy of the last champion as the fallback.
5. **Online, batch, or both:** one request per order for everything; a nightly table for everything; both.

## What was measured

| Question | Result | Where |
|---|---|---|
| One request at a time, over HTTP | p50 8.10 ms, p99 9.65 ms, 121 per second; inside: features 4.22 ms, model 1.79 ms, answer 0.12 ms; FastAPI 0.30 ms; outside (network, uvicorn, client) 1.65 ms | 'A prediction service' |
| The service resting 20 ms before each request | p50 18.11 ms, p99 22.11 ms (every step about 2.5 times slower; likely the processor's clock, not proven) | 'A prediction service' |
| 8 requests at once, `async def` against `def` | 146 against 51 per second; p99 59 against 286 ms | 'A prediction service' |
| First request without and with a warm-up | 35 ms against 7.8 ms | 'A prediction service' |
| A hand-written fast path for one order | 0.014 ms against 4.06 ms for the training code; the same inputs today, but a second code; miles, meters and nine other variants of it changed the predictions silently, and only a row-by-row comparison caught all of them | 'One feature, two codes: training-serving skew' |
| Loading the champion | from the registry 1.00 to 1.02 s; from the local copy 0.06 s; MLflow's client against a dead address gave up after 247 s | 'Which model is the real one? A registry' |
| 2,604 open orders of one night | one request each: 20.3 s, 6,456 ms of processor time per 1,000; `/predict/batch`: 0.40 s, 134 ms; nightly batch in one call: 0.009 s, 3.3 ms; a lookup in the table: 0.29 ms | 'Online or batch?' |
| The most requests per second (16 at once) | 1 worker process 151, 2 workers 287, 4 workers 509 | 'Review: ship the first model' |
| 100 requests per second, random arrivals | 1 worker: p50 16.03 ms, p99 48.21 ms (equal gaps: p99 11.90 ms); 2 workers: p99 39.83 ms; 4 workers: p99 41.06 ms; 1 worker at 130 per second: p99 100.74 ms, at 150 the line grew without end | 'Review: ship the first model' |

## Decision

- **One service, raw facts in.** `src/orbit/serving/delivery_service.py` (FastAPI) takes an order as the shop knows it at the purchase and computes the inputs with the training code (`item_rows()`, then `features_from_items()` of `features.py`; the zip map from the same SQL text as training). Requests are checked by Pydantic with `extra="forbid"` and the ranges of `checks.LIMITS`. No second code for any input: a guard test (`tests/test_delivery_consistency.py`) fails if feature logic appears outside `features.py`, and `python -m orbit.serving.delivery_consistency` compares training and served inputs row by row.
- **`POST /predict` is `async def`;** `POST /predict/batch` takes up to 1,000 orders. Nothing that waits may be added to them without `await`.
- **The champion is loaded once, at start,** with `load_in_use()`: a one-second health check of the registry, then the champion; without the registry, the last champion this computer saw (`models/delivery/registry/champion.json`), SHA-256 checked before loading. A warm-up request runs before the service says it is ready. Every answer carries the stamp (model, version, run) and a Server-Timing header with the time of each step.
- **More traffic means more worker processes, never more threads:** `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uvicorn orbit.serving.delivery_service:app --workers N`. The number comes from the capacity estimate N = rate ÷ (151 × 0.5): each worker at most half busy, so random crowds and peaks do not build a line. For 100 requests per second: 1.3, so **2 workers**; for a peak of 200 per second: 2.6, so 3, and we run **4** (measured: p99 36 ms at 200 per second).
- **Known orders are answered from a nightly table.** `python -m orbit.models.delivery.batch` writes `ml.late_delivery_predictions` (day, order, probability, inputs, stamp, time of scoring) in one transaction; Leo's list and the order page read it, and the order page asks the service only for orders the night did not know (the hybrid of 'Online or batch?').
- **Callers keep one open connection, wait at most 0.3 s, and show no warning without an answer.**

## Consequences

- The inputs of the service are the inputs of training by construction; a skew needs someone to break a test first.
- **The training code is the bottleneck of every request:** about 4 ms of the 6.6 ms a worker spends on one order is pandas machinery built for 96,470 rows running on one. One worker takes about 151 requests per second at most.
- More workers add room, not speed: at 100 requests per second, one, two and four workers gave a p99 of 48, 40 and 41 ms, because a worker that rests between requests runs every step more slowly (the service's own time 6.2 ms with one worker, 11.7 ms with four).
- Each worker is a whole Python with the model, the zip map and the libraries: about 305 MB of memory each ('Online or batch?'), and its own copy of anything kept in memory (a cache would be one cache per worker).
- Under load, `/health` waits behind the orders in front of it (54.6 ms with 8 at once, 'A prediction service'): a load balancer that checks it needs a timeout above the p99, or it will take a busy service for a dead one.
- A new champion reaches the service only when its workers restart, and the nightly table only the next night; every answer and every row carries its version, so a mix can be seen.
- The service needs the shop's database at start (the zip map), not afterwards.

## What would make us change it

- **The p99 must fall, not only the rate rise:** make the shared feature code fast for one order inside `features.py`, so that training and serving both get it, and check it with the consistency check. 'One feature, two codes: training-serving skew' showed that the same rules take 0.014 ms in plain Python; the model itself would then be the larger part (1.8 ms).
- **More than one machine can serve:** several copies behind a load balancer, released one at a time ('Serving and safe releases', 'Load test and capacity').
- **A request log shows that the same questions come back:** a cache keyed by the order's facts and the model version ('Drill: an LRU cache'), shared between workers once it pays ('From our own store to Redis').
- **A richer model with inputs that change by the minute** (the seller's queue, a carrier's scan): inputs stored and served by a feature store ('The feature platform').
- **The champion changes often:** reload without a restart, behind a canary ('Canary and blue-green').
