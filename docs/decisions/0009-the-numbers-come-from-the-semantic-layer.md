# 0009: Orbit's key numbers are defined once, in a semantic layer next to the dbt models, and the SQL assistant reads them from there

**Date:** 2026-12-30 · **Status:** accepted · **Made on:** [Define a number once: the semantic layer](../../iterations/phase-15-orchestration-dbt/176-define-a-number-once-the-semantic-layer.md) · **Follows:** [0006](0006-late-delivery-rate-by-the-month-of-delivery.md)

## Context

Two teams reported two "active customers" for the same day, 2018-09-01: 6,154 (anyone who ordered in the last 30 days) and 18,288 (an order that was not canceled in the last 90 days, the rule of the handbook page *How Orbit defines its numbers*). Both queries were correct; the word hid two definitions. The same disease had already reached the SQL assistant: decision 0006 found that the data dictionary (`src/orbit/text_to_sql/data_dictionary.toml`, read in every prompt) and the handbook described the late delivery rate in two ways, and fixed it by copying the handbook's rule into the dictionary. Its follow-up asked for one place that defines each number once, which the dictionary and the handbook point to instead of repeating it.

## What changed

1. **A mart [`fact_orders`](../../warehouse/models/marts/fact_orders.sql)**: one row per order (99,441), with the person, status, state, purchase, delivery and promised days, `is_delivered`, `is_late`, `items`, `item_revenue` and `freight`; an enforced contract with `order_id` as primary key.
2. **The semantic layer [`warehouse/models/marts/_semantic_layer.yml`](../../warehouse/models/marts/_semantic_layer.yml)**, in dbt 1.12's format: one semantic model (`fact_orders`, entities `order` and `customer`, counted on `purchase_date` by default) and eleven metrics: `orders`, `revenue`, `gmv`, `orders_not_canceled`, `customers`, `customers_not_canceled`, `delivered_orders` and `late_deliveries` (both counted on `delivered_date`, decision 0006's rule), `late_delivery_rate` and `average_order_value` (ratios), `active_customers` (cumulative, 90 days). `dim_date` is declared as the time spine in `_marts.yml`, which `dbt parse` requires for metrics.
3. **A compiler and checker [`src/orbit/pipelines/semantic.py`](../../src/orbit/pipelines/semantic.py)**: reads the file (PyYAML, already installed with dbt), writes the SQL for a request (metric, grain, dimensions, half-open period), refuses what it cannot express, compares eight requests with the question library's verified queries and the handbook's rules (`check`), and computes the console's scorecard (`numbers`).
4. **The SQL assistant's definitions of numbers come from the layer.** `schema_context.load_dictionary(numbers="semantic")` puts one definition per metric (label and description) where the dictionary's "revenue" and "delivery and late" were; those two carry `replaced_by` in the dictionary, and the last sentence of "delivery and late" (days between two times count with fractions) became its own definition, marked `added_with`. The product (`answer.py`, the console's data tab, the data agent) uses `schema_context.PRODUCT_NUMBERS = "semantic"`. `load_dictionary()` without arguments still returns the old definitions word for word, so every exam variant made before this record is reproduced unchanged.
5. **Two exam variants**: `shots-embed-3-hints-semantic` (the product variant with the semantic definitions) and `shots-embed-3-hints-semantic-table` (the same, plus a block that describes `fact_orders` and the metric formulas on it; the dbt models are put in front of the generated query as CTEs, so the query runs on the shop's tables through the safe tool, whose allow-list is unchanged).
6. **A console tab *Numbers*** (`GET /api/numbers`): the key numbers of the last whole month against the month before, each with its definition and the SQL that ran.

## What was measured

On a copy of the shop's database (`orbit_p10`), on this server, with Qwen3-8B on one V100:

| Check | Result |
|---|---|
| `semantic check` (8 requests against 4 verified library queries and 4 handbook rules) | 8 of 8 equal; with the window changed to 30 days, 7 of 8 (6,082 against 18,288) and exit code 1 |
| MetricFlow (`dbt-metricflow==0.16.0` with dbt-core 1.12.8, run through `uv run --with`) on the same file | the same numbers: late delivery rate 78 / 5,839 and 553 / 8,314, August's orders, revenue, GMV, customers and average order value, active customers 18,288 |
| Time of one request, median of 5 | ours 0.27 s, MetricFlow 3.16 s |
| Definitions block in the prompt (Qwen3 tokenizer) | 911 tokens (14 old definitions) to 1,281 (24 with the metrics) |
| Exam, old variant `shots-embed-3-hints` run again | strict 10/44, 0 new model calls, prompt hash `2d5c4b8340de`: reproduced |
| Exam, `shots-embed-3-hints-semantic` against `shots-embed-3-hints-delivery-month` | strict 10/44 against 10/44, lenient 12/44 against 12/44, ran 34 against 37; 1 better, 1 worse, sign test p = 1.000; neither flip is a question about the changed definitions; the 12 questions whose verified SQL reads prices: the same 3 strict and 5 lenient in both, 6 of them with the same SQL |
| Exam, `shots-embed-3-hints-semantic-table` (plus the table `fact_orders` and the metric formulas, 488 more tokens) | strict 9/44, lenient 10/44, ran 37; against 0006: 2 better, 3 worse, p = 1.000; the model used `fact_orders` in 0 of 44 queries (its three worked examples read the shop's tables) |
| Data agent, "Did we keep our delivery promise last month?" | 553 late of 8,314 (6.65%), the handbook's count |
| Data agent, "How many active customers do we have?" | no number: it joined `customer_unique_id` to `customer_id` and used `CURRENT_DATE`, then said it did not know |

Commands:

```bash
POSTGRES_DB=orbit_p10 uv run dbt build --project-dir warehouse --profiles-dir warehouse --select +fact_orders
POSTGRES_DB=orbit_p10 uv run python -m orbit.pipelines.semantic check
POSTGRES_DB=orbit_p10 uv run python -m orbit.pipelines.semantic numbers
CUDA_VISIBLE_DEVICES=1 POSTGRES_DB=orbit_p10 uv run python -m orbit.evals.sql_exam --server http://127.0.0.1:8180 run --name shots-embed-3-hints-semantic --variant shots-embed-3-hints-semantic
CUDA_VISIBLE_DEVICES=1 POSTGRES_DB=orbit_p10 uv run python -m orbit.evals.sql_exam --server http://127.0.0.1:8180 run --name shots-embed-3-hints-semantic-table --variant shots-embed-3-hints-semantic-table
uv run python -m orbit.evals.sql_exam compare shots-embed-3-hints-delivery-month shots-embed-3-hints-semantic
cd warehouse && uv run --with dbt-metricflow==0.16.0 mf query --metrics late_delivery_rate,late_deliveries,delivered_orders --group-by metric_time__month --start-time 2018-07-01 --end-time 2018-08-31
```

## Decision

- **The semantic layer is the single source of truth for the eleven metrics.** A number that is in it is defined there and nowhere else; a report, the console and the assistant ask for it by name. A change to a definition is a change to `_semantic_layer.yml`, checked by `dbt parse`, by `semantic check` and by the tests.
- **The product's SQL assistant reads its definitions of numbers from the layer** (`PRODUCT_NUMBERS = "semantic"`). The exam did not get better and did not get worse (10/44 strict both times, p = 1.000): the change is kept because it removes a copy, not because it scored. Decision 0006's two rules hold: the delivery month is in the metrics' counted-on day and descriptions, the half-open month stays a convention of the dictionary.
- **The table variant is not the product.** Giving the model the ready table and its formulas did not help (9/44) and the model never used it; the variant stays in the exam as a measured option, and the product does not send the table.
- **MetricFlow is the reference, not a dependency.** The compiler in `semantic.py` writes the product's SQL; MetricFlow's command line (`dbt-metricflow`, Apache 2.0, 64 packages in its environment) is run through `uv run --with dbt-metricflow==0.16.0` to check it. `metricflow` itself is already installed as part of dbt-core 1.12. The file is written in dbt's own format, so the move costs no rewrite.

## Consequences

- The dictionary keeps the conventions (the shop's clock, half-open months, people are `customer_unique_id`, missing days) and the numbers of the visits table (active visitors, retention, sessions, the funnel), which the warehouse does not hold yet. They move into the layer when a mart of visits exists.
- The prompt is 370 tokens longer for every question.
- **An open conflict, for the handbook's owner:** the handbook defines *Revenue* as the money Orbit keeps (commissions and fees), which the data do not hold; the dictionary, the question library and every report so far call the sum of item prices "revenue". The layer keeps the library's meaning under `revenue` and adds the handbook's GMV as `gmv`. The handbook is not changed by this record; it should point to the layer once the owner decides the name.
- `fact_orders` is built by every `dbt build` (CI and the nightly job); the console's tab says how to build it when it is missing.
- Asking the data agent for "active customers" still fails: a definition in text is not enough when the model also has to know the shop's "today" and the right key.

## What would change the decision

- **A metric needs two tables joined, a period offset or a conversion**: then `dbt-metricflow` is added to the project, MetricFlow writes the SQL, and the compiler in `semantic.py` is removed.
- **A variant that asks the layer for a metric by name** (a tool of the agent, or a template the model fills) scores clearly better on an exam that has questions about the key numbers: then it becomes the product's way to answer them.
- **The exam gets worse** after a change to a definition: then the change is reviewed, whichever side it is on.
