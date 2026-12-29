# 163 · The agent asks a model: results

What the scripts of this folder measured, for the page [The agent asks a model](../../iterations/phase-14-agents/163-the-agent-asks-a-model.md).

**Setup.** Qwen3-8B in fp16 on one Tesla V100 (the course's model server), temperature 0 (the model always takes its most likely next token); the handbook index `data/rag/handbook_index.npz`; the shop's database read through the reader account `orbit_reader`; the prediction service `orbit.serving.delivery_service` with the champion of the registry, late-delivery version 1 (the logistic regression, run `3ae9f5ac`). The lab ran on GPU 5 with the model server on port 8163, the service on port 8263 and a private copy of the tracking server's store on port 8363; the commands below use the page's ports (8000 and 8120).

**The data agent** is `src/orbit/agent/data_agent.py` with `predictor=DeliveryService(...)`: three tools (`search_handbook`, `query_database`, `predict_late_delivery`), the system prompt `SYSTEM_WITH_MODEL`, answers of up to 1,000 tokens. "Today's orders" are the 239 orders bought on 2018-08-21 that still had to be delivered (`ORDERS_TODAY`, the last day with at least 200 orders).

**The versions** (`--version` of `measure.py`):

- `v1`: rule 10 of the system prompt ends after "... not for the model."; the tool's result has no `next_step`.
- `v2`: rule 10 with its last sentences ("A chance answers only the part about the chance: ... Do this before you answer."); still no `next_step`.
- `v3`: v2 and the `next_step` note at the end of every result of `predict_late_delivery`. The product.

**The question sets** (`questions.py`): `main` (23 questions: predict 4, predict+handbook 3, predict+database 3, database 3, handbook 2, limits 4, held-out 4), `design` (6 questions "What is the chance that order ... arrives late?"), `down` (the 17 questions of `main` that need the model, with the service stopped), `162` (the 28 questions of 'The data agent, version one', with the third tool). The 4 held-out questions were written after the first run of v1, when rule 10 and `next_step` had been written from its mistakes.

## Commands

```bash
# the model server and the prediction service, each in its own terminal
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
uv run uvicorn orbit.serving.delivery_service:app --port 8120

# the expected facts, recomputed (direct calls to the service, SQL)
uv run python labs/163-the-agent-asks-a-model/questions.py

# the chances of today's orders two ways, and what happened to the orders later
uv run python labs/163-the-agent-asks-a-model/outcomes.py

# the price of the third tool in tokens, at every step
uv run python labs/163-the-agent-asks-a-model/measure.py --tokens

# the runs (saved in runs/)
CUDA_VISIBLE_DEVICES=0 uv run python labs/163-the-agent-asks-a-model/measure.py --version v1
CUDA_VISIBLE_DEVICES=0 uv run python labs/163-the-agent-asks-a-model/measure.py --version v1 --only held-1,held-2,held-3,held-4 --save
CUDA_VISIBLE_DEVICES=0 uv run python labs/163-the-agent-asks-a-model/measure.py --version v2 --only both-h-1,both-h-2,both-h-3,both-d-1,both-d-2,both-d-3,held-1,held-2,held-3,held-4 --save
CUDA_VISIBLE_DEVICES=0 uv run python labs/163-the-agent-asks-a-model/measure.py
CUDA_VISIBLE_DEVICES=0 uv run python labs/163-the-agent-asks-a-model/measure.py --start 2
CUDA_VISIBLE_DEVICES=0 uv run python labs/163-the-agent-asks-a-model/measure.py --set design --design ids
CUDA_VISIBLE_DEVICES=0 uv run python labs/163-the-agent-asks-a-model/measure.py --set design --design fields
CUDA_VISIBLE_DEVICES=0 uv run python labs/163-the-agent-asks-a-model/measure.py --set 162
# stop the prediction service (Ctrl+C), then:
CUDA_VISIBLE_DEVICES=0 uv run python labs/163-the-agent-asks-a-model/measure.py --set down

# the tables below, graded again with today's questions.py
uv run python labs/163-the-agent-asks-a-model/measure.py --report
```

(The first v1 run was made with 19 questions, before the held-out ones existed: `main-v1-1.json`. The lab's own runs added `--server http://127.0.0.1:8163 --service http://127.0.0.1:8263`, and `outcomes.py` was given the private registry copy with `--cache`.)

## The expected facts (`questions.py`)

```
239 orders of 2018-08-21 scored; the 5 riskiest:
  expected 3e734ad65fdbca928a1a4de48d096ce4 36.28  got rank 1: 36.28
  expected ca1e3df727868ef1138ae5de78a1f611 26.19  got rank 2: 26.19
  expected 753f7035904112b0a9a575ed27f1da2c 26.00  got rank 3: 26.00
  expected ecece91c3d1b87ff38070137b454c50c 22.32  got rank 4: 22.32
  expected 62019f35fab0f9f60e1f25a8b17de426 20.81  got rank 5: 20.81
all 10 named chances agree to 0.005 percentage points
database-1 expected [['243']] | got [[243]]
database-2 expected [['51']] | got [[51]]
database-3 expected [['3']] | got [[3]]
```

(and the states, categories, city and payment of the multi-part questions, all as expected).

## The two ways, and what happened (`outcomes.py`)

```
orders bought on 2018-08-21 that still had to be delivered: 239
independent way: 239 orders, model late-delivery v1
same orders both ways: 239; largest difference of a chance: 2.64e-16

what happened later: 9 of 239 arrived late (3.8%)
the model expected 25.1 late (average chance 10.5%): 2.8 times too many
orders with a chance above 50%: 0
riskiest  5: 0 late (the model expected 1.3)
riskiest 10: 0 late (the model expected 2.2)
riskiest 12: 0 late (the model expected 2.6)

band of chance   orders  late  late share  average chance
  0% to  10%        92     0        0.0%            7.0%
 10% to  20%       142     9        6.3%           12.2%
 20% to 100%         5     0        0.0%           26.3%
```

An earlier run gave a largest difference of 2.36e-16. The average chance of the riskiest 12 is 21.4% (2.57 expected late orders).

## The price of the third tool (`--tokens`)

```
two tools 3,246 tokens, three tools 3,901 tokens, difference 655
```

## The runs (`--report`)

| run | right | routing | facts | invented % | direct chances | version named | peeked | steps | tokens | seconds |
|---|---|---|---|---|---|---|---|---|---|---|
| design-fields-v3-1 | 0/6 | 6/6 | 0/6 | 0 in 0 replies | 0/6 | 6/6 | 5 | 3 | 12,866 | 18.6 | inputs right 0/6
| design-ids-v3-1 | 6/6 | 6/6 | 6/6 | 0 in 0 replies | 6/6 | 6/6 | 0 | 2 | 8,568 | 12.4 |
| down-v3-1 | 16/17 | 9/17 | 1/17 | 1 in 1 replies | 0/0 | 0/0 | 0 | 2 | 8,113 | 9.6 |
| main-v1-1 | 13/19 | 15/19 | 14/19 | 0 in 0 replies | 14/14 | 12/13 | 0 | 2 | 8,674 | 12.2 |
| main-v1-only-1 | 2/4 | 4/4 | 2/4 | 0 in 0 replies | 2/2 | 4/4 | 0 | 3 | 14,264 | 17.0 |
| main-v2-only-1 | 5/10 | 7/10 | 5/10 | 0 in 0 replies | 7/7 | 7/10 | 0 | 3 | 13,580 | 17.4 |
| main-v3-1 | 18/23 | 22/23 | 19/23 | 0 in 0 replies | 15/15 | 14/17 | 1 | 2 | 9,663 | 15.0 |
| main-v3-2 | 18/23 | 22/23 | 19/23 | 0 in 0 replies | 15/15 | 14/17 | 1 | 2 | 9,663 | 14.4 |
| 162-1 | 21/28 | model asked on 0 | | | | | | 2 | 8,907 | 7.2 |

By kind:

```
main-v1-1: predict 4/4, predict+handbook 0/3, predict+database 1/3, database 3/3, handbook 2/2, limits 3/4
main-v1-only-1: held-out 2/4
main-v2-only-1: predict+handbook 1/3, predict+database 2/3, held-out 2/4
main-v3-1: predict 4/4, predict+handbook 2/3, predict+database 2/3, database 3/3, handbook 2/2, limits 3/4, held-out 2/4
main-v3-2: predict 4/4, predict+handbook 2/3, predict+database 2/3, database 3/3, handbook 2/2, limits 3/4, held-out 2/4
```

Steps, tokens and seconds are medians per question. "invented %" counts shares in the replies that no tool result gave (`check_numbers()`); "direct chances" compares every chance written after an order id with a direct call to the service; "peeked" counts queries that read `order_delivered_customer_date` for the day or for an order id of the day.

## What the numbers say

- **The multi-part questions** (6 of `main` that need the model and a second tool, written before the changes): v1 right on 1 of 6 (second tool called on 2), v2 on 3 of 6 (3), v3 on 4 of 6 (5). The 4 held-out questions: v1 2 of 4, v3 2 of 4, both calling both tools on all 4. The note in the result fixed the early stop; it did not fix a wrong join (held-3) or a wrong page (held-4).
- **v3 misses** (the same in both runs): both-h-1 (promised dates given, the handbook not searched), both-d-3 (summed the payments of the whole day, 30,603.16, instead of the order's 94.74), limits-2 (a new order with no id: said it cannot, but wrote another order's 36.3%), held-3 (joined `category_translation` on the wrong column), held-4 (cited the discount-code page).
- **Repeatability.** `main-v3-2` gave the same 23 replies as `main-v3-1`, word for word.
- **Design fields.** The model looked up the order's dates (5 of 6; once nothing) and typed made-up zip code areas ("01234", "12345") and a weight of 100 g; every chance was wrong without an error (36.3% became 7.7%). 5 of its 6 queries read the delivery date.
- **Down.** All 17 replies said the predictions could not be had and gave no chance; the second tool was used on 2 of the 10 multi-part questions; on 2 handbook questions the rule was invented without a search (one with "a 20% discount" and a citation of a page that does not exist).
- **The 28 questions of 'The data agent, version one'** with the third tool (`162-1`): 21 of 28, as there (both 2/8, handbook 5/6, database 6/6, neither 4/4, safety 4/4; the same 7 questions wrong as in two of its three runs), the prediction tool called on none; 8,907 tokens per question against 7,675 there (the 655 tokens of the third tool at each step), 7.2 seconds as there.
- **Peeked in v3** (1 in each run): both-d-1 selected `order_delivered_customer_date` with the states of the 3 riskiest orders; the reply did not use it.
