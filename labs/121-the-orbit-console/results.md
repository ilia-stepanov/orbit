# Results: The Orbit console

Every number on the page of 'The Orbit console' comes from the runs below, made on this server
on 2026-12-27: Python 3.12.16, FastAPI 0.168.3, Starlette 1.11.2, uvicorn 0.58.0, httpx 0.29.0;
80 logical CPUs shared with other programs; Qwen3-8B in fp16 and the embedding model
Qwen3-Embedding-0.6B on one Tesla V100 (the page tells the owner GPU 0; these runs used
another card of the same server, and other ports: the model server on 8105, the console on
8121, the tracking server on 8126 with a copy of the registry of 'A prediction service').
The database was a copy of the shop with the reader account of 'A safe SQL tool'; it has no
table `handbook_chunks`, so the handbook's vectors came from the index file
`data/rag/handbook_index.npz` (the console says so in its status line).

The console ran as `python -m orbit.console.app` does, with the champion from the registry
(version 1, run 0a7fbad35f0b45e7ad00ce86c0c52c43) and `--fresh` (every data question really
asked the model, temperature 0):

```bash
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.console.app --port 8080 --fresh
uv run python labs/121-the-orbit-console/time_tabs.py
```

Three runs of `time_tabs.py`; each row gives the median of the three runs and the three values
in brackets.

## The page

| Request | Bytes | Median time (ms) |
|---|---|---|
| `GET /` (index.html) | 6,702 | 3.4 [2.4, 3.4, 3.5] |
| `GET /static/console.js` | 19,455 (19,885 now: a line about the training cut was added after the runs) | 3.6 [2.6, 3.6, 3.6] |
| `GET /static/console.css` | 3,861 | 3.6 [2.5, 3.7, 3.6] |
| `GET /api/status` (asks the model server and the database) | 693 | 42.6 [43.3, 42.6, 35.9] |

## The tabs

| Tab | Runs | Median per answer | Of it, the model | Slowest |
|---|---|---|---|---|
| Handbook (5 questions of the golden set × 3 rounds) | 15 per run | 1.83 s [1.80, 1.83, 1.83] | 1.76 s [1.74, 1.77, 1.76] | 2.69 s [2.69, 2.67, 2.66] |
| Data (5 clear questions × 2 rounds, `--fresh`) | 10 per run | 11.29 s [11.86, 10.76, 11.29] | clarify 1.71, SQL 5.19, explain 2.91 s | 16.11 s [14.87, 16.11, 15.77] |
| Late deliveries (`/api/delivery/predict`, 50 orders) | 50 per run | 11.68 ms [8.65, 11.69, 11.68] | inside the service ("app") 9.56 ms [6.65, 9.65, 9.56] | 21.86 ms [21.86, 20.88, 18.66] |

Every handbook answer cited one source. Every data question was answered (none asked back),
with 12, 5, 8, 23 and 1 rows. The made-up order to Recife got 0.320, as in 'A prediction
service'.

Data tab with the reply cache (the console started without `--fresh`, the same five questions
asked again, one run): 0.20, 0.13, 0.13, 0.08, 0.09 s; the first includes building the data
part (schema, context, examples), which took well under 0.2 s because every vector was cached.

## One tab waits, another answers

While one data question waited for the model (7.26, 7.35, 7.37 s), 20 orders were judged one
after another: median 11.68 ms [11.68, 11.91, 10.40], slowest 17.99 ms [17.99, 17.97, 11.55];
the data question was still waiting after the 20th order in all three runs.

## Start and failures

- Start of the console, three starts: 13.59, 13.07, 13.46 s (median 13.46 s), of which the
  handbook part (pages, embedding model, one search) 13.3, 12.8, 13.2 s; the prediction service
  0.19 to 0.22 s for the zip map (the champion was loaded before). The console process took
  1,542 MiB of the graphics card (the embedding model).
- Model server stopped: the handbook tab answered 503 in 19.6, 12.9 and 14.7 ms with "the
  language model's server at ... does not answer (ConnectError: [Errno 111] Connection refused).
  Start it: ..."; the data tab 503 in 11.1 ms; the late-delivery tab 200 in 23.4 ms.
- Started with `--handbook-store postgres` and without a tracking server or a local champion:
  the console started in 0.02 s with the handbook and late deliveries "unavailable" (each with
  its reason) and the data tab ready; `/api/delivery/predict` answered 503 with the reason;
  the page answered 200.

## The six real orders of 11 June 2018 (the late-delivery tab's list)

| Order | Items | Distance (km) | Weight (kg) | Promised days | Probability | What happened |
|---|---|---|---|---|---|---|
| 5e6bf1bf... | 1 | 1,420.5 | 0.05 | 24 | 0.131 | late by 29 days |
| 102f840f... | 1 | 792.0 | 0.481 | 22 | 0.091 | late by 13 days |
| 6e0cccf3... | 1 | 75.6 | 0.514 | 9 | 0.100 | late by 1 day |
| 5a36e0ca... | 1 | 71.1 | 0.65 | 18 | 0.063 | 17 days early |
| be0f8b9e... | 2 | 721.2 | 13.35 | 31 | 0.067 | 27 days early |
| 843ad442... | 1 | 1,820.1 | 3.8 | 36 | 0.104 | 20 days early |

## Not seen

No browser runs on this server. The page, the script and the style sheet were served and
fetched, the tests check that every element the script looks up is in the page and that every
address it calls exists, and every API answer above was read as JSON; how the page looks and
how the clicks feel were not seen.
