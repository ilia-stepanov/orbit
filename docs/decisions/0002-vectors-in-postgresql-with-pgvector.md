# 0002: Keep the assistant's vectors in PostgreSQL with pgvector

**Date:** 2026-12-25 · **Status:** accepted · **Iteration:** [Keep the vectors in a database](../../iterations/phase-03-rag-basics/034-keep-the-vectors-in-a-database.md)

## Context

Since 'The whole RAG pipeline', the handbook's 108 chunks and their vectors (lists of 1,024 numbers that stand for the meaning of a text) live in one NumPy file, `data/rag/handbook_index.npz` (752 kB). Every program reads the whole file into memory before its first search, and every change rewrites the whole file. The file cannot be filtered by the facts of a chunk: for the question "Refunds above which amount are checked by a team lead?", four chunks of the page for managers only came 2nd to 5th, and all of them went into a customer's prompt. Orbit's shop data already lives in PostgreSQL 19.0 (container `orbit-postgres`, image `postgres:19.0-trixie`), which has no vector type.

## Decision

- Run the database from the image `pgvector/pgvector:1.0.0-pg19-trixie`: the same PostgreSQL 19.0 build (`19.0-2.pgdg13+1`) on the same Debian, built from the official image, plus the pgvector extension 1.0.0. Same major version, same data folder, same user id, so the container is recreated on the same volume `orbit_pgdata` and opens its files as they are (tried on a throwaway copy: the rows were there, `CREATE EXTENSION vector` worked, healthy after 6.3 s).
- Keep the chunks in one table, `handbook_chunks`: one row per chunk, its facts in ordinary columns (page, heading path, audience, tokens, ...) and its vector in a `vector(1024)` column with `STORAGE PLAIN`. The index card goes into `index_cards`. Code: `src/orbit/retrieval/pg_store.py` (`PgVectorStore`, the `ChunkStore` interface of `store.py`) and `src/orbit/retrieval/pg_pipeline.py` (commands `setup`, `index`, `compare`, `ask`, `eval`, `bench`).
- Write by upsert: a fingerprint per chunk; only new or changed chunks are written (`INSERT ... ON CONFLICT (id) DO UPDATE`), chunks that are gone are deleted, in one transaction.
- Search exactly (every row compared, no vector index) with the cosine distance `<=>`; filter on the columns (`WHERE audience = ANY(...)`) before the k best are chosen.

## What was measured

| | NumPy file | PostgreSQL + pgvector |
|---|---|---|
| Top 10 chunks of the 30 handbook questions | reference | the same 30 of 30, in the same order (largest score difference 2 × 10⁻⁷) |
| Answers (Qwen3-8B, 10 chunks / 1,000 tokens) | 30 of 30 | 30 of 30 |
| One search, from Python | 0.10 ms | 1.6 ms (0.17 ms inside the database) |
| On disk | 752 kB | 1,081 kB (one row per 8 kB page) |
| Write all 108 chunks | 2.9 ms, 752 kB written | 22.6 ms, 645 kB of WAL |
| Write again, one chunk changed | the whole file again | 9.6 ms, 6 kB of WAL, 1 row updated |
| Open the store and search once (cold start) | 2.1 ms (whole file read) | 16 ms (connect) |
| Filter: a reader who may not see "managers only" | filter after the top 10: 3 of 30 questions got fewer than 10 chunks | filter inside the search: always 10, none of those pages |
| 100,000 random vectors, exact search | 410 MB in memory, 14 ms | 820 MB on disk, 171 ms (`halfvec`: 273 MB, 43 ms) |

## Consequences

- The vectors sit next to the shop's data, survive restarts without loading a file, can be filtered and joined with SQL, and change one row at a time. The 30 questions give the same chunks and the same answers.
- A search costs about 1.5 ms more than in memory. Against 44 ms for embedding the question and about 1.7 s for the answer, that does not matter at 108 chunks; at 100,000 vectors an exact scan in the database takes 171 ms, so a large collection needs an approximate index ('How vector indexes work') or `halfvec`, and 'pgvector or a vector database?' measures the alternatives.
- The database image is no longer the official one. Going back needs the vectors removed first: on the plain image any query that touches a `vector` column fails (`could not access file "vector"`). Undo: `DROP TABLE handbook_chunks, index_cards; DROP EXTENSION vector;`, then the old image.
- From now on the product indexes and answers with `pg_pipeline.py` (the same pipeline, the database as its store). `pipeline.py` still writes the file by default; the file stays as the reference that `compare` checks the database against, and for the tests that run without a database.
