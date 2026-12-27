# Design: the late-delivery service at a hundred requests per second

Started in iteration 127, *Review: ship the first model*. This is a **performance design**, not a new model: the model and the service exist ('A prediction service'), and the question is what it takes to answer 100 requests per second. So the steps are not the seven of [the template](template.md) but the five of a capacity question: requirements, the capacity estimate, what to measure first, the bottleneck, what to change. The template's last parts (risks, questions they may ask) stay.

The parts in plain text are facts measured in the course, each with the page it comes from. The parts in *italics* are yours to fill. Mark your own guesses *assumed*. Numbers from this iteration's lab are in [`labs/127-review-ship-the-first-model/results.md`](../../labs/127-review-ship-the-first-model/results.md). Do not read **A model answer** at the end before you have written yours.

## 0. The goal in one sentence

- **Who asked, and why:** Priya, head of the shop: the warning "this parcel will probably arrive late" on product pages while shoppers browse, not only at checkout.
- **The number:** 100 requests per second.
- **Today:** a median of 198 new orders a day in the summer of 2018 ('Online or batch?'): about one every seven minutes. 100 per second is a different service, not a small change.
- *Your sentence: "the service must answer ___ requests per second, with a p99 under ___ ms, at the busiest ___ of the day."*

## 1. Requirements

_The questions you ask before any estimate. Each answer changes the design._

- **Is 100 per second the average, or the busiest minute?** *assumed: ...* (Black Friday 2017 had 1,176 orders against about 222 on a normal day of 2018, more than five times as many: 'From a business goal to an ML task'.)
- **How fast must the answer be, and for which share of requests?** *p50 and p99 targets, and why (the page waits for it, or loads it later?)*
- **What happens without an answer?** The rule of 'Online or batch?': wait at most 0.3 s, then show no warning. *Is that still right on a product page?*
- **How many different questions?** *Does the same product page for the same customer area come back often? (If yes, a cache helps; if each request is new, it does not.)*
- **Which orders already exist?** Orders already placed are in the nightly table ('Online or batch?'); only questions about orders that do not exist yet need the service.
- **What may it cost?** *Cores, memory, machines.*

## 2. The capacity estimate

The words, each with the number measured for our service:

| Word | Meaning | Our number | Where |
|---|---|---|---|
| service time S | the time one worker process is busy with one request | about 6.6 ms (1 ÷ 151 per second); the service's own part 6.2 ms: features 4.1, model 1.7, answer 0.1, FastAPI 0.3 | 'A prediction service', this lab |
| capacity μ of one worker | the most requests per second one process can answer | 151 per second (closed loop, 16 at once) | this lab |
| arrival rate λ | requests per second that arrive | 100 per second | Priya |
| utilization ρ | the share of time a worker is busy: ρ = λ ÷ (N × μ) | one worker at 100 per second: 100 ÷ 151 = 0.66 | |
| two and four workers | the most per second | 287 and 509 | this lab |

The formulas, with ours:

- **Workers needed:** N = λ ÷ (μ × ρ_target). With every worker at most half busy (ρ_target = 0.5): 100 ÷ (151 × 0.5) = 1.32, so **2**. *Your ρ_target and why: ...*
- **Time in the system, rough rule:** time ≈ S ÷ (1 − ρ). One worker at 100 per second: 6.6 ÷ (1 − 0.66) = 19.4 ms; measured mean 18.76 ms. At 130 per second: 6.6 ÷ (1 − 0.86) = 47 ms; measured mean 36.39 ms (the rule is pessimistic for work that always takes about the same time).
- **Memory:** about 305 MB per worker process ('Online or batch?'). *For your N: ...*
- **Cores:** one busy core per worker at full load. *For your N, on a shared server: ...*

## 3. What to measure first

_Before changing anything. Write what you would look at, and why._

- **Per step, from the service itself:** the Server-Timing header already splits every answer into features, model, answer and app; the load script splits the rest into FastAPI and outside ('A prediction service').
- **At the real arrival pattern:** shoppers arrive at random moments, not one after another. One worker at 100 per second: equal gaps p99 11.90 ms, random gaps p99 48.21 ms (this lab).
- **p50 and p99 apart:** *what each one tells you.*
- **The client:** the slowest request of 'A prediction service' was the load script's own garbage collector; at 400 per second this lab's script itself was the limit (cores busy 1.00).
- *What else: ...*

## 4. The bottleneck

- **Facts:** one process calculates one order at a time (the GIL: 'Threads, processes and async'); of the 6.2 ms inside the service, 4.1 ms is the training code's feature step for one order, run with machinery built for 96,470 rows ('A prediction service').
- *Your sentence: "the bottleneck is ___, because ___; the second one is ___."*

## 5. What to change, in order, with the cost of each

_For each: what it changes, what it costs, how you would check it._

1. **More worker processes** (`uvicorn --workers N`, with `OPENBLAS_NUM_THREADS=1`): *...*
2. **A faster feature step for one order, in the shared code:** *...*
3. **`/predict/batch` for callers that ask about many orders at once:** *...*
4. **A cache of answers:** *...*
5. **Answers computed at night for orders that already exist:** *...*
- **Not this:** *which change would make it worse, and the number that says so (hint: the thread pool).*

## 6. How you would know it worked

- **The test:** `labs/127-review-ship-the-first-model/at_a_rate.py --rate 100` (and the busiest rate) against the changed service, three runs, medians, the same seed.
- *Your pass line: p99 under ___ ms at ___ per second, with ___ workers.*

## 7. What to watch after the launch

- *The numbers on the dashboard (rate, p50, p99, errors and timeouts, utilization per worker, the model version in the answers) and what would wake Olu at night.*

## The decision record in five lines

_Write it before you read [docs/decisions/0004-late-delivery-service-on-raw-orders.md](../../docs/decisions/0004-late-delivery-service-on-raw-orders.md)._

- **Context:** *...*
- **Decision:** *...*
- **Alternatives considered, with the number that decided:** *...*
- **Consequences, the bad ones too:** *...*
- **What would make us change it:** *...*

## Risks and trade-offs

_Two or three, each in four parts: decision, alternative, evidence, limit._

## Questions they may ask

- Why not threads? *...*
- Why do four workers not answer faster than one at 100 per second? *...*
- What happens at 150 per second on one worker? *...*
- Why not let the caller send the three numbers? *...*
- The service is slow only for some requests. Where do you look? *...*

## A model answer

*Read only after you have written yours.*

- **Requirements, assumed:** 100 per second is the busiest minute of a normal evening, 200 on Black Friday; p99 under 50 ms, because the warning loads after the product page; no answer within 0.3 s means no warning; most questions are new (each shopper, product and day differs), so a cache is not counted on until a request log says otherwise.
- **Estimate:** one worker takes 151 per second at most, so 100 per second would keep it 66% busy, and random arrivals already push its p99 to 48 ms (measured), at the edge of the target, with no room for a peak: 130 per second gave p99 101 ms, 150 per second a line that never ends. With every worker at most half busy: 2 workers for 100 per second, 3 for 200; run 4 (measured at 200 per second: p99 36 ms), about 1.2 GB of memory and four cores.
- **Measure first:** the arrival pattern (open loop, not one request after another), p50 and p99 apart, Server-Timing per step, the client's own load.
- **The bottleneck:** processor time per request in one process, and inside it the feature step: 4.1 of the 6.2 ms.
- **Changes in order:** (1) workers: cheap and measured, about 1.9 times the rate with 2, 3.4 times with 4; they do not make one answer faster (four workers at 100 per second: p99 41 ms, because each one rests between requests and runs more slowly). (2) The feature step made fast for one order in `features.py`, the one code for training and serving, guarded by the consistency check: it attacks two thirds of the work; its cost is careful work in shared code, and a risk of skew if anyone does it as a second code. (3) `/predict/batch` for a page that shows twenty products: one request instead of twenty ('Online or batch?': 134 against 6,456 ms of processor time per 1,000). (4) Orders that exist come from the nightly table (0.29 ms a lookup) and never reach the service. (5) A cache only after a request log shows repeats; its key holds the order's facts and the model version, and it is one cache per worker. Not threads: FastAPI's thread pool answered 51 per second against 146.
- **Watch:** rate, p50, p99, timeouts, utilization per worker, the version in the answers; the health check's timeout above the p99, because `/health` waits behind the queue.
- **The decision record:** [0004](../../docs/decisions/0004-late-delivery-service-on-raw-orders.md).
