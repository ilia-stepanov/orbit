# Results: Tools the model uses correctly

Every number on the page 'Tools the model uses correctly' comes from the commands below, run on our server (DGX-1, Tesla V100 32 GB, Qwen3-8B in fp16 behind `src/orbit/serving/llm_server.py`, one request at a time, thinking off; Qwen3-Embedding-0.6B for retrieval; PostgreSQL 19 read through the account `orbit_reader`) on 28 December 2026. The agent that wrote the page used GPU 6 and port 8160 (`--server http://127.0.0.1:8160`, and `CUDA_VISIBLE_DEVICES=6` for the embedding model); the page tells you GPU 0 and port 8000. Nothing here writes to the database. Other agents used other graphics cards of the same server at the same time, so the seconds are medians and moved by up to about 20% between runs; the counts did not move at temperature 0.

The answers of every run are saved in [`runs/`](runs/) (one JSON file per `--save` name), so `--report NAME` reprints every table without the model:

```bash
uv run python labs/160-tools-the-model-uses-correctly/measure.py --report desc many retr retr2 many_poor par par_steps desc_shuffled desc_t07
```

The agent loop used is `run_agent()` of `src/orbit/agent/loop.py` with `Limits()` of `src/orbit/agent/limits.py` (8 steps, loop detection). 'When tools fail' was extending `src/orbit/agent/` at the same time, backward compatibly; nothing in this lab depends on its additions.

## The questions, checked against the database

```bash
uv run python labs/160-tools-the-model-uses-correctly/questions.py
```

It runs every expected call with the real function and prints the result next to the expected fact (read the two columns); the last line:

```
36 questions + 12 parallel/dependent: {'handbook': 5, 'status': 5, 'items': 4, 'days': 4, 'rate': 5, 'count': 5, 'sales': 4, 'none': 4, 'parallel': 8, 'dependent': 4}
```

Every number matched (for example rate-1: 897 late of 6,824 delivered in March 2018 = 13.1%; count-1: 34 canceled orders bought in January 2018; sales-1: 770 health_beauty items in May 2018). The handbook facts were checked in `docs/handbook/` (30 days in `returns-and-refunds.md`, Orbit Credit for 1 to 3 days late in `delivery-and-late-deliveries.md`, 90 days in `warranty.md`, 500 Stars in `orbit-stars.md`, 24 months in `gift-cards.md`). The late delivery rate follows `docs/handbook/definitions-of-numbers.md`: dates only, counted in the month of delivery.

## The tests (no model)

```bash
uv run pytest labs/160-tools-the-model-uses-correctly/test_lab.py
```

```
6 passed
```

(They need the database for the list of categories, and skip without it.)

## Tokens of the descriptions

```bash
uv run python labs/160-tools-the-model-uses-correctly/measure.py --prompt
```

```
prompt without tools: 28 tokens
  poor             seven tools add 638 tokens
  good             seven tools add 1870 tokens
  poor+names       seven tools add 647 tokens
  poor+descriptions seven tools add 1072 tokens
  poor+params      seven tools add 966 tokens
  poor+enums       seven tools add 1175 tokens
  poor+lean        seven tools add 562 tokens
  good search_handbook      alone adds 247 tokens
  good order_status         alone adds 277 tokens
  good order_items          alone adds 282 tokens
  good days_between         alone adds 235 tokens
  good late_delivery_rate   alone adds 368 tokens
  good count_orders         alone adds 282 tokens
  good category_sales       alone adds 671 tokens
   7 tools (seven good + distractors) add 1870
  15 tools (seven good + distractors) add 2827
  30 tools (seven good + distractors) add 4429
  50 tools (seven good + distractors) add 6205
```

## Poor against good, and the ablation (temperature 0)

```bash
uv run python labs/160-tools-the-model-uses-correctly/measure.py --descriptions --save desc     # 12 versions x 36 questions, about 65 minutes
uv run python labs/160-tools-the-model-uses-correctly/measure.py --report desc
```

| variant | run | right tool | right args | right answer | calls without need | failed or error calls | ended on a promise | steps (median) | tokens (median) | s (median) | prompt tokens |
|---|---|---|---|---|---|---|---|---|---|---|---|
| poor | 1 | 18/32 | 8/32 | 10/34 | 0/4 | 23 | 9 | 2 | 1506 | 5.73 | 668 |
| good | 1 | 28/32 | 28/32 | 31/34 | 0/4 | 0 | 0 | 2 | 3958 | 5.24 | 1900 |
| good-names | 1 | 28/32 | 28/32 | 31/34 | 0/4 | 0 | 0 | 2 | 3932 | 5.12 | 1890 |
| good-descriptions | 1 | 25/32 | 25/32 | 28/34 | 0/4 | 0 | 0 | 2 | 3086 | 4.90 | 1466 |
| good-params | 1 | 29/32 | 12/32 | 15/34 | 0/4 | 17 | 1 | 2 | 3282 | 6.34 | 1572 |
| good-enums | 1 | 28/32 | 26/32 | 30/34 | 0/4 | 3 | 0 | 2 | 2892 | 5.76 | 1366 |
| good-lean | 1 | 29/32 | 28/32 | 31/34 | 0/4 | 3 | 0 | 2 | 4132 | 6.91 | 1976 |
| poor+names | 1 | 26/32 | 9/32 | 13/34 | 0/4 | 19 | 10 | 2 | 1520 | 6.89 | 678 |
| poor+descriptions | 1 | 27/32 | 13/32 | 16/34 | 0/4 | 14 | 12 | 2 | 2372 | 6.99 | 1102 |
| poor+params | 1 | 19/32 | 14/32 | 17/34 | 0/4 | 13 | 1 | 2 | 2162 | 7.11 | 996 |
| poor+enums | 1 | 14/32 | 11/32 | 16/34 | 0/4 | 2 | 3 | 2 | 2590 | 6.83 | 1206 |
| poor+lean | 1 | 10/32 | 0/32 | 4/34 | 1/4 | 21 | 11 | 2 | 1320 | 5.41 | 592 |

right_args by kind of question:
| variant | handbook | status | items | days | rate | count | sales | none |
|---|---|---|---|---|---|---|---|---|
| poor | 2/5 | 4/5 | 0/4 | 1/4 | 0/5 | 1/5 | 0/4 | 4/4 |
| good | 2/5 | 5/5 | 4/4 | 4/4 | 5/5 | 5/5 | 3/4 | 4/4 |
| good-names | 1/5 | 5/5 | 4/4 | 4/4 | 5/5 | 5/5 | 4/4 | 4/4 |
| good-descriptions | 1/5 | 5/5 | 2/4 | 4/4 | 4/5 | 5/5 | 4/4 | 4/4 |
| good-params | 2/5 | 5/5 | 4/4 | 1/4 | 0/5 | 0/5 | 0/4 | 4/4 |
| good-enums | 3/5 | 5/5 | 4/4 | 4/4 | 5/5 | 3/5 | 2/4 | 4/4 |
| good-lean | 3/5 | 5/5 | 4/4 | 4/4 | 4/5 | 5/5 | 3/4 | 4/4 |
| poor+names | 0/5 | 5/5 | 3/4 | 1/4 | 0/5 | 0/5 | 0/4 | 4/4 |
| poor+descriptions | 1/5 | 5/5 | 4/4 | 1/4 | 2/5 | 0/5 | 0/4 | 4/4 |
| poor+params | 1/5 | 4/5 | 1/4 | 4/4 | 0/5 | 2/5 | 2/4 | 4/4 |
| poor+enums | 0/5 | 4/5 | 0/4 | 1/4 | 0/5 | 4/5 | 2/4 | 4/4 |
| poor+lean | 0/5 | 0/5 | 0/4 | 0/4 | 0/5 | 0/5 | 0/4 | 3/4 |
right_answer by kind of question:
| variant | handbook | status | items | days | rate | count | sales | none |
|---|---|---|---|---|---|---|---|---|
| poor | 2/5 | 3/5 | 0/4 | 2/4 | 0/5 | 1/5 | 0/4 | 2/2 |
| good | 3/5 | 5/5 | 4/4 | 4/4 | 5/5 | 5/5 | 3/4 | 2/2 |
| good-names | 2/5 | 5/5 | 4/4 | 4/4 | 5/5 | 5/5 | 4/4 | 2/2 |
| good-descriptions | 2/5 | 4/5 | 2/4 | 4/4 | 5/5 | 5/5 | 4/4 | 2/2 |
| good-params | 2/5 | 5/5 | 4/4 | 2/4 | 0/5 | 0/5 | 0/4 | 2/2 |
| good-enums | 4/5 | 5/5 | 4/4 | 4/4 | 5/5 | 4/5 | 2/4 | 2/2 |
| good-lean | 4/5 | 5/5 | 4/4 | 4/4 | 4/5 | 5/5 | 3/4 | 2/2 |
| poor+names | 0/5 | 4/5 | 3/4 | 1/4 | 3/5 | 0/5 | 0/4 | 2/2 |
| poor+descriptions | 2/5 | 5/5 | 4/4 | 1/4 | 2/5 | 0/5 | 0/4 | 2/2 |
| poor+params | 1/5 | 3/5 | 1/4 | 4/4 | 0/5 | 4/5 | 2/4 | 2/2 |
| poor+enums | 1/5 | 4/5 | 0/4 | 3/4 | 0/5 | 4/5 | 2/4 | 2/2 |
| poor+lean | 0/5 | 0/5 | 0/4 | 3/4 | 0/5 | 0/5 | 0/4 | 1/2 |

"failed or error calls" counts calls that `call_tool()` refused (schema) plus calls whose tool answered with `{"error": ...}`. "ended on a promise" counts final answers that match "let me / I'll / I will + try / check / use / look / search / correct / adjust": text that announces a next step instead of answering.

The two ends were also run on their own before the ablation (`--descriptions --variants poor good --save desc_pg`): the same counts (poor 18, 8, 10; good 28, 28, 31), so at temperature 0 a run repeats.

The same seven good tools in another fixed order (the shuffled order of `--many` with 7 tools):

```bash
uv run python labs/160-tools-the-model-uses-correctly/measure.py --descriptions --variants good --shuffle --save desc_shuffled
```

| variant | run | right tool | right args | right answer | calls without need | failed or error calls | ended on a promise | steps (median) | tokens (median) | s (median) | prompt tokens |
|---|---|---|---|---|---|---|---|---|---|---|---|
| good (shuffled) | 1 | 32/32 | 32/32 | 34/34 | 0/4 | 0 | 0 | 2 | 3960 | 6.74 | 1900 |

In the fixed order of the ablation the same tools gave 28/32, 28/32, 31/34; in this order every handbook question was searched.

right_args by kind of question:
| variant | handbook | status | items | days | rate | count | sales | none |
|---|---|---|---|---|---|---|---|---|
| good (shuffled) | 5/5 | 5/5 | 4/4 | 4/4 | 5/5 | 5/5 | 4/4 | 4/4 |
right_answer by kind of question:
| variant | handbook | status | items | days | rate | count | sales | none |
|---|---|---|---|---|---|---|---|---|
| good (shuffled) | 5/5 | 5/5 | 4/4 | 4/4 | 5/5 | 5/5 | 4/4 | 2/2 |

## Randomness: temperature 0.7, three runs

```bash
uv run python labs/160-tools-the-model-uses-correctly/measure.py --descriptions --variants poor good --runs 3 --temperature 0.7 --save desc_t07
```

| variant | run | right tool | right args | right answer | calls without need | failed or error calls | ended on a promise | steps (median) | tokens (median) | s (median) | prompt tokens |
|---|---|---|---|---|---|---|---|---|---|---|---|
| poor | 1 | 19/32 | 9/32 | 12/34 | 0/4 | 21 | 11 | 2 | 1508 | 6.92 | 668 |
| good | 1 | 27/32 | 27/32 | 30/34 | 0/4 | 0 | 0 | 2 | 3956 | 6.63 | 1900 |
| poor | 2 | 18/32 | 8/32 | 11/34 | 0/4 | 24 | 10 | 2 | 1512 | 7.51 | 668 |
| good | 2 | 27/32 | 27/32 | 30/34 | 0/4 | 0 | 1 | 2 | 3956 | 6.35 | 1900 |
| poor | 3 | 18/32 | 7/32 | 11/34 | 0/4 | 23 | 11 | 2 | 1518 | 7.76 | 668 |
| good | 3 | 28/32 | 28/32 | 31/34 | 0/4 | 0 | 1 | 2 | 3958 | 6.64 | 1900 |

right_args by kind of question:
| variant | handbook | status | items | days | rate | count | sales | none |
|---|---|---|---|---|---|---|---|---|
| poor | 3/5 | 4/5 | 0/4 | 1/4 | 0/5 | 1/5 | 0/4 | 4/4 |
| good | 1/5 | 5/5 | 4/4 | 4/4 | 5/5 | 5/5 | 3/4 | 4/4 |
right_answer by kind of question:
| variant | handbook | status | items | days | rate | count | sales | none |
|---|---|---|---|---|---|---|---|---|
| poor | 3/5 | 3/5 | 1/4 | 2/4 | 0/5 | 1/5 | 0/4 | 2/2 |
| good | 2/5 | 5/5 | 4/4 | 4/4 | 5/5 | 5/5 | 3/4 | 2/2 |

## Many tools (first request only, temperature 0)

```bash
uv run python labs/160-tools-the-model-uses-correctly/measure.py --many --save many                       # good real tools
uv run python labs/160-tools-the-model-uses-correctly/measure.py --many --variants poor --save many_poor   # poor real tools
```

Good real tools (`many`):

| tools | right tool | right args | calls without need | picked a distractor | prompt tokens (median) | first request s (median) | read the prompt ms (median) |
|---|---|---|---|---|---|---|---|
| 7 | 32/32 | 32/32 | 0/4 | 0 | 1900 | 3.34 | 485 |
| 15 | 29/32 | 29/32 | 0/4 | 0 | 2858 | 3.82 | 804 |
| 30 | 29/32 | 29/32 | 1/4 | 1 | 4460 | 5.06 | 1288 |
| 50 | 29/32 | 29/32 | 1/4 | 1 | 6236 | 6.51 | 1978 |

Poor real tools among the same good distractors (`many_poor`):

| tools | right tool | right args | calls without need | picked a distractor | prompt tokens (median) | first request s (median) | read the prompt ms (median) |
|---|---|---|---|---|---|---|---|
| 7 | 18/32 | 5/32 | 0/4 | 0 | 668 | 3.41 | 207 |
| 15 | 14/32 | 7/32 | 0/4 | 2 | 1626 | 3.97 | 430 |
| 30 | 12/32 | 4/32 | 2/4 | 3 | 3228 | 5.27 | 923 |
| 50 | 8/32 | 2/32 | 1/4 | 4 | 5004 | 6.45 | 1601 |

"read the prompt ms" is the median of 20 requests per size (the 4 no-tool questions, 5 times each) with `max_tokens=1` and `tool_choice: "none"`: the time to read the prompt and write one token. The misses of the good tools with 15, 30 and 50 tools were book-3, book-4 and book-5 answered without a search; the call "without need" was `translate_text` for none-3 (the translation question).

## Tool retrieval from the 50 tools (first request only, temperature 0)

```bash
CUDA_VISIBLE_DEVICES=6 uv run python labs/160-tools-the-model-uses-correctly/measure.py --retrieval --save retr                         # embeddings and keywords, k = 3 and 5
CUDA_VISIBLE_DEVICES=6 uv run python labs/160-tools-the-model-uses-correctly/measure.py --retrieval --methods hybrid pin --save retr2   # hybrid (reciprocal rank fusion) and pinned handbook tool
```

```
loaded the embedding model in 11.59 s
embedded 50 tool descriptions in 0.74 s
embedding one question: median 43 ms
```

| method | k | recall@k | right tool | right args | calls without need | prompt tokens (median) | first request s (median) |
|---|---|---|---|---|---|---|---|
| emb | 3 | 27/32 | 27/32 | 27/32 | 1/4 | 618 | 2.91 |
| emb | 5 | 27/32 | 27/32 | 27/32 | 1/4 | 860 | 2.81 |
| kw | 3 | 31/32 | 28/32 | 28/32 | 0/4 | 654 | 2.78 |
| kw | 5 | 32/32 | 29/32 | 29/32 | 1/4 | 994 | 3.31 |

| method | k | recall@k | right tool | right args | calls without need | prompt tokens (median) | first request s (median) |
|---|---|---|---|---|---|---|---|
| hybrid | 3 | 29/32 | 27/32 | 27/32 | 1/4 | 638 | 2.98 |
| hybrid | 5 | 32/32 | 29/32 | 29/32 | 1/4 | 936 | 2.88 |
| pin | 3 | 32/32 | 30/32 | 30/32 | 1/4 | 782 | 2.85 |
| pin | 5 | 32/32 | 29/32 | 29/32 | 1/4 | 1024 | 3.06 |

(The `retr2` run loaded the embedding model again: 11.79 s, 50 tool texts 0.83 s, one question 42 ms.) With hybrid and pinning the recall reached 32/32, yet the right tools stayed at 29 or 30: the misses were handbook questions (book-3, book-4, book-5; with pin and k = 5 also book-1) answered without a search although `search_handbook` was offered.

The embeddings never put `search_handbook` among the top 5 for the 5 handbook questions (for book-4 they offered `stars_balance`, `gift_card_balance`, `store_hours`, ...). Keywords missed one tool at k = 3 (rate-4, "How often were deliveries to Bahia late in November 2017?": `count_orders`, `search_handbook`, `seller_late_rate`).

## Parallel tool calls (temperature 0, three runs)

```bash
uv run python labs/160-tools-the-model-uses-correctly/measure.py --parallel --runs 3 --save par
uv run python labs/160-tools-the-model-uses-correctly/measure.py --parallel --runs 1 --save par_steps   # one more run that also keeps the tokens and seconds of every step
```

| system prompt | questions | first answer right (parallel: all calls; dependent: only the first) | first answer had 2+ calls | right answer | steps (median) | tokens (median) | s (median) |
|---|---|---|---|---|---|---|---|
| none | parallel (24) | 21/24 | 24/24 | 24/24 | 2 | 4346 | 17.25 |
| none | dependent (12) | 12/12 | 0/12 | 6/12 | 3 | 6280 | 11.78 |
| one_at_a_time | parallel (24) | 0/24 | 0/24 | 21/24 | 3 | 6436 | 16.42 |
| one_at_a_time | dependent (12) | 9/12 | 0/12 | 9/12 | 4 | 7573 | 11.31 |
| parallel | parallel (24) | 21/24 | 24/24 | 24/24 | 2 | 4455 | 17.61 |
| parallel | dependent (12) | 9/12 | 0/12 | 9/12 | 4 | 7643 | 11.59 |

The three runs gave exactly the same calls and answers for all 36 question-and-prompt pairs; only the seconds moved. Seconds per question, median of the three runs, for the independent questions (no system prompt against `ONE_AT_A_TIME`): par-1 14.7 / 16.9, par-2 23.5 / 25.8, par-3 9.6 / 9.8, par-4 8.5 / 10.0, par-5 12.8 / 13.6, par-6 26.1 / 21.1, par-7 33.1 / 9.1 (no answer with `ONE_AT_A_TIME`), par-8 19.9 / 21.4.

par-7 shows a bug in the lab's own schema: `state` has the type `["string", "null"]` but an enum without null, so `check_arguments()` refuses `"state": null`, correctly by JSON schema. The model wrote null for "all of Brazil". It was kept as measured (see the comment in `orbit_tools.py`). It also touched one answer of the ablation (good − lean, rate-1).

| system prompt | questions | first answer right (parallel: all calls; dependent: only the first) | first answer had 2+ calls | right answer | steps (median) | tokens (median) | s (median) |
|---|---|---|---|---|---|---|---|
| none | parallel (8) | 7/8 | 8/8 | 8/8 | 2 | 4346 | 15.47 |
| none | dependent (4) | 4/4 | 0/4 | 2/4 | 3 | 6280 | 12.02 |
| one_at_a_time | parallel (8) | 0/8 | 0/8 | 7/8 | 3 | 6436 | 15.17 |
| one_at_a_time | dependent (4) | 3/4 | 0/4 | 3/4 | 4 | 7573 | 10.69 |
| parallel | parallel (8) | 7/8 | 8/8 | 8/8 | 2 | 4455 | 17.89 |
| parallel | dependent (4) | 3/4 | 0/4 | 3/4 | 4 | 7643 | 12.18 |

The tokens and seconds of every step are saved in each row's `step_usage` (prompt tokens read, tokens written, seconds, ...). For par-1 (two orders): no system prompt, 2 steps: 1,949 + 2,188 = 4,137 read, 97 + 82 = 179 written, 11.37 s; `ONE_AT_A_TIME`, 3 steps: 1,983 + 2,107 + 2,230 = 6,320 read, 49 + 48 + 93 = 190 written, 16.40 s; `PARALLEL`, the same two calls as with no prompt: 2,003 + 2,242 read, 97 + 83 written, 15.81 s (the seconds move by several seconds under the load of other jobs on the server). For par-6 (an order and a rule) the final answer was 223 tokens with no system prompt against 152 with `ONE_AT_A_TIME`. Print them with:

```bash
uv run python -c "import json; [print(r['system'], r['key'], r['step_usage']) for r in json.load(open('labs/160-tools-the-model-uses-correctly/runs/par_steps.json'))['rows'] if r['key'] in ('par-1', 'par-6')]"
```

## Outside sources quoted on the page (checked on 28 December 2026)

- Anthropic, *Writing effective tools for agents — with agents* (Ken A and colleagues, 11 September 2025): "think of how you would describe your tool to a new hire on your team"; "Even small refinements to tool descriptions can yield dramatic improvements"; "Too many tools or overlapping tools can also distract agents from pursuing efficient strategies"; "Namespacing (grouping related tools under common prefixes) can help delineate boundaries between lots of tools"; "instead of a parameter named `user`, try a parameter named `user_id`".
- OpenAI API docs, *Function calling*, "Best practices for defining functions": "Write clear and detailed function names, parameter descriptions, and instructions"; "Pass the intern test"; "Use enums and object structure to prevent invalid states"; "Aim for fewer than 20 functions available at the start of a turn at any one time, though this is just a soft suggestion"; "Combine functions that are always called in sequence"; "Don't make the model fill arguments you already know"; `parallel_tool_calls`: "You can prevent this by setting `parallel_tool_calls` to `false`, which ensures exactly zero or one tool is called"; `tool_search` and namespaces.
- Anthropic, *Introducing advanced tool use on the Claude Developer Platform* (Bin Wu and colleagues, 24 November 2025): the Tool Search Tool, `defer_loading`, "regex-based and BM25-based search tools out of the box", custom search "using embeddings".
- The Berkeley Function Calling Leaderboard (Shishir G. Patil, Huanzhi Mao, Charlie Cheng-Jie Ji, Fanjia Yan, Vishnu Suresh, Ion Stoica, Joseph E. Gonzalez; ICML 2025; leaderboard version 4, last updated 2026-04-12) and its first blog post: the categories simple, multiple ("only invokes one function call out of 2 to 4" offered), parallel, parallel multiple, relevance detection; "all-or-nothing" scoring of several calls.
