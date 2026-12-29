# 0006: The late delivery rate is counted in the month of the delivery, and a month is a half-open range

**Date:** 2026-12-29 · **Status:** accepted · **Found on:** [The data agent, version one](../../iterations/phase-14-agents/162-the-data-agent-version-one.md), traced on [See what the agent did: tracing](../../iterations/phase-14-agents/164-see-what-the-agent-did-tracing.md), left open on [Review: agents](../../iterations/phase-14-agents/165-review-agents.md)

## Context

The data agent answered "Did we keep our delivery promise last month?" with **393 late of 6,351 delivered (6.19%)**. The handbook page *How Orbit defines its numbers* (`docs/handbook/definitions-of-numbers.md`) counts the late delivery rate "in the **month of the delivery**", which gives **553 late of 8,314 delivered (6.65%)** for August 2018.

The trace showed the wrong step: the search returned the right definition, and the next query filtered on `order_purchase_timestamp`. The cause was the data dictionary (`src/orbit/text_to_sql/data_dictionary.toml`, the description of the database that every SQL prompt reads at every step): it said "the day of an order is `order_purchase_timestamp::date`" and nothing about which month a delivery belongs to. Two sources described one number differently, and the one read at every step won. A ninth rule in the agent's prompt did not change the score (21 of 28 both times).

The dictionary is shared by the whole text-to-SQL assistant of the phase 'Ask the data', so a change to it must pass that phase's exam before and after.

## What changed

1. **The dictionary's definition "delivery and late"** gained one sentence: the late delivery rate of a period counts the orders **delivered** in that period, with both the late deliveries and the delivered orders dated by `order_delivered_customer_date::date`, the month of the delivery, not of the purchase. Its `source` now names the handbook page. "The day of an order is its purchase date" stays as it was, for order counts and revenue.
2. **The definition "months and weeks"** gained the half-open range: a month is filtered as day >= its first day AND day < the first day of the next month. With the first change alone, the agent counted the right month but wrote `BETWEEN '2018-08-01' AND '2018-09-01'`, which includes September 1st: 559 late of 8,320 instead of 553 of 8,314. The rule comes from 'Time, dates and missing days', which teaches a day as a half-open range.
3. **The data agent's SQL tool** (`period_notes()` in `src/orbit/agent/data_agent.py`) sends back a query whose date filter reaches the first day of the next month (`BETWEEN ... AND '2018-09-01'`, or `<= '2018-09-01'`) as bad arguments, with the fix. A note beside the result was tried first: the model ignored it and answered 87 of 6,097 for July (the right count is 78 of 5,839). As an error, the model rewrote the query and got 78 of 5,839. This follows 'When tools fail': an actionable error gets repaired, a remark does not.

## What was measured

Qwen3-8B on one V100 (GPU 1), temperature 0, the model server of 'Serve the model as an API'. The exam ran on a fresh copy of the shop's database with the visits and contacts tables (`orbit_p10`, made with `CREATE DATABASE ... TEMPLATE orbit`, then `orbit.data.visits` and `orbit.data.contacts`); all 87 verified answers of the question library came out the same as in the exam's result cache before the run, so the copy was the same data. The copy was dropped afterwards.

| Check | Before | After | Verdict |
|---|---|---|---|
| The phase-10 exam, the product's prompt `shots-embed-3-hints`, strict | 11 of 44 | 10 of 44 | 1 better (`longest_streaks`), 2 worse (`events_on_another_date_in_utc`, `library_half_of_revenue`), sign test p = 1.000: no real difference |
| The same exam, lenient | 13 of 44 | 12 of 44 | |
| The same generated SQL | | 20 of 44 | the new text of the prompt moves the model's choices on unrelated questions |
| The same prompt and today's code, old dictionary | 11 of 44 | | the 74 cached replies were reused (same prompt hash, 15747c7ebc64): the difference comes from the dictionary alone |
| The data agent on the 28 questions of 'The data agent, version one' | 21 of 28 | 22 of 28 | |
| "Did we keep our delivery promise last month?" | 393 of 6,351 (6.19%) | 553 of 8,314 (6.65%) | fixed |
| "What was our late delivery rate in July 2018 ...?" | right | right, after one repaired query (78 of 5,839) | |
| "... to the Northeast region of Brazil last month?" | right | wrong: counted by the delivery month, but listed four states of the North region (AC, AP, AM, TO) as the Northeast | a new mistake, not about months |
| Rows written in the shop's tables | 0 | 0 | |
| Median tokens per question | 7,675 | 7,840 | |

The two exam questions that went from right to wrong are not about dates of deliveries or month ranges: one compares the UTC day of an event with the shop's day (the earlier pass was a strange query that happened to give the right count), the other is a running total that broke on GROUP BY.

Commands (GPU 0 and port 8000 on the owner's machine):

```bash
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
POSTGRES_DB=orbit_p10 uv run python -m orbit.evals.sql_exam run --name shots-embed-3-hints-delivery-month --variant shots-embed-3-hints
uv run python -m orbit.evals.sql_exam compare shots-embed-3-hints shots-embed-3-hints-delivery-month
uv run python labs/162-the-data-agent-version-one/measure.py --system agent-sql --only <the 28 ids>   # printed, not saved
uv run python -m orbit.agent.data_agent --no-model --steps "Did we keep our delivery promise last month?"
```

The report is `evals/reports/sql-exam-shots-embed-3-hints-delivery-month.json` (prompt hash 4f9a9aca3fe8). The runs of `labs/162-the-data-agent-version-one/runs/` are the page's, made before this change, and were not replaced.

## Decision

- **Keep the change.** The definition the handbook gives is now the one the database description gives too. The exam did not get measurably worse (p = 1.000), and the agent's answers about late deliveries now follow the handbook.
- **The pages of 'Ask the data' and 'From chat to agent' keep the numbers they measured**, with the dictionary of their time: "11 of 44" on the exam, 6.19% on the promise question. Their commands now give the numbers above.

## Consequences

- Every SQL prompt that carries the definitions is 94 tokens longer: the definitions block grew from 817 to 911 tokens (Qwen3's tokenizer, `schema_context.qwen_counter()` on the `- term: rule` lines of the old and the new dictionary).
- A question that really means a period ending on the first day of a month gets one extra step in the data agent: the model must write it as day < the day after.
- The Northeast question shows the next gap: the dictionary does not say which states make up each region of Brazil. That is a fact for the dictionary, not for the model's memory.

## What would change the decision

- **A run of the exam where the change costs questions for a reason**, a sign test that says the difference is real, with the lost questions about dates. Then the wording of the rule is the problem, not the rule.
- **One place that defines each number once** ('Define a number once: the semantic layer', in the phase 'Pipelines on a schedule'): the late delivery rate then comes from that layer, and the dictionary and the handbook point to it instead of repeating it.
