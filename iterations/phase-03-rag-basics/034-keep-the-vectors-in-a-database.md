# 034 · Keep the vectors in a database

`AI` · `Evolve` · [Phase 03: Ask the documents](README.md) · 30 minutes

**Goal:** move the assistant's chunks and their vectors out of the NumPy file of 'The whole RAG pipeline' and into the shop's PostgreSQL database, with the pgvector extension. Switch the database's image without losing the shop, write the chunks so that a changed page rewrites only its changed rows, search with SQL, and filter by who may read a page. Prove that the 30 handbook questions get the same chunks as before, and measure what the database costs and buys: search time, writing, disk, a cold start, and a hundred thousand vectors.

**You will learn:** what a vector store is and why a file loaded into memory stops being enough; what a PostgreSQL extension is, and why pgvector needs a new image but not a new database; how a table holds a vector next to ordinary columns, and why we keep it inside the row; how to search by meaning in SQL with the cosine distance, and why the result equals NumPy's; what an upsert is and how a fingerprint per chunk makes re-indexing cheap; what a metadata filter is and why it must run inside the search, not after it; what persistence and a cold start cost; and where to store embeddings, and why.

**Words you need first:**

- **Chunk:** one piece of a handbook page, cut at its headings with a cap of 256 tokens, carrying its page, its heading path and the facts line of its page, such as `Audience: managers only` ('Chunking'). A **token** is a small piece of text, a word or part of one, that a model reads as one unit.
- **Embedding** (or **vector**): a list of 1,024 numbers that Qwen3-Embedding-0.6B makes from a text, so that texts with a similar meaning get similar lists; **cosine similarity** says how close two of them are, from -1 to 1 ('Embeddings: meaning as numbers').
- **The pipeline and its store:** `pipeline.py` builds an index of 108 chunks (`index`), answers questions from it (`ask`) and measures (`eval`). It keeps the chunks through a small **interface**, `ChunkStore` (three methods: `write`, `search`, `info`), and so far one store, `FileStore`: one `.npz` file of 752 kB ('The whole RAG pipeline').
- **PostgreSQL, container, image, volume:** the shop's database runs in a Docker **container** (a sealed, running copy of a program) made from the **image** `postgres:19.0-trixie` (the packed program), and keeps its files in the **volume** `orbit_pgdata` (a folder that survives the container) ('Meet the data: load the shop into Postgres').
- **Transaction:** a group of changes the database saves all together or not at all; other connections never see changes that are not committed ('Transactions and isolation').
- **EXPLAIN ANALYZE:** the command that runs a query and shows the plan the database chose, with the real time of each step; a **Seq Scan** reads every row ('Indexes and query plans').

> **From Ada, security and privacy:** I asked the assistant, as a customer, "Refunds above which amount are checked by a team lead?" It answered, and named our page *Internal: refund approvals* as its source: four pieces of that managers-only page, pay bands included, went into a customer's prompt. The search lives in a file that knows nothing about who may read what, and every program loads all of it. Put the knowledge where the rest of our data lives, with the page's facts next to every piece, so that the search can leave out what the reader may not see. And show me that nothing else got worse.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Switch the image, build the index in the database, compare, change a page, filter | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught: the pipeline and its index file, honest answers, the two kinds of search, the chunk size, when to use RAG, the database's volume, indexes, transactions and the cost of embedding. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 034` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **chunk** is one piece of a handbook page; an **embedding** is a list of numbers that stands for the meaning of a text; a **token** is a small piece of text that a language model reads as one unit.

**1.** *(review: 'The whole RAG pipeline')* The default setting of the pipeline is written `10/1000`. What does it mean?

- A. Ten questions per second, at most 1,000 a day
- B. Ten handbook pages, each cut into at most 1,000 chunks
- C. The retriever brings the 10 best chunks, and the budget keeps as many of them, best first, as fit into 1,000 tokens
- D. The model answers in at most 10 sentences and 1,000 tokens

**Your answer:**

**2.** *(review: 'The whole RAG pipeline')* After `index`, where are the 108 chunks and their vectors, and what does every new program that answers a question do with them?

- A. In one file, `data/rag/handbook_index.npz` (752 kB), with a card next to it; each new program reads the whole file into memory before its first search
- B. In the shop's database; each program asks for the rows it needs
- C. In the cache of embeddings only; each program embeds the chunks again
- D. In the model server's memory; programs ask the server for them

**Your answer:**

**3.** *(review: 'Grounded answers and citations')* Why are the correct abstention rate (the share of unanswerable questions the assistant declined) and the wrong abstention rate (the share of answerable ones it declined) always reported together?

- A. Because the two rates always add up to 100%
- B. Because one alone can be won by doing nothing: an assistant that always says "I do not know." declines every unanswerable question and answers no other
- C. Because the automatic check can only compute them together
- D. Because the wrong abstention rate is only defined when the other one is 100%

**Your answer:**

**4.** *(review: 'Search by meaning in NumPy')* Keyword search and search by meaning each put the right page first for 25 of the 30 handbook questions. What did the comparison find?

- A. They failed on the same five questions, so neither helps the other
- B. Search by meaning won every question that keyword search won
- C. They failed on different questions: exact names favoured keywords, paraphrases favoured meaning, so each catches some that the other misses
- D. Keyword search was right only by luck

**Your answer:**

**5.** *(review: 'Chunking')* Chunks are cut at the headings, but a section longer than 256 tokens is still split. Why a cap at all?

- A. Because the database refuses texts longer than 256 tokens
- B. Because the embedding model cannot read more than 256 tokens
- C. Because a large chunk gets one vector for many topics, a blurred average that searches badly, and the prompt pays for text it does not need
- D. Because every chunk must have exactly 256 tokens

**Your answer:**

**6.** *(review: 'What RAG is, and the simplest one')* A model gives wrong answers about your company. In which order should you try prompting, RAG and fine-tuning (training the model further on your own examples)?

- A. Prompting first (cheap, often enough), then RAG when the model lacks facts, then fine-tuning when it has the facts but still behaves wrongly (format, tone)
- B. Fine-tuning first, because it teaches the model the facts for good
- C. RAG first, then prompting, never fine-tuning
- D. All three at once, then remove the ones that did not help

**Your answer:**

**7.** *(review: 'Meet the data: load the shop into Postgres')* Our Compose file (the file that tells Docker how to start the database) mounts the named volume `orbit_pgdata` at `/var/lib/postgresql`. What for?

- A. To make the database faster, because a volume sits in memory
- B. To share the database's files with other computers on the network
- C. To keep the image smaller
- D. So that the database's files live outside the container: the container can be removed and created again, even from another image, and the data stays

**Your answer:**

**8.** *(review: 'Indexes and query plans')* A B-tree index (a sorted list of a column's values that points to the rows) is on a column. When is the planner (the part of the database that chooses how to run a query) right to read the whole table instead?

- A. When the filter keeps a large share of the rows: reading every page in order is then cheaper than jumping to most of them one by one
- B. Never: an index is always faster
- C. Only when the table has no primary key
- D. When the query has a LIMIT

**Your answer:**

**9.** *(review: 'Transactions and isolation')* Connection A starts a transaction, deletes 108 rows and inserts 108 new ones, and has not committed yet. Connection B now reads the table (PostgreSQL's default isolation, READ COMMITTED). What does B see?

- A. Nothing: the table is locked until A commits
- B. The old 108 rows; B sees the new ones only after A commits, and never a mix
- C. The new 108 rows, because they are already written
- D. The old rows and the new ones together, 216 rows

**Your answer:**

**10.** *(review: 'Search by meaning in NumPy')* Building the index without the cache took 13.7 s, of which 12.2 s was loading the embedding model and about 1.1 s embedding the 108 chunks. A colleague changes one sentence on one page. Why can the next `index` skip most of that work?

- A. Because the embedding model remembers the last page it read
- B. Because NumPy compresses unchanged rows
- C. Because the index file is only appended to
- D. Because the cache of embeddings finds every unchanged chunk's vector by a hash of the model's name and the text; only the changed chunk is embedded again

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Why the file stops being enough, how PostgreSQL learns vectors, the table, the search in SQL, writing only what changed, the filter, and what a database costs. Every new word is explained the first time it appears. All numbers come from [`src/orbit/retrieval/pg_store.py`](../../src/orbit/retrieval/pg_store.py) and [`src/orbit/retrieval/pg_pipeline.py`](../../src/orbit/retrieval/pg_pipeline.py), run on our server against a trial copy of the database (the same image, an empty volume), with Qwen3-Embedding-0.6B on one Tesla V100. Timings are medians of several runs, because other programs share the server.

### 1. What a file cannot do

A **vector store** is the place where vectors are kept between runs, together with what each one stands for, so that a search can find the closest ones. Since 'The whole RAG pipeline', ours is `FileStore`: one NumPy file with the 108 chunks and their vectors. It worked: 30 of 30 answers. Ada's ticket shows what it cannot do:

- **It is loaded whole on every start.** Every program that answers reads the entire file into its own memory before the first search. At 108 chunks that is 2 ms; at a hundred thousand vectors it is 410 MB and 0.18 s (part 7), in every program, every time.
- **It is written whole on every change.** One changed sentence rewrites all 752 kB, and two programs that write at once overwrite each other.
- **It cannot ask "who may read this?".** The search returns the 10 closest chunks, whatever they are. For "Refunds above which amount are checked by a team lead before they are paid?", the chunks at ranks 2 to 5 came from *Internal: refund approvals*, the page marked `Audience: managers only`. All four went into the prompt, and the answer named that page as its source.
- **It lives apart from the data.** The shop's orders are in PostgreSQL; the knowledge is in a file next to the code. A question that needs both ("which of this customer's orders does this rule cover?") would need two systems.

A library works the same way. A photocopy of the whole catalogue on every desk is fast to read, but every desk must copy it again when one card changes, and every copy shows every book, even those in the locked room. The library's own catalogue is one place, changed card by card, and the librarian checks your card before showing the locked shelf.

**Persistence** means that data outlives the program that wrote it, without being rebuilt or reloaded by hand. A database is built for it: it keeps its files on disk, reads only the pages it needs, survives crashes (part 5), and many programs use it at the same time. The plan's chain *Where vectors are stored* goes from the file, to PostgreSQL in this iteration, to a trial of a database built only for vectors in 'pgvector or a vector database?'.

### 2. pgvector: an extension, a new image, the same data

PostgreSQL knows numbers, text, dates, arrays, JSON, but no type that says "a vector, compare it by distance". An **extension** is a package that adds types, functions and operators to PostgreSQL. It has two halves:

1. **Program files** on the server: a compiled library (`vector.so`) and SQL scripts. They must be inside the image the container runs.
2. **A registration in each database:** `CREATE EXTENSION vector;` adds the types and operators to one database. It writes into that database's catalog (its tables about itself), which lives in the volume.

**pgvector** is the extension for vectors: a column type `vector(n)`, distance operators, and two kinds of approximate index (part 4). It is open source (PostgreSQL License) and maintained on [GitHub](https://github.com/pgvector/pgvector); version 1.0.0 came out on 8 December 2026. Our image, `postgres:19.0-trixie`, does not have its files. On it:

```
orbit=# CREATE EXTENSION vector;
ERROR:  extension "vector" is not available
HINT:  The extension must first be installed on the system where PostgreSQL is running.
```

The project behind pgvector publishes images that do have them: [`pgvector/pgvector`](https://hub.docker.com/r/pgvector/pgvector). We pin the tag `1.0.0-pg19-trixie` (pgvector 1.0.0, PostgreSQL 19, Debian "trixie"), for the same reason 'Meet the data: load the shop into Postgres' pinned `19.0-trixie`: the same program on every machine, today and next year. The image is built `FROM` the official PostgreSQL image, plus one layer that compiles pgvector (15.6 MB). It takes 695 MB on disk, against 681 MB for the old one.

**Why the shop's data survives the switch.** The image holds the programs; the volume holds the data. A new container from another image opens the files in the volume if three things match, and we checked each one on our server:

| What must match | Old image | New image |
|---|---|---|
| The PostgreSQL build (a new **major** version, such as 20, cannot read 19's files) | `19.0-2.pgdg13+1` | `19.0-2.pgdg13+1`, the same package |
| Where it looks for its files (`PGDATA`) | `/var/lib/postgresql/19/docker` | the same |
| The user that owns the files (user id) | `postgres`, 999 | `postgres`, 999 |

So the switch is: change one line of [`infra/docker-compose.yml`](../../infra/docker-compose.yml), and run `docker compose up -d`. Compose sees that the image changed and **recreates** the container: removes the old one and creates a new one from the new image, on the same volume. We tried it on a throwaway copy (its own volume with 99,441 rows): `Recreate`, `Started`, healthy after **6.3 s**, the log said "database directory appears to contain a database; Skipping initialization", the 99,441 rows were there, and `CREATE EXTENSION vector` worked.

**Going back** is the trap. Once a table has a `vector` column, the plain image cannot read it. On the throwaway copy, back on `postgres:19.0-trixie`, ordinary tables worked and `SELECT count(*)` on the vector table worked too, but `SELECT *` failed: `could not access file "vector": No such file or directory`. So the undo goes in this order: on the new image, `DROP TABLE handbook_chunks, index_cards; DROP EXTENSION vector;`, and only then the old image. (`DROP EXTENSION vector CASCADE` would also work: it drops every column of type vector, and with it every vector.)

### 3. The table: a vector next to ordinary columns

One row per chunk, in the table `handbook_chunks`:

```sql
CREATE TABLE IF NOT EXISTS handbook_chunks (
    id           text PRIMARY KEY,      -- "returns-and-refunds.md#4": page and position
    page         text NOT NULL,         -- "returns-and-refunds.md"
    title        text NOT NULL,
    headings     text[] NOT NULL,       -- the heading path, title first
    position     integer NOT NULL,
    start_char   integer NOT NULL,
    end_char     integer NOT NULL,
    text         text NOT NULL,         -- the chunk's own text
    tokens       integer NOT NULL,      -- for the context budget
    audience     text NOT NULL,         -- "everyone", "staff", "sellers and staff", "managers only"
    meta         jsonb NOT NULL,        -- the page's whole facts line
    content_hash text NOT NULL,         -- a fingerprint of the row (part 5)
    embedding    vector(1024) STORAGE PLAIN NOT NULL,
    updated_at   timestamptz NOT NULL DEFAULT now()
);
```

Every field of the `Chunk` of 'Chunking' has its column, so a row turns back into the same `Chunk` (a test checks it). The **metadata**, the facts about a chunk, are now ordinary columns: SQL can count them, filter by them and join them with other tables. The audience is copied out of `meta` into its own column, because the filter of part 6 asks for it on every search. The handbook gives 85 chunks for `everyone`, 13 for `sellers and staff`, 6 for `staff` and 4 for `managers only`. A second small table, `index_cards`, keeps the card of 'The whole RAG pipeline' (embedding model, chunking, the handbook's fingerprint), so `check_index()` warns about a stale index as before.

**The vector column.** `vector(1024)` holds exactly 1,024 numbers of 4 bytes (float32, a decimal number stored in 4 bytes); a vector of another length is refused. pgvector's documentation gives its size:

> bytes = 4 × dimensions + 8

Read it as "four bytes for each number, plus 8 bytes of header" (the header says how long the value is and how many numbers it has). For us: 4 × 1,024 + 8 = **4,104 bytes**, and `pg_column_size(embedding)` said 4,104.

**Inside the row, or beside it?** PostgreSQL stores a table in **pages** of 8 kB (8,192 bytes), like a book of fixed-size pages. A row bigger than about 2 kB is too big to keep many per page, so PostgreSQL moves its large values into a side table and leaves a pointer in the row. This side storage is called **TOAST** ("The Oversized-Attribute Storage Technique"). pgvector's type is moved out by default (its storage is `EXTERNAL`: out of the row, not compressed). Then every search must follow 108 pointers to read the vectors. `STORAGE PLAIN` keeps the vector inside the row; pgvector's documentation recommends it "for best performance". We measured both on the 108 chunks (`EXPLAIN ANALYZE` of the search, medians of 5):

| Storage of the vector | Table on disk | Pages read by one search | Search inside the database |
|---|---|---|---|
| `EXTERNAL` (pgvector's default) | 754 kB | 264 | 0.55 ms |
| **`PLAIN` (our choice)** | **1,081 kB** | **114** | **0.17 ms** |

The price of `PLAIN` is disk: a row is about 4.8 kB (4,104 bytes of vector, the text and the other columns), and two of them do not fit in one page of 8 kB, so every row takes a page of its own: 108 rows, 108 pages, 864 kB, plus the moved-out text (88 kB) and the index of the primary key (16 kB). The file of 'The whole RAG pipeline' had 752 kB.

### 4. The search in SQL, and why it equals NumPy's

pgvector adds operators that give the **distance** between two vectors (smaller is closer):

| Operator | Distance | For vectors of length 1 |
|---|---|---|
| `<->` | Euclidean distance (the straight line between the two points) | orders like the cosine |
| `<#>` | the dot product, times -1 (so that smaller is closer) | the cosine, times -1 |
| `<=>` | the **cosine distance** | 1 − cosine |

The cosine distance is

> cosine distance = 1 − cosine similarity

Read it as "one minus the cosine similarity". Two vectors pointing the same way have a cosine of 1 and a distance of 0; at right angles, a cosine of 0 and a distance of 1; opposite, -1 and 2. For "How much does it cost to send back an item I no longer want?", the best chunk had a cosine of 0.639, so its distance is 1 − 0.639 = **0.361**. Our search:

```sql
SELECT id, page, ..., text, 1 - (embedding <=> %s) AS score
FROM handbook_chunks
ORDER BY embedding <=> %s
LIMIT 10;
```

The `%s` are the places for the question's vector, sent as a **parameter** (a value passed beside the SQL text, never pasted into it). `ORDER BY` the distance with `LIMIT 10` keeps the 10 smallest distances; `1 - distance` gives back the cosine, the same score as `FileStore`. The Python library `pgvector` (installed with the project) teaches psycopg (the Python library that talks to PostgreSQL) to send a NumPy array as a `vector` and read one back: `register_vector(connection)`.

**Exact, like NumPy.** Without an index on the vectors, PostgreSQL compares the question with every row. `EXPLAIN ANALYZE` shows it:

```
Limit (actual time=0.122..0.123 rows=10)
  ->  Sort ... Sort Method: top-N heapsort  Memory: 26kB
        ->  Seq Scan on handbook_chunks (actual time=0.016..0.101 rows=108)
Execution Time: 0.153 ms
```

A Seq Scan reads all 108 rows and computes 108 distances; a **top-N heapsort** keeps only the 10 best while it reads, without sorting all of them (the same idea as `np.argpartition` in 'Search by meaning in NumPy'). This is **exact nearest-neighbor search**, brute force, the same as `FileStore`. We checked it on the 30 handbook questions, top 10 each: **the same chunks in the same order for 30 of 30**, and the largest difference between two scores was **0.0000002**. Not exactly zero, because NumPy and pgvector add up the 1,024 products in a different order, and float32 rounds each sum a little differently; the order of the chunks did not change. With the same chunks in the prompt, the pipeline gave **30 of 30** right answers again.

pgvector also has two **approximate** indexes, HNSW and IVFFlat. They look at a small part of the vectors and accept that they miss a true neighbor now and then, for a search that stays fast at millions of vectors. We create none: at 108 rows, exact is fast and perfect. 'How vector indexes work' builds both kinds by hand.

**How fast.** From Python, one search took a median of **1.6 ms** with the database and **0.10 ms** with the file in memory. Inside the database it took 0.17 ms; the rest is the trip: the question's 1,024 numbers are sent as text, the 10 rows come back over the connection and become `Chunk` objects. Sixteen times slower sounds bad; against **44 ms** to embed the question and about **1.7 s** to generate the answer, 1.5 ms is about a thousandth of an answer.

### 5. Writing only what changed: upsert

An **upsert** (update + insert) writes a row if its key is new, and updates the row if the key is already there. PostgreSQL writes it as `INSERT ... ON CONFLICT`:

```sql
INSERT INTO handbook_chunks (id, page, ..., embedding) VALUES (...)
ON CONFLICT (id) DO UPDATE SET page = EXCLUDED.page, ..., embedding = EXCLUDED.embedding,
                               updated_at = now();
```

`ON CONFLICT (id)` names the primary key: a "conflict" is an insert that would give two rows the same id. `DO UPDATE SET ...` then copies the new values into the existing row; `EXCLUDED` is the row that was proposed. A mailbox with names on it works the same way: a letter for a new name gets a new box, a letter for a known name replaces what was in that box. 'Duplicates and upserts' goes deeper (the standard command `MERGE`, two programs upserting at the same moment, and the cost on 99,441 orders); here we need the idea, and one more trick.

**A fingerprint per chunk.** Most chunks do not change between two runs of `index`. Each row stores a `content_hash`: a hash (a short fingerprint) of everything the row holds, the chunk's text, heading path, position and facts, plus the name of the embedding model. `write()` does, in **one transaction**:

1. read the stored `{id: content_hash}`;
2. compare with the new chunks: a new id is **inserted**, an id with another hash is **updated**, an id with the same hash is **left alone**, a stored id that is not among the new chunks is **deleted** (a section that was removed);
3. upsert the inserted and the updated ones, delete the gone ones, write the card.

The transaction makes it all or nothing: a program that searches during the write sees the old rows until the commit, then the new ones, never a mix; a crash in the middle changes nothing. (The file did the same with a rename; a database does it for any number of rows and readers.)

**What it saves.** Writing the 108 chunks into each store, without any model (`pg_pipeline bench`, medians of 20). The database's work is measured in **WAL**, the write-ahead log: PostgreSQL first writes every change to this log, so that after a crash it can redo it; its size is a fair measure of how much was written.

| Write | Time | Written |
|---|---|---|
| File: the whole `.npz` again | 2.9 ms | 752 kB |
| Database: delete all, insert all 108 | 22.6 ms | 645 kB of WAL |
| Database: upsert, nothing changed | 8.1 ms | 0 kB of WAL |
| Database: upsert, one chunk changed | 9.6 ms | 6 kB of WAL |

The file is faster at writing 108 chunks: one file, no log. But it always writes everything. The upsert writes one row when one chunk changed, a hundredth of the full write; its 8 ms are mostly Python computing 108 fingerprints. The whole `index` command, with one page edited (the return fee changed from R$ 19.90 to R$ 21.90 in a copy of the handbook), reported `inserted 0, updated 1, unchanged 107, deleted 0`: only the chunk *What a return costs* changed. That run took 12.8 s, 9.6 s of it in "embed": the cache of embeddings found 107 chunks, and the model had to load (about 9 s) for the one new text. Without the model, the same run takes 3.2 s, nearly all of it loading the tokenizer (the program that cuts text into tokens) and its libraries.

Two details worth knowing. An `UPDATE` in PostgreSQL does not overwrite a row in place; it writes a new version and marks the old one dead, so that a reader in the middle of a transaction still sees the old one. Each update grew our table by one page (8 kB) until `VACUUM`, PostgreSQL's cleaner, which runs by itself, reclaims the space. And the chunk ids are made of the page and the **position**: insert a new section at the top of a page, and every later chunk of that page gets a new id, so they all count as deleted and inserted. That is still correct, only more writing; ids that survive such edits are a topic of 'Fresh knowledge: updates and deletes'.

### 6. The metadata filter: inside the search, not after it

A **metadata filter** limits a search to the chunks whose facts match a condition: only pages for this audience, only this kind of document, only this customer's data. In SQL it is a `WHERE` before the `ORDER BY`:

```sql
SELECT ... FROM handbook_chunks
WHERE audience = ANY(%s)          -- %s = ['everyone', 'sellers and staff', 'staff']
ORDER BY embedding <=> %s
LIMIT 10;
```

`= ANY(list)` is true when the value is one of the list. `PgVectorStore(reader="staff")` adds this condition to every search; the readers are a small table in the code (`READERS`): a customer sees `everyone`, a seller also `sellers and staff`, staff also `staff`, a manager everything. A filter on other columns works the same way: `store.search(vector, 10, where={"page": ["rides.md"]})`. Column names are checked against a fixed list, and values are always parameters, so no text from a user can become SQL.

**Where the filter runs matters.** On the 30 questions, `FileStore`'s top 10 held a managers-only chunk for 3 questions (question 6 at ranks 2 to 5, questions 5 and 26 once each). Two ways to keep them out:

| | Filter after the top 10 (the file) | Filter inside the search (the database) |
|---|---|---|
| How | take the 10 best, then drop what the reader may not see | drop first, then take the 10 best of what is left |
| Questions with fewer than 10 chunks | 3 of 30 (question 6 kept 6) | 0 of 30 |
| Managers-only chunks in any result | 0 | 0 |

Both keep the secret, but filtering afterwards throws away places in the result: question 6 lost four of its ten candidates. Inside the database, `WHERE` runs before `LIMIT`, so the reader always gets the 10 best chunks they may see. (With an approximate index the order is less simple: the index finds its candidates first, then the filter may leave fewer than 10. Since version 1.0, pgvector's HNSW index goes on searching by default when that happens; 'pgvector or a vector database?' measures filtered search.)

What it did to Ada's question, through the whole pipeline with the model:

```
no filter:          "Refunds of more than R$ 1,500 are checked by a team lead ...
                     [internal-support-team § Who may approve a refund]"
                     read from 7 chunks, 4 of them "for managers only" (one is "Pay bands of the support team")
--reader customer:  "Refunds above R$ 1,500 are checked by a team lead ... [returns-and-refunds § Large refunds]"
                     read from 7 chunks, all "for everyone"
```

(The part in square brackets is the citation that 'Grounded answers and citations' added.) Over all 30 questions, with the default setting `10/1000`: no reader **30 of 30**, reader `staff` **30 of 30**, reader `customer` **26 of 30**. The four "losses" are questions 24 to 27, whose answers are on the pages for sellers and for staff (commissions, payouts, the definition of an active customer). A customer's assistant should not answer them from those pages, so 26 is the right score for that reader.

The same column answers two common interview topics. **Multi-tenancy** (one system serving several companies, the **tenants**, whose data must never mix) is a `tenant_id` column and `WHERE tenant_id = %s` on every search. An **access control list** (ACL, the list of who may read each document) is the audience column made precise: a list of groups per chunk, and a filter by the groups of the person who asks. Making that safe, where the reader comes from, who sets it, and tests that try to break it, is 'Search that respects permissions'. This iteration gives it the place to stand: facts next to every vector, and a filter inside the search.

### 7. Cold starts, scale, and where to keep embeddings

A **cold start** is the first search of a program that has just started, when nothing is loaded yet. Opening the store and searching once (`pg_pipeline bench`, medians of 20): the file **2.1 ms** (it reads the whole 752 kB file from the operating system's cache), the database **16 ms** (it opens a connection, checks that its tables exist, and searches). At 108 chunks the file wins. The difference is how they grow. The same benchmark with **100,000 random vectors** of 1,024 numbers:

| Kept as | On disk | Load before the first search | One exact search |
|---|---|---|---|
| NumPy file, in memory | 410 MB | 178 ms, and 410 MB of memory in every program | 14 ms |
| `vector`, `PLAIN` | 820 MB | none | 171 ms |
| `vector`, `EXTERNAL` (default) | 558 MB | none | 670 ms |
| `halfvec`, `PLAIN` | 273 MB | none | 43 ms |

What this says:

- **An exact search in the database is slow at scale.** 171 ms for 100,000 rows, twelve times NumPy's 14 ms: the database reads every row through its pages, and 820 MB do not fit into its default memory for pages (`shared_buffers`, 128 MB), so it reads from the operating system each time. A million chunks need an approximate index ('How vector indexes work').
- **One vector per page wastes half the disk.** A row of 4,104 bytes plus a header is just too big for two to share a page of 8 kB, so 410 MB of vectors take 820 MB.
- **`halfvec`** is pgvector's type with 2 bytes per number (fp16, the format our embedding model computes in anyway): 2,052 bytes a vector, three rows per page, 273 MB, 43 ms. Whether it keeps the same top chunks is a measurement for 'pgvector or a vector database?'; at 108 chunks we keep the exact `vector`, so the result equals the file's to the seventh digit.
- **The file must be loaded before anything else**, by every program: 178 ms and 410 MB at 100,000 vectors; at a million chunks the vectors alone would be 4.1 GB ('Search by meaning in NumPy'), in the memory of every program. The database loads nothing, shares one copy among all programs, and survives restarts.

**So where do embeddings go?** It depends on the size and on what else is needed:

| Where | When it fits | What it costs |
|---|---|---|
| A file loaded into memory (NumPy, FAISS) | a few thousand to a few million vectors, one program, rebuilt as a whole | loaded on every start; no filters, no partial updates |
| **PostgreSQL with pgvector** (our choice) | up to a few million, when the data is already in PostgreSQL and needs filters, joins, transactions, backups | slower than memory; approximate indexes need tuning; one server |
| A dedicated vector database (Qdrant, Milvus, Weaviate) | hundreds of millions, many servers, heavy filtered search | another system to run, back up and keep in step with the data |
| A search engine (Elasticsearch, OpenSearch) | when keyword search and vectors are needed together, often already there | heavy to run; vector search added to a text engine |

Orbit's choice and its reasons are written down in [docs/decisions/0002](../../docs/decisions/0002-vectors-in-postgresql-with-pgvector.md). The file stays as the reference that `compare` checks the database against.

### Key terms

| Term | Meaning |
|---|---|
| **Vector store** | The place where vectors are kept between runs with what each one stands for, and searched for the closest ones |
| **pgvector** | An extension of PostgreSQL that adds the types vector and halfvec, distance operators and approximate indexes |
| **Extension (PostgreSQL)** | A package of types and functions: program files in the server's image, registered in a database with CREATE EXTENSION |
| **vector(n)** | pgvector's column type: exactly n float32 numbers, 4 × n + 8 bytes |
| **halfvec(n)** | pgvector's column type with 2-byte numbers: half the size, a little less precise |
| **Cosine distance (<=>)** | 1 minus the cosine similarity: 0 for the same direction, 2 for opposite |
| **TOAST** | PostgreSQL's storage of large values outside the row; STORAGE PLAIN keeps a value in the row |
| **Upsert** | Insert a row, or update it when a row with the same key exists: INSERT ... ON CONFLICT ... DO UPDATE |
| **Content hash** | A fingerprint of everything a row holds; an unchanged hash means the row need not be written again |
| **WAL** | The write-ahead log: every change is written there first, so a crash loses nothing; its size measures how much was written |
| **Metadata filter** | A condition on the facts of a chunk (audience, page, type, tenant) applied in the search |
| **Pre-filtering and post-filtering** | Filtering before the top k are chosen (always k results) or after (fewer, sometimes none) |
| **Multi-tenancy** | One system serving several customers (tenants) whose data must never mix; a tenant column and a filter on it |
| **Persistence** | Data outliving the program that wrote it, without being rebuilt or reloaded by hand |
| **Cold start** | The first request of a program that has just started, before anything is loaded |
| **Exact nearest-neighbor search** | Comparing the question with every stored vector; perfect results, time grows with the number of vectors |

### Common mistakes

- Switching to an image with another major version of PostgreSQL to get an extension. Version 20 cannot open version 19's files; pick the extension's image for the same major version.
- Going back to the plain image while a table still has a `vector` column: queries on it fail with `could not access file "vector"`. Drop the vector tables and the extension first.
- Leaving the vector in its default storage. Each search then follows a pointer per row: 0.55 ms instead of 0.17 ms on our 108 chunks, 670 ms instead of 171 ms on 100,000 vectors.
- Filtering after the top k. Question 6 kept 6 of its 10 chunks; with a strict filter, a result can be empty. Filter in the `WHERE` of the search.
- Pasting values or column names from a request into the SQL text. Send values as parameters, and check column names against a fixed list.
- Rewriting every row on every run. A fingerprint per chunk writes one row when one chunk changed: 6 kB of WAL instead of 645 kB.
- Expecting the database to search faster than memory. It was 16 times slower per search at 108 chunks and 12 times at 100,000; the reasons to move are persistence, filters, partial updates and one place for the data.
- Trusting that the new store gives the same results. Check it: the same 30 questions, the same top 10, the same order, before the old store is retired.
- Adding an approximate index at 108 rows. It costs build time and memory and may miss neighbors; exact search took 0.17 ms.
- Forgetting the model's name in the fingerprint. Vectors of another embedding model must never be mixed with the old ones; the hash and the card both name it.

### Read more

- [pgvector](https://github.com/pgvector/pgvector) on GitHub: the README covers the types, the operators, storage ("Use PLAIN storage for best performance"), filtering and the approximate indexes. Its [CHANGELOG](https://github.com/pgvector/pgvector/blob/master/CHANGELOG.md) lists what changed in 1.0.0.
- [pgvector-python](https://github.com/pgvector/pgvector-python): `register_vector` for psycopg 3, and loading many vectors with `COPY`.
- PostgreSQL docs: [*CREATE EXTENSION*](https://www.postgresql.org/docs/19/sql-createextension.html), [*TOAST*](https://www.postgresql.org/docs/19/storage-toast.html), [*Database Page Layout*](https://www.postgresql.org/docs/19/storage-page-layout.html) (why a page holds only one of our rows), [*INSERT*](https://www.postgresql.org/docs/19/sql-insert.html) (`ON CONFLICT`), [*Write-Ahead Logging*](https://www.postgresql.org/docs/19/wal-intro.html) and [*Routine Vacuuming*](https://www.postgresql.org/docs/19/routine-vacuuming.html).
- The image on Docker Hub: [pgvector/pgvector](https://hub.docker.com/r/pgvector/pgvector), with its tags.

## Practice

You need one terminal (a text window where you type commands), in the project folder: `cd ~/orbit`. Steps 2 and 4 load the embedding model on GPU 0 (the first graphics card, about 1.5 GB). Step 5 asks the model server too; start it in a second terminal as in 'The whole RAG pipeline' (`CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000`), or skip that one command.

### 1. Switch the database to the pgvector image (2 min)

The repository already has the new line in [`infra/docker-compose.yml`](../../infra/docker-compose.yml) (the file that tells Docker Compose, the tool that starts our containers, how to run the database). See it, then recreate the container:

```bash
git diff infra/docker-compose.yml                    # postgres:19.0-trixie -> pgvector/pgvector:1.0.0-pg19-trixie
docker compose -f infra/docker-compose.yml up -d     # downloads the image (about 175 MB) and recreates the container
docker compose -f infra/docker-compose.yml ps        # wait for "healthy"
docker exec orbit-postgres psql -U orbit -d orbit -c "SELECT count(*) FROM orders"
```

On the throwaway copy, `up -d` printed `Container ... Recreate`, `Recreated`, `Started`, and the database was healthy 6.3 s later. The count must still be **99,441**: the same volume, the same files. Now register the extension and create the two tables, with the command-line tool of this iteration, [`pg_pipeline.py`](../../src/orbit/retrieval/pg_pipeline.py):

```bash
uv run python -m orbit.retrieval.pg_pipeline setup
```

```
PostgreSQL 19.0 (Debian 19.0-2.pgdg13+1), pgvector 1.0.0, table handbook_chunks
```

(To undo the whole iteration later: `docker exec orbit-postgres psql -U orbit -d orbit -c "DROP TABLE handbook_chunks, index_cards; DROP EXTENSION vector;"`, then put the old image back into the Compose file and run `up -d` again.)

### 2. Build the index in the database (2 min)

`index` runs the indexing half of 'The whole RAG pipeline', the same `build_index()`, with `PgVectorStore` as the store. First without the cache of embeddings, then with it:

```bash
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.retrieval.pg_pipeline index --no-cache
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.retrieval.pg_pipeline index
```

What we got the first time (an empty table):

```
19 pages -> 108 chunks, 11,166 tokens
  ingest                                                0.00 s
  load embedding model                                 11.80 s
  connect                                               0.09 s
  load tokenizer                                        0.63 s
  chunk                                                 0.09 s
  embed                                                 1.19 s
  write                                                 0.03 s
  total                                                13.84 s
Rows: inserted 108, updated 0, unchanged 0, deleted 0
Table handbook_chunks: 108 rows, 1073 kB on disk
```

The second time: `Rows: inserted 0, updated 0, unchanged 108, deleted 0`, about 3.2 s, and no model loaded at all, because every chunk's vector was in the cache and every fingerprint matched.

### 3. Look inside with psql (2 min)

**psql** is PostgreSQL's own tool for typing SQL; it runs inside the container. Open it, then type the queries after `orbit=#`:

```bash
docker exec -it orbit-postgres psql -U orbit -d orbit
```

```sql
SELECT id, audience, tokens, left(text, 30) FROM handbook_chunks
WHERE page = 'returns-and-refunds.md' ORDER BY position LIMIT 5;

SELECT audience, count(*) FROM handbook_chunks GROUP BY audience;

\set q '(SELECT embedding FROM handbook_chunks WHERE id = ''returns-and-refunds.md#4'')'
SELECT id, round((1 - (embedding <=> :q))::numeric, 3) AS cosine
FROM handbook_chunks ORDER BY embedding <=> :q LIMIT 3;

EXPLAIN ANALYZE SELECT id FROM handbook_chunks ORDER BY embedding <=> :q LIMIT 10;
```

The third query searches with a chunk's own vector (`\set q` names a piece of SQL, used as `:q`): the chunk itself comes first with a cosine of 1.000, then `returns-and-refunds.md#0` (0.645) and `#7` (0.599). The plan shows the `Seq Scan` and the `top-N heapsort` of theory part 4. Leave psql with `\q`.

### 4. Compare with the file (2 min)

`compare` embeds the 30 handbook questions once and searches both stores: the file `data/rag/handbook_index.npz` of 'The whole RAG pipeline' (run `uv run python -m orbit.retrieval.pipeline index` first if you do not have it) and the database. It runs each search 20 times, and then the filtered search for a reader who may not see "managers only":

```bash
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.retrieval.pg_pipeline compare
```

```
Top 10 of 30 questions: same chunks in the same order 30/30,
same chunks in any order 30/30, largest score difference 1.95e-07
Search, median over the questions of the median of 20 runs: file 0.10 ms, database 1.58 ms
question 5: internal-support-team.md#3 (managers only) at rank 7
question 6: internal-support-team.md#1 (managers only) at rank 2
question 6: internal-support-team.md#0 (managers only) at rank 3
question 6: internal-support-team.md#3 (managers only) at rank 4
question 6: internal-support-team.md#2 (managers only) at rank 5
question 26: internal-support-team.md#2 (managers only) at rank 4

Reader 'staff' (may not see 'managers only'): 3/30 questions had such a chunk in the file's top 10.
  File, then filter the 10 results: 3/30 questions got fewer than 10 chunks.
  Database, filter inside the search: 0/30 got fewer than 10; no 'managers only' chunk in any result.
```

### 5. Change a page, ask with a reader, measure, test (2 min)

Edit a **copy** of the handbook (the real one stays as it is), index the copy, and go back:

```bash
cp -r docs/handbook /tmp/handbook-edit
sed -i 's/R\$ 19\.90/R$ 21.90/' /tmp/handbook-edit/returns-and-refunds.md     # sed: replace text in a file
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.retrieval.pg_pipeline index --handbook /tmp/handbook-edit
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.retrieval.pg_pipeline index     # back to the real handbook
```

Both runs print `Rows: inserted 0, updated 1, unchanged 107, deleted 0`. Then Ada's question as a customer (with the model server running), the benchmark of theory parts 5 and 7 (no model; about 40 seconds; it writes its own tables and drops them at the end; WAL is the database's log of changes, a measure of how much it wrote), and the tests:

```bash
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.retrieval.pg_pipeline ask "Refunds above which amount are checked by a team lead before they are paid?" --reader customer
uv run python -m orbit.retrieval.pg_pipeline bench
uv run pytest tests/test_retrieval_pg_store.py
```

What `bench` printed for us:

```
Write 108 chunks (median of 20 runs):
  file: the whole .npz again             2.9 ms      752 kB written
  database: delete all, insert all      22.6 ms      645 kB of WAL
  database: upsert, nothing changed      8.1 ms        0 kB of WAL
  database: upsert, one chunk changed     9.6 ms        6 kB of WAL
Cold start, open the store + first search (median of 20):
  file 2.1 ms, database 15.8 ms
100,000 random vectors of 1,024 numbers:
  file:         410 MB, saved in 0.27 s, loaded in 178 ms, search 14.1 ms (NumPy, all in memory)
  database, vector, PLAIN      820 MB, loaded in  3.0 s, search  170.7 ms (exact: every row compared)
  database, vector, EXTERNAL   558 MB, loaded in  3.4 s, search  670.2 ms (exact: every row compared)
  database, halfvec, PLAIN     273 MB, loaded in  4.4 s, search   43.1 ms (exact: every row compared)
```

The 13 tests: nine need no database (the SQL text, the filter that refuses unknown columns, the readers, the fingerprints, the plan of what to write, a chunk's trip to a row and back); four use the database, in temporary tables that vanish when the test ends, and are skipped when no PostgreSQL with pgvector answers (search order equals NumPy's, only changed rows are written, the filter, the whole indexing of the pipeline).

### What you built

- **The shop's database with pgvector:** the same PostgreSQL 19.0 and the same data, from the image `pgvector/pgvector:1.0.0-pg19-trixie`, with the extension registered.
- **`PgVectorStore`**, [`src/orbit/retrieval/pg_store.py`](../../src/orbit/retrieval/pg_store.py): the `ChunkStore` interface in PostgreSQL. One row per chunk with its facts in columns and its vector in the row; writes only what changed, in one transaction; searches exactly with the cosine distance; filters by reader or page inside the search.
- **`pg_pipeline.py`**: the pipeline of 'The whole RAG pipeline' on the database (`setup`, `index`, `ask`, `eval`), plus `compare` and `bench`.
- **A decision record**, [docs/decisions/0002](../../docs/decisions/0002-vectors-in-postgresql-with-pgvector.md): why the vectors moved, what was measured, how to undo it.
- **The numbers for Ada:** the same top 10 for 30 of 30 questions, 30 of 30 answers; no managers-only chunk for a customer or staff reader, and always 10 chunks; one search 1.6 ms instead of 0.1 ms; one changed chunk writes 6 kB instead of the whole index.

## Quiz after

Ten questions about what you just did and saw. A few words used in them: a **chunk** is one piece of a handbook page; its **vector** (embedding) is a list of 1,024 numbers that stands for its meaning; **pgvector** is the extension (add-on package) that gives PostgreSQL a vector type; an **upsert** inserts a row or updates it when its key exists; a **metadata filter** limits a search by the facts of a chunk, such as who may read it. Answer all 10, then check them in [Answers: quiz after](#answers-quiz-after).

**1.** The container was recreated from `pgvector/pgvector:1.0.0-pg19-trixie`, and the 99,441 orders were still there. Why?

- A. Docker copied the tables from the old container into the new one
- B. The new image contains a copy of the shop's data
- C. `up -d` makes a backup first and loads it into the new container
- D. The image holds the programs, the volume holds the data; the new image has the same PostgreSQL build (19.0), the same data folder and the same user, so it opens the files in the volume as they are

**Your answer:**

**2.** On the old image, `CREATE EXTENSION vector` failed with "extension is not available". What does the command do, and why did it need the new image?

- A. It registers pgvector's types and operators in this database; their program files must be on the server, and only the pgvector image has them
- B. It downloads pgvector from the internet; the old image had no network
- C. It creates the table `handbook_chunks`; the old image had no permission
- D. It converts the database to a new format that only the new image reads

**Your answer:**

**3.** For the return-fee question, the best chunk had a cosine similarity of 0.639. What does `embedding <=> question` (pgvector's distance operator in our search) give for it?

- A. 0.361
- B. 0.639
- C. 1.000
- D. 1.639

**Your answer:**

**4.** The top 10 chunks of the 30 questions were the same, in the same order, in the file and in the database, but the scores differed by up to 0.0000002. Why not exactly zero?

- A. The database stores the vectors with fewer digits
- B. NumPy and pgvector add up the 1,024 products in a different order, and float32 rounds each sum a little differently
- C. The database embedded the chunks again with another model
- D. The cosine distance is a different measure from the cosine similarity

**Your answer:**

**5.** A search took 1.6 ms with the database and 0.10 ms with the file. Should Ada worry about the answers getting slower?

- A. Yes: the answers are now 16 times slower
- B. Yes, unless an approximate index is added at once
- C. No: embedding the question takes 44 ms and generating the answer about 1.7 s, so 1.5 ms is about a thousandth of an answer; inside the database the search took 0.17 ms, the rest is the trip over the connection
- D. No, because the database caches the answers

**Your answer:**

**6.** One page is edited (the return fee in one chunk) and `index` runs again. What does `write()` do?

- A. It compares each chunk's fingerprint with the stored one, upserts the one changed chunk, leaves 107 alone and deletes nothing, all in one transaction: about 6 kB of WAL (the database's log of changes) instead of 645 kB for writing everything
- B. It deletes all 108 rows and inserts them again
- C. It appends a 109th row and keeps the old one for history
- D. It rewrites the whole table file, like `FileStore`

**Your answer:**

**7.** A staff reader may not see "managers only" pages. Why did the database give 10 chunks for every question, while "take the file's 10 best, then drop what the reader may not see" gave fewer for 3 questions?

- A. Because the database has more chunks than the file
- B. Because `WHERE` runs before `ORDER BY ... LIMIT 10`: the database drops those chunks first and then takes the 10 best of the rest, while filtering afterwards throws away places that were already taken (question 6 kept 6)
- C. Because the database ignores the filter when it would give fewer than 10
- D. Because the file's vectors are less precise

**Your answer:**

**8.** With `--reader customer`, the pipeline got 26 of 30 right instead of 30. What does that say?

- A. The filter breaks the search
- B. The database lost four chunks
- C. Questions 24 to 27 are answered by pages for sellers and for staff; a customer's assistant should not answer them from those pages, so 26 is the right result for that reader
- D. The model is worse with fewer chunks

**Your answer:**

**9.** Why does the vector column say `STORAGE PLAIN`?

- A. Because pgvector requires it
- B. Because it compresses the vectors
- C. Because it lets the table hold more rows per page
- D. It keeps the vector inside the row instead of in TOAST (the side storage for large values), so a search does not follow a pointer per row: 0.17 ms instead of 0.55 ms on our chunks; the price is disk, one row per 8 kB page (1,081 kB instead of 754 kB)

**Your answer:**

**10.** With 100,000 random vectors, an exact search took 171 ms in the database and 14 ms in NumPy, and loading the file took 178 ms. What follows?

- A. The database is always the wrong place for vectors
- B. The file is always better, because its search is faster
- C. The database does not win on the speed of an exact scan; it wins on persistence (nothing to load), filters, partial updates and one place for the data; a large collection needs an approximate index or the smaller `halfvec` (pgvector's type with 2-byte numbers: 43 ms)
- D. The two are equal once the file is loaded

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Embedding** (vector): a list of numbers that stands for the meaning of a text; texts with a similar meaning get similar lists.
- **RAG** (retrieval-augmented generation): find the text that holds the answer first, then let the model write the answer from it.
- **Vector store:** where the vectors are kept and searched; **pgvector** is the extension that lets PostgreSQL be one.

### AI engineering

**1. Where do you store embeddings, and why?**

*Think of the file, PostgreSQL with pgvector, a dedicated vector database and a search engine; of size, filters, updates and what is already running.*

**2. When do you choose a dedicated vector database over pgvector or Elasticsearch?**

*Think of the number of vectors, the number of servers, filtered search, the cost of a second system, and keeping it in step with the data.*

**3. How do metadata filters work in retrieval? How do you handle several customers and access rights?**

*Think of where the filter runs, what happens to k, a tenant column, and what a safe permission check needs.*

### Data engineering

**4. The documents change every day. How do you keep the vector index up to date without rebuilding everything?**

*Think of a fingerprint per chunk, the upsert, deletes, one transaction, the cache of embeddings, and ids that move.*

**5. You must change the image of a running PostgreSQL container to add an extension. How do you do it safely?**

*Think of what the image holds and what the volume holds, the major version, a trial on a copy, and the way back.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 13 | A dedicated vector database, or pgvector / Elasticsearch? | [Interview questions 1 and 2](#answers-interview-questions), [Theory, part 7](#7-cold-starts-scale-and-where-to-keep-embeddings) |
| AI 14 | Metadata filters, multi-tenancy and access control in retrieval | [Interview question 3](#answers-interview-questions), [Theory, part 6](#6-the-metadata-filter-inside-the-search-not-after-it) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 034 | [Keep the vectors in a database](phase-03-rag-basics/034-keep-the-vectors-in-a-database.md) | Evolve | 7/10 | 9/10 | 2027-01-26 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from steps 2, 4 and 5 of the practice (put the next free number in the first column):

```
| N | 034 · Keep the vectors in a database | Handbook chunks in PostgreSQL 19 + pgvector 1.0.0 (vector(1024) STORAGE PLAIN, exact cosine search, upsert by fingerprint, audience filter) against the NumPy file | Same top 10 for 30/30 questions (score difference 2e-7), 30/30 answers at 10/1000; search 1.6 ms (file 0.10 ms); table 1,081 kB (file 752 kB); one changed chunk: 1 row, 6 kB WAL (full write 645 kB) | Filter after the file's top 10: 3/30 questions short of 10 chunks; inside the database: 0/30. 100,000 vectors: exact search 171 ms (NumPy 14 ms, halfvec 43 ms) | `uv run python -m orbit.retrieval.pg_pipeline compare` and `bench`, `eval --settings 10/1000 [--reader customer]` with the model server |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 034: keep the vectors in a database"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'The whole RAG pipeline'. `10/1000` is "k/budget": the retriever brings the 10 best chunks, and the budget walks down them, best first, keeping each one that still fits into 1,000 tokens of context. This page keeps the setting and changes only where the chunks come from.
*Why not the others:* A: the setting is about chunks, not traffic. B: the handbook has 19 pages and 108 chunks in all. D: the length of the answer is `max_tokens` (200), not this setting.

**2. A.** Taught in 'The whole RAG pipeline'. `FileStore` writes one `.npz` file and a card; the first search of every program reads the whole file into memory. That is the "file loaded into memory on every start" this page replaces.
*Why not the others:* B: that is what this iteration builds. C: the cache only spares the embedding; the index file is read whole. D: the model server knows nothing about the chunks; the pipeline sends them in the prompt.

**3. B.** Taught in 'Grounded answers and citations'. A prompt that always declines scores 12 of 12 on the unanswerable questions and 0 of 30 on the others. Only both rates together show whether the assistant is honest and useful. This page measures the same way: the reader filter is judged by what it hides and by how many questions still get their answer.
*Why not the others:* A: they are shares of two different groups of questions, so they need not add up to anything. C: each is a simple count; the check computes either alone. D: both are always defined.

**4. C.** Taught in 'Search by meaning in NumPy'. The two tied at 25 of 30 but won different questions: exact names such as "Orbit Credit" favoured keywords, paraphrases favoured meaning, which is why 'Hybrid search' combines them later. A database can hold both kinds of search next to each other, which is one more reason to keep the chunks there.
*Why not the others:* A: they failed on different questions. B: keyword search won some that meaning lost. D: it won where the question used the handbook's own words.

**5. C.** Taught in 'Chunking'. An embedding gives every text the same 1,024 numbers; a long text with many topics gets a blurred average, and the prompt pays for all of it. The cap keeps chunks focused and cheap; sections under it stay whole. In this page every chunk is one row, with its `tokens` in a column.
*Why not the others:* A: PostgreSQL stores texts of any reasonable length. B: the model reads much longer texts. D: the cap is a ceiling, not a target: chunks have 45 to 256 tokens.

**6. A.** Taught in 'What RAG is, and the simplest one'. Prompting is cheap and often enough; RAG brings facts the model never saw; fine-tuning changes behaviour (format, tone) when the facts are there. RAG's documents can change any day, which is why this page makes the store easy to update.
*Why not the others:* B: fine-tuning is the most expensive, does not show sources, and must be repeated when a rule changes. C: prompting comes first, and fine-tuning has its place. D: trying all at once hides which one helped.

**7. D.** Taught in 'Meet the data: load the shop into Postgres'. A container can be deleted and created again; what it wrote inside itself is lost then, so the database's files live in the named volume. This page relies on it: the container is recreated from another image, and the volume keeps the shop.
*Why not the others:* A: a volume is a folder on disk, not memory. B: the database opens a port for this computer only; the volume is not shared. C: the image's size does not change.

**8. A.** Taught in 'Indexes and query plans'. Selectivity is the share of rows a filter keeps; an index pays off for a small share, and beyond a few percent reading the whole table in order wins. Our `audience` filter keeps 85 to 108 of 108 rows, which is why this page puts no index on that column: the planner would read the whole table anyway.
*Why not the others:* B: jumping to most rows one page at a time costs more than reading them in order. C: a primary key has nothing to do with this choice. D: a LIMIT can make an index more attractive, not less.

**9. B.** Taught in 'Transactions and isolation'. PostgreSQL never shows changes that are not committed; at READ COMMITTED, B sees the old rows until A commits, and the new ones after. `PgVectorStore.write()` puts its upserts and deletes into one transaction for exactly this: a search during re-indexing sees the old index or the new one, never a mix.
*Why not the others:* A: readers are not blocked by writers in PostgreSQL. C: uncommitted rows are invisible to others. D: a reader never sees two versions of the data at once.

**10. D.** Taught in 'Search by meaning in NumPy'. The cache key is a hash of the model's name and the text, so 107 unchanged chunks are found in the cache and only the edited one is embedded. This page adds the second half: a fingerprint per row, so that only the changed row is written.
*Why not the others:* A: the model keeps nothing between calls. B: `np.savez` does not compress, and the file is written whole. C: the file is rewritten whole each time.

### Answers: quiz after

**1. D.** The image is the program, the volume is the data. A new container from an image with the same PostgreSQL build (19.0-2.pgdg13+1), the same `PGDATA` and the same user id opens the old files; the log said "Skipping initialization". A different major version could not.
*Why not the others:* A: Docker copies nothing between containers; the volume is the same folder. B: images never hold our data. C: Compose makes no backup; that is why a trial on a copy came first.

**2. A.** An extension has two halves: program files on the server (in the image) and a registration in each database (`CREATE EXTENSION`, written into the catalog in the volume). The old image had no `vector` files, so there was nothing to register.
*Why not the others:* B: PostgreSQL never downloads extensions. C: the table is created by `setup` after the extension, with ordinary `CREATE TABLE`. D: the data's format does not change; the same build reads it.

**3. A.** The cosine distance is 1 − cosine similarity: 1 − 0.639 = 0.361. Smaller is closer, so `ORDER BY embedding <=> question` puts this chunk first, and `1 - distance` gives the 0.639 back as the score.
*Why not the others:* B: that is the similarity, not the distance. C: a distance of 1 means a cosine of 0, at right angles. D: that would be 1 + 0.639, not a distance pgvector computes.

**4. B.** Both stores compute the same 1,024 products, but sum them in a different order; float32 keeps about 7 digits, so the last digit can differ. Two chunks closer than 0.0000002 could swap places; none did on the 30 questions.
*Why not the others:* A: `vector` stores the same float32 numbers. C: the vectors came from the same cache, by the same model; the card checks it. D: the score is computed back as 1 − distance, the same cosine.

**5. C.** The answer takes about 1.76 s: 44 ms to embed the question, about 1.7 s to generate. Adding 1.5 ms changes it by about 0.1%. Inside the database the search took 0.17 ms; the rest is sending 1,024 numbers and getting 10 rows back.
*Why not the others:* A: only the search is 16 times slower, and it is a tiny part of the answer. B: at 108 rows an approximate index would add work and may miss neighbors. D: nothing caches answers.

**6. A.** The fingerprints say: 1 changed, 107 the same, none gone. One upsert, no delete, the card, one commit. The benchmark measured 6 kB of WAL for one changed chunk against 645 kB for writing all 108.
*Why not the others:* B: that is the "delete all, insert all" row of the benchmark, which this store avoids. C: the primary key forbids a second row with the same id; the upsert updates it. D: a database writes only the pages it changes.

**7. B.** SQL applies `WHERE` first, then orders and limits what is left. Filtering after a top 10 can only remove: question 6 had managers-only chunks at ranks 2 to 5 and kept 6. With a strict filter, a post-filtered result can even be empty.
*Why not the others:* A: both hold the same 108 chunks. C: the database never ignores a `WHERE`. D: the vectors and scores were the same to the seventh digit.

**8. C.** The filter worked: the answers of questions 24 to 27 (commissions, the days to hand an order to the carrier, payouts, the definition of an active customer) are on pages for sellers and staff. With reader `staff`, 30 of 30. A score must be read against what that reader should get.
*Why not the others:* A: for the other 26 the answers were right, and with reader staff all 30. B: the table still has 108 rows. D: the prompts had about as many tokens; the right chunks were filtered on purpose.

**9. D.** pgvector's type is stored out of the row by default; a 4,104-byte vector would go to TOAST. `PLAIN` keeps it in the row: the search read 114 pages instead of 264, 0.17 ms instead of 0.55 ms. The price: two rows of 4.8 kB do not fit into one 8 kB page.
*Why not the others:* A: pgvector works with either; its documentation recommends PLAIN for speed. B: PLAIN never compresses. C: the opposite: one row per page.

**10. C.** An exact scan reads every row through the database's pages, and 820 MB did not fit into its 128 MB of memory for pages. The database's strengths are elsewhere: nothing to load (the file needed 178 ms and 410 MB of memory in every program), filters inside the search, one-row updates, transactions, and the shop's data next to it. For a large collection, an approximate index ('How vector indexes work') or `halfvec` (273 MB, 43 ms).
*Why not the others:* A: at our size it gives the same results with persistence and filters. B: the file must be loaded by every program, cannot be filtered or partly updated. D: once loaded, the file's search was 12 times faster.

### Answers: interview questions

#### 1. Where do you store embeddings, and why?

- **Next to what they stand for, in the system that already holds the data, as long as it fits.** We moved the handbook's vectors from a NumPy file into PostgreSQL with pgvector: one row per chunk, its facts in columns (page, heading path, audience, tokens) and its vector in a `vector(1024)` column kept in the row.
- **Why not the file:** loaded whole by every program before its first search (178 ms and 410 MB at 100,000 vectors), rewritten whole on every change, no filter by who may read, apart from the data. Fine for a lab or a few thousand vectors in one process.
- **What the database gave:** the same top 10 for 30 of 30 questions and the same answers; persistence without loading; upserts that write one row for one changed chunk (6 kB of WAL instead of 645 kB); a filter inside the search; transactions; one backup.
- **What it cost:** 1.6 ms per search instead of 0.1 ms (nothing against 44 ms for the question's embedding and 1.7 s for the answer), 1,081 kB instead of 752 kB on disk, and an exact scan that grows badly (171 ms at 100,000 vectors). Beyond a few million vectors or many servers: approximate indexes, `halfvec`, or a dedicated vector database.
- **Always:** store the model's name with the vectors (never mix two models), and keep the text with the vector so the answer can quote and cite it.

#### 2. When do you choose a dedicated vector database over pgvector or Elasticsearch?

- **Start where the data is.** If the documents and their facts are in PostgreSQL, pgvector gives vectors with SQL filters, joins, transactions and the backups you already run. If keyword search runs on Elasticsearch or OpenSearch, its vector fields give hybrid search in one system.
- **A dedicated vector database (Qdrant, Milvus, Weaviate) pays off** when the collection reaches hundreds of millions of vectors, needs many servers (sharding: splitting the data across machines), when filtered approximate search must stay fast under heavy load, or when you need features such as built-in quantization (smaller numbers per vector) and multi-vector search.
- **Its cost:** another system to run, monitor and back up, and keeping it in step with the source of truth (every update and delete written twice). Two stores can disagree.
- **Decide by measuring on your own data:** recall (the share of true neighbors found), latency at your filters, memory per vector, operational cost. Our numbers at 108 chunks: exact search 0.17 ms inside PostgreSQL; at 100,000 vectors 171 ms exact, 43 ms with `halfvec`. 'pgvector or a vector database?' runs that comparison with Qdrant.

#### 3. How do metadata filters work in retrieval? How do you handle several customers and access rights?

- **A metadata filter is a condition on a chunk's facts** (audience, document type, date, tenant) applied in the search. In PostgreSQL it is a `WHERE` before `ORDER BY embedding <=> q LIMIT k`.
- **Pre-filter, do not post-filter.** Filtering after the top k throws places away: on our 30 questions, dropping managers-only chunks from the file's top 10 left 3 questions with fewer than 10 chunks (one kept 6); the `WHERE` inside the search gave 10 every time. With approximate indexes, check that the filtered search still returns k (pgvector 1.0 continues an HNSW scan by default until it has enough rows; dedicated vector databases build filters into the index).
- **Multi-tenancy:** a `tenant_id` on every chunk and a filter on it in every query, set by the server from the logged-in user, never from the request text; for strong isolation, a table, schema or database per tenant, or PostgreSQL's row-level security (rules in the database that hide rows a user may not see).
- **Access control:** store who may read each chunk (an audience or a list of groups, copied from the source document at ingestion), filter by the asker's groups, and test it by trying to break it. Measured: without a filter, four managers-only chunks went into a customer's prompt and the answer cited that page; with the customer filter, none. 'Search that respects permissions' builds the full version.

#### 4. The documents change every day. How do you keep the vector index up to date without rebuilding everything?

- **A fingerprint per chunk:** a hash of its text, metadata and the embedding model's name, stored in the row. On each run, compare: new ids are inserted, changed hashes updated, unchanged rows left alone, missing ids deleted.
- **Upsert in one transaction:** `INSERT ... ON CONFLICT (id) DO UPDATE`, plus the deletes and the index card, committed together, so readers see the old index or the new one. Ours: one edited fee gave `updated 1, unchanged 107`, 6 kB of WAL against 645 kB for a full reload.
- **Embed only what changed:** a cache keyed by the model's name and the text; the model loads only when there is new text (9 s here, for one chunk).
- **Watch the ids:** ids made of position shift when a section is inserted, so everything after it looks changed; stable ids (from the heading path, or kept by the source system) avoid that.
- **Then schedule it** with checks and the question set after each run ('The knowledge pipeline'), and handle deletes within minutes ('Fresh knowledge: updates and deletes').

#### 5. You must change the image of a running PostgreSQL container to add an extension. How do you do it safely?

- **Know what lives where:** the image holds programs, the volume holds the data. A new image can open the old data folder only with the same major version, the same data path and the same file owner. We checked all three: build `19.0-2.pgdg13+1`, `PGDATA=/var/lib/postgresql/19/docker`, user id 999 in both images.
- **Pin the new image** (`pgvector/pgvector:1.0.0-pg19-trixie`), and prefer one built from the official image you run.
- **Try it on a copy first:** a throwaway Compose project with its own volume, with data in it; switch the image; check the rows, `CREATE EXTENSION`, and the health check. Ours: recreated and healthy in 6.3 s, rows intact.
- **Then the real switch:** take a backup (`pg_dump`), change the line in `docker-compose.yml`, `docker compose up -d` (Compose recreates the container), check `ps` for healthy, count rows, run `CREATE EXTENSION`. Expect a few seconds of downtime; tell the users.
- **Plan the way back:** objects that use the extension must be dropped before returning to the old image (on the plain image, reading a vector column fails with `could not access file "vector"`). Write the undo steps down, as in our decision record.

<!-- nav:start -->
**Previous:** [033 · Grounded answers and citations](033-grounded-answers-and-citations.md) · **Next:** [035 · Why RAG fails](035-why-rag-fails.md) · [Phase 03: Ask the documents](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *A model learns with ten lines of math that you wrote yourself.* (Gradient descent by hand, in 20 iterations)
<!-- nav:end -->
