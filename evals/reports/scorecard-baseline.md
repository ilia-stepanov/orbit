# Scorecard: baseline

Made 2026-12-26T08:23:46+00:00 in 560.8 s by `harness --server http://127.0.0.1:8066 run --name baseline`.

| Part of the version | Value |
|---|---|
| code | commit fefba58 + uncommitted changes (dirty), src e4f8d9cc22b5 |
| prompt | grounded, hash f3cd7f5cd807 |
| setting | 10/1000, longest answer 200 tokens, temperature 0 |
| model | qwen3-8b (answers and grader) at http://127.0.0.1:8066 |
| rubrics | correctness-v1 (b34017f36e18), faithfulness-v1 (d974c933ebd6) |
| index | Qwen3-Embedding-0.6B, sections 256, 108 chunks, handbook be591142084a2147 |
| golden set | 50 cases (all), hash 0d2cc207d43a |

| Score | Value |
|---|---|
| search.hit@5 | 0.868 |
| search.recall@10 | 0.895 |
| search.mrr@10 | 0.763 |
| search.ndcg@10 | 0.793 |
| context_recall | 0.868 |
| behaviour | 38/50 (0.76) |
| behaviour.answerable | 31/34 (0.91) |
| behaviour.unanswerable | 4/8 (0.50) |
| behaviour.restricted | 1/4 (0.25) |
| behaviour.not-handbook | 2/4 (0.50) |
| rough_check | 25/34 (0.74) |
| numbers_supported | 0.993 |
| correctness | 29/50 (0.58) |
| faithfulness | 46/50 (0.92) |
| leaked | 3: g23 g47 g48 |
| invented | 1: g37 |
| unparsed | 0 |
| answer_seconds | 1.94 |
| prompt_tokens | 1105.5 |

Faithfulness is reported, not gated: in 'Can we trust the grader?' this grader failed only 3 of the 10 answers a careful reader found unfaithful (TPR 0.30), so a pass is weak evidence.

Cost: answers 50 calls (50 asked, 0 reused), 55,423 tokens in, 1,967 out, 122.1 s of model time spent, 0 s saved by the cache; grades 100 calls (100 asked, 0 reused), 90,157 tokens in, 6,930 out, 419.3 s of model time spent, 0 s saved by the cache.
