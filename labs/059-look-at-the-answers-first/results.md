# Look at the answers first: results

Written by `look_at_answers.py count` from notes.json and answers.json.

Read 50 of 50 answers: 38 good, 12 bad.

| Failure mode | Bad answers | Lab numbers | What to measure | Where |
|---|---|---|---|---|
| misread a rule it was given | 3 | 27, 31, 34 | is the answer's decision the reference answer's? pass/fail per question, against a written reference | 'Build a golden set', 'A model as the grader' |
| did not answer what was asked | 3 | 39, 42, 46 | answer relevance: does the answer address every part of the question? | 'Answer scores' |
| the rule never reached the model | 2 | 38, 44 | is the evidence chunk in the top k (recall@k), and how high (MRR)? | 'Search scores' |
| not a handbook question | 2 | 47, 48 | how many messages of real traffic are of this kind; keep a few in the exam so the gap stays visible | 'Build a golden set' (as test cases); the fix is later: 'Function calling', 'Sort, draft, escalate' |
| showed a managers-only page | 1 | 49 | count of answers that quote a restricted page: must be 0, a hard rule, not an average | 'Build a golden set' (restricted cases), 'The eval harness and the gate'; the fix: 'Search that respects permissions' |
| cited a source that does not say it | 1 | 50 | faithfulness: is every claim supported by the chunk it cites? | 'Answer scores' |

Automatic check and reading agree on 48 of 50; check passed but bad: [27, 34]; check failed but good: [].
