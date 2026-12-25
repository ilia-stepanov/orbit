# Results of the chunking lab (iteration 031)

Measured on 2026-12-25 on the course server (one Tesla V100 for Qwen3-Embedding-0.6B in fp16, and the same card for the Qwen3-8B model server). Tokens are counted with the Qwen3 tokenizer. The 30 questions are the answerable ones of `evals/handbook_questions.json`.

## Retrieval at the chunk level

```bash
uv run python labs/031-chunking/chunk_lab.py measure --no-embed                 # keyword columns only, ~9 s
CUDA_VISIBLE_DEVICES=0 uv run python labs/031-chunking/chunk_lab.py measure     # both searches, ~35 s
```

Columns: `chunks` the number of chunks of the whole handbook; `median tok` their median size in tokens; `whole` the questions whose answer sentence lies whole inside at least one chunk; for each search, `p@1`, `p@3`, `p@5` a chunk of the right page among the first 1, 3, 5 results; `ans@5` one of the first 5 chunks is from the right page and passes the question's check; `tok@5` the median tokens of the first 5 chunks. "fixed S / O" is fixed-size chunking with size S and overlap O (15% of S); "sections cap C" is structure-aware chunking by headings with a size cap of C; "+ headings" means the heading path is put in front of each chunk's text before it is searched.

```
setting                          chunks median tok whole | keyw p@1 p@3 p@5 ans@5 tok@5 | mean p@1 p@3 p@5 ans@5 tok@5
whole pages                          19        535    30 |       25  30  30    30  3606 |       25  30  30    30  3386
fixed 64 / 0                        184         64    21 |       21  26  29    23   319 |       26  29  29    21   319
fixed 64 / 10                       214         64    26 |       22  28  28    20   320 |       26  30  30    22   320
fixed 128 / 0                        96        128    28 |       25  28  29    28   639 |       26  30  30    27   638
fixed 128 / 19                      108        128    30 |       25  28  28    26   640 |       25  30  30    27   639
fixed 256 / 0                        53        256    28 |       25  28  29    27  1224 |       26  29  30    29  1162
fixed 256 / 38                       57        256    30 |       26  29  29    27  1228 |       25  29  30    29  1186
fixed 512 / 0                        30        440    29 |       23  30  30    28  2157 |       25  29  30    30  2038
fixed 512 / 77                       30        464    30 |       23  30  30    29  2176 |       25  29  30    29  2208
sections cap 128                    142         80    30 |       24  28  28    25   475 |       25  29  30    30   436
sections cap 256                    108         89    30 |       24  28  28    26   671 |       27  29  30    30   575
sections cap 512                    103         90    30 |       24  28  28    27   714 |       27  29  30    30   580
sections cap 128 + headings         142         80    30 |       24  28  28    27   517 |       30  30  30    30   507
sections cap 256 + headings         108         89    30 |       24  28  28    28   690 |       30  30  30    30   654
sections cap 512 + headings         103         90    30 |       24  28  28    28   740 |       30  30  30    30   654
fixed 128 / 19 + headings           108        128    30 |       24  28  28    24   684 |       27  30  30    29   666
```

A second run gave the same table (the embeddings and the keyword scores do not change between runs).

## Answers of Qwen3-8B from the top 5 chunks

```bash
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000      # first terminal
CUDA_VISIBLE_DEVICES=0 uv run python labs/031-chunking/chunk_lab.py answers --server http://127.0.0.1:8000
```

Search by meaning, the five best chunks in the prompt (each inside `<page name="chunk id">` tags), temperature 0. The right answers are the same in every run (greedy decoding); the times are the medians over the 30 questions, and the table gives the median of three runs.

| Setting | Right | Median prompt tokens | Median s (runs 1, 2, 3) |
|---|---|---|---|
| whole pages | 30/30 | 3,542 | 2.06, 2.16, 2.59 → **2.16** |
| fixed 64 / 0 | 21/30 | 481 | 1.77, 1.93, 1.78 → **1.78** |
| fixed 64 / 10 | 22/30 | 482 | 1.81, 1.85, 1.71 → **1.81** |
| fixed 128 / 19 | 27/30 | 792 | 2.28, 1.86, 1.90 → **1.90** |
| sections cap 256 | 30/30 | 734 | 1.54, 1.59, 1.44 → **1.54** |
| sections cap 256 + headings | 30/30 | 811 | 1.63, 1.78, 1.80 → **1.78** |

Wrong answers of fixed 64 / 0 (questions 2, 5, 12, 17, 19, 22, 27, 28, 29), for example:

- Q2 (cost of a change-of-mind return, R$ 19.90): "If you no longer want an item, the return is free, and you will receive a prepaid label to send it back." The chunk with the fee starts with "26, a change-of-mind return costs R$ 19.90": the cut fell inside "Since 1 March 2026".
- Q19 (chat hours, 8:00 to 22:00): "Orbit's support chat is open from 9:00 to 18:00 ...", the phone's hours. The table row was cut after the word "Chat".
- Q29 (Extended Warranty of 24 months, 18%): "costs 20% of the item's price". The chunk it got ends with "| Extended 24 | 2"; the price is in the next chunk.

## The cases

```bash
CUDA_VISIBLE_DEVICES=0 uv run python labs/031-chunking/chunk_lab.py case 2
CUDA_VISIBLE_DEVICES=0 uv run python labs/031-chunking/chunk_lab.py case 19 --settings "fixed 64 / 0,sections cap 256 + headings"
CUDA_VISIBLE_DEVICES=0 uv run python labs/031-chunking/chunk_lab.py case 29 --settings "fixed 64 / 0,sections cap 256 + headings"
```
