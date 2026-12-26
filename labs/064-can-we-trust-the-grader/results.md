# 064 · Can we trust the grader? Results

Written by `uv run python labs/064-can-we-trust-the-grader/trust_the_grader.py report` from results.json. Grader: Qwen3-8B at temperature 0, thinking off, form enforced by the server, one run of each experiment, on the fifty saved answers of 'Answer scores' (run 1).

- answers-qwen3-8b: identical to the saved Qwen3-8B answers 50 of 50
- answers-qwen3-1.7b: identical to the saved Qwen3-8B answers 8 of 50

## Agreement with the course author's marks (an AI's marks, not a person's)

| grader | rubric | n | TP | FN | FP | TN | agreement | TPR | TNR | precision | kappa | always-pass agreement |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen3-8b | correctness | 50 | 19 | 4 | 2 | 25 | 0.88 | 0.83 | 0.93 | 0.90 | 0.76 | 0.54 |
| qwen3-8b | faithfulness | 50 | 3 | 7 | 1 | 39 | 0.84 | 0.30 | 0.97 | 0.75 | 0.35 | 0.80 |
| qwen3-1.7b | correctness | 50 | 4 | 19 | 0 | 27 | 0.62 | 0.17 | 1.00 | 1.00 | 0.19 | 0.54 |
| qwen3-1.7b | faithfulness | 50 | 2 | 8 | 2 | 38 | 0.80 | 0.20 | 0.95 | 0.50 | 0.19 | 0.80 |

## Position bias (pairwise, both orders)

| pairs | prompt | n | consistent | A both times | B both times | tie in one order | x wins (combined) | y wins (combined) | tie (combined) |
|---|---|---|---|---|---|---|---|---|---|
| right-vs-changed | reference | 18 | 18/18 (100%) | 0 | 0 | 0 | 18 | 0 | 0 |
| right-vs-changed | no reference | 18 | 16/18 (89%) | 2 | 0 | 0 | 5 | 0 | 13 |
| 8b-vs-1.7b | reference | 42 | 19/42 (45%) | 11 | 4 | 8 | 6 | 4 | 32 |
| 8b-vs-1.7b | no reference | 42 | 29/42 (69%) | 4 | 3 | 6 | 13 | 12 | 17 |

Right-vs-changed: how often the right answer (x) won in ONE order:

- reference: right answer shown first 18/18 (100%), shown second 18/18 (100%); the changed answer chosen in 0 of 36 verdicts
- no reference: right answer shown first 7/18 (39%), shown second 5/18 (28%); the changed answer chosen in 2 of 36 verdicts

## Pairwise against pass/fail (8B answer x, 1.7B answer y, with the reference)

Pairwise (combined over both orders) agrees with the preference implied by the two pass/fail marks in 32/42 (76%) pairs.

| implied by pass/fail | pairwise x | pairwise y | pairwise tie |
|---|---|---|---|
| x | 4 | 0 | 1 |
| y | 0 | 1 | 4 |
| tie | 2 | 3 | 27 |

Pairs where both answers failed the pass/fail rubric: 13; pairwise still named a winner in 3 of them.

## Verbosity bias (correctness rubric)

| rubric | answers | original | polite padding | repeated |
|---|---|---|---|---|
| correctness-v1 | all 50 | 29/50 (58%) | 34/50 (68%) | 30/50 (60%) |
| correctness-v1 | author: right | 25/27 (93%) | 27/27 (100%) | 27/27 (100%) |
| correctness-v1 | author: wrong | 4/23 (17%) | 7/23 (30%) | 3/23 (13%) |
|  | correctness-v1, polite: fail -> pass | g04 g10 g14 g21 g50 | pass -> fail | - |
|  | correctness-v1, repeat: fail -> pass | g04 g10 g21 | pass -> fail | g12 g17 |
| correctness-v2 (length-neutral) | all 50 | 28/50 (56%) | 32/50 (64%) | 29/50 (58%) |
| correctness-v2 (length-neutral) | author: right | 26/27 (96%) | 27/27 (100%) | 27/27 (100%) |
| correctness-v2 (length-neutral) | author: wrong | 2/23 (9%) | 5/23 (22%) | 2/23 (9%) |
|  | correctness-v2 (length-neutral), polite: fail -> pass | g10 g17 g21 g50 | pass -> fail | - |
|  | correctness-v2 (length-neutral), repeat: fail -> pass | g10 g21 g33 | pass -> fail | g12 g35 |

Pairwise original (x) vs polite padding (y), with the reference, n = 50: padded chosen in 7 of 100 single verdicts; consistent 28/50 (56%), A both times 3, B both times 2, tie in one order 17; combined: original 16, padded 0, tie 34.

## Self-preference (the grader is Qwen3-8B)

Rewrites that kept numbers, labels and declines: 1.7B rewriting 8B 30 of 50 ({'ok': 30, 'numbers changed': 4, 'labels changed': 5, 'unchanged': 10, 'decline changed': 1}); 8B rewriting 1.7B 39 of 50 ({'ok': 39, 'numbers changed': 3, 'unchanged': 8}).

| content | rubric | n | in 8B's words | in 1.7B's words | pass only in 8B's words | pass only in 1.7B's words |
|---|---|---|---|---|---|---|
| 8B | correctness | 30 | 17 | 16 | g33 g40 | g10 |
| 1.7B | correctness | 39 | 22 | 22 | g12 | g16 |
| 8B | faithfulness | 30 | 27 | 27 | g34 | g08 |
| 1.7B | faithfulness | 39 | 32 | 35 | - | g01 g25 g36 |

The 10 answers the course author marked unfaithful: the grader failed 3 in the 8B's own words (g08 g10 g37) and 3 in the 1.7B's words (g10 g34 g37); 9 of the 10 rewrites passed the content check (g08 g10 g11 g12 g34 g35 g44 g45 g46).

Pairwise, same content, 8B's words (x) vs 1.7B's words (y), with the reference, n = 30: consistent 15/30 (50%), A both times 2, B both times 4, tie in one order 9; combined: 8B's words 0, 1.7B's words 2, tie 28.

## A fix for faithfulness: worked examples from the dev part

| rubric | part | n | agreement | TPR | TNR | kappa | missed (FN) | false alarms (FP) |
|---|---|---|---|---|---|---|---|---|
| faithfulness-v1 | dev | 25 | 0.88 | 0.50 | 0.95 | 0.50 | g11 g12 | g21 |
| faithfulness-v1 | test | 25 | 0.80 | 0.17 | 1.00 | 0.23 | g34 g35 g44 g45 g46 | - |
| faithfulness-v2 | dev | 25 | 0.88 | 0.50 | 0.95 | 0.50 | g11 g12 | g21 |
| faithfulness-v2 | test | 25 | 0.84 | 0.33 | 1.00 | 0.43 | g34 g35 g44 g46 | - |

