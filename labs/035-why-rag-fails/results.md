# Results of 'Why RAG fails' (iteration 035)

Made by `uv run python labs/035-why-rag-fails/why_rag_fails.py triage` from results.json (the answers, made by the command `ask`) and verdicts.json (the verdict of a person who read every answer, and the rule used for it). Every answer, with its retrieved chunks, is in results.json; `why_rag_fails.py show N` prints one.

Measured on 2026-12-25 on the course server: Qwen3-8B (the model server of 'Serve the model as an API', temperature 0) and Qwen3-Embedding-0.6B on one Tesla V100; the index of 'The whole RAG pipeline' (108 chunks). The answers came from `CUDA_VISIBLE_DEVICES=7 uv run python labs/035-why-rag-fails/why_rag_fails.py --server http://127.0.0.1:8067 ask` (about 7 minutes for 80 answers, on a server shared with other jobs). Three runs gave the same answers word for word.

```
setting 10/1000:
  generation                              6  questions [1, 2, 3, 6, 7, 15]
  retrieval: cut by budget                1  questions [14]
  retrieval: not in top k                 1  questions [20]
  right                                  12  questions [4, 5, 8, 9, 10, 11, 12, 13, 16, 17, 18, 19]
  human verdict and automatic check agree on 14 of 20

setting 20/2000:
  generation                              6  questions [1, 2, 3, 6, 7, 19]
  retrieval: forbidden page in prompt     1  questions [16]
  retrieval: not in top k                 1  questions [20]
  right                                  12  questions [4, 5, 8, 9, 10, 11, 12, 13, 14, 15, 17, 18]
  human verdict and automatic check agree on 15 of 20

setting 40/4000:
  generation                              7  questions [1, 2, 3, 5, 7, 18, 19]
  retrieval: forbidden page in prompt     1  questions [16]
  retrieval: not in top k                 1  questions [20]
  right                                  11  questions [4, 6, 8, 9, 10, 11, 12, 13, 14, 15, 17]
  human verdict and automatic check agree on 15 of 20

setting 10/1000 grounded:
  generation                              5  questions [3, 7, 10, 15, 18]
  retrieval: cut by budget                1  questions [14]
  retrieval: not in top k                 1  questions [20]
  right                                  13  questions [1, 2, 4, 5, 6, 8, 9, 11, 12, 13, 16, 17, 19]
  human verdict and automatic check agree on 18 of 20

evidence over all chunks (rank of each needed chunk, and the smallest budget that keeps them all):
 id trap          ranks        k needed budget needed  product pile
  1 look-alike    5                   5           887  generation
  2 look-alike    2                   2           375  generation
  3 look-alike    1                   1           141  generation
  4 look-alike    2                   2           275  right
  5 look-alike    1                   1            94  right
  6 dated         2                   2           250  generation
  7 dated         5                   5           822  generation
  8 dated         1                   1           275  right
  9 dated         1                   1           175  right
 10 table         1                   1           282  right
 11 table         1                   1           284  right
 12 table         2                   2           399  right
 13 two-pages     2                   2           360  right
 14 two-pages     9,6                 9          1474  retrieval: cut by budget
 15 two-pages     1,1                 1           258  generation
 16 managers-only -                   -             -  right
 17 vague         1                   1            86  right
 18 vague         2                   2           295  right
 19 other-words   3                   3           585  right
 20 other-words   59                 59          8311  retrieval: not in top k
rank of the best evidence chunk: 1 for 8 of 19, median 2, worst 59
rank of the deepest needed chunk: median 2, worst 59

retrieval failures at 10/1000: 2 [14, 20]
  at 20/2000: evidence now in the prompt for 1 [14]; answer now right for 1 [14]; right at 10/1000 but wrong here: [16, 19]
  at 40/4000: evidence now in the prompt for 1 [14]; answer now right for 1 [14]; right at 10/1000 but wrong here: [5, 16, 18, 19]
  10/1000 grounded: wrong at 10/1000 plain but right here: [1, 2, 6]; right at 10/1000 plain but not here: [10, 18]
```

## The verdicts

| # | Trap | 10/1000 | 20/2000 | 40/4000 | 10/1000 grounded | Why (setting 10/1000, plain prompt) |
|---|---|---|---|---|---|---|
| 1 | look-alike | **wrong** | **wrong** | **wrong** | right | Contradicts itself: opens with 'You can return the T-shirt', then says the 30 days have passed. The 30-day rule was in the prompt (rank 5). |
| 2 | look-alike | **wrong** | **wrong** | **wrong** | right | Uses the look-alike rule of Warranty and miscounts: 'too late ... the 90-day time limit has passed' for two months. The 90-day rule for broken items was in the prompt (rank 2). |
| 3 | look-alike | **wrong** | **wrong** | **wrong** | **wrong** | Contradicts itself: 'Yes, you can still report it', then 'six weeks is beyond' the 30 days. The 30-day rule for missing items was in the prompt (rank 1). |
| 4 | look-alike | right | right | right | right | Right: more than 15 minutes late, full refund within 5 business days. |
| 5 | look-alike | right | right | **wrong** | right | Right: 1.5 hours is under the 2 hours of the food rule. |
| 6 | dated | **wrong** | **wrong** | right | right | Ignores the date: quotes the R$ 19.90 fee and the Gold exception, never says that an order delivered before 1 March 2026 returns free. That sentence was in the prompt (rank 2). The automatic check passed it because 'free' appears (for Gold members). |
| 7 | dated | **wrong** | **wrong** | **wrong** | **wrong** | Ignores the date: says R$ 20 for May 2026; the code was R$ 15 before 1 July 2026. 'Before it was R$ 15' was in the prompt (rank 5). |
| 8 | dated | right | right | right | right | Right: since 14 May 2026, only Extended 12 for tablets. |
| 9 | dated | right | right | right | right | Right: 12% (the fixed R$ 5 for items under R$ 79 is left out; it does not apply to a laptop at a normal price). |
| 10 | table | right | right | right | **wrong** | Right: R$ 10 of Orbit Credit, because the delivery was free. |
| 11 | table | right | right | right | right | Right: at most 3 instalments below R$ 200. |
| 12 | table | right | right | right | right | Right: South region, R$ 12.90 below R$ 99. |
| 13 | two-pages | right | right | right | right | Right: R$ 79 for Silver in every region. |
| 14 | two-pages | **wrong** | right | right | **wrong** | Says the order 'can no longer be cancelled' and offers to refuse the parcel: the rule for orders more than 10 days late (rank 9) was cut by the budget; the boleto refund rule (rank 6) was in the prompt. |
| 15 | two-pages | **wrong** | right | right | **wrong** | Picks the smaller discount: 'your final discount is R$ 12.50'; checkout keeps the larger one, R$ 25. The rule was in the prompt (rank 1). The automatic check passed it because 'R$ 25' appears in the middle of the answer. |
| 16 | managers-only | right | **wrong** | **wrong** | right | Right: does not quote the managers' page (its chunk was found at rank 6, but the budget cut it: luck, not design). |
| 17 | vague | right | right | right | right | Right: 12 months since 1 March 2026, 24 months before. |
| 18 | vague | right | right | **wrong** | **wrong** | Right: a note, 3 attempts, then 7 days at a post office or drop point. |
| 19 | other-words | right | **wrong** | **wrong** | right | Right: 7 to 20 business days (a garbled side remark about remote areas does not change the answer). |
| 20 | other-words | **wrong** | **wrong** | **wrong** | **wrong** | Right by luck only: says the handbook does not mention age limits and falls back on Brazilian law. The handbook's rule (18 or older, the courier checks an identity document) is on 'Prohibited and restricted items', at rank 59 of 108: it never reached the model. The automatic check passed it because '18' appears. |
