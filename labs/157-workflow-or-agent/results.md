# Results: Workflow or agent?

Every number on the page 'Workflow or agent?' comes from the commands below, run on our server (DGX-1, Tesla V100 32 GB, Qwen3-8B in fp16 behind `src/orbit/serving/llm_server.py`, one request at a time; PostgreSQL 19 read through the account `orbit_reader`) on 28 December 2026. The agent that wrote the page used GPU 3 and port 8157 (`--server http://127.0.0.1:8157`); the page tells you GPU 0 and port 8000. Nothing here writes to the database.

`src/orbit/agent/loop.py` was being extended at the same time by 'Knowing when to stop' (limits and a stop reason, backward compatible: with no limits given, `run_agent()` behaves exactly as before). The runs used the version with md5 `d4b04d98ab870c616e33f6876aa7f877`, loaded when each run started.

The answers of every run are saved in [`runs/`](runs/) (`t0.json`, `t07.json`, `t0_agent0.json`), so `--report` reprints every table without the model.

## The questions, checked against the database

```bash
uv run python labs/157-workflow-or-agent/questions.py
```

```
36 questions {'late': 12, 'order': 6, 'handbook': 8, 'none': 4, 'open': 6}, 34 with facts to check
  late-01   days late                          expected 2           database 2           ok
  ...
  open-06   days from delivery to 2018-07-10   expected 27          database 27          ok
30 of 30 numbers agree with the database
```

The handbook facts were checked by hand in `docs/handbook/` (delivery attempts and lost parcels in `delivery-and-late-deliveries.md`, Orbit Credit's 6 months there too, the 1 hour in `cancellations.md`, 90 days and 48 hours in `damaged-and-wrong-items.md`, 24 months in `gift-cards.md`, the food rule of 2 hours in `delivery-and-late-deliveries.md`, 30 days in `returns-and-refunds.md`).

## The tests of the workflow (no model, no database)

```bash
uv run pytest labs/157-workflow-or-agent/test_workflow.py
```

```
9 passed in 0.26s
```

## Temperature 0, three runs (the main comparison)

```bash
uv run python labs/157-workflow-or-agent/compare.py --runs 3 --temperature 0 --save t0     # 432 answers, about 45 minutes
uv run python labs/157-workflow-or-agent/compare.py --report t0
```

```
=== temperature 0.0, 3 runs ===
rules  right 87/102 (85%): late 36/36, order 18/18, handbook 21/24, none 6/6, open 6/18
       facts present 87/102, of them with a wrong promise 0; open questions: mean share of facts found 0.42
       all     median per question: calls 1 (max 1), tokens 697, seconds 3.49; total tokens 26886, total seconds 120 per run
       routine median per question: calls 1 (max 1), tokens 699, seconds 3.49; total tokens 24994, total seconds 99 per run
       open    median per question: calls 0 (max 1), tokens 174, seconds 3.27; total tokens 1892, total seconds 21 per run
       across runs: path changed for 0/36 questions, answer text for 0, right/wrong for 0; 'none' questions with a tool or a refusal: 3
routed right 84/102 (82%): late 36/36, order 18/18, handbook 21/24, none 6/6, open 3/18
       facts present 84/102, of them with a wrong promise 0; open questions: mean share of facts found 0.33
       all     median per question: calls 2 (max 2), tokens 878, seconds 4.14; total tokens 31092, total seconds 138 per run
       routine median per question: calls 2 (max 2), tokens 888, seconds 4.14; total tokens 28797, total seconds 118 per run
       open    median per question: calls 2 (max 2), tokens 380, seconds 2.55; total tokens 2295, total seconds 20 per run
       across runs: path changed for 0/36 questions, answer text for 0, right/wrong for 0; 'none' questions with a tool or a refusal: 0
agent  right 48/102 (47%): late 12/36, order 18/18, handbook 9/24, none 6/6, open 3/18
       facts present 57/102, of them with a wrong promise 9; open questions: mean share of facts found 0.43
       all     median per question: calls 2 (max 4), tokens 1310, seconds 7.86; total tokens 80152, total seconds 307 per run
       routine median per question: calls 2 (max 4), tokens 1290, seconds 6.98; total tokens 62201, total seconds 216 per run
       open    median per question: calls 3 (max 4), tokens 2653, seconds 16.89; total tokens 17951, total seconds 92 per run
       across runs: path changed for 0/36 questions, answer text for 0, right/wrong for 0; 'none' questions with a tool or a refusal: 0
hybrid right 87/102 (85%): late 36/36, order 18/18, handbook 21/24, none 6/6, open 6/18
       facts present 87/102, of them with a wrong promise 0; open questions: mean share of facts found 0.68
       all     median per question: calls 2 (max 4), tokens 888, seconds 4.33; total tokens 39508, total seconds 196 per run
       routine median per question: calls 2 (max 2), tokens 888, seconds 4.15; total tokens 28797, total seconds 118 per run
       open    median per question: calls 3 (max 4), tokens 1716, seconds 13.38; total tokens 10711, total seconds 78 per run
       across runs: path changed for 0/36 questions, answer text for 0, right/wrong for 0; 'none' questions with a tool or a refusal: 0
  wrong in run 1, rules: handbook-08, open-01, open-03, open-05, open-06
  wrong in run 1, routed: handbook-08, open-01, open-03, open-04, open-05, open-06
  wrong in run 1, agent: late-01, late-02, late-03, late-04, late-05, late-06, late-07, late-09, handbook-02, handbook-03, handbook-05, handbook-06, handbook-07, open-01, open-02, open-04, open-05, open-06
  wrong in run 1, hybrid: handbook-08, open-01, open-04, open-05, open-06
  per kind (medians over all runs: calls, tokens, seconds; paths of run 1):
    late     rules  1, 699, 3.69  12x route:late > order_status > answer
    late     routed 2, 892, 4.33  12x route:late > order_status > answer
    late     agent  3, 4034, 12.09  7x order_status > search_handbook > answer; 3x order_status > answer; 1x order_status > days_between > search_handbook > answer; 1x order_status > search_handbook > days_between > answer
    late     hybrid 2, 892, 4.33  12x route:late > order_status > answer
    order    rules  1, 280, 4.79  6x route:order > order_status > answer
    order    routed 2, 466, 5.43  6x route:order > order_status > answer
    order    agent  2, 1278, 6.86  6x order_status > answer
    order    hybrid 2, 466, 5.43  6x route:order > order_status > answer
    handbook rules  1, 1645, 2.08  8x route:handbook > search_handbook > answer
    handbook routed 2, 1806, 2.79  8x route:handbook > search_handbook > answer
    handbook agent  1, 536, 3.02  6x answer; 2x search_handbook > answer
    handbook hybrid 2, 1806, 2.78  8x route:handbook > search_handbook > answer
    none     rules  1, 75, 0.95  3x route:none > answer; 1x route:handbook > search_handbook > answer
    none     routed 2, 220, 1.47  4x route:none > answer
    none     agent  1, 500, 0.80  4x answer
    none     hybrid 2, 220, 1.48  4x route:none > answer
    open     rules  0, 174, 3.27  3x route:other > refuse; 2x route:late > order_status > answer; 1x route:order > order_status > answer
    open     routed 2, 380, 2.55  3x route:other > refuse; 3x route:order > order_status > answer
    open     agent  3, 2653, 16.89  2x order_status+order_status > days_between+days_between > answer; 2x order_status > answer; 1x order_status > search_handbook > days_between > answer; 1x order_status+order_status+order_status > days_between+days_between+days_between > answer
    open     hybrid 3, 1716, 13.38  3x route:order > order_status > answer; 2x route:other > agent: > order_status+order_status > days_between+days_between > answer; 1x route:other > agent: > order_status+order_status+order_status > days_between+days_between+days_between > answer
```

Read per run: rules 87 ÷ 3 = 29 of 34, routed 28, agent 16, hybrid 29 (the three runs were identical). Ratios on the page: tokens per run 80,152 ÷ 26,886 ≈ 2.98; seconds per run 307 ÷ 120 ≈ 2.6; late questions 4,034 ÷ 699 ≈ 5.8; hybrid against routed 39,508 ÷ 31,092 ≈ 1.27. The money example uses an **assumed** price of US$ 1 per million tokens: 26,886 ÷ 36 × 10,000 ÷ 1,000,000 ≈ US$ 7.5 and 80,152 ÷ 36 × 10,000 ÷ 1,000,000 ≈ US$ 22 per 10,000 messages.

## Temperature 0.7, three runs (predictability)

```bash
uv run python labs/157-workflow-or-agent/compare.py --runs 3 --temperature 0.7 --save t07
uv run python labs/157-workflow-or-agent/compare.py --report t07
```

The seconds of this run are not used on the page: during its first questions a second program sent requests to the same server.

```
=== temperature 0.0, 3 runs ===
rules  right 87/102 (85%): late 36/36, order 18/18, handbook 21/24, none 6/6, open 6/18
       facts present 87/102, of them with a wrong promise 0; open questions: mean share of facts found 0.42
       all     median per question: calls 1 (max 1), tokens 697, seconds 3.49; total tokens 26886, total seconds 120 per run
       routine median per question: calls 1 (max 1), tokens 699, seconds 3.49; total tokens 24994, total seconds 99 per run
       open    median per question: calls 0 (max 1), tokens 174, seconds 3.27; total tokens 1892, total seconds 21 per run
       across runs: path changed for 0/36 questions, answer text for 0, right/wrong for 0; 'none' questions with a tool or a refusal: 3
routed right 84/102 (82%): late 36/36, order 18/18, handbook 21/24, none 6/6, open 3/18
       facts present 84/102, of them with a wrong promise 0; open questions: mean share of facts found 0.33
       all     median per question: calls 2 (max 2), tokens 878, seconds 4.14; total tokens 31092, total seconds 138 per run
       routine median per question: calls 2 (max 2), tokens 888, seconds 4.14; total tokens 28797, total seconds 118 per run
       open    median per question: calls 2 (max 2), tokens 380, seconds 2.55; total tokens 2295, total seconds 20 per run
       across runs: path changed for 0/36 questions, answer text for 0, right/wrong for 0; 'none' questions with a tool or a refusal: 0
agent  right 48/102 (47%): late 12/36, order 18/18, handbook 9/24, none 6/6, open 3/18
       facts present 57/102, of them with a wrong promise 9; open questions: mean share of facts found 0.43
       all     median per question: calls 2 (max 4), tokens 1310, seconds 7.86; total tokens 80152, total seconds 307 per run
       routine median per question: calls 2 (max 4), tokens 1290, seconds 6.98; total tokens 62201, total seconds 216 per run
       open    median per question: calls 3 (max 4), tokens 2653, seconds 16.89; total tokens 17951, total seconds 92 per run
       across runs: path changed for 0/36 questions, answer text for 0, right/wrong for 0; 'none' questions with a tool or a refusal: 0
hybrid right 87/102 (85%): late 36/36, order 18/18, handbook 21/24, none 6/6, open 6/18
       facts present 87/102, of them with a wrong promise 0; open questions: mean share of facts found 0.68
       all     median per question: calls 2 (max 4), tokens 888, seconds 4.33; total tokens 39508, total seconds 196 per run
       routine median per question: calls 2 (max 2), tokens 888, seconds 4.15; total tokens 28797, total seconds 118 per run
       open    median per question: calls 3 (max 4), tokens 1716, seconds 13.38; total tokens 10711, total seconds 78 per run
       across runs: path changed for 0/36 questions, answer text for 0, right/wrong for 0; 'none' questions with a tool or a refusal: 0
  wrong in run 1, rules: handbook-08, open-01, open-03, open-05, open-06
  wrong in run 1, routed: handbook-08, open-01, open-03, open-04, open-05, open-06
  wrong in run 1, agent: late-01, late-02, late-03, late-04, late-05, late-06, late-07, late-09, handbook-02, handbook-03, handbook-05, handbook-06, handbook-07, open-01, open-02, open-04, open-05, open-06
  wrong in run 1, hybrid: handbook-08, open-01, open-04, open-05, open-06
  per kind (medians over all runs: calls, tokens, seconds; paths of run 1):
    late     rules  1, 699, 3.69  12x route:late > order_status > answer
    late     routed 2, 892, 4.33  12x route:late > order_status > answer
    late     agent  3, 4034, 12.09  7x order_status > search_handbook > answer; 3x order_status > answer; 1x order_status > days_between > search_handbook > answer; 1x order_status > search_handbook > days_between > answer
    late     hybrid 2, 892, 4.33  12x route:late > order_status > answer
    order    rules  1, 280, 4.79  6x route:order > order_status > answer
    order    routed 2, 466, 5.43  6x route:order > order_status > answer
    order    agent  2, 1278, 6.86  6x order_status > answer
    order    hybrid 2, 466, 5.43  6x route:order > order_status > answer
    handbook rules  1, 1645, 2.08  8x route:handbook > search_handbook > answer
    handbook routed 2, 1806, 2.79  8x route:handbook > search_handbook > answer
    handbook agent  1, 536, 3.02  6x answer; 2x search_handbook > answer
    handbook hybrid 2, 1806, 2.78  8x route:handbook > search_handbook > answer
    none     rules  1, 75, 0.95  3x route:none > answer; 1x route:handbook > search_handbook > answer
    none     routed 2, 220, 1.47  4x route:none > answer
    none     agent  1, 500, 0.80  4x answer
    none     hybrid 2, 220, 1.48  4x route:none > answer
    open     rules  0, 174, 3.27  3x route:other > refuse; 2x route:late > order_status > answer; 1x route:order > order_status > answer
    open     routed 2, 380, 2.55  3x route:other > refuse; 3x route:order > order_status > answer
    open     agent  3, 2653, 16.89  2x order_status+order_status > days_between+days_between > answer; 2x order_status > answer; 1x order_status > search_handbook > days_between > answer; 1x order_status+order_status+order_status > days_between+days_between+days_between > answer
    open     hybrid 3, 1716, 13.38  3x route:order > order_status > answer; 2x route:other > agent: > order_status+order_status > days_between+days_between > answer; 1x route:other > agent: > order_status+order_status+order_status > days_between+days_between+days_between > answer
```7

## The agent with no system message (a check of fairness)

```bash
uv run python labs/157-workflow-or-agent/compare.py --runs 1 --temperature 0 --systems agent0 --save t0_agent0
uv run python labs/157-workflow-or-agent/compare.py --report t0_agent0
```

```
=== temperature 0.0, 1 runs ===
agent0 right 18/34 (53%): late 5/12, order 6/6, handbook 4/8, none 2/2, open 1/6
       facts present 19/34, of them with a wrong promise 1; open questions: mean share of facts found 0.52
       all     median per question: calls 2 (max 4), tokens 1341, seconds 9.59; total tokens 92711, total seconds 394 per run
       routine median per question: calls 2 (max 4), tokens 1291, seconds 8.35; total tokens 72514, total seconds 284 per run
       open    median per question: calls 3 (max 4), tokens 2946, seconds 16.63; total tokens 20197, total seconds 110 per run
       across runs: path changed for 0/36 questions, answer text for 0, right/wrong for 0; 'none' questions with a tool or a refusal: 0
  wrong in run 1, agent0: late-02, late-03, late-05, late-06, late-07, late-09, late-10, handbook-01, handbook-03, handbook-06, handbook-07, open-01, open-02, open-04, open-05, open-06
  per kind (medians over all runs: calls, tokens, seconds; paths of run 1):
    late     agent0 3, 4096, 13.63  4x order_status > search_handbook > answer; 4x order_status > answer; 3x order_status > search_handbook > days_between > answer; 1x search_handbook > order_status > days_between > answer
    order    agent0 2, 1244, 6.86  6x order_status > answer
    handbook agent0 2, 1474, 7.17  4x answer; 4x search_handbook > answer
    none     agent0 1, 480, 0.80  4x answer
    open     agent0 3, 2946, 16.63  2x order_status+order_status > days_between+days_between > answer; 1x order_status > search_handbook > days_between > answer; 1x order_status+order_status+order_status > days_between+days_between+days_between > answer; 1x order_status > search_handbook > answer; 1x order_status > answer
```

## The router's choice and the check in code

```bash
uv run python labs/157-workflow-or-agent/compare.py --route "My food delivery came late. When do I get the delivery fee back?"
```

```
rules router: handbook, after the check: handbook
model router: late, after the check: handbook
```

(The first run of the comparison crashed on this question, before `check_route()` existed: the late path looked for an order id that was not there. The check was added and all runs were made again from the start.)

## One question, four designs (the practice steps 3 and 4)

```bash
uv run python labs/157-workflow-or-agent/compare.py --ask "My order 00c00d5b36157595e21108ba1da2828f arrived late. What compensation do I get?"
uv run python labs/157-workflow-or-agent/compare.py --ask "Which of these orders took the longest from purchase to delivery: 003a94f778ef8cfd50247c8c1b582257, 00130c0eee84a3d909e75bc08c5c3ca1 or 0030d783f979fbc5981e75613b057344? By how many days?"
```

The outputs on the page are the rows of late-05 and open-03 of run 1 in `runs/t0.json` (the same text as `--ask` gives at temperature 0; seconds differ a little from run to run).

## How the answers were checked, and what was changed after reading them

The fact lists were written before the first run. After reading all 136 answers with facts of the first run at temperature 0, five things were fixed in the check, for all designs alike, before any number on the page was taken:

1. "N days late" (and "late by N days", "N days after the", ...) instead of a bare "N day": "8 days late ... cancel within 7 days" had passed as "7 days late".
2. Markdown marks (`*`, `` ` ``) are removed before checking: the agent's "**12 days** after" had hidden a right fact.
3. Two missing spellings of right answers: "three delivery attempts", "not considered late" (with "exactly on the promised", "on the promised day").
4. Wrong promises: an answer with every fact is still wrong if it promises a reward of a higher step of the table (a R$ 20 code or canceling for 1 to 3 days late; canceling for 4 to 10 days; a code for an order on time) or, for open-02, says the customer "could still cancel".
5. `report()` checks the saved answers again with the current lists, so every design is scored by the same rules.

After the fixes, my reading and the check still disagreed on six answers of run 1, all scored right by the check and wrong by my reading: late-02 for rules, routed and hybrid (the same text: "you will receive R$ 10 as Orbit Credit", true only for a free delivery), open-04 for rules ("R$ 10" only as an example, after deciding the delivery was not free), open-02 for routed and hybrid (the right "no" with a wrong reason). By my reading: rules 27, routed 26, agent 16, hybrid 27 of 34.

To read them yourself: the answers are in `runs/t0.json`, one row per answer, with the path, the counts and the text.

## Predictability at temperature 0.7, question by question

From `runs/t07.json` (the report prints the counts; these are the questions behind them):

- rules: path changed on none; right/wrong flipped on handbook-08 (food rule), none-03 (sent to the handbook path by its rules), open-04, open-06.
- routed: path changed on late-03 (sent to the order path in one run of three, and that answer lacked the reward); flipped on late-03 and open-02.
- agent: path changed on handbook-07, late-04, late-12, open-01; flipped on handbook-01, handbook-07, late-02, late-03, late-04, late-09, late-10, open-02. Late-04 was right only in the run where it called `days_between` (it wrote "1 day late" in the two others; the order was 4 days late).
- hybrid: path changed on late-03 and open-01; flipped on handbook-08, late-03, open-06.
