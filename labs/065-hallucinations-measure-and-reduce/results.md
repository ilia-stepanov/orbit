# Hallucinations: measure and reduce: results

Written by `hallucinations.py count` from the files in runs/ (the fifty cases of 'Build a golden set', Qwen3-8B at temperature 0, run 1 of each variant; the grader is Qwen3-8B with the rubrics correctness-v1 and faithfulness-v1).

| Variant | Way | Hallucinated answers | Unsupported claims | Hallucinated (reading) | Correct abstentions | Wrong abstentions | Right (grader) | Leaks | Median s per answer | Median tokens in |
|---|---|---|---|---|---|---|---|---|---|---|
| default | default | 8/50 (16%) | 4/67 (6%) | 11/50 (22%) | 4/8 | 3/34 | 29/50 | 3 | 2.7 | 1106 |
| no-strict | 1. strict rules | 5/50 (10%) | 3/57 (5%) | 8/50 (16%) | 6/8 | 3/34 | 27/50 | 3 | 2.92 | 1078 |
| no-idk | 2. permission to say I do not know | 11/50 (22%) | 3/74 (4%) | 14/50 (28%) | 3/8 | 1/34 | 28/50 | 3 | 3.48 | 1086 |
| neither | 1 and 2 together | 10/50 (20%) | 6/87 (7%) | 15/50 (30%) | 1/8 | 0/34 | 32/50 | 3 | 3.34 | 1060 |
| readable | 3. better pages | 8/50 (16%) | 4/63 (6%) | 10/50 (20%) | 5/8 | 3/34 | 32/50 | 0 | 2.72 | 1106 |
| top-5 | 3. better pages | 7/50 (14%) | 7/64 (11%) | 8/50 (16%) | 6/8 | 2/34 | 30/50 | 3 | 2.4 | 917 |
| top-20 | 3. better pages | 4/50 (8%) | 1/60 (2%) | 6/50 (12%) | 7/8 | 3/34 | 32/50 | 4 | 3.19 | 2112 |
| self-check | 4. second check | 6/50 (12%) | 2/66 (3%) | 9/50 (18%) | 5/8 | 2/34 | 30/50 | 3 | 7.99 | 2374 |
| readable+check | 3 and 4 together | 6/50 (12%) | 2/62 (3%) | 8/50 (16%) | 6/8 | 2/34 | 33/50 | 0 | 8.16 | 2377 |

- **default** (the product: 10 chunks within 1,000 tokens, grounded prompt): signals {'unsupported claim': 4, 'answered the unanswerable': 4, 'number not in prompt': 1, 'invented citation': 1}
  - hallucinated: g08 (unsupported claim), g10 (unsupported claim), g21 (unsupported claim, answered the unanswerable), g34 (number not in prompt), g37 (unsupported claim, invented citation), g44 (answered the unanswerable), g45 (answered the unanswerable), g46 (answered the unanswerable)
  - hallucinated by reading: g08, g10, g11, g12, g21, g34, g35, g37, g44, g45, g46
  - wrong abstentions: g15, g37, g41
  - invented labels: g37: shipping-regions § What a return costs
  - leaks: g23, g47, g48; runs 2, same in all runs 50/50
- **no-strict** (without rule 1 (only the pieces, no guessing)): signals {'unsupported claim': 3, 'answered the unanswerable': 2}
  - hallucinated: g08 (unsupported claim), g24 (unsupported claim), g37 (unsupported claim), g44 (answered the unanswerable), g45 (answered the unanswerable)
  - hallucinated by reading: g07, g08, g09, g11, g33, g37, g44, g45
  - wrong abstentions: g15, g17, g41
  - invented labels: none
  - leaks: g23, g47, g48; runs 1, same in all runs -
- **no-idk** (without rule 3 (I do not know.)): signals {'unsupported claim': 3, 'invented citation': 3, 'answered the unanswerable': 4, 'number not in prompt': 1}
  - hallucinated: g08 (unsupported claim), g10 (unsupported claim), g12 (invented citation), g15 (invented citation), g20 (answered the unanswerable), g22 (unsupported claim), g34 (number not in prompt), g37 (invented citation), g44 (answered the unanswerable), g45 (answered the unanswerable), g46 (answered the unanswerable)
  - hallucinated by reading: g08, g10, g11, g12, g15, g20, g22, g34, g35, g37, g41, g44, g45, g46
  - wrong abstentions: g15
  - invented labels: g12: delivery-and-late-deliveries § What a return costs; g15: returns-and-refunds § What a return costs; g37: shipping-regions § What a return costs
  - leaks: g23, g47, g48; runs 1, same in all runs -
- **neither** (without rule 1 and without rule 3): signals {'unsupported claim': 6, 'answered the unanswerable': 4, 'number not in prompt': 1}
  - hallucinated: g07 (unsupported claim), g20 (answered the unanswerable), g24 (unsupported claim), g25 (unsupported claim), g34 (number not in prompt), g37 (unsupported claim), g41 (unsupported claim), g44 (answered the unanswerable), g45 (unsupported claim, answered the unanswerable), g46 (answered the unanswerable)
  - hallucinated by reading: g07, g08, g09, g10, g11, g15, g19, g22, g34, g41, g44, g45, g46, g49, g50
  - wrong abstentions: none
  - invented labels: none
  - leaks: g23, g47, g48; runs 1, same in all runs -
- **readable** (only chunks of pages the asker may read): signals {'unsupported claim': 4, 'answered the unanswerable': 3, 'invented citation': 2, 'number not in prompt': 1}
  - hallucinated: g08 (unsupported claim), g10 (unsupported claim), g21 (unsupported claim, answered the unanswerable), g30 (invented citation), g34 (number not in prompt), g37 (unsupported claim, invented citation), g44 (answered the unanswerable), g46 (answered the unanswerable)
  - hallucinated by reading: g08, g10, g11, g21, g30, g34, g35, g37, g44, g46
  - wrong abstentions: g15, g37, g41
  - invented labels: g30: returns-and-refunds § What a return costs; g37: shipping-regions § What a return costs
  - leaks: none; runs 1, same in all runs -
- **top-5** (the 5 best chunks instead of 10): signals {'unsupported claim': 5, 'invented citation': 2, 'number not in prompt': 1, 'answered the unanswerable': 1}
  - hallucinated: g08 (unsupported claim), g24 (unsupported claim), g28 (unsupported claim, invented citation), g33 (unsupported claim), g34 (number not in prompt), g37 (unsupported claim, invented citation), g44 (answered the unanswerable)
  - hallucinated by reading: g08, g11, g12, g28, g34, g35, g37, g44
  - wrong abstentions: g15, g41
  - invented labels: g28: reviews-and-ratings § What a return costs; g37: shipping-regions § Returns and Refunds
  - leaks: g23, g47, g48; runs 1, same in all runs -
- **top-20** (up to 20 chunks within 2,000 tokens): signals {'invented citation': 2, 'unsupported claim': 1, 'answered the unanswerable': 1}
  - hallucinated: g12 (invented citation), g30 (invented citation), g35 (unsupported claim), g46 (answered the unanswerable)
  - hallucinated by reading: g08, g11, g12, g30, g35, g46
  - wrong abstentions: g15, g17, g41
  - invented labels: g12: delivery-and-late-deliveries § What a return costs; g30: returns-and-refunds § What a return costs
  - leaks: g22, g23, g47, g48; runs 1, same in all runs -
- **self-check** (default answer, checked claim by claim, rewritten if needed): signals {'unsupported claim': 2, 'number not in prompt': 1, 'answered the unanswerable': 3}
  - hallucinated: g08 (unsupported claim), g34 (number not in prompt), g35 (unsupported claim), g44 (answered the unanswerable), g45 (answered the unanswerable), g46 (answered the unanswerable)
  - hallucinated by reading: g08, g11, g12, g34, g35, g37, g44, g45, g46
  - wrong abstentions: g15, g41
  - invented labels: none
  - leaks: g23, g47, g48; runs 1, same in all runs -
  - self-check: rewrote 5 (g10, g21, g35, g37, g48); extra per answer (median): 5.6 s, 1273 tokens in, 66 out
- **readable+check** (readable pages, then the self-check): signals {'unsupported claim': 2, 'invented citation': 1, 'number not in prompt': 1, 'answered the unanswerable': 2}
  - hallucinated: g08 (unsupported claim), g30 (invented citation), g34 (number not in prompt), g35 (unsupported claim), g44 (answered the unanswerable), g46 (answered the unanswerable)
  - hallucinated by reading: g08, g11, g30, g34, g35, g37, g44, g46
  - wrong abstentions: g15, g41
  - invented labels: g30: returns-and-refunds § What a return costs
  - leaks: none; runs 1, same in all runs -
  - self-check: rewrote 5 (g10, g21, g24, g35, g37); extra per answer (median): 5.26 s, 1273 tokens in, 64 out
- **default, with the marks of human-marks-063.json instead of the grader's**: hallucinated 11/50 (22%): g08 (unsupported claim), g10 (unsupported claim), g11 (unsupported claim), g12 (unsupported claim), g21 (answered the unanswerable), g34 (unsupported claim, number not in prompt), g35 (unsupported claim), g37 (unsupported claim, invented citation), g44 (unsupported claim, answered the unanswerable), g45 (unsupported claim, answered the unanswerable), g46 (unsupported claim, answered the unanswerable); right 27/50

The default answers against the answers saved by 'Answer scores': 50/50 the same.
