"""The RAG pipeline with its vectors in PostgreSQL (pgvector) instead of a file.

Run it from the project folder. The database must run the image with pgvector (see
infra/docker-compose.yml). Pick a free graphics card with CUDA_VISIBLE_DEVICES for the
embedding model (about 1.5 GB of it).

    uv run python -m orbit.retrieval.pg_pipeline setup             # once: extension + tables
    CUDA_VISIBLE_DEVICES=1 uv run python -m orbit.retrieval.pg_pipeline index
    CUDA_VISIBLE_DEVICES=1 uv run python -m orbit.retrieval.pg_pipeline index --handbook /tmp/handbook-edit
    CUDA_VISIBLE_DEVICES=1 uv run python -m orbit.retrieval.pg_pipeline compare
    CUDA_VISIBLE_DEVICES=1 uv run python -m orbit.retrieval.pg_pipeline ask "How much does a return cost?" --reader customer
    CUDA_VISIBLE_DEVICES=1 uv run python -m orbit.retrieval.pg_pipeline eval --settings 10/1000
    uv run python -m orbit.retrieval.pg_pipeline bench --rows 100000

ORBIT_DB_PORT=5434 in front of a command points it at another database server (a trial
container); --server http://127.0.0.1:8001 (before the command name) at another model server.

What this file does:
    1. setup: creates the pgvector extension and the tables (pg_store.py) and prints the
       versions.
    2. index: the indexing half of 'The whole RAG pipeline' (build_index of pipeline.py),
       with PgVectorStore as the store: only new or changed chunks are written (upsert),
       chunks that are gone are deleted. --handbook reads the pages from another folder,
       for example an edited copy, to see what one changed page costs.
    3. compare: embeds the 30 handbook questions and searches both stores, the file of
       'The whole RAG pipeline' and the database: are the top chunks the same, in the same
       order, with the same scores? How long does each search take? And a filtered search:
       what a reader who may not see "managers only" pages gets from each store.
    4. ask and eval: the pipeline of pipeline.py (retriever, budget, generator, log),
       unchanged, with the database as its store; --reader limits the search to the pages
       that reader may see.
    5. bench: no model needed. What writing the 108 chunks costs in each store (everything
       again, or only what changed), what a cold start costs (a new program's first search),
       and the same with many random vectors, to see how both grow.

Words used below:
    pgvector     an extension of PostgreSQL that adds a vector type and distance operators
    store        where the chunks and their vectors are kept between runs
    upsert       insert a row, or update it when a row with that key is already there
    WAL          the write-ahead log: PostgreSQL writes every change to this log first, so a
                 crash loses nothing; its size measures how much was written
    cold start   the first search of a program that has just started: nothing loaded yet
    median       the middle value when the values are sorted (fair when some runs are slow)
    exact search compare the question with every stored vector (brute force)
"""

import argparse
import statistics
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

from orbit.retrieval.handbook import HANDBOOK_DIR
from orbit.retrieval.pg_store import READERS, PgVectorStore
from orbit.retrieval.pipeline import (
    DEFAULT_BUDGET,
    DEFAULT_K,
    INDEX_FILE,
    LOG_FILE,
    RagPipeline,
    Retriever,
    build_index,
    check_index,
    evaluate,
    ingest,
    make_embedder,
    parse_setting,
)
from orbit.retrieval.store import FileStore
from orbit.retrieval.vector_search import VectorIndex, normalize


def median_ms(fn, repeats: int) -> float:
    """Run fn() `repeats` times; the median time of one run in milliseconds."""
    times = []
    for _ in range(repeats):
        started = time.perf_counter()
        fn()
        times.append(time.perf_counter() - started)
    return statistics.median(times) * 1000


# ------------------------------------------------------------------ setup and index


def cmd_setup() -> None:
    """Create the extension and the tables; print what the database runs."""
    store = PgVectorStore()
    store.setup()
    version = store.conn.execute("SHOW server_version").fetchone()[0]
    print(f"PostgreSQL {version}, pgvector {store.pgvector_version()}, table {store.table}")


def cmd_index(no_cache: bool, handbook: Path) -> None:
    """Build or update the index in the database, and print what it took and wrote."""
    started = time.perf_counter()
    pages = ingest(handbook)
    t_ingest = time.perf_counter() - started
    embedder = make_embedder(no_cache)
    seconds = {"ingest": t_ingest}
    if no_cache:  # every chunk will be embedded: load the model first, so it is timed apart
        started = time.perf_counter()
        _ = embedder.dim  # reading the dimension loads the model
        seconds["load embedding model"] = time.perf_counter() - started
    store = PgVectorStore()
    started = time.perf_counter()
    store.setup()  # connect, and make sure the extension and the tables are there
    seconds["connect"] = time.perf_counter() - started
    report = build_index(pages, embedder, store)
    seconds.update(report.seconds)
    if not no_cache:  # rename the stage, in its place: the cache answered, or the model ran
        label = "embed (cache; the model loads for new text only)"
        seconds = {(label if name == "embed" else name): s for name, s in seconds.items()}
    print(f"{report.pages} pages -> {report.chunks} chunks, {report.chunk_tokens:,} tokens")
    for stage, s in seconds.items():
        print(f"  {stage:50}{s:8.2f} s")
    print(f"  {'total':50}{sum(seconds.values()):8.2f} s")
    print("Rows:", ", ".join(f"{name} {n}" for name, n in store.last_write.items()))
    print(f"Table {store.table}: {store.count()} rows, {store.size_bytes() / 1000:.0f} kB on disk")


# ------------------------------------------------------------------ compare the two stores


def cmd_compare(k: int, repeats: int, file: Path) -> None:
    """Search the same 30 questions in the file and in the database, and compare."""
    from orbit.retrieval.simple_rag import load_questions

    pages = ingest()
    embedder = make_embedder()
    file_store, db_store = FileStore(file), PgVectorStore()
    for name, store in (("file", file_store), ("database", db_store)):
        for warning in check_index(store, pages, embedder):
            print(f"WARNING ({name}): {warning}", file=sys.stderr)

    questions = load_questions()
    vectors = embedder.embed_queries([q["question"] for q in questions])
    file_store.search(vectors[0], k)  # load the file once (a warm start for both)
    db_store.search(vectors[0], k)

    same_order, same_set, worst = 0, 0, 0.0
    file_ms, db_ms = [], []
    for q, vector in zip(questions, vectors):
        a, b = file_store.search(vector, k), db_store.search(vector, k)
        ids_a, ids_b = [h.chunk.id for h in a], [h.chunk.id for h in b]
        same_order += ids_a == ids_b
        same_set += set(ids_a) == set(ids_b)
        worst = max([worst] + [abs(x.score - y.score) for x, y in zip(a, b)])
        if ids_a != ids_b:
            print(f"question {q['id']}: file {ids_a}\n{'':12}db   {ids_b}")
        file_ms.append(median_ms(lambda v=vector: file_store.search(v, k), repeats))
        db_ms.append(median_ms(lambda v=vector: db_store.search(v, k), repeats))
    n = len(questions)
    print(f"\nTop {k} of {n} questions: same chunks in the same order {same_order}/{n},")
    print(f"same chunks in any order {same_set}/{n}, largest score difference {worst:.2e}")
    print(
        f"Search, median over the questions of the median of {repeats} runs: "
        f"file {statistics.median(file_ms):.2f} ms, database {statistics.median(db_ms):.2f} ms"
    )

    # The filtered search: a staff member may not read "managers only" pages.
    staff = PgVectorStore(reader="staff")
    allowed = set(READERS["staff"])
    touched, short_after, short_db = 0, 0, 0
    for q, vector in zip(questions, vectors):
        hits = file_store.search(vector, k)
        kept = [h for h in hits if h.chunk.meta.get("Audience") in allowed]  # filter AFTER
        filtered = staff.search(vector, k)  # filter BEFORE, inside the database
        touched += len(kept) < len(hits)
        for h in hits:
            if h.chunk.meta.get("Audience") not in allowed:
                print(f"question {q['id']}: {h.chunk.id} (managers only) at rank {h.rank}")
        short_after += len(kept) < k
        short_db += len(filtered) < k
        assert all(h.chunk.meta.get("Audience") in allowed for h in filtered)
    print(
        f"\nReader 'staff' (may not see 'managers only'): {touched}/{n} questions had such a "
        f"chunk in the file's top {k}.\n  File, then filter the {k} results: {short_after}/{n} "
        f"questions got fewer than {k} chunks.\n  Database, filter inside the search: "
        f"{short_db}/{n} got fewer than {k}; no 'managers only' chunk in any result."
    )
    filtered_ms = median_ms(lambda: staff.search(vectors[0], k), repeats)
    print(f"  Filtered search in the database: {filtered_ms:.2f} ms")


# ------------------------------------------------------------------ ask and eval


def make_pipeline(args, embedder=None) -> RagPipeline:
    """The pipeline of pipeline.py, with the database as its store."""
    from orbit.llm.client import ModelClient
    from orbit.retrieval.chunking import qwen_token_spans

    pages, embedder = ingest(), embedder or make_embedder()
    store = PgVectorStore(reader=args.reader)
    for warning in check_index(store, pages, embedder) if store.exists() else ["no index yet"]:
        print(f"WARNING: {warning}", file=sys.stderr)
    client = ModelClient(server=args.server) if args.server else ModelClient()
    k, budget = parse_setting(args.setting)
    return RagPipeline(
        Retriever(embedder, store), client, qwen_token_spans(), k, budget, log_file=LOG_FILE
    )


def cmd_ask(args) -> None:
    """Answer one question from the database's chunks; print the answer and its sources."""
    pipeline = make_pipeline(args)
    print(f"(start-up, not counted below: {pipeline.warm_up():.1f} s)")
    result = pipeline.answer(args.question)
    print(result.text, "\n\nRead from:")
    for hit, source in zip(result.used, result.sources()):
        audience = hit.chunk.meta.get("Audience", "?")
        print(f"  {hit.rank:2}. {source}  (cosine {hit.score:.3f}, for {audience})")
    print("  ".join(f"{s}: {t * 1000:.1f} ms" for s, t in result.seconds.items()))


def cmd_eval(args) -> None:
    """Every answerable question in every setting, with the database as the store."""
    from orbit.retrieval.simple_rag import load_questions

    questions, embedder = load_questions(), make_embedder()
    for setting in args.settings.split(","):
        args.setting = setting
        pipeline = make_pipeline(args, embedder)
        pipeline.warm_up()
        s = evaluate(pipeline, questions, verbose=False)
        t = s["seconds"]
        print(
            f"setting {setting}: right {s['right']}/{s['n']}, answer in prompt "
            f"{s['in_prompt']}/{s['n']}, prompt {s['prompt_tokens']:.0f} tokens, "
            f"search {t['search'] * 1e3:.2f} ms, total {t['total']:.2f} s"
        )


# ------------------------------------------------------------------ bench (no model)


def wal_bytes(conn, fn) -> int:
    """How many bytes of WAL (the database's log of changes) fn() made the server write."""
    before = conn.execute("SELECT pg_current_wal_lsn()").fetchone()[0]
    fn()
    return conn.execute("SELECT pg_wal_lsn_diff(pg_current_wal_lsn(), %s)", [before]).fetchone()[0]


def bench_writes(index: VectorIndex, repeats: int) -> None:
    """Write the handbook's chunks into each store: everything, or only what changed."""
    from orbit.retrieval.store import chunk_from_dict

    chunks = [chunk_from_dict(item) for item in index.items]
    vectors, info = index.matrix, {"embedding_model": "bench"}
    edited = list(chunks)  # one chunk changed: a word added to its text, its vector moved
    edited[4] = chunk_from_dict({**index.items[4], "text": index.items[4]["text"] + " (edited)"})
    edited_vectors = vectors.copy()
    edited_vectors[4] = normalize(vectors[4] + 0.01)

    with tempfile.TemporaryDirectory() as folder:
        file_store = FileStore(Path(folder) / "bench.npz")
        file_ms = median_ms(lambda: file_store.write(chunks, vectors, info), repeats)
        file_kb = file_store.size_bytes() / 1000

    store = PgVectorStore(table="bench_chunks")
    conn = store.conn

    def reload():  # delete everything, write everything
        conn.execute("TRUNCATE bench_chunks")
        store.write(chunks, vectors, info)

    def upsert_same():
        store.write(chunks, vectors, info)

    def upsert_one():  # change one chunk, then change it back (two writes of one row)
        store.write(edited, edited_vectors, info)
        store.write(chunks, vectors, info)

    rows = []
    for name, fn, per in (
        ("delete all, insert all", reload, 1),
        ("upsert, nothing changed", upsert_same, 1),
        ("upsert, one chunk changed", upsert_one, 2),
    ):
        fn()  # once first, so the table is in the state the timing starts from
        ms = median_ms(fn, repeats) / per
        wal = statistics.median(wal_bytes(conn, fn) for _ in range(3)) / per
        rows.append((name, ms, wal, dict(store.last_write)))
    print(f"Write {len(chunks)} chunks (median of {repeats} runs):")
    print(f"  {'file: the whole .npz again':34}{file_ms:8.1f} ms   {file_kb:6.0f} kB written")
    for name, ms, wal, counts in rows:
        print(f"  {'database: ' + name:34}{ms:8.1f} ms   {wal / 1000:6.0f} kB of WAL")
    conn.execute("DROP TABLE bench_chunks")
    conn.execute("DELETE FROM index_cards WHERE name = 'bench_chunks'")


def bench_cold(file: Path, query: np.ndarray, repeats: int) -> None:
    """A new program's first search: open the store, search once. Nothing kept between runs."""

    def file_cold():
        FileStore(file).search(query, 10)  # reads the whole .npz into memory, then searches

    def db_cold():
        store = PgVectorStore()  # opens a connection, checks the tables, then searches
        store.search(query, 10)
        store.close()

    print(f"Cold start, open the store + first search (median of {repeats}):")
    print(
        f"  file {median_ms(file_cold, repeats):.1f} ms, database {median_ms(db_cold, repeats):.1f} ms"
    )


def bench_scale(rows: int, repeats: int, seed: int = 0) -> None:
    """Many random vectors of 1,024 numbers in both stores: size, load, search."""
    rng = np.random.default_rng(seed)
    matrix = normalize(rng.standard_normal((rows, 1024)).astype(np.float32))
    queries = normalize(rng.standard_normal((repeats, 1024)).astype(np.float32))
    print(f"{rows:,} random vectors of 1,024 numbers:")

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "scale.npy"
        started = time.perf_counter()
        np.save(path, matrix)
        t_save = time.perf_counter() - started
        size = path.stat().st_size
        load_ms = median_ms(lambda: np.load(path), 3)
    loaded = matrix
    np_ms = statistics.median(
        median_ms(lambda q=q: np.argsort(-(loaded @ q))[:10], 1) for q in queries
    )
    print(
        f"  file:     {size / 1e6:7.0f} MB, saved in {t_save:.2f} s, loaded in {load_ms:.0f} ms,"
        f" search {np_ms:.1f} ms (NumPy, all in memory)"
    )

    from pgvector.psycopg import register_vector

    from orbit.retrieval.pg_store import default_connect

    conn = default_connect()
    register_vector(conn)  # the extension exists: setup ran before
    # Three ways to keep the same vectors: pgvector's vector with STORAGE PLAIN (inside the
    # row, our choice), vector with its default storage EXTERNAL (moved out of the row into
    # the TOAST table, because a row over about 2 kB is too big), and halfvec (2 bytes a
    # number instead of 4) with STORAGE PLAIN.
    layouts = [
        ("vector, PLAIN", "vector(1024) STORAGE PLAIN", ""),
        ("vector, EXTERNAL", "vector(1024)", ""),
        ("halfvec, PLAIN", "halfvec(1024) STORAGE PLAIN", "::halfvec(1024)"),
    ]
    for name, column, cast in layouts:
        conn.execute("DROP TABLE IF EXISTS bench_vectors")
        conn.execute(f"CREATE TABLE bench_vectors (id integer, embedding {column})")
        started = time.perf_counter()
        # COPY ... FORMAT BINARY: the fastest way to load many rows (pgvector's README)
        copy_sql = "COPY bench_vectors (id, embedding) FROM STDIN WITH (FORMAT BINARY)"
        if cast:  # load as vector, then let the database convert every row to halfvec
            conn.execute("CREATE TEMPORARY TABLE bench_load (id integer, embedding vector(1024))")
            copy_sql = copy_sql.replace("bench_vectors", "bench_load")
        with conn.cursor() as cur, cur.copy(copy_sql) as copy:
            copy.set_types(["int4", "vector"])
            for i, row in enumerate(matrix):
                copy.write_row([i, row])
        if cast:
            conn.execute(f"INSERT INTO bench_vectors SELECT id, embedding{cast} FROM bench_load")
            conn.execute("DROP TABLE bench_load")
        t_copy = time.perf_counter() - started
        conn.execute("VACUUM ANALYZE bench_vectors")  # statistics for the query planner
        size = conn.execute("SELECT pg_total_relation_size('bench_vectors')").fetchone()[0]
        sql = f"SELECT id FROM bench_vectors ORDER BY embedding <=> %s{cast} LIMIT 10"
        conn.execute(sql, [queries[0]]).fetchall()  # warm up: read the table once
        db_ms = statistics.median(
            median_ms(lambda q=q, s=sql: conn.execute(s, [q]).fetchall(), 1) for q in queries
        )
        print(
            f"  database, {name:17}{size / 1e6:5.0f} MB, loaded in {t_copy:4.1f} s,"
            f" search {db_ms:6.1f} ms (exact: every row compared)"
        )
    conn.execute("DROP TABLE bench_vectors")
    conn.close()


def cmd_bench(rows: int, repeats: int, file: Path) -> None:
    """All three benchmarks; the handbook's chunks come from the file index."""
    index = VectorIndex.load(file)
    bench_writes(index, repeats)
    bench_cold(file, index.matrix[0], repeats)
    if rows:
        bench_scale(rows, repeats)


# ------------------------------------------------------------------ the command line


def main() -> None:
    """Read the command line and run the chosen command."""
    parser = argparse.ArgumentParser(description="Orbit's RAG pipeline with pgvector.")
    parser.add_argument("--server", default=None, help="the model server (default: port 8000)")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("setup", help="create the extension and the tables")
    index = commands.add_parser("index", help="write the handbook's chunks into the database")
    index.add_argument("--no-cache", action="store_true", help="embed every chunk again")
    index.add_argument("--handbook", type=Path, default=HANDBOOK_DIR, help="the pages' folder")
    compare = commands.add_parser("compare", help="the file against the database")
    compare.add_argument("--k", type=int, default=10)
    compare.add_argument("--repeats", type=int, default=20)
    compare.add_argument("--file", type=Path, default=INDEX_FILE)
    for name in ("ask", "eval"):
        cmd = commands.add_parser(name, help=f"{name} with the database as the store")
        if name == "ask":
            cmd.add_argument("question")
            cmd.add_argument("--setting", default=f"{DEFAULT_K}/{DEFAULT_BUDGET}")
        else:
            cmd.add_argument("--settings", default=f"{DEFAULT_K}/{DEFAULT_BUDGET}")
        cmd.add_argument("--reader", choices=list(READERS), default=None)
    bench = commands.add_parser("bench", help="writes, cold start and scale; no model")
    bench.add_argument("--rows", type=int, default=100_000, help="random vectors (0: skip)")
    bench.add_argument("--repeats", type=int, default=20)
    bench.add_argument("--file", type=Path, default=INDEX_FILE)
    args = parser.parse_args()

    if args.command == "setup":
        return cmd_setup()
    if args.command == "index":
        return cmd_index(args.no_cache, args.handbook)
    if args.command == "compare":
        return cmd_compare(args.k, args.repeats, args.file)
    if args.command == "ask":
        return cmd_ask(args)
    if args.command == "eval":
        return cmd_eval(args)
    return cmd_bench(args.rows, args.repeats, args.file)


if __name__ == "__main__":
    main()
