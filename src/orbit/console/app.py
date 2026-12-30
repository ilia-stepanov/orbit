"""The Orbit console: one web page, one tab for each part of the system, one program behind it.

From 'The Orbit console'. Until now every part of Orbit answered in a terminal: the handbook
assistant, the data assistant, the late-delivery model. The console puts them on one web page
that anyone at Orbit can open in a browser. This file is its BACK END: the program that runs
on the server, does the work and answers in JSON. The FRONT END is the page itself, three
small files in ui/console/ (index.html, console.js, console.css) that the browser downloads
and runs. The back end sends those files too, so one program is all there is to start.

How to run it, from the project folder (~/orbit). It needs the language model's server
('Serve the model as an API') for the two assistants, the shop's database, and the
late-delivery champion (the tracking server, or the local copy the registry left):

    # terminal 1: the language model (about 17 GB of the graphics card)
    CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
    # terminal 2: the console (the embedding model takes about 1.5 GB of the same card)
    CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.console.app --port 8080

Then open http://127.0.0.1:8080 in a browser. Options (all can be left out):

    --port 8080                  where the console listens
    --llm-server URL             the language model's server (http://127.0.0.1:8000)
    --handbook-store auto        where the handbook's vectors are read from: "postgres" (the
                                 table of 'Keep the vectors in a database'), "file" (the index
                                 file of 'The whole RAG pipeline'), or "auto": PostgreSQL when
                                 its table is there, else the file, and the page says which
    --fresh                      ask the model again even when the data assistant's reply
                                 cache already holds the reply

What the program does:
    1. When it starts (the "lifespan" below), it prepares each part on its own, so that one
       broken part does not stop the others:
         handbook   reads the handbook pages, loads the embedding model, opens the store of
                    vectors and searches once (the warm-up); nothing is asked of the model yet
         data       nothing yet: it connects to the database and the model on the first
                    question, and keeps what it built (the schema, the context, the examples)
         delivery   the prediction service of 'A prediction service', the very same app,
                    mounted under /api/delivery: its own lifespan loads the champion and the
                    zip map and warms up
       A part that fails is marked "unavailable" with the reason; the others start anyway.
    2. GET / sends the page, GET /static/... its script and its style sheet (the front end).
    3. The tabs ask the back end with JSON requests (the API of the console):
         POST /api/handbook        {"question": ...}: the grounded answer of 'Grounded answers
                                   and citations', with its sources and the citation check
         POST /api/data            {"question": ...}: the trusted answer of 'Numbers you can
                                   trust: tables and charts' (table, query, provenance, facts,
                                   checks, chart, or a question back), written by the product
                                   of 'Ask the data': the data dictionary, three solved
                                   examples chosen by meaning, and repair hints
         POST /api/delivery/predict  one order: the prediction service's own endpoint, with
                                   the model stamp in every answer (also /model, /health)
         GET  /api/real-orders     six real orders of June 2018 (or ?order_id=... for one),
                                   in the form /predict takes, with what really happened
         GET  /api/numbers         the tab Numbers ('Define a number once: the semantic
                                   layer'): the company's key numbers of the last whole
                                   month and the month before, each computed from its one
                                   definition in the semantic layer (orbit.pipelines.semantic)
                                   on the tables dbt builds, with the definition and the SQL
         GET  /api/status          which parts are ready, and whether the model server and
                                   the database answer right now
    4. A part that cannot answer says why, in JSON, with a status code: 503 when a service
       it needs is down (the model server, the database), 500 for a bug, 422 for a request
       that breaks the form (an empty question). The page shows the message; nothing is
       swallowed.

Words used below:
    front end     what runs in the user's browser: the page (HTML), its look (CSS) and its
                  behavior (JavaScript)
    back end      what runs on the server: this program, which does the work and answers
    API           the agreed requests and answers between the two (here JSON over HTTP)
    JSON          a text format for data, such as {"question": "How much does a return cost?"}
    static file   a file the server sends as it is, unchanged (the page, the script)
    mount         attach a whole app under a path: every request under /api/delivery goes to
                  the prediction service's app
    lifespan      code that runs once when the program starts, and once when it stops
    thread pool   FastAPI runs every plain `def` endpoint in one of its worker threads, so the
                  one thread that receives requests (the event loop) stays free while an
                  endpoint waits seconds for the language model
    503           the status code "the service is not available right now"
    stamp         name, version and run of the model that made a prediction
"""

import argparse
import logging
import threading
import time
from collections.abc import AsyncIterator, Callable, Iterable
from contextlib import AsyncExitStack, asynccontextmanager
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx
import pandas as pd
import psycopg
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from orbit.data.shop_db import connect, connection_settings
from orbit.llm.chat import ChatError
from orbit.llm.client import ModelClient, ModelUnavailable
from orbit.models.delivery.data import LABELED_ORDERS_SQL, add_late_label, rows_to_frame
from orbit.models.delivery.split import CUT_DATE
from orbit.pipelines import semantic
from orbit.retrieval.chunking import qwen_token_spans
from orbit.retrieval.pg_store import READERS, PgVectorStore
from orbit.retrieval.pipeline import (
    DEFAULT_BUDGET,
    DEFAULT_K,
    DEFAULT_PROMPT,
    INDEX_FILE,
    LOG_FILE,
    RagAnswer,
    RagPipeline,
    Retriever,
    check_index,
    ingest,
    make_embedder,
)
from orbit.retrieval.store import FileStore, Hit
from orbit.serving import delivery_service
from orbit.serving.delivery_consistency import RAW_ITEMS_SQL, requests_from_rows
from orbit.text_to_sql.answer import TrustedAnswer, answer, fill_chart, fmt, to_decimal
from orbit.text_to_sql.generate import DEFAULT_SERVER

# uvicorn writes its messages through this logger; ours go through it too, in the same style.
log = logging.getLogger("uvicorn.error")

# The project folder is three folders up from this file (src/orbit/console/). The front end
# lives in ui/console/, the folder of the course's web pages (docs/architecture.md).
PROJECT = Path(__file__).resolve().parents[3]
UI_DIR = PROJECT / "ui" / "console"
# The port the page tells the owner (8000 is the language model, 8120 the prediction
# service, 5050 the tracking server).
DEFAULT_PORT = 8080
# The longest question a tab accepts, in characters: a question, not a document.
MAX_QUESTION = 500
# The most table rows one data answer sends to the page (the answer says how many there are).
MAX_ROWS = 200
# Who reads the handbook through the console: Orbit's staff. The pages for managers only stay
# out of its answers (READERS of 'Keep the vectors in a database').
READER = "staff"
# The real orders the late-delivery tab offers: bought on this day (after the cut date of the
# split, so the model never learned from them), three late and three on time. That day had
# 294 delivered orders, 9 of them late.
EXAMPLE_DAY = date(2018, 6, 11)
EXAMPLES_EACH = 3
# How long the status check waits for the model server or the database, in seconds.
CHECK_TIMEOUT = 1.0


class ServiceDown(Exception):
    """A service a tab needs (the model server, the database) does not answer: status 503."""


# ------------------------------------------------------------------- the status of each part


def ready(detail: str, **more: Any) -> dict[str, Any]:
    """The record of a part that can answer: {"state": "ready", "detail": ..., ...}."""
    return {"state": "ready", "detail": detail, **more}


def unavailable(error: BaseException) -> dict[str, Any]:
    """The record of a part that cannot answer, with the reason in words."""
    return {"state": "unavailable", "detail": failure(error)[1]}


def failure(error: BaseException) -> tuple[int, str]:
    """The status code and the message for an error that stopped a tab.

    In:  the error. Out: (503, "...") when a service the tab needs failed, else (500, "...").
    SystemExit counts too: the product's code raises it for a missing setting (no
    ORBIT_READER_PASSWORD in .env) and for a model server that does not answer; in a web
    program it must become a message, not the end of the program.
    """
    if isinstance(error, ServiceDown):
        return 503, str(error)
    if isinstance(error, ModelUnavailable | ChatError | httpx.HTTPError):
        return 503, f"the language model's server failed: {error}"
    if isinstance(error, psycopg.Error):
        first_line = str(error).strip().splitlines()[0] if str(error).strip() else repr(error)
        return 503, f"the database failed: {first_line}"
    if isinstance(error, SystemExit):
        return 503, str(error.code)
    return 500, f"{type(error).__name__}: {error}"


def llm_answers(server: str, timeout: float = CHECK_TIMEOUT) -> tuple[bool, str]:
    """Does the language model's server answer? (True, its model's name) or (False, why)."""
    try:
        response = httpx.get(f"{server.rstrip('/')}/v1/models", timeout=timeout)
        response.raise_for_status()
        return True, response.json()["data"][0]["id"]
    except (httpx.HTTPError, ValueError, KeyError, IndexError) as error:
        return False, f"{type(error).__name__}: {error}"


def require_llm(server: str) -> None:
    """Raise ServiceDown at once when the model server is down.

    Without this check, the model client would try four times with growing pauses (its
    retries of 'A client that survives errors') before giving up: seconds of waiting for an
    answer we can know in a millisecond.
    """
    up, detail = llm_answers(server)
    if not up:
        raise ServiceDown(
            f"the language model's server at {server} does not answer ({detail}). Start it: "
            "CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000"
        )


def database_answers(timeout: float = CHECK_TIMEOUT) -> tuple[bool, str]:
    """Does the shop's database answer? (True, its name) or (False, why). Reads nothing."""
    try:
        name = str(connection_settings()["dbname"])  # never the password
        with connect(connect_timeout=max(1, round(timeout))) as conn:
            conn.execute("SELECT 1")
        return True, name
    except (psycopg.Error, SystemExit) as error:
        return False, failure(error)[1]


# --------------------------------------------------------------------- 1. the handbook tab


class StaffOnly:
    """A store of chunks searched as Orbit's staff: chunks of pages for managers only are left
    out. PostgreSQL filters inside its search (PgVectorStore(reader="staff")); the index file
    cannot, so this wrapper asks the file for every chunk, best first, and keeps the first k
    that staff may read (108 chunks: one product of a matrix and a vector, well under 1 ms).
    """

    def __init__(self, store: FileStore, audiences: Iterable[str] = READERS[READER]):
        self.store = store
        self.audiences = set(audiences)

    def exists(self) -> bool:
        return self.store.exists()

    def info(self) -> dict:
        return self.store.info()

    def search(self, vector: Any, k: int) -> list[Hit]:
        """The k best chunks that staff may read, ranked 1, 2, 3, ... among themselves."""
        every = self.store.search(vector, 1_000_000)  # more than there are: all of them
        kept = [h for h in every if h.chunk.meta.get("Audience", "everyone") in self.audiences]
        return [Hit(h.chunk, h.score, rank) for rank, h in enumerate(kept[:k], start=1)]


def handbook_in_postgres() -> tuple[bool, str]:
    """Is the handbook in PostgreSQL? (True, "") or (False, why not).

    Checked with a plain query BEFORE PgVectorStore is made, because PgVectorStore creates
    its extension and tables when they are missing: the console must never write.
    """
    try:
        with connect(connect_timeout=2) as conn:
            exists = conn.execute("SELECT to_regclass('handbook_chunks') IS NOT NULL").fetchone()
            if not exists or not exists[0]:
                return False, "the database has no table handbook_chunks"
            count = conn.execute("SELECT count(*) FROM handbook_chunks").fetchone()
            if not count or not count[0]:
                return False, "the table handbook_chunks is empty"
            return True, ""
    except (psycopg.Error, SystemExit) as error:
        return False, failure(error)[1]


def choose_store(choice: str) -> tuple[Any, str]:
    """The store of the handbook's vectors, and a sentence that says which one it is.

    In:  "postgres", "file" or "auto" (PostgreSQL when its table is there, else the file).
    Out: (store, description). Raises RuntimeError for "postgres" without the table.
    """
    if choice in ("auto", "postgres"):
        found, why = handbook_in_postgres()
        if found:
            return PgVectorStore(reader=READER), "PostgreSQL table handbook_chunks (pgvector)"
        if choice == "postgres":
            raise RuntimeError(
                f"{why}: run `uv run python -m orbit.retrieval.pg_pipeline setup` and `index`"
            )
        where = INDEX_FILE.relative_to(PROJECT)
        return StaffOnly(FileStore(INDEX_FILE)), f"the index file {where} ({why})"
    return StaffOnly(FileStore(INDEX_FILE)), f"the index file {INDEX_FILE.relative_to(PROJECT)}"


def build_handbook(server: str, choice: str) -> tuple[RagPipeline, str]:
    """The handbook assistant of 'The whole RAG pipeline', with its product settings.

    In:  the model server's address, and the store choice (see choose_store).
    Out: (the pipeline, a sentence for the status line). The embedding model is loaded and
    the store searched once here (the warm-up), so that the first question does not pay it.
    """
    started = time.perf_counter()
    pages = ingest()
    embedder = make_embedder()
    store, about = choose_store(choice)
    if not store.exists():
        raise RuntimeError(
            f"no handbook index in {about}: run "
            "`uv run python -m orbit.retrieval.pipeline index` (or pg_pipeline index)"
        )
    warnings = check_index(store, pages, embedder)  # an index older than the handbook?
    pipeline = RagPipeline(
        Retriever(embedder, store),
        ModelClient(server=server),
        qwen_token_spans(),  # the tokenizer that counts the context budget
        DEFAULT_K,  # the 10 best chunks ...
        DEFAULT_BUDGET,  # ... as many as fit into 1,000 tokens
        log_file=LOG_FILE,  # one line per question, as the command line writes
        prompt=DEFAULT_PROMPT,  # "grounded": cite a source after each sentence, or abstain
    )
    pipeline.retriever.retrieve("warm-up", 1)  # loads the embedding model and the index
    seconds = time.perf_counter() - started
    about = f"{len(pages)} pages; vectors from {about}; ready in {seconds:.1f} s"
    return pipeline, about + "".join(f"; WARNING: {w}" for w in warnings)


def handbook_reply(question: str, result: RagAnswer) -> dict[str, Any]:
    """The JSON the handbook tab shows: the answer, every chunk it read, the citation check.

    In:  the question and the pipeline's RagAnswer.
    Out: {"question", "answer", "abstained", "sources": [{"label", "page", "section",
         "score", "rank", "cited", "text"}], "invented", "uncited", "prompt_tokens",
         "seconds"}. `text` is the chunk itself, so a reader can check a citation.
    """
    label_of = {hit.chunk.id: label for label, hit in result.labelled.items()}
    cited = set(result.check.cited) if result.check else set()
    sources = []
    for hit in result.used:
        label = label_of.get(hit.chunk.id, "")
        sources.append(
            {
                "label": label,
                "page": hit.chunk.page,
                "section": " > ".join(hit.chunk.headings[1:]) or hit.chunk.title,
                "score": round(hit.score, 3),
                "rank": hit.rank,
                "cited": label in cited,
                "text": hit.chunk.text,
            }
        )
    return {
        "question": question,
        "answer": result.text,
        "abstained": result.abstained,
        "sources": sources,
        "invented": result.check.invented if result.check else [],
        "uncited": result.check.uncited if result.check else [],
        "prompt_tokens": result.prompt_tokens,
        "seconds": {step: round(s, 3) for step, s in result.seconds.items()},
    }


# ------------------------------------------------------------------------- 2. the data tab


@dataclass
class DataAssistant:
    """The data assistant: the product of 'Ask the data' inside a trusted answer.

    What it builds on the first question, and keeps: the model client (with the reply cache
    of 'Text-to-SQL, version one'), the shop's schema read as orbit_reader, the product's
    context (the data dictionary without sample rows), the repair hints, and the chooser of
    three solved examples by meaning. A failure builds nothing, and the next question tries
    again: the console does not have to be restarted when the database comes back.

    The tests hand in a fake client, a ready context, a chooser and a runner (a fake safe
    tool), so that nothing outside the program is touched.
    """

    server: str = DEFAULT_SERVER
    fresh: bool = False  # True: ask the model again even when the cache has the reply
    client: Any = None
    context: str | None = None
    schema: Any = None
    hints: Callable[[str, str], str] | None = None
    choose: Callable[[str], list[tuple[str, str]]] | None = None
    runner: Callable[..., Any] | None = None
    pool_size: int = 0
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def prepare(self) -> None:
        """Build what is still missing (one thread at a time, so it is built only once)."""
        from orbit.text_to_sql import examples as ex
        from orbit.text_to_sql import generate, repair
        from orbit.text_to_sql.answer import product_context
        from orbit.text_to_sql.safe_sql import reader_connect

        with self._lock:
            if self.client is None:
                require_llm(self.server)
                self.client = generate.make_client(self.server, self.fresh)
            if self.context is None:
                with reader_connect(connect_timeout=5) as conn:
                    schema = generate.read_schema(conn)
                self.schema, self.context = schema, product_context(schema)
                self.hints = repair.hinter(schema)
            if self.choose is None:
                from orbit.evals.sql_exam import halves

                pool = ex.pool_from(halves()[1])  # the examples half, never the exam
                index = ex.default_index()  # the embedding model; vectors cached on disk
                self.pool_size = len(pool)
                self.choose = lambda q: ex.pairs(ex.select(q, pool, "meaning", 3, index=index))

    def ask(self, question: str) -> tuple[TrustedAnswer, list[str]]:
        """Answer one question. Out: (the TrustedAnswer, the questions of the examples used)."""
        from orbit.text_to_sql.safe_sql import reader_connect

        self.prepare()
        if self.runner is None:  # the server must be up for the clarifier, the SQL, the words
            require_llm(self.server)
        chosen = self.choose(question) if self.choose else []
        settings: dict[str, Any] = {
            "context": self.context,
            "schema": self.schema,
            "examples": chosen,
            "repair_hints": self.hints,
        }
        if self.runner is not None:  # the tests: a fake safe tool, no database
            done = answer(question, self.client, runner=self.runner, **settings)
        else:  # one login as orbit_reader for the whole answer, closed at the end
            with reader_connect(connect_timeout=5) as conn:
                done = answer(question, self.client, conn=conn, **settings)
        return done, [q for q, _ in chosen]

    def about(self) -> str:
        """A sentence for the status line, once the first question has built everything."""
        tables = len(self.schema) if self.schema is not None else 0
        return (
            f"{tables} tables as orbit_reader; context {len(self.context or ''):,} characters; "
            f"3 of {self.pool_size} solved examples by meaning; repair hints"
        )


def data_reply(done: TrustedAnswer, examples: list[str]) -> dict[str, Any]:
    """The JSON the data tab shows: TrustedAnswer.as_dict(), plus what a page needs to draw.

    Added to as_dict():
        chart_points  the chart's points, filled from the table by fill_chart():
                      [{"x": "2018-01-01", "series": null, "y": 950000.1}, ...]
        chart_text    the same chart drawn with characters (for a long time series)
        examples      the questions of the solved examples that went into the prompt
        tries, cached how many tries the query took; True when every model reply came from
                      the reply cache (instant, not a new answer of the model)
        text          the whole answer as the command line prints it
    rows is cut at MAX_ROWS; row_count still says how many rows there are.
    """
    reply = done.as_dict()
    result = done.result
    points = fill_chart(done.chart, result) if done.chart and result is not None else []
    reply["chart_points"] = [
        {
            "x": "" if x is None else fmt(x),
            "series": None if series is None else fmt(series),
            "y": float(to_decimal(y)),
        }
        for x, series, y in points
    ]
    reply["chart_text"] = done.chart_text
    reply["examples"] = examples
    attempts = done.generated.attempts if done.generated is not None else []
    reply["tries"] = len(attempts)
    reply["cached"] = bool(attempts) and all(a.cached for a in attempts)
    reply["rows"] = reply["rows"][:MAX_ROWS]
    reply["text"] = done.as_text()
    return reply


# ---------------------------------------------------------------- 3. the late-delivery tab

# The labeled orders of data.py and the raw facts of the consistency check, for chosen orders
# only. The two SQL texts are used as they are, inside a subquery: no second copy of what an
# order or a label is. (%(name)s marks a value psycopg sends apart from the text.)
LABELED_BY_DAY_SQL = (
    f"SELECT * FROM ({LABELED_ORDERS_SQL}) o\n"
    "WHERE o.order_purchase_timestamp >= %(first)s AND o.order_purchase_timestamp < %(end)s"
)
LABELED_BY_ID_SQL = f"SELECT * FROM ({LABELED_ORDERS_SQL}) o\nWHERE o.order_id = ANY(%(ids)s)"
RAW_BY_ID_SQL = (
    f"SELECT * FROM ({RAW_ITEMS_SQL}) r\nWHERE r.order_id = ANY(%(ids)s) ORDER BY r.order_id"
)


def query_frame(conn: Any, sql: str, params: dict[str, Any]) -> tuple[list[str], list[tuple]]:
    """Run one query; out: (the column names, the rows)."""
    cursor = conn.execute(sql, params)
    columns = [c.name for c in cursor.description] if cursor.description else []
    return columns, cursor.fetchall()


def real_orders(
    conn: Any,
    order_ids: list[str] | None = None,
    day: date = EXAMPLE_DAY,
    each: int = EXAMPLES_EACH,
) -> list[dict[str, Any]]:
    """Real delivered orders, in the form POST /predict takes, with what really happened.

    In:  an open connection; order_ids (None: the first `each` late and `each` on-time
         orders bought on `day`, by purchase time).
    Out: one dict per order: {"order_id", "request" (the JSON body for /predict),
         "really": {"late", "delivered", "promised", "days_after_promise"},
         "seen_in_training"} (True when it was bought before the cut date of the split:
         the model learned from it, so its answer is not a fair test).
    """
    if order_ids:
        columns, rows = query_frame(conn, LABELED_BY_ID_SQL, {"ids": order_ids})
        labeled = add_late_label(rows_to_frame(columns, rows))
    else:
        first = datetime.combine(day, datetime.min.time())
        params = {"first": first, "end": first + timedelta(days=1)}
        columns, rows = query_frame(conn, LABELED_BY_DAY_SQL, params)
        frame = add_late_label(rows_to_frame(columns, rows))
        frame = frame.sort_values(["order_purchase_timestamp", "order_id"])
        late, on_time = frame[frame["late"] == 1], frame[frame["late"] == 0]
        labeled = pd.concat([late.head(each), on_time.head(each)])
    if labeled.empty:
        return []
    ids = labeled["order_id"].tolist()
    columns, rows = query_frame(conn, RAW_BY_ID_SQL, {"ids": ids})
    requests = requests_from_rows(pd.DataFrame(rows, columns=columns))
    out = []
    for row in labeled.itertuples(index=False):
        if row.order_id not in requests:  # an order without items: nothing to judge
            continue
        request = requests[row.order_id]
        delivered = row.order_delivered_customer_date
        promised = row.order_estimated_delivery_date
        out.append(
            {
                "order_id": row.order_id,
                "request": {
                    "order_id": row.order_id,
                    "customer_zip": request["customer_zip"],
                    "purchase_time": pd.Timestamp(request["purchase_time"]).isoformat(),
                    "promised_date": request["promised_date"].isoformat(),
                    "items": request["items"],
                },
                "really": {
                    "late": bool(row.late),
                    "delivered": delivered.date().isoformat(),
                    "promised": promised.date().isoformat(),
                    # days from the promised day to the delivery day; above 0 means late
                    "days_after_promise": (delivered.normalize() - promised.normalize()).days,
                },
                "seen_in_training": bool(row.order_purchase_timestamp < CUT_DATE),
            }
        )
    return out


def real_orders_from_database(order_ids: list[str] | None) -> list[dict[str, Any]]:
    """real_orders() with its own connection, in a READ ONLY transaction (nothing can be
    written, even by mistake)."""
    with connect(connect_timeout=5) as conn:
        conn.read_only = True
        return real_orders(conn, order_ids)


# ---------------------------------------------------------------------- 4. the numbers tab


def numbers_from_database() -> dict[str, Any]:
    """The key numbers of semantic.scorecard(), on a READ ONLY connection.

    It reads the table the semantic layer counts from, analytics.fact_orders, which dbt
    builds (`uv run dbt build --project-dir warehouse --profiles-dir warehouse`). Without it
    the tab says so (503) instead of failing with a bug.
    """
    with connect(connect_timeout=5) as conn:
        conn.read_only = True
        relation = f"{semantic.SCHEMA}.fact_orders"
        if conn.execute("SELECT to_regclass(%s)", (relation,)).fetchone()[0] is None:
            raise ServiceDown(
                f"the table {relation} is not built: run "
                "`uv run dbt build --project-dir warehouse --profiles-dir warehouse`"
            )
        return semantic.scorecard(lambda sql: conn.execute(sql).fetchall())


class WhenReady:
    """Lets requests through to a mounted app only while its part is ready; else 503.

    A middleware in front of the prediction service: if its lifespan failed (no champion
    could be loaded), its endpoints would crash with 500 on the missing model. This answers
    503 with the reason instead, which the page shows.
    """

    def __init__(self, app: Any, part: str, parts: dict[str, dict[str, Any]]):
        self.app, self.part, self.parts = app, part, parts

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        record = self.parts.get(self.part, {})
        if scope["type"] == "http" and record.get("state") != "ready":
            message = record.get("detail", "the part has not started")
            response = JSONResponse({"error": message, "part": self.part}, status_code=503)
            await response(scope, receive, send)
            return
        await self.app(scope, receive, send)


# ------------------------------------------------------------------------------ the console


class Question(BaseModel):
    """The request of the two assistants' tabs: one question, 1 to 500 characters."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    question: str = Field(min_length=1, max_length=MAX_QUESTION)


@dataclass(frozen=True)
class Settings:
    """The console's settings, from the command line (see main())."""

    llm_server: str = DEFAULT_SERVER
    handbook_store: str = "auto"  # "auto", "postgres" or "file"
    fresh: bool = False


def create_app(
    settings: Settings = Settings(),
    handbook: Any = None,
    data: DataAssistant | None = None,
    delivery: FastAPI | None = None,
    orders: Callable[[list[str] | None], list[dict[str, Any]]] = real_orders_from_database,
    numbers: Callable[[], dict[str, Any]] = numbers_from_database,
) -> FastAPI:
    """Build the console.

    In:  settings; and, for the tests, ready parts: `handbook` (anything with
         answer(question) -> RagAnswer), `data` (a DataAssistant), `delivery` (the
         prediction service's app), `orders` (order ids -> real orders) and `numbers` (the
         key numbers of the tab Numbers, from the semantic layer). None means:
         build the real part when the program starts.
    Out: the FastAPI app. Nothing is loaded here; the lifespan loads.
    """
    # One record per part, shared by the lifespan, the status endpoint and WhenReady.
    parts: dict[str, dict[str, Any]] = {
        "handbook": {"state": "starting", "detail": ""},
        "data": {"state": "starting", "detail": ""},
        "delivery": {"state": "starting", "detail": ""},
    }
    delivery_app = delivery if delivery is not None else delivery_service.create_app()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        """Runs once at start: prepare each part on its own; a failure marks only that part."""
        started = time.perf_counter()
        # 1. The handbook: pages, embedding model, store, one warm-up search.
        app.state.handbook = handbook
        if handbook is not None:
            parts["handbook"] = ready("handed in")
        else:
            try:
                app.state.handbook, about = build_handbook(
                    settings.llm_server, settings.handbook_store
                )
                parts["handbook"] = ready(about)
            except (Exception, SystemExit) as error:  # any failure: this part is down, not all
                log.exception("the handbook part did not start")  # with the traceback
                parts["handbook"] = unavailable(error)
        # 2. The data assistant: built on its first question.
        app.state.data = (
            data if data is not None else DataAssistant(settings.llm_server, settings.fresh)
        )
        parts["data"] = {
            "state": "ready",
            "detail": "connects to the database and the model on the first question",
        }
        async with AsyncExitStack() as stack:
            # 3. The prediction service: its own lifespan (champion, zip map, warm-up).
            try:
                await stack.enter_async_context(delivery_app.router.lifespan_context(delivery_app))
                found = delivery_app.state.in_use
                parts["delivery"] = ready(
                    f"model {found.name} version {found.version} from the {found.source}",
                    stamp=found.stamp(),
                )
            except (Exception, SystemExit) as error:  # any failure: this part is down, not all
                log.exception("the late-delivery part did not start")
                parts["delivery"] = unavailable(error)
            app.state.started_at = datetime.now().astimezone().isoformat(timespec="seconds")
            app.state.start_seconds = round(time.perf_counter() - started, 2)
            for name, record in parts.items():
                log.info("%s: %s (%s)", name, record["state"], record["detail"])
            yield  # the console runs here; at the end the prediction service's lifespan ends

    app = FastAPI(title="Orbit console", lifespan=lifespan)
    app.state.parts = parts

    def run_part(part: str, work: Callable[[], Any]) -> Any:
        """Run one tab's work; turn any failure into JSON with a status code and the reason.

        Nothing is swallowed: the reason goes to the page and into the log (with the
        traceback for a 500, a bug of ours).
        """
        try:
            return work()
        except (Exception, SystemExit) as error:  # every failure gets a message
            status, message = failure(error)
            if status == 500:
                log.exception("%s failed", part)
            else:
                log.warning("%s: %s", part, message)
            return JSONResponse({"error": message, "part": part}, status_code=status)

    # --- the front end: the page and its two files -----------------------------------------

    @app.get("/", include_in_schema=False)
    def page() -> FileResponse:
        """The page itself (index.html); the browser then asks for /static/console.js and
        /static/console.css, which it names."""
        return FileResponse(UI_DIR / "index.html")

    app.mount("/static", StaticFiles(directory=UI_DIR), name="static")

    # --- the back end: one endpoint per tab -----------------------------------------------
    # Plain `def`: each of these waits for the language model (seconds) or the database, so
    # FastAPI runs it in its thread pool, and the event loop keeps answering the other tabs.

    @app.post("/api/handbook")
    def ask_handbook(body: Question, request: Request) -> Any:
        """The handbook tab: a grounded answer with its sources."""

        def work() -> dict[str, Any]:
            pipeline = request.app.state.handbook
            if pipeline is None:
                raise ServiceDown(
                    f"the handbook assistant did not start: {parts['handbook']['detail']}"
                )
            if handbook is None:  # the real pipeline: is the model server up?
                require_llm(settings.llm_server)
            return handbook_reply(body.question, pipeline.answer(body.question))

        return run_part("handbook", work)

    @app.post("/api/data")
    def ask_data(body: Question, request: Request) -> Any:
        """The data tab: a trusted answer, or a question back."""
        assistant: DataAssistant = request.app.state.data

        def work() -> dict[str, Any]:
            done, examples = assistant.ask(body.question)
            if data is None:  # the real assistant is built now: say what it uses
                parts["data"] = ready(assistant.about())
            return data_reply(done, examples)

        return run_part("data", work)

    @app.get("/api/real-orders")
    def get_real_orders(order_id: str | None = None) -> Any:
        """Real orders for the late-delivery tab (six examples, or the one asked for)."""
        return run_part("delivery", lambda: {"orders": orders([order_id] if order_id else None)})

    @app.get("/api/numbers")
    def get_numbers() -> Any:
        """The tab Numbers: the key numbers, each from its one definition."""
        return run_part("numbers", numbers)

    @app.get("/api/status")
    def status(request: Request) -> dict[str, Any]:
        """Which parts are ready, and whether the model server and the database answer now."""
        llm_up, llm_detail = llm_answers(settings.llm_server)
        db_up, db_detail = database_answers()
        return {
            "started_at": getattr(request.app.state, "started_at", None),
            "start_seconds": getattr(request.app.state, "start_seconds", None),
            "parts": parts,
            "llm_server": {"address": settings.llm_server, "answers": llm_up, "detail": llm_detail},
            "database": {"answers": db_up, "detail": db_detail},
        }

    # The prediction service, unchanged, under /api/delivery: /api/delivery/predict,
    # /api/delivery/model, /api/delivery/health, /api/delivery/predict/batch.
    app.mount("/api/delivery", WhenReady(delivery_app, "delivery", parts))
    return app


# What uvicorn runs (`uv run uvicorn orbit.console.app:app --port 8080`): the default settings.
# Nothing is loaded here; the lifespan loads when the program starts.
app = create_app()


def main(argv: list[str] | None = None) -> None:
    """Read the options, build the console and run it with uvicorn until Ctrl+C."""
    import uvicorn  # the program that runs a FastAPI app on a port

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="where to listen")
    parser.add_argument("--llm-server", default=DEFAULT_SERVER, help="the model server")
    parser.add_argument(
        "--handbook-store",
        choices=["auto", "postgres", "file"],
        default="auto",
        help="where the handbook's vectors are read from",
    )
    parser.add_argument("--fresh", action="store_true", help="ask the model again, no cache")
    args = parser.parse_args(argv)
    settings = Settings(args.llm_server, args.handbook_store, args.fresh)
    # host 127.0.0.1: only this computer can open the page (see the page about who may).
    uvicorn.run(create_app(settings), host="127.0.0.1", port=args.port)


if __name__ == "__main__":
    main()
