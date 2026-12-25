"""The RAG pipeline's store in PostgreSQL: chunks and their vectors in one table, with pgvector.

Use it from Python (pg_pipeline.py does), in place of the FileStore of store.py:

    from orbit.retrieval.pg_store import PgVectorStore

    store = PgVectorStore()                                    # the shop's database, see .env
    store.write(chunks, vectors, info={"embedding_model": "Qwen3-Embedding-0.6B"})
    print(store.last_write)                                    # inserted, updated, unchanged, deleted
    for hit in store.search(question_vector, k=5):
        print(hit.rank, hit.score, hit.chunk.id)

    staff_store = PgVectorStore(reader="staff")                # never sees "managers only" pages
    hits = store.search(question_vector, k=5, where={"page": ["rides.md"]})

The database needs the pgvector extension: run the image pgvector/pgvector (see
infra/docker-compose.yml) and `uv run python -m orbit.retrieval.pg_pipeline setup` once.

What this file does:
    1. It describes one table, handbook_chunks: one row per chunk, with the chunk's facts in
       ordinary columns (page, title, heading path, position, text, tokens, audience ...)
       and its embedding in a column of type vector(1024), the type that pgvector adds.
       A second small table, index_cards, keeps the index card (how the index was built).
    2. write() keeps the store in step with a new set of chunks: it compares a fingerprint
       of every new chunk with the one stored, and writes only what is new or changed
       (an UPSERT: INSERT ... ON CONFLICT (id) DO UPDATE), deletes the chunks that are gone,
       and writes the card, all in one transaction (all or nothing).
    3. search() asks the database for the k chunks closest to a question's vector:
       ORDER BY embedding <=> question LIMIT k. "<=>" is pgvector's cosine distance
       (1 minus the cosine similarity). Without an index on the vectors, PostgreSQL compares
       the question with every row: the same exact, brute-force search as FileStore.
    4. A metadata filter (a WHERE condition on the ordinary columns) limits the search to
       the chunks a reader may see, or to some pages, BEFORE the k best are chosen.
    5. It satisfies the ChunkStore interface of store.py (write, search, info), so the
       pipeline of 'The whole RAG pipeline' works with it unchanged.

Words used below:
    pgvector     an extension of PostgreSQL that adds a vector type and distance operators
    extension    a package of extra types and functions that is added to a database with
                 CREATE EXTENSION; its program files must be in the server's image
    vector(1024) pgvector's column type: a list of exactly 1,024 float32 numbers
    <=>          pgvector's cosine distance: 1 - cosine similarity (0 = same direction)
    upsert       insert a row, or update it when a row with the same key is already there
    metadata filter  a condition on the facts of a chunk (page, audience ...) in the search
    psycopg      the Python library that talks to PostgreSQL (version 3)
    transaction  a group of changes that the database saves all together or not at all
    TOAST        PostgreSQL's way of storing a large value outside the row; STORAGE PLAIN
                 keeps the vector inside the row, so a search does not have to fetch it
"""

import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from orbit.retrieval.chunking import Chunk
from orbit.retrieval.store import Hit, chunk_to_dict
from orbit.retrieval.vector_search import normalize

TABLE = "handbook_chunks"
CARDS = "index_cards"
DIM = 1024  # numbers per vector of Qwen3-Embedding-0.6B

# Who may read which pages. Every handbook page says its audience in its facts line
# ("*Audience: managers only · ...*"); a reader sees the pages of these audiences only.
READERS = {
    "customer": ["everyone"],
    "seller": ["everyone", "sellers and staff"],
    "staff": ["everyone", "sellers and staff", "staff"],
    "manager": ["everyone", "sellers and staff", "staff", "managers only"],
}

# The columns a filter may name. Column names cannot be sent as query parameters, so they
# are checked against this list before they go into the SQL text (the values are always
# sent as parameters, never pasted into the text).
FILTER_COLUMNS = ("page", "audience", "title")

# The columns of a row, in the order the INSERT and the SELECT use them.
COLUMNS = (
    "id",
    "page",
    "title",
    "headings",
    "position",
    "start_char",
    "end_char",
    "text",
    "tokens",
    "audience",
    "meta",
    "content_hash",
    "embedding",
)


# ------------------------------------------------------------------ the SQL, as plain text


def schema_sql(table: str = TABLE, dim: int = DIM, temporary: bool = False) -> str:
    """The SQL that creates the two tables (nothing happens when they already exist).

    In:  the table's name, the vector's dimension, and whether the tables are TEMPORARY
         (they vanish when the connection closes: the tests use that).
    Out: one SQL text. The extension itself is created by setup(), once.
    """
    temp = "TEMPORARY " if temporary else ""
    return f"""
CREATE {temp}TABLE IF NOT EXISTS {table} (
    id           text PRIMARY KEY,          -- "returns-and-refunds.md#4": page and position
    page         text NOT NULL,             -- "returns-and-refunds.md"
    title        text NOT NULL,             -- "Returns and refunds"
    headings     text[] NOT NULL,           -- the heading path, title first
    position     integer NOT NULL,          -- 0 for the first chunk of the page
    start_char   integer NOT NULL,          -- where the chunk starts in the page's text
    end_char     integer NOT NULL,          -- where it ends
    text         text NOT NULL,             -- the chunk's own text
    tokens       integer NOT NULL,          -- its size in tokens, for the context budget
    audience     text NOT NULL,             -- who may read it: "everyone", "managers only" ...
    meta         jsonb NOT NULL,            -- the whole facts line of the page
    content_hash text NOT NULL,             -- a fingerprint of all of the above + the model
    embedding    vector({dim}) STORAGE PLAIN NOT NULL,  -- the 1,024 numbers, kept in the row
    updated_at   timestamptz NOT NULL DEFAULT now()
);
CREATE {temp}TABLE IF NOT EXISTS {CARDS} (
    name    text PRIMARY KEY,               -- the table the card describes
    card    jsonb NOT NULL                  -- embedding model, chunking, fingerprint, ...
);
"""


def upsert_sql(table: str = TABLE) -> str:
    """INSERT one chunk; if a row with the same id is there, overwrite it (an upsert).

    ON CONFLICT (id) names the primary key: "a conflict" is an insert that would give two
    rows the same id. DO UPDATE SET col = EXCLUDED.col copies the new values (EXCLUDED is
    the row that was proposed) into the existing row.
    """
    columns = ", ".join(COLUMNS)
    values = ", ".join(f"%({c})s" for c in COLUMNS)
    updates = ", ".join(f"{c} = EXCLUDED.{c}" for c in COLUMNS if c != "id")
    return (
        f"INSERT INTO {table} ({columns}) VALUES ({values})\n"
        f"ON CONFLICT (id) DO UPDATE SET {updates}, updated_at = now()"
    )


def filter_sql(where: dict | None) -> tuple[str, list]:
    """A WHERE condition from a dict of allowed values, and its parameters.

    In:  {"audience": ["everyone", "staff"], "page": ["rides.md"]} or None.
    Out: ("WHERE audience = ANY(%s) AND page = ANY(%s)", [["everyone", "staff"], ["rides.md"]])
         or ("", []). "= ANY(list)" is true when the value is one of the list.
    A column that is not in FILTER_COLUMNS raises ValueError, so no text from outside can
    ever become part of the SQL.
    """
    if not where:
        return "", []
    parts, params = [], []
    for column, allowed in where.items():
        if column not in FILTER_COLUMNS:
            raise ValueError(f"cannot filter on {column!r}: use one of {FILTER_COLUMNS}")
        parts.append(f"{column} = ANY(%s)")
        params.append(list(allowed))
    return "WHERE " + " AND ".join(parts), params


def search_sql(table: str = TABLE, where_sql: str = "") -> str:
    """The search: the k rows whose vectors are closest to the question's, best first.

    embedding <=> %s is the cosine distance (0 = same direction, 2 = opposite);
    1 - distance is the cosine similarity, the score FileStore gives. ORDER BY the distance
    and LIMIT k keep the k smallest distances. The filter (WHERE) is applied first, so the
    result still has k rows when some chunks are filtered out.
    """
    columns = ", ".join(c for c in COLUMNS if c != "embedding")
    return (
        f"SELECT {columns}, 1 - (embedding <=> %s) AS score\n"
        f"FROM {table} {where_sql}\n"
        f"ORDER BY embedding <=> %s\n"
        f"LIMIT %s"
    )


# ------------------------------------------------------------------ rows and fingerprints


def content_hash(chunk: Chunk, model: str) -> str:
    """A fingerprint of everything a row holds: the chunk (text, heading path, position,
    metadata ...) and the name of the embedding model. Same chunk, same model: same hash;
    so a chunk whose hash is unchanged needs no new row (and no new vector)."""
    data = json.dumps(chunk_to_dict(chunk), sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(f"{model}\n{data}".encode()).hexdigest()[:32]


def chunk_row(chunk: Chunk, vector: np.ndarray, model: str) -> dict:
    """One chunk and its vector as the values of one row (a dict: column -> value)."""
    return {
        "id": chunk.id,
        "page": chunk.page,
        "title": chunk.title,
        "headings": list(chunk.headings),
        "position": chunk.position,
        "start_char": chunk.start,
        "end_char": chunk.end,
        "text": chunk.text,
        "tokens": chunk.tokens,
        "audience": chunk.meta.get("Audience", "everyone"),
        "meta": json.dumps(chunk.meta, ensure_ascii=False),
        "content_hash": content_hash(chunk, model),
        "embedding": np.asarray(vector, dtype=np.float32),
    }


def chunk_from_row(row: dict) -> Chunk:
    """The Chunk back from a row of the search (a dict with the column names as keys)."""
    meta = row["meta"] if isinstance(row["meta"], dict) else json.loads(row["meta"])
    return Chunk(
        page=row["page"],
        title=row["title"],
        headings=tuple(row["headings"]),
        position=row["position"],
        start=row["start_char"],
        end=row["end_char"],
        text=row["text"],
        tokens=row["tokens"],
        meta=meta,
    )


@dataclass
class WritePlan:
    """What write() must do, found by comparing fingerprints: the ids of the chunks to
    insert (new), to update (changed), to leave alone (unchanged) and to delete (gone)."""

    insert: list[str]
    update: list[str]
    unchanged: list[str]
    delete: list[str]

    def counts(self) -> dict:
        """How many of each, for printing: {"inserted": 0, "updated": 1, ...}."""
        return {
            "inserted": len(self.insert),
            "updated": len(self.update),
            "unchanged": len(self.unchanged),
            "deleted": len(self.delete),
        }


def plan_write(stored: dict[str, str], new: dict[str, str]) -> WritePlan:
    """Compare the stored rows with the new chunks.

    In:  stored = {id: content_hash} of the rows in the table now; new = the same for the
         chunks to write.
    Out: a WritePlan. A new id is inserted; an id with another hash is updated; an id with
         the same hash is left alone; a stored id that is not among the new ones is deleted.
    """
    return WritePlan(
        insert=sorted(i for i in new if i not in stored),
        update=sorted(i for i in new if i in stored and stored[i] != new[i]),
        unchanged=sorted(i for i in new if stored.get(i) == new[i]),
        delete=sorted(i for i in stored if i not in new),
    )


# ------------------------------------------------------------------ the store


def default_connect():
    """A connection to the shop's database, with the settings of .env (shop_db.py).
    ORBIT_DB_PORT=5434 in the shell points it at another server, for a trial."""
    from orbit.data.shop_db import connect  # imported here: the pure tests need no database

    return connect(autocommit=True)


class PgVectorStore:
    """A ChunkStore in PostgreSQL: one row per chunk, the vector in a pgvector column."""

    def __init__(
        self,
        table: str = TABLE,
        dim: int = DIM,
        reader: str | None = None,
        connect: Callable | None = None,
        temporary: bool = False,
    ):
        """In: the table's name; the vector's dimension; the reader (None: no filter;
        "customer", "seller", "staff" or "manager": search only the pages of the audiences
        in READERS); a function that opens a connection (None: the shop's database); and
        whether the tables are TEMPORARY (for the tests)."""
        if not table.isidentifier():  # the name goes into the SQL text: letters, digits, _
            raise ValueError(f"not a valid table name: {table!r}")
        if reader is not None and reader not in READERS:
            raise ValueError(f"unknown reader {reader!r}: use one of {list(READERS)}")
        self.table = table
        self.dim = dim
        self.reader = reader
        self.temporary = temporary
        self._connect = connect or default_connect
        self._conn = None
        self.last_write: dict = {}

    # -------------------------------------------------------------- the connection

    @property
    def conn(self):
        """The open connection (opened on first use, then reused).

        register_vector() teaches psycopg the vector type, so that a NumPy array can be
        sent as a parameter and a vector comes back as a NumPy array. It needs the
        extension to exist in the database, so setup() runs first."""
        if self._conn is None:
            from pgvector.psycopg import register_vector

            self._conn = self._connect()
            self.setup()
            register_vector(self._conn)
        return self._conn

    def setup(self) -> None:
        """Create the extension and the tables, if they are not there yet.

        CREATE EXTENSION vector adds pgvector's types and operators to THIS database (its
        program files come with the image). IF NOT EXISTS: a second run does nothing."""
        if self._conn is None:
            _ = self.conn  # opening the connection runs setup() once, registers the type
            return
        self._conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
        self._conn.execute(schema_sql(self.table, self.dim, self.temporary))

    def close(self) -> None:
        """Close the connection (a new one opens on the next use)."""
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    # -------------------------------------------------------------- the ChunkStore interface

    def write(self, chunks: list[Chunk], vectors: np.ndarray, info: dict) -> None:
        """Make the table hold exactly these chunks, writing only what changed.

        In:  the chunks, their vectors (one row per chunk) and the facts for the card.
        Steps, all inside one transaction (other connections see the old rows until the
        end, then the new ones; never a mix; a crash in the middle changes nothing):
            1. read the stored fingerprints {id: content_hash};
            2. compare them with the new chunks' fingerprints (plan_write);
            3. upsert the new and the changed chunks;
            4. delete the chunks that are gone (a page that was removed, a section cut);
            5. upsert the card.
        The counts go into self.last_write, e.g. {"inserted": 0, "updated": 1, ...}.
        """
        if len(chunks) != len(vectors):
            raise ValueError(f"{len(chunks)} chunks but {len(vectors)} vectors")
        model = info.get("embedding_model", "")
        vectors = normalize(vectors)  # length 1, as in FileStore
        rows = {c.id: chunk_row(c, v, model) for c, v in zip(chunks, vectors)}
        with self.conn.transaction():
            stored = dict(self.conn.execute(f"SELECT id, content_hash FROM {self.table}"))
            plan = plan_write(stored, {i: r["content_hash"] for i, r in rows.items()})
            to_write = [rows[i] for i in plan.insert + plan.update]
            if to_write:
                with self.conn.cursor() as cur:
                    cur.executemany(upsert_sql(self.table), to_write)
            if plan.delete:
                self.conn.execute(f"DELETE FROM {self.table} WHERE id = ANY(%s)", [plan.delete])
            card = {**info, "chunks": len(chunks), "dim": int(vectors.shape[1])}
            self.conn.execute(
                f"INSERT INTO {CARDS} (name, card) VALUES (%s, %s)"
                " ON CONFLICT (name) DO UPDATE SET card = EXCLUDED.card",
                [self.table, json.dumps(card)],
            )
        self.last_write = plan.counts()

    def search(self, vector: np.ndarray, k: int, where: dict | None = None) -> list[Hit]:
        """The k chunks closest to the vector, best first, as Hits (like FileStore.search).

        In:  the question's vector; k; and an optional filter such as {"page": [...]},
             added to the reader's filter (both must hold).
        Out: at most k Hits; score = the cosine similarity; rank 1 = the best.
        """
        conditions = dict(where or {})
        if self.reader is not None:
            conditions["audience"] = READERS[self.reader]
        where_sql, params = filter_sql(conditions)
        query = normalize(np.asarray(vector, dtype=np.float32))
        with self.conn.cursor() as cur:
            cur.execute(search_sql(self.table, where_sql), [query, *params, query, k])
            names = [d.name for d in cur.description]
            rows = [dict(zip(names, r)) for r in cur.fetchall()]
        return [
            Hit(chunk_from_row(r), float(r["score"]), rank) for rank, r in enumerate(rows, start=1)
        ]

    def info(self) -> dict:
        """The card written with the chunks (empty if none)."""
        row = self.conn.execute(
            f"SELECT card FROM {CARDS} WHERE name = %s", [self.table]
        ).fetchone()
        return row[0] if row else {}

    # -------------------------------------------------------------- extras

    def exists(self) -> bool:
        """Has an index been written here (is there a card)?"""
        return bool(self.info())

    def count(self) -> int:
        """How many chunks the table holds."""
        return self.conn.execute(f"SELECT count(*) FROM {self.table}").fetchone()[0]

    def size_bytes(self) -> int:
        """How many bytes the table takes on disk, with its index on id and its TOAST part
        (pg_total_relation_size counts all three)."""
        return self.conn.execute("SELECT pg_total_relation_size(%s)", [self.table]).fetchone()[0]

    def pgvector_version(self) -> str:
        """The version of the extension in this database, such as "1.0.0"."""
        row = self.conn.execute(
            "SELECT extversion FROM pg_extension WHERE extname = 'vector'"
        ).fetchone()
        return row[0] if row else ""
