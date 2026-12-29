# Results: Think first or act first?

Every number on the page 'Think first or act first?' comes from the commands below, run on our server (DGX-1, Tesla V100 32 GB, Qwen3-8B in fp16 behind `src/orbit/serving/llm_server.py`, one request at a time; PostgreSQL 19 read through the read-only account `orbit_reader`) on 28 December 2026. The agent that wrote the page used GPU 7 and port 8161 (`CUDA_VISIBLE_DEVICES=7` and `--server http://127.0.0.1:8161`); the page tells you GPU 0 and port 8000. Nothing here writes to the database.

The model server was started at 07:47, after its last change (md5 of `llm_server.py`: `63e671a17d30e48bc716d96923255a95`), and served every run below except two: the routing check ran on the small model (its own section), and the curl measurement of "17 * 23" ran on the large model started again afterwards (same code, `Model loaded in 17.2 s, GPU memory 15.3 GiB`).

```bash
CUDA_VISIBLE_DEVICES=7 uv run uvicorn orbit.serving.llm_server:app --port 8161
# INFO:     Model loaded in 15.8 s, GPU memory 15.3 GiB
```

The agent code used by the runs: `src/orbit/agent/loop.py` md5 `f7e49c3fb38a06fb019836767f4783fd`, `limits.py` `478ef934414dcbd1ccfa0d5480de1509`, `tools.py` `975036af72d6f26b708f96b5faf1cc98` (other pages of the phase were extending these files at the same time, backward compatibly; these are the versions on disk during every run).

The answers of every run are saved in [`runs/`](runs/) (`main.json`, `fill.json`, `sampled.json`, `react_think.json`), so `--report` reprints every table without the model.

## The questions, with their right answers from the database

```bash
uv run python labs/161-think-first-or-act-first/question_set.py
```

```
easy: 10 questions
multi: 10 questions
hard: 12 questions
  chain2-1: dates after each hop ['2018-01-21', '2018-02-02']
  chain2-2: dates after each hop ['2018-01-14', '2018-02-05']
  chain2-3: dates after each hop ['2018-01-05', '2018-01-10']
  chain2-4: dates after each hop ['2018-01-12', '2018-01-16']
  chain3-1: dates after each hop ['2018-01-15', '2018-02-09', '2018-03-01']
  chain3-2: dates after each hop ['2018-01-08', '2018-01-16', '2018-01-22']
  chain3-3: dates after each hop ['2018-01-10', '2018-01-15', '2018-01-23']
  chain3-4: dates after each hop ['2018-01-11', '2018-01-14', '2018-02-05']
  chain4-1: dates after each hop ['2018-01-29', '2018-02-10', '2018-02-25', '2018-02-28']
  chain4-2: dates after each hop ['2018-01-09', '2018-02-10', '2018-02-25', '2018-03-07']
  chain4-3: dates after each hop ['2018-01-08', '2018-01-14', '2018-01-30', '2018-02-11']
  chain4-4: dates after each hop ['2018-01-15', '2018-01-28', '2018-02-02', '2018-02-08']
```

The 20 easy and multi questions are those of 'Workflow or agent?' (`labs/157-workflow-or-agent/questions.py`), whose numbers were checked against the database there (30 of 30). The 12 chains are made by `question_set.py` from 36 delivered orders (`ORDER BY order_id LIMIT 36 OFFSET 400`, read only), and the date after every hop is computed from the database with Python's date arithmetic.

## The tests (no model, no graphics card, no database)

```bash
uv run pytest labs/161-think-first-or-act-first/test_agents.py tests/test_llm_server_thinking.py
# 30 passed (13 and 17)
uv run pytest tests/test_llm_server.py tests/test_llm_server_context.py tests/test_llm_server_tools.py tests/test_json_constraint.py
# 73 passed: the server's old tests, unchanged by the thinking switch
```

## Thinking for one request (part 4 and practice step 2)

```bash
uv run python labs/161-think-first-or-act-first/think_switch.py --runs 3 --server http://127.0.0.1:8161
```

```
thinking off: 22 tokens, the prompt ends with 'd|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n'
thinking on : 18 tokens, the prompt ends with ' is 17 * 23?<|im_end|>\n<|im_start|>assistant\n'

thinking off run 1: 6 steps, 336 answer tokens (0 thinking), 21.3 s 
    1. order_status: Look up the order with ID 00bf1320ffb5fe47a845feca16c0e0b4 to get its purchase date and delivery date.
    2. days_between: Count the days from the purchase date of order 00bf1320ffb5fe47a845feca16c0e0b4 to its delivery date.
    3. add_days: Move the current date (2018-01-01) forward by the number of days calculated in step 2.
    4. order_status: Look up the order with ID 00e054d0da011d5016f31011af488f4f to get its purchase date and delivery date.
    5. days_between: Count the days from the purchase date of order 00e054d0da011d5016f31011af488f4f to its delivery date.
    6. add_days: Move the current date (from step 3) forward by the number of days calculated in step 5.

thinking off run 2: 6 steps, 336 answer tokens (0 thinking), 23.5 s 
    1. order_status: Look up the order with ID 00bf1320ffb5fe47a845feca16c0e0b4 to get its purchase date and delivery date.
    2. days_between: Count the days from the purchase date of order 00bf1320ffb5fe47a845feca16c0e0b4 to its delivery date.
    3. add_days: Move the current date (2018-01-01) forward by the number of days calculated in step 2.
    4. order_status: Look up the order with ID 00e054d0da011d5016f31011af488f4f to get its purchase date and delivery date.
    5. days_between: Count the days from the purchase date of order 00e054d0da011d5016f31011af488f4f to its delivery date.
    6. add_days: Move the current date (from step 3) forward by the number of days calculated in step 5.

thinking off run 3: 6 steps, 336 answer tokens (0 thinking), 23.6 s 
    1. order_status: Look up the order with ID 00bf1320ffb5fe47a845feca16c0e0b4 to get its purchase date and delivery date.
    2. days_between: Count the days from the purchase date of order 00bf1320ffb5fe47a845feca16c0e0b4 to its delivery date.
    3. add_days: Move the current date (2018-01-01) forward by the number of days calculated in step 2.
    4. order_status: Look up the order with ID 00e054d0da011d5016f31011af488f4f to get its purchase date and delivery date.
    5. days_between: Count the days from the purchase date of order 00e054d0da011d5016f31011af488f4f to its delivery date.
    6. add_days: Move the current date (from step 3) forward by the number of days calculated in step 5.
thinking off: median 23.5 s, 1134 tokens, 0 thinking

thinking on  run 1: 6 steps, 1428 answer tokens (1218 thinking), 104.9 s 
    1. order_status: Look up the first order to get its purchase date and delivery date.
    2. days_between: Count the days from the purchase date to delivery date of the first order.
    3. add_days: Add the days from step 2 to the initial date 2018-01-01.
    4. order_status: Look up the second order to get its purchase date and delivery date.
    5. days_between: Count the days from the purchase date to delivery date of the second order.
    6. add_days: Add the days from step 5 to the current date from step 3.
    reasoning starts: Okay, let's tackle this step by step. The user wants to start with the date 2018-01-01 and then process each order in sequence. For each order, I need to look up its status to get the purchase date and delivery date. Then, calculate the days between those two dates and add that number of days to the ...

thinking on  run 2: 6 steps, 1040 answer tokens (725 thinking), 74.1 s 
    1. order_status: Look up the first order to get its purchase date and delivery date: 00bf1320ffb5fe47a845feca16c0e0b4
    2. days_between: Count the days from the purchase date to delivery date of the first order (start: purchase date from step 1, e
    3. add_days: Move the initial date 2018-01-01 forward by the days from step 2
    4. order_status: Look up the second order to get its purchase date and delivery date: 00e054d0da011d5016f31011af488f4f
    5. days_between: Count the days from the purchase date to delivery date of the second order (start: purchase date from step 4, 
    6. add_days: Move the current date (from step 3) forward by the days from step 5 to get the final date
    reasoning starts: Okay, let's tackle this question step by step. The user wants to start with the date 2018-01-01 and then process each order in sequence. For each order, I need to look up its details, calculate the days between purchase and delivery, and add that to the current date. Finally, determine the final dat ...

thinking on  run 3: 6 steps, 699 answer tokens (352 thinking), 51.0 s 
    1. order_status: Look up the first order to get its purchase date and delivery date. The order ID is 00bf1320ffb5fe47a845feca16
    2. days_between: Count the days from the purchase date to the delivery date of the first order. Use the purchase date from step
    3. add_days: Move the starting date (2018-01-01) forward by the number of days calculated in step 2. This gives the new cur
    4. order_status: Look up the second order to get its purchase date and delivery date. The order ID is 00e054d0da011d5016f31011a
    5. days_between: Count the days from the purchase date to the delivery date of the second order. Use the purchase date from ste
    6. add_days: Move the current date (from step 3) forward by the number of days calculated in step 5. This gives the final d
    reasoning starts: Okay, let's tackle this problem step by step. The user wants to start with the date 2018-01-01 and then process each order in sequence. For each order, I need to look up its details, calculate the days between purchase and delivery, and add that to the current date. The final date after processing b ...
thinking on: median 74.1 s, 1834 tokens, 725 thinking
```

"What is 17 * 23?", thinking on and off, with curl (the commands print the answer, the usage and the seconds):

```bash
# thinking off (the default): the answer only
time curl -s http://127.0.0.1:8161/v1/chat/completions -H 'Content-Type: application/json' \
  -d '{"messages": [{"role": "user", "content": "What is 17 * 23? Answer with the number only."}], "max_tokens": 3000}' \
  | python3 -c 'import json, sys; r = json.load(sys.stdin); m = r["choices"][0]["message"]; print(repr(m["content"]), m.get("reasoning"), r["usage"])'
# thinking on, for this request only
time curl -s http://127.0.0.1:8161/v1/chat/completions -H 'Content-Type: application/json' \
  -d '{"messages": [{"role": "user", "content": "What is 17 * 23? Answer with the number only."}], "max_tokens": 3000, "chat_template_kwargs": {"enable_thinking": true}}' \
  | python3 -c 'import json, sys; r = json.load(sys.stdin); m = r["choices"][0]["message"]; print(repr(m["content"]), len(m["reasoning"]), "characters of reasoning", r["usage"])'
# what the four runs printed (off, on, on again, off again):
# '391' None {'prompt_tokens': 28, 'completion_tokens': 4, 'total_tokens': 32}
# real	0m1.984s
# '391' 4610 characters of reasoning {'prompt_tokens': 24, 'completion_tokens': 1772, 'total_tokens': 1796, 'completion_tokens_details': {'reasoning_tokens': 1767}}
# real	1m43.052s
# '391' 3225 characters of reasoning {'prompt_tokens': 24, 'completion_tokens': 1294, 'total_tokens': 1318, 'completion_tokens_details': {'reasoning_tokens': 1289}}
# real	1m23.506s
# '391' None {'prompt_tokens': 28, 'completion_tokens': 4, 'total_tokens': 32}
# real	0m0.267s
```

The server's log says the same in its own words, for example `24 prompt tokens, 1772 answer tokens (stop), 1767 of them thinking, ... total 103.03 s`. The first request after the start is slow (1.92 s in the log for 4 tokens: the card warms up); the page uses the second request without thinking (0.25 s in the log). Two earlier thinking requests of the same question, during the development of the server, took 1,095 and 666 thinking tokens: the length changes from run to run, because thinking samples.

## The main comparison: 32 questions, 4 designs (parts 6 and 7)

```bash
uv run python labs/161-think-first-or-act-first/compare.py --server http://127.0.0.1:8161 --save main
uv run python labs/161-think-first-or-act-first/compare.py --report main
```

The run took about 1 hour 50 minutes (6,466 seconds of answers). The report:

```
=== 128 answers, 1 run(s) ===

react (1 run(s))
  easy  right 8/9; median calls 2.0, tools 1.0, tokens 1540, thinking 0, seconds 6.4; total tokens 18221, seconds 59 per run
  multi right 6/10; median calls 4.0, tools 3.0, tokens 6262, thinking 0, seconds 16.4; total tokens 58235, seconds 181 per run
  hard  right 12/12; median calls 10.0, tools 9.0, tokens 12153, thinking 0, seconds 32.1; total tokens 149613, seconds 390 per run
  all   right 26/31; median calls 4.0, tools 3.0, tokens 7228, thinking 0, seconds 17.7; total tokens 226069, seconds 630 per run
        chains of 2: right 4/4, median calls 7.0, tokens 7386, seconds 21.7
        chains of 3: right 4/4, median calls 10.0, tokens 12153, seconds 32.1
        chains of 4: right 4/4, median calls 13.0, tokens 17860, seconds 43.6
        chains that called add_days: 12/12
  late questions: used days_between 5/5, searched the handbook 4/5
  per role, per run: react 180 calls, 226069 tokens, 628 s
  stops ['answer']; replans 0; failed tool calls 0

react_thought (1 run(s))
  easy  right 9/9; median calls 2.0, tools 1.0, tokens 1659, thinking 0, seconds 7.3; total tokens 40293, seconds 97 per run
  multi right 8/10; median calls 4.0, tools 3.0, tokens 7424, thinking 0, seconds 27.1; total tokens 72366, seconds 266 per run
  hard  right 7/12; median calls 7.0, tools 6.0, tokens 9838, thinking 0, seconds 51.0; total tokens 128968, seconds 643 per run
  all   right 24/31; median calls 4.5, tools 3.5, tokens 6174, thinking 0, seconds 30.5; total tokens 241627, seconds 1006 per run
        chains of 2: right 3/4, median calls 5.0, tokens 6164, seconds 37.3
        chains of 3: right 3/4, median calls 7.0, tokens 9838, seconds 51.0
        chains of 4: right 1/4, median calls 9.0, tokens 14314, seconds 67.7
        chains that called add_days: 2/12
  late questions: used days_between 3/5, searched the handbook 5/5
  per role, per run: react 154 calls, 241627 tokens, 1004 s
  stops ['answer']; replans 0; failed tool calls 0

plan (1 run(s))
  easy  right 7/9; median calls 2.5, tools 0.5, tokens 1120, thinking 0, seconds 5.9; total tokens 12755, seconds 75 per run
  multi right 7/10; median calls 6.5, tools 4.0, tokens 5844, thinking 0, seconds 44.9; total tokens 70158, seconds 472 per run
  hard  right 12/12; median calls 11.0, tools 9.0, tokens 11973, thinking 0, seconds 72.7; total tokens 151891, seconds 903 per run
  all   right 26/31; median calls 7.0, tools 5.0, tokens 6562, thinking 0, seconds 47.4; total tokens 234804, seconds 1450 per run
        chains of 2: right 4/4, median calls 8.0, tokens 7284, seconds 53.0, first plan's steps [6, 6, 6, 6] (full: 6)
        chains of 3: right 4/4, median calls 11.0, tokens 11973, seconds 72.7, first plan's steps [9, 9, 9, 9] (full: 9)
        chains of 4: right 4/4, median calls 14.0, tokens 18502, seconds 99.6, first plan's steps [12, 12, 12, 12] (full: 12)
        chains that called add_days: 12/12
  late questions: used days_between 5/5, searched the handbook 5/5
  empty first plans on rule questions: 3 ['handbook-01', 'handbook-03', 'handbook-04']
  per role, per run: plan 33 calls, 33480 tokens, 573 s; execute 159 calls, 166388 tokens, 751 s; answer 32 calls, 34936 tokens, 124 s
  stops ['answer']; replans 1; failed tool calls 4
  median planning seconds per group: easy 2.1, multi 14.2, hard 29.4

plan_think (1 run(s))
  easy  right 9/9; median calls 3.0, tools 1.0, tokens 1674, thinking 200, seconds 24.3; total tokens 20663, seconds 263 per run
  multi right 5/10; median calls 7.0, tools 4.0, tokens 9132, thinking 760, seconds 98.9; total tokens 84045, seconds 1176 per run
  hard  right 12/12; median calls 11.0, tools 9.0, tokens 12913, thinking 977, seconds 137.2; total tokens 160922, seconds 1941 per run
  all   right 26/31; median calls 7.0, tools 4.5, tokens 7546, thinking 654, seconds 98.9; total tokens 265630, seconds 3380 per run
        chains of 2: right 4/4, median calls 8.0, tokens 7546, seconds 120.0, first plan's steps [6, 6, 6, 6] (full: 6)
        chains of 3: right 4/4, median calls 11.0, tokens 12913, seconds 147.0, first plan's steps [9, 9, 9, 9] (full: 9)
        chains of 4: right 4/4, median calls 14.0, tokens 20048, seconds 218.7, first plan's steps [12, 12, 12, 12] (full: 12)
        chains that called add_days: 12/12
  late questions: used days_between 5/5, searched the handbook 5/5
  empty first plans on rule questions: 1 ['handbook-01']
  per role, per run: plan 33 calls, 59339 tokens, 2491 s; execute 163 calls, 162984 tokens, 763 s; answer 32 calls, 43307 tokens, 124 s
  stops ['answer']; replans 1; failed tool calls 7
  median planning seconds per group: easy 17.5, multi 68.2, hard 91.9
  planner: median thinking tokens 654 (most 2894), median planning seconds 68.2 (most 233.4)
```

Read by hand (part 6, "Checking the check"): two answers passed that should not have, both on open-01 (react and react_thought put the order 8 days late into the "1 to 3 days late" row). By that reading: react 25, react_thought 23, plan 26, plan_think 26 of 31. The answers are in `runs/main.json`.

The same question again for practice step 3, three hours after the main run, gave the same answers word for word (temperature 0):

```bash
uv run python labs/161-think-first-or-act-first/compare.py --server http://127.0.0.1:8161 --designs react plan --ask "Orders 00a379dfab816a83741012b71b264098 and 00b9e0f8f588d0406a3de447eb606970: how many days late was each, and how many days apart were their promised delivery dates?"
```

```
--- react: 5 model calls, 4 tool calls, 4923 tokens (0 thinking), 18.5 s, stop answer
    path: order_status > order_status > days_between > days_between
    answer: Order 00a379dfab816a83741012b71b264098 was delivered 2 days late, and its promised delivery date was 2 days apart from the actual delivery date. 

Order 00b9e0f8f588d0406a3de447eb606970 was delivered 2 days late, and its promised delivery date was also 2 days apart from the actual delivery date.
--- plan: 7 model calls, 5 tool calls, 6223 tokens (0 thinking), 50.7 s, stop answer
    plan 1. order_status: Look up the status and details for order 00a379dfab816a83741012b71b264098.
    plan 2. order_status: Look up the status and details for order 00b9e0f8f588d0406a3de447eb606970.
    plan 3. days_between: Calculate the number of days between the promised delivery dates of the two orders, using the promised delivery date from step 1 and the promised delivery date from step 2.
    plan 4. days_between: Calculate how many days late order 00a379dfab816a83741012b71b264098 was, using the promised delivery date from step 1 and the actual delivery date from step 1.
    plan 5. days_between: Calculate how many days late order 00b9e0f8f588d0406a3de447eb606970 was, using the promised delivery date from step 2 and the actual delivery date from step 2.
    path: order_status > order_status > days_between > days_between > days_between
    answer: Order 00a379dfab816a83741012b71b264098 was 2 days late, and its promised delivery date was 2 days apart from its actual delivery date.  

Order 00b9e0f8f588d0406a3de447eb606970 was 2 days late, and its promised delivery date was 175 days apart from the other order's promised delivery date.
```

Single numbers of parts 6 to 9 that the report does not print (the greeting with the thinking planner, ReAct's two-order chain, the model calls of the chains with a visible thought, the date arithmetic in a thought), read from `runs/main.json`:

```bash
uv run python - <<'PY'
import json
rows = json.load(open("labs/161-think-first-or-act-first/runs/main.json"))
row = {(r["design"], r["id"]): r for r in rows}
hello = row["plan_think", "none-01"]
print("Hello, plan_think:", hello["seconds"], "s;", hello["roles"]["plan"])
print("Hello, plan:", row["plan", "none-01"]["seconds"], "s")
react = row["react", "chain2-1"]
print("chain2-1, react:", react["seconds"], "s,", react["calls"], "calls, right:", react["right"])
thought = [r for r in rows if r["design"] == "react_thought" and r["group"] == "hard"]
print("react_thought chains, model calls:", [r["calls"] for r in thought])
print("react_thought chain2-1 answer:", row["react_thought", "chain2-1"]["answer"][-160:])
PY
```

```
Hello, plan_think: 24.3 s; {'calls': 1, 'tokens': 1002, 'thinking': 317, 'seconds': 22.9}
Hello, plan: 2.09 s
chain2-1, react: 21.24 s, 7 calls, right: True
react_thought chains, model calls: [5, 5, 5, 5, 10, 7, 7, 7, 9, 10, 9, 9]
react_thought chain2-1 answer: inal date is 2018-01-01 plus 32 days, which is 2018-01-33. Since there are only 31 days in January, the final date is 2018-02-01.

The final date is 2018-02-01.
```

The speed of writing, "about 14 tokens a second", is the server's own count in its log: over the 159 thinking requests of the runs on Qwen3-8B the mean is 14.2 tokens per second (from 11.3 to 16.9), and the two thinking answers of "17 * 23" above wrote 17.2 and 15.5. Command, on the log of the server (`server.log`, kept outside the repo): `grep thinking server.log | grep -o "[0-9.]* tokens/s" | awk '{s += $1; n++} END {print s / n, n}'`.

## The ReWOO-style plan, with and without thinking (parts 7 and 8)

```bash
uv run python labs/161-think-first-or-act-first/compare.py --server http://127.0.0.1:8161 --designs plan_fill plan_fill_think --save fill
uv run python labs/161-think-first-or-act-first/compare.py --report fill
```

```
=== 64 answers, 1 run(s) ===

plan_fill (1 run(s))
  easy  right 8/9; median calls 2.0, tools 1.0, tokens 1139, thinking 0, seconds 6.5; total tokens 13067, seconds 58 per run
  multi right 6/10; median calls 2.0, tools 2.0, tokens 3158, thinking 0, seconds 16.0; total tokens 29983, seconds 182 per run
  hard  right 1/12; median calls 3.0, tools 9.0, tokens 4504, thinking 0, seconds 40.8; total tokens 61450, seconds 536 per run
  all   right 15/31; median calls 2.0, tools 2.5, tokens 3171, thinking 0, seconds 17.4; total tokens 104500, seconds 776 per run
        chains of 2: right 0/4, median calls 3.0, tokens 3738, seconds 27.6, first plan's steps [6, 6, 6, 6] (full: 6)
        chains of 3: right 0/4, median calls 3.0, tokens 4504, seconds 40.8, first plan's steps [9, 9, 9, 9] (full: 9)
        chains of 4: right 1/4, median calls 3.5, tokens 6342, seconds 60.7, first plan's steps [12, 12, 12, 12] (full: 12)
        chains that called add_days: 12/12
  late questions: used days_between 0/5, searched the handbook 5/5
  empty first plans on rule questions: 2 ['handbook-01', 'handbook-03']
  per role, per run: plan 47 calls, 64517 tokens, 647 s; answer 32 calls, 39983 tokens, 128 s
  stops ['answer']; replans 15; failed tool calls 16
  median planning seconds per group: easy 3.2, multi 7.6, hard 38.8

plan_fill_think (1 run(s))
  easy  right 8/9; median calls 2.0, tools 1.0, tokens 1434, thinking 250, seconds 24.2; total tokens 18524, seconds 259 per run
  multi right 6/10; median calls 2.0, tools 3.0, tokens 3616, thinking 623, seconds 58.4; total tokens 40492, seconds 907 per run
  hard  right 10/12; median calls 2.0, tools 9.0, tokens 3980, thinking 1610, seconds 158.0; total tokens 57778, seconds 2184 per run
  all   right 24/31; median calls 2.0, tools 3.0, tokens 3446, thinking 623, seconds 58.4; total tokens 116794, seconds 3351 per run
        chains of 2: right 4/4, median calls 2.0, tokens 2767, seconds 93.8, first plan's steps [6, 6, 6, 6] (full: 6)
        chains of 3: right 2/4, median calls 2.0, tokens 3753, seconds 149.5, first plan's steps [9, 9, 9, 9] (full: 9)
        chains of 4: right 4/4, median calls 2.0, tokens 4620, seconds 194.9, first plan's steps [12, 12, 12, 12] (full: 12)
        chains that called add_days: 12/12
  late questions: used days_between 3/5, searched the handbook 5/5
  empty first plans on rule questions: 0 []
  per role, per run: plan 37 calls, 79133 tokens, 3218 s; answer 32 calls, 37661 tokens, 132 s
  stops ['answer']; replans 5; failed tool calls 5
  median planning seconds per group: easy 20.3, multi 51.8, hard 155.7
  planner: median thinking tokens 623 (most 4689), median planning seconds 53.6 (most 389.2)
```

The first plans of the chains with every placeholder right (part 8: 0 of 12 without thinking, 8 of 12 with), counted from `runs/fill.json`:

```bash
uv run python - <<'PY'
import json
rows = json.load(open("labs/161-think-first-or-act-first/runs/fill.json"))
def right_refs(plan):  # every placeholder of a chain plan points at the right step
    for k in range(len(plan) // 3):
        s = 3 * k
        count, move = plan[s + 1]["arguments"], plan[s + 2]["arguments"]
        if (count.get("start"), count.get("end")) != (f"#E{s + 1}.bought", f"#E{s + 1}.delivered"):
            return False
        if move.get("start") != ("2018-01-01" if k == 0 else f"#E{s}") or move.get("days") != f"#E{s + 2}":
            return False
    return True
for design in ("plan_fill", "plan_fill_think"):
    chains = [r for r in rows if r["design"] == design and r["group"] == "hard"]
    print(design, sum(right_refs(r["plans"][0]) for r in chains), "of", len(chains))
PY
```

```
plan_fill 0 of 12
plan_fill_think 8 of 12
```

## The thinking planner, three runs, and the sampled planner without thinking (part 8)

```bash
uv run python labs/161-think-first-or-act-first/compare.py --server http://127.0.0.1:8161 --designs plan_think plan_t06 --runs 2 --first-run 2 --only easy multi --save sampled
uv run python labs/161-think-first-or-act-first/compare.py --report sampled
```

```
=== 80 answers, 3 run(s) ===

plan_think (2 run(s))
  easy  right 17/18; median calls 3.0, tools 1.0, tokens 1727, thinking 202, seconds 23.4; total tokens 19444, seconds 234 per run
  multi right 9/20; median calls 7.0, tools 4.0, tokens 6952, thinking 487, seconds 76.7; total tokens 82282, seconds 953 per run
  all   right 26/38; median calls 3.5, tools 1.5, tokens 3692, thinking 311, seconds 43.8; total tokens 101725, seconds 1186 per run
  late questions: used days_between 10/10, searched the handbook 10/10
  empty first plans on rule questions: 1 ['handbook-01']
  per role, per run: plan 21 calls, 27116 tokens, 815 s; execute 55 calls, 42034 tokens, 265 s; answer 20 calls, 32575 tokens, 105 s
  stops ['answer']; replans 2; failed tool calls 11
  median planning seconds per group: easy 16.5, multi 51.0
  planner: median thinking tokens 311 (most 2125), median planning seconds 28.9 (most 174.0)
  right in one run and wrong in another: 2 ['handbook-03', 'late-08']

plan_t06 (2 run(s))
  easy  right 14/18; median calls 3.0, tools 1.0, tokens 1518, thinking 0, seconds 7.9; total tokens 14792, seconds 84 per run
  multi right 13/20; median calls 6.0, tools 3.0, tokens 5500, thinking 0, seconds 37.8; total tokens 61027, seconds 481 per run
  all   right 27/38; median calls 4.5, tools 2.0, tokens 4708, thinking 0, seconds 20.3; total tokens 75819, seconds 565 per run
  late questions: used days_between 10/10, searched the handbook 9/10
  empty first plans on rule questions: 5 ['handbook-01', 'handbook-03', 'handbook-01', 'handbook-03', 'handbook-04']
  per role, per run: plan 20 calls, 18120 tokens, 251 s; execute 47 calls, 35361 tokens, 223 s; answer 20 calls, 22338 tokens, 90 s
  stops ['answer']; replans 1; failed tool calls 6
  median planning seconds per group: easy 3.3, multi 14.7
  right in one run and wrong in another: 3 ['late-04', 'late-08', 'open-05']
```

Right answers per run on the easy and multi questions, empty first plans for the rule questions, and seconds per run (the table of part 8), counted from `runs/main.json` and `runs/sampled.json`:

```bash
uv run python - <<'PY'
import json
lab = "labs/161-think-first-or-act-first/runs/"
rows = json.load(open(lab + "main.json")) + json.load(open(lab + "sampled.json"))
for design in ("plan", "plan_t06", "plan_think"):
    for run in (1, 2, 3):
        part = [r for r in rows if r["design"] == design and r["run"] == run and r["group"] in ("easy", "multi")]
        if part:
            easy = sum(r["right"] is True for r in part if r["group"] == "easy")
            multi = sum(r["right"] is True for r in part if r["group"] == "multi")
            empty = sum(r["id"].startswith("handbook") and r["plans"][0] == [] for r in part)
            seconds = sum(r["seconds"] for r in part)
            print(f"{design:10} run {run}: easy {easy}/9, multi {multi}/10, empty rule plans {empty}/4, {seconds:.0f} s")
PY
```

```
plan       run 1: easy 7/9, multi 7/10, empty rule plans 3/4, 547 s
plan_t06   run 2: easy 7/9, multi 5/10, empty rule plans 2/4, 641 s
plan_t06   run 3: easy 7/9, multi 8/10, empty rule plans 3/4, 488 s
plan_think run 1: easy 9/9, multi 5/10, empty rule plans 1/4, 1439 s
plan_think run 2: easy 8/9, multi 5/10, empty rule plans 0/4, 1097 s
plan_think run 3: easy 9/9, multi 4/10, empty rule plans 1/4, 1276 s
```

## ReAct with thinking on every request (part 8)

```bash
uv run python labs/161-think-first-or-act-first/compare.py --server http://127.0.0.1:8161 --designs react_think --only multi chain2-1 chain3-1 chain4-1 --save react_think
uv run python labs/161-think-first-or-act-first/compare.py --report react_think
```

We stopped this run after chain2-1 (it had taken 240.5 seconds; the two longer chains would have taken several minutes each), so the saved answers are those of `--only multi chain2-1`.

```
=== 11 answers, 1 run(s) ===

react_think (1 run(s))
  multi right 8/10; median calls 3.0, tools 2.0, tokens 5288, thinking 1040, seconds 88.8; total tokens 54361, seconds 1029 per run
  hard  right 0/1; median calls 6, tools 5, tokens 9360, thinking 3206, seconds 240.5; total tokens 9360, seconds 241 per run
  all   right 8/11; median calls 3, tools 2, tokens 5377, thinking 1172, seconds 98.8; total tokens 63721, seconds 1269 per run
        chains of 2: right 0/1, median calls 6, tokens 9360, seconds 240.5
        chains that called add_days: 1/1
  late questions: used days_between 0/5, searched the handbook 5/5
  per role, per run: react 36 calls, 63721 tokens, 1269 s
  stops ['answer']; replans 0; failed tool calls 0
```

ReAct without thinking on the same 10 multi questions, from the main run: 6 right, 181 seconds, 58,235 tokens (`--report main`, line `multi` of react).

## Routing: Qwen3-8B plans, Qwen3-1.7B carries out and answers (part 9)

The server was restarted with the small model (same code, `small_server.py`), on the same card and port:

```bash
CUDA_VISIBLE_DEVICES=7 uv run uvicorn --app-dir labs/161-think-first-or-act-first small_server:app --port 8161
# INFO:     Model loaded in 13.1 s, GPU memory 3.2 GiB
uv run python labs/161-think-first-or-act-first/small_model.py --server http://127.0.0.1:8161 --save small
uv run python labs/161-think-first-or-act-first/compare.py --report small
```

The plans are the first plans of `plan` and `plan_think` in `runs/main.json`, written by Qwen3-8B; their cost is in the main report (planner of plan: 573 s; of plan_think: 2,491 s), not in this one. A replan gets the rest of the same saved plan. (A first version of the stand-in returned an empty plan on a replan, which dropped the rest of the plan; it was replaced before this run, and its answers were thrown away.)

```
=== 96 answers, 1 run(s) ===

react_small (1 run(s))
  easy  right 5/9; median calls 2.0, tools 1.0, tokens 1532, thinking 0, seconds 5.4; total tokens 65046, seconds 59 per run
  multi right 2/10; median calls 4.0, tools 4.0, tokens 9086, thinking 0, seconds 13.9; total tokens 108511, seconds 156 per run
  hard  right 0/12; median calls 4.0, tools 8.0, tokens 5241, thinking 0, seconds 17.7; total tokens 88791, seconds 235 per run
  all   right 7/31; median calls 4.0, tools 6.0, tokens 5241, thinking 0, seconds 12.5; total tokens 262348, seconds 450 per run
        chains of 2: right 0/4, median calls 4.0, tokens 4369, seconds 12.2
        chains of 3: right 0/4, median calls 4.0, tokens 5286, seconds 17.7
        chains of 4: right 0/4, median calls 4.0, tokens 5626, seconds 24.2
        chains that called add_days: 10/12
  late questions: used days_between 4/5, searched the handbook 4/5
  per role, per run: react 144 calls, 262348 tokens, 448 s
  stops ['answer', 'ping_pong', 'repeated_call']; replans 0; failed tool calls 44

plan_small (1 run(s))
  easy  right 6/9; median calls 2.5, tools 0.5, tokens 406, thinking 0, seconds 2.7; total tokens 5453, seconds 29 per run
  multi right 1/10; median calls 7.0, tools 3.0, tokens 4916, thinking 0, seconds 14.8; total tokens 71281, seconds 182 per run
  hard  right 9/12; median calls 11.0, tools 9.0, tokens 10710, thinking 0, seconds 17.4; total tokens 136504, seconds 227 per run
  all   right 16/31; median calls 7.0, tools 4.0, tokens 5414, thinking 0, seconds 13.4; total tokens 213238, seconds 438 per run
        chains of 2: right 4/4, median calls 8.0, tokens 6142, seconds 11.8, first plan's steps [6, 6, 6, 6] (full: 6)
        chains of 3: right 2/4, median calls 11.0, tokens 10710, seconds 17.4, first plan's steps [9, 9, 9, 9] (full: 9)
        chains of 4: right 3/4, median calls 14.0, tokens 17072, seconds 27.2, first plan's steps [12, 12, 12, 12] (full: 12)
        chains that called add_days: 12/12
  late questions: used days_between 5/5, searched the handbook 5/5
  empty first plans on rule questions: 3 ['handbook-01', 'handbook-03', 'handbook-04']
  per role, per run: plan 42 calls, 0 tokens, 0 s; execute 167 calls, 177050 tokens, 353 s; answer 32 calls, 36188 tokens, 83 s
  stops ['answer']; replans 10; failed tool calls 26
  median planning seconds per group: easy 0.0, multi 0.0, hard 0.0

plan_think_small (1 run(s))
  easy  right 8/9; median calls 3.0, tools 1.0, tokens 744, thinking 0, seconds 4.1; total tokens 10883, seconds 35 per run
  multi right 2/10; median calls 7.5, tools 3.5, tokens 6502, thinking 0, seconds 15.2; total tokens 69920, seconds 181 per run
  hard  right 8/12; median calls 11.0, tools 9.0, tokens 10628, thinking 0, seconds 18.7; total tokens 145095, seconds 257 per run
  all   right 18/31; median calls 8.0, tools 4.0, tokens 5642, thinking 0, seconds 14.4; total tokens 225898, seconds 474 per run
        chains of 2: right 3/4, median calls 8.0, tokens 5750, seconds 11.8, first plan's steps [6, 6, 6, 6] (full: 6)
        chains of 3: right 4/4, median calls 11.0, tokens 10628, seconds 17.2, first plan's steps [9, 9, 9, 9] (full: 9)
        chains of 4: right 1/4, median calls 14.5, tokens 17718, seconds 29.0, first plan's steps [12, 12, 12, 12] (full: 12)
        chains that called add_days: 12/12
  late questions: used days_between 5/5, searched the handbook 5/5
  empty first plans on rule questions: 1 ['handbook-01']
  per role, per run: plan 47 calls, 0 tokens, 0 s; execute 178 calls, 183656 tokens, 385 s; answer 32 calls, 42242 tokens, 86 s
  stops ['answer']; replans 15; failed tool calls 44
  median planning seconds per group: easy 0.0, multi 0.0, hard 0.0
```

For comparison, the same two roles on Qwen3-8B in the main run (`--report main`, "per role"): plan: execute 751 s and answer 124 s; plan_think: execute 763 s and answer 124 s.
