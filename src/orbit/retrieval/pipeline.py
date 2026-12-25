"""The whole RAG pipeline: from the handbook folder to an answer, with the chunks it came from.

Run it from the project folder. Pick a free graphics card with CUDA_VISIBLE_DEVICES; the
embedding model needs about 1.5 GB of it, and runs (slower) on the processor without one.

    # 1. once, and again whenever a handbook page changes: build the index file
    CUDA_VISIBLE_DEVICES=1 uv run python -m orbit.retrieval.pipeline index

    # 2. ask a question (the model server must be running, see 'Serve the model as an API')
    CUDA_VISIBLE_DEVICES=1 uv run python -m orbit.retrieval.pipeline ask "How much does a change-of-mind return cost?"
    CUDA_VISIBLE_DEVICES=1 uv run python -m orbit.retrieval.pipeline ask "..." --show-context
    CUDA_VISIBLE_DEVICES=1 uv run python -m orbit.retrieval.pipeline ask "..." --prompt plain

    # 3. measure: every answerable question of evals/handbook_questions.json, in one or
    #    more settings ("5" = the 5 best chunks; "10/500" = up to 10 chunks in 500 tokens)
    CUDA_VISIBLE_DEVICES=1 uv run python -m orbit.retrieval.pipeline eval
    CUDA_VISIBLE_DEVICES=1 uv run python -m orbit.retrieval.pipeline eval --settings 3,5,10,10/500
    #    and the prompts of 'Grounded answers and citations', on every question, answerable
    #    and unanswerable ("plain" is the prompt of 'The whole RAG pipeline')
    CUDA_VISIBLE_DEVICES=1 uv run python -m orbit.retrieval.pipeline eval --prompts plain,grounded,json

Add --server http://127.0.0.1:8061 (before the command name) for a model server at another port.

What this file does:
    1. INGESTION: it loads the handbook pages with their metadata (handbook.py).
    2. INDEXING: it cuts them into chunks with the product's default of 'Chunking'
       (sections by headings, a cap of 256 tokens), embeds each chunk's text with its
       heading path in front (embeddings.py), and writes chunks and vectors into a store:
       one file under data/rag/ (store.py). This half runs before any question.
    3. THE RETRIEVER: for a question, it embeds the question and asks the store for the k
       chunks closest in meaning (the brute-force search of vector_search.py).
    4. THE CONTEXT BUDGET: it walks down the found chunks, best first, and keeps each one
       that still fits into a budget of tokens; each kept chunk is labelled with its page
       and its heading path.
    5. THE GENERATOR: it puts the kept chunks and the question into a prompt and asks the
       model (through ModelClient and ask() of simple_rag.py), at temperature 0. Three
       prompts exist: "grounded" (the default since 'Grounded answers and citations': use
       only the chunks, cite a label after each sentence, or say "I do not know."), "json"
       (the same rules as a JSON object whose labels the server enforces) and "plain" (the
       first prompt of 'The whole RAG pipeline', which allows guessing and asks for no
       citations). grounded.py holds the grounded parts; this file checks every citation
       against the chunks that were really given.
    6. It returns the answer together with the chunks it used and the time of each stage,
       and writes one line per question into a log file, so a wrong answer can be traced
       back to what the retriever found ('Why RAG fails' reads it).

Words used below:
    RAG          retrieval-augmented generation: find the text that holds the answer first,
                 then let the model write the answer from it
    pipeline     a chain of steps in which the output of one step is the input of the next
    ingestion    reading the documents in, with their facts (title, audience, date)
    indexing     turning the documents into something searchable: chunks and their vectors
    chunk        one piece of a page, cut at its headings ('Chunking')
    embedding    a list of 1,024 numbers that stands for the meaning of a text
    retriever    the part that finds the chunks most likely to answer a question
    generator    the part that writes the answer: the prompt and the language model
    context budget  the most tokens the retrieved chunks may take in the prompt
    citation     a label in square brackets after a sentence, naming the chunk it came from
    abstention   declining to answer: "I do not know."
    token        a small piece of text (a word or part of one) that a model reads as a unit
    log          a file that the program writes one line into for every event
    median       the middle value when the values are sorted
"""

import argparse
import hashlib
import json
import statistics
import sys
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from orbit.llm.client import ModelClient
from orbit.retrieval import grounded
from orbit.retrieval.chunking import Chunk, TokenSpans, chunk_pages, count_tokens, qwen_token_spans
from orbit.retrieval.embeddings import Embedder
from orbit.retrieval.handbook import HANDBOOK_DIR, Page, load_handbook
from orbit.retrieval.simple_rag import SYSTEM, Answer, ask, is_right, load_questions
from orbit.retrieval.store import ChunkStore, FileStore, Hit

# The project folder is three folders up from this file (src/orbit/retrieval/). The index
# and the log live in data/, which git ignores: they can always be rebuilt.
DATA_DIR = Path(__file__).resolve().parents[3] / "data" / "rag"
INDEX_FILE = DATA_DIR / "handbook_index.npz"
LOG_FILE = DATA_DIR / "answers.jsonl"

# The product's settings, chosen by the measurement of 'The whole RAG pipeline' (see the
# page): the retriever brings the 10 best chunks, and the budget keeps as many of them, best
# first, as fit into 1,000 tokens.
DEFAULT_K = 10
DEFAULT_BUDGET = 1000

# The prompt of the generator. "grounded" became the default in 'Grounded answers and
# citations', after the measurement on that page; "plain" is the prompt of 'The whole RAG
# pipeline', kept to compare with; "json" is the structured variant.
PROMPTS = ("grounded", "json", "plain")
DEFAULT_PROMPT = "grounded"


# ------------------------------------------------------------------ 1. ingestion


def fingerprint(pages: list[Page]) -> str:
    """A short fingerprint of the whole handbook: the SHA-256 hash of every page's name and
    text, first 16 hex digits. Change one comma on one page and the fingerprint changes, so
    the pipeline can tell that its index was built from an older handbook."""
    digest = hashlib.sha256()
    for page in pages:
        digest.update(page.name.encode() + b"\0" + page.text.encode() + b"\0")
    return digest.hexdigest()[:16]


def ingest(folder: Path = HANDBOOK_DIR) -> list[Page]:
    """Ingestion: read every page of the handbook with its metadata (handbook.py).

    In:  the folder of Markdown pages. Out: the pages, sorted by file name, without the
    index page README.md (it names every topic and holds no rule)."""
    return load_handbook(folder)


# ------------------------------------------------------------------ 2. indexing


@dataclass
class IndexReport:
    """What build_index() did: counts, sizes and the seconds of each stage."""

    pages: int
    chunks: int
    chunk_tokens: int  # all chunks together, in tokens
    seconds: dict  # stage name -> seconds
    size_bytes: int  # the index on disk
    info: dict  # the card written with the index


def build_index(
    pages: list[Page],
    embedder,
    store: ChunkStore,
    spans: TokenSpans | None = None,
    strategy: str = "sections",
    size: int = 256,
) -> IndexReport:
    """Indexing: chunk the pages, embed the chunks, write them into the store.

    In:  the pages (from ingest()); an embedder (Embedder, or any object with
         embed_documents and a name: the tests use a fake); the store (FileStore, or later
         the database store); the tokenizer that counts tokens (None: Qwen3's); and the
         chunking, by default the winner of 'Chunking': sections with a cap of 256 tokens.
    Out: an IndexReport. Each chunk is embedded as search_text(): its heading path, then its
    text, so that a short section such as "It costs R$ 19.90" still says what it is about.
    """
    seconds = {}
    started = time.perf_counter()
    spans = spans or qwen_token_spans()  # loads the tokenizer only (about a second)
    seconds["load tokenizer"] = time.perf_counter() - started

    started = time.perf_counter()
    chunks = chunk_pages(pages, strategy=strategy, size=size, spans=spans)
    seconds["chunk"] = time.perf_counter() - started

    started = time.perf_counter()
    vectors = embedder.embed_documents([chunk.search_text() for chunk in chunks])
    seconds["embed"] = time.perf_counter() - started

    info = {
        "embedding_model": embedder.name,
        "strategy": strategy,
        "size": size,
        "handbook": fingerprint(pages),
        "built": datetime.now(UTC).isoformat(timespec="seconds"),
    }
    started = time.perf_counter()
    store.write(chunks, vectors, info)
    seconds["write"] = time.perf_counter() - started
    size_bytes = store.size_bytes() if hasattr(store, "size_bytes") else 0
    return IndexReport(
        pages=len(pages),
        chunks=len(chunks),
        chunk_tokens=sum(c.tokens for c in chunks),
        seconds=seconds,
        size_bytes=size_bytes,
        info=store.info(),
    )


def check_index(store: ChunkStore, pages: list[Page], embedder) -> list[str]:
    """Warnings when the index no longer fits the handbook or the embedding model.

    In:  the store, the pages as they are now, and the embedder the questions will use.
    Out: a list of warnings, empty when all is well. A stale index (built from an older
    handbook) answers with old rules; an index built by another embedding model gives
    vectors whose numbers mean something else, and its search results are noise."""
    info, warnings = store.info(), []
    if info.get("handbook") != fingerprint(pages):
        warnings.append("the handbook changed since the index was built: run the index command")
    if info.get("embedding_model") != embedder.name:
        warnings.append(
            f"the index was built with {info.get('embedding_model')!r}, "
            f"the questions use {embedder.name!r}: run the index command"
        )
    return warnings


# ------------------------------------------------------------------ 3. the retriever


class Retriever:
    """Finds the chunks closest in meaning to a question: embed the question, search the store."""

    def __init__(self, embedder, store: ChunkStore):
        """In: the embedder that built the index (questions and chunks must share one model)
        and the store that holds the index."""
        self.embedder = embedder
        self.store = store

    def retrieve(self, question: str, k: int) -> tuple[list[Hit], dict]:
        """The k best chunks for the question, and the seconds of each step.

        Out: (hits, seconds); hits best first; seconds = {"embed question": ..., "search": ...}.
        The question is embedded WITH the query instruction of the model card (embeddings.py
        adds it), the chunks were embedded without it.
        """
        started = time.perf_counter()
        vector = self.embedder.embed_queries([question])[0]  # one question in, one row out
        t_embed = time.perf_counter() - started
        started = time.perf_counter()
        hits = self.store.search(vector, k)
        t_search = time.perf_counter() - started
        return hits, {"embed question": t_embed, "search": t_search}


# ------------------------------------------------------------------ 4. the context budget


def format_chunk(chunk: Chunk) -> str:
    """One chunk as the model reads it: inside <chunk> tags that name its id and page, with
    its heading path on the first line. Example:

        <chunk id="returns-and-refunds.md#4" page="returns-and-refunds.md">
        Returns and refunds > Change-of-mind returns > What a return costs
        ### What a return costs
        **Since 1 March 2026, a change-of-mind return costs R$ 19.90** ...
        </chunk>

    The tags are delimiters ('Prompting techniques'): they show where a chunk starts and
    ends, and the labels say where it came from, which the answer can then name."""
    return f'<chunk id="{chunk.id}" page="{chunk.page}">\n{chunk.search_text()}\n</chunk>'


def labelled_chunk(chunk: Chunk) -> str:
    """One chunk as the grounded and json prompts show it (with its label "page § section"),
    for counting its cost in the budget. (When two parts of one section meet in a prompt, the
    second one's label gets "(part 2)": about 3 tokens that this count leaves out.)"""
    return grounded.format_labelled(chunk, grounded.base_label(chunk))


def fit_budget(
    hits: list[Hit], budget: int | None, spans: TokenSpans, fmt=format_chunk
) -> tuple[list[Hit], int]:
    """Keep the best chunks that fit into the budget, in the order of the search.

    In:  the hits, best first; the budget in tokens (None: no limit, keep them all); the
         tokenizer that counts the tokens; and the function that writes a chunk as the
         prompt shows it (format_chunk for the plain prompt, labelled_chunk for the others).
    Out: (kept hits, tokens they take). Each chunk costs the tokens of its formatted text
         (fmt: the tags, the labels and the text) plus 2 for the blank line between
         chunks. Walking down the list, a chunk that still fits is kept; one that does not
         fit is skipped, and the walk goes on, because a smaller chunk further down may still
         fit. So the budget is never exceeded, and better chunks always come first.
    """
    kept, used = [], 0
    for hit in hits:
        cost = count_tokens(fmt(hit.chunk), spans) + 2
        if budget is not None and used + cost > budget:
            continue  # too big for what is left: skip it, try the next (smaller?) one
        kept.append(hit)
        used += cost
    return kept, used


# ------------------------------------------------------------------ 5. the generator


def build_rag_messages(question: str, hits: list[Hit]) -> list[dict]:
    """The prompt: the system message of 'What RAG is, and the simplest one', then the kept
    chunks, then the question.

    In:  the question, and the chunks that passed the budget. Out: two messages.
    This "plain" prompt does not forbid guessing, nor ask for citations: 'Grounded answers
    and citations' adds that in grounded.py, and measures it against this one.
    """
    if not hits:
        user = question  # nothing found or nothing fitted: the bare question
    else:
        context = "\n\n".join(format_chunk(hit.chunk) for hit in hits)
        user = (
            f"Here are pieces of Orbit's handbook:\n\n{context}\n\n"
            f"Answer from the handbook pieces above.\nQuestion: {question}"
        )
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]


# ------------------------------------------------------------------ 6. the whole pipeline


@dataclass
class RagAnswer:
    """What the pipeline gives back for one question.

    text            the model's answer
    used            the chunks that went into the prompt, best first
    retrieved       every chunk the retriever brought, including those the budget skipped
    context_tokens  the tokens the used chunks took (counted by our tokenizer)
    prompt_tokens   the tokens of the whole prompt (counted by the model server)
    seconds         the time of each stage: embed question, search, budget, generate, total
    prompt          which prompt wrote it: "grounded", "json" or "plain"
    labelled        the labels the prompt gave the chunks: label -> hit (empty for "plain")
    check           what the citation checker found (None for "plain", which cites nothing)
    """

    text: str
    used: list[Hit]
    retrieved: list[Hit]
    context_tokens: int
    prompt_tokens: int
    seconds: dict = field(default_factory=dict)
    prompt: str = "plain"
    labelled: dict = field(default_factory=dict)
    check: grounded.CitationCheck | None = None

    @property
    def abstained(self) -> bool:
        """Did the answer decline ("I do not know", "the handbook does not say ...")?"""
        return grounded.is_abstention(self.text)

    def sources(self) -> list[str]:
        """The places the answer came from, one line per used chunk:
        "returns-and-refunds.md · Change-of-mind returns > What a return costs"."""
        return [
            f"{h.chunk.page} · {' > '.join(h.chunk.headings[1:]) or h.chunk.title}"
            for h in self.used
        ]


class RagPipeline:
    """The retriever, the context budget and the generator, joined: answer(question)."""

    def __init__(
        self,
        retriever: Retriever,
        client,
        spans: TokenSpans,
        k: int = DEFAULT_K,
        budget: int | None = DEFAULT_BUDGET,
        max_tokens: int = 200,
        log_file: Path | None = None,
        prompt: str = DEFAULT_PROMPT,
    ):
        """In: the retriever; the model client (ModelClient, or a fake with post()); the
        tokenizer for the budget; k, how many chunks the retriever brings; the budget in
        tokens (None: no limit); the longest answer, in tokens; the log file (None: no
        log); and the prompt, one of PROMPTS."""
        if prompt not in PROMPTS:
            raise ValueError(f"Unknown prompt {prompt!r}; the prompts are {PROMPTS}")
        self.retriever = retriever
        self.client = client
        self.spans = spans
        self.k = k
        self.budget = budget
        self.max_tokens = max_tokens
        self.log_file = log_file
        self.prompt = prompt

    def answer(self, question: str) -> RagAnswer:
        """Answer one question from the handbook, and say which chunks the answer read."""
        started = time.perf_counter()
        retrieved, seconds = self.retriever.retrieve(question, self.k)

        t = time.perf_counter()
        fmt = format_chunk if self.prompt == "plain" else labelled_chunk
        used, context_tokens = fit_budget(retrieved, self.budget, self.spans, fmt)
        seconds["budget"] = time.perf_counter() - t

        # The generator: one of the three prompts. The grounded ones label each chunk, and
        # their answer is checked: every [label] it cites must be a label that was given.
        labelled, check = {}, None
        if self.prompt == "plain":
            reply: Answer = ask(self.client, build_rag_messages(question, used), self.max_tokens)
        elif self.prompt == "grounded":
            messages = grounded.build_grounded_messages(question, used)
            reply = ask(self.client, messages, self.max_tokens)
        else:  # "json": the server enforces the schema; it needs room for the JSON around
            reply = grounded.ask_json(self.client, question, used, self.max_tokens + 100)
        if self.prompt != "plain":
            labelled = grounded.label_chunks(used)
            check = grounded.check_citations(reply.text, labelled)
            if self.prompt == "json":
                check.uncited = []  # its citations belong to the whole answer, not a sentence
        seconds["generate"] = reply.seconds
        seconds["total"] = time.perf_counter() - started

        result = RagAnswer(
            reply.text,
            used,
            retrieved,
            context_tokens,
            reply.prompt_tokens,
            seconds,
            self.prompt,
            labelled,
            check,
        )
        if self.log_file is not None:
            self.log(question, result)
        return result

    def warm_up(self) -> float:
        """Load what loads on first use (the embedding model, the index file) and send the
        model server one request of one token, and return the seconds it took. The first
        call of each is much slower than the rest, so it is kept out of the measured times.
        Nothing is written to the log."""
        started = time.perf_counter()
        self.retriever.retrieve("warm-up", 1)
        ask(self.client, build_rag_messages("Hi", []), max_tokens=1)
        return time.perf_counter() - started

    def log(self, question: str, result: RagAnswer) -> None:
        """Add one line of JSON to the log: the question, the settings, every retrieved chunk
        (id, rank, cosine, used or skipped by the budget), the tokens, the times and the
        answer. One line per question ("JSON Lines"), so the file can grow forever and be
        read line by line."""
        used_ids = {h.chunk.id for h in result.used}
        record = {
            "time": datetime.now(UTC).isoformat(timespec="seconds"),
            "question": question,
            "k": self.k,
            "budget": self.budget,
            "prompt": result.prompt,
            "retrieved": [
                {
                    "id": h.chunk.id,
                    "rank": h.rank,
                    "score": round(h.score, 4),
                    "used": h.chunk.id in used_ids,
                }
                for h in result.retrieved
            ],
            "context_tokens": result.context_tokens,
            "prompt_tokens": result.prompt_tokens,
            "seconds": {name: round(s, 4) for name, s in result.seconds.items()},
            "answer": result.text,
            # what the citation checker found: which labels point to given chunks (with the
            # chunk's id), which were invented, which sentences cite nothing
            "cited": {label: result.labelled[label].chunk.id for label in result.check.cited}
            if result.check
            else {},
            "invented": result.check.invented if result.check else [],
            "uncited": result.check.uncited if result.check else [],
            "abstained": result.abstained,
        }
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.log_file, "a", encoding="utf-8") as f:  # "a": add at the end
            f.write(json.dumps(record, ensure_ascii=False) + "\n")


# ------------------------------------------------------------------ measuring


def parse_setting(text: str) -> tuple[int, int | None]:
    """ "5" -> (5, None): the 5 best chunks, no budget. "10/500" -> (10, 500): up to 10
    chunks, at most 500 tokens of them."""
    k, _, budget = text.partition("/")
    return int(k), (int(budget) if budget else None)


def answer_in_context(hits: list[Hit], question: dict) -> bool:
    """Did the prompt hold the answer? True when a used chunk is from the right page and
    passes the question's automatic check (every required number or phrase is in it):
    'answer@5' of 'Chunking', for the chunks that passed the budget."""
    return any(
        h.chunk.page == question["page"] and is_right(h.chunk.text, question["must_contain"])
        for h in hits
    )


def evaluate(pipeline: RagPipeline, questions: list[dict], verbose: bool = True) -> dict:
    """Ask every question and sum up.

    In:  the pipeline (with its k, budget and prompt), the questions (answerable ones, and
         unanswerable ones if given), and whether to print a line per question.
    Out: a dict. For the answerable questions: "n", "right", "in_prompt" (the answer was in
         a kept chunk), "wrong_abstain" (said "I do not know" though the answer was in the
         handbook), "cited" (cited at least one given chunk), "right_page" (cited a chunk of
         the right page), "answer_chunk" (cited the chunk that holds the answer). For the
         unanswerable ones: "n_unanswerable", "abstained" (correct abstentions). For all:
         "invented" (answers with at least one invented citation), and the medians of the
         chunks used, the context tokens, the prompt tokens and every stage's seconds
         (over the answerable questions, as in 'The whole RAG pipeline').
    The right answers are checked on the text without its [labels] (grounded.grade), so a
    label never passes the check for the answer.
    """
    rows = []  # (question, Grade, in prompt?, RagAnswer)
    for q in questions:
        result = pipeline.answer(q["question"])
        score = grounded.grade(result.text, result.labelled, q, result.prompt != "plain")
        found = q["kind"] == "answerable" and answer_in_context(result.used, q)
        rows.append((q, score, found, result))
        if verbose:
            if score.answerable:
                mark = "RIGHT" if score.right else ("ABSTN" if score.abstained else "wrong")
                where = f"in prompt: {'yes' if found else 'NO '}"
            else:
                mark, where = ("ABSTN" if score.abstained else "GUESS"), "no answer   "
            cite = (
                "cites the answer"
                if score.answer_chunk
                else (
                    "cites the page  "
                    if score.right_page
                    else ("cites           " if score.cited else "no citation     ")
                )
            )
            bad = f" INVENTED {score.invented}" if score.invented else ""
            short = result.text.replace("\n", " ")[:110]
            print(f"{q['id']:2} {mark} {where} {cite} {result.prompt_tokens:5} tok{bad}  {short}")
    answerable = [(s, f, r) for q, s, f, r in rows if s.answerable]
    unanswerable = [s for q, s, f, r in rows if not s.answerable]
    results = [r for _, _, r in answerable] or [r for *_, r in rows]
    stages = results[0].seconds.keys() if results else []
    return {
        "n": len(answerable),
        "right": sum(s.right for s, _, _ in answerable),
        "in_prompt": sum(f for _, f, _ in answerable),
        "wrong_abstain": sum(s.abstained for s, _, _ in answerable),
        "cited": sum(s.cited for s, _, _ in answerable),
        "right_page": sum(s.right_page for s, _, _ in answerable),
        "answer_chunk": sum(s.answer_chunk for s, _, _ in answerable),
        "n_unanswerable": len(unanswerable),
        "abstained": sum(s.abstained for s in unanswerable),
        "invented": sum(bool(s.invented) for _, s, _, _ in rows),
        "chunks": statistics.median(len(r.used) for r in results),
        "context_tokens": statistics.median(r.context_tokens for r in results),
        "prompt_tokens": statistics.median(r.prompt_tokens for r in results),
        "seconds": {s: statistics.median(r.seconds[s] for r in results) for s in stages},
    }


# ------------------------------------------------------------------ the commands


def make_embedder(no_cache: bool = False) -> Embedder:
    """The product's embedder; with no_cache, every text is embedded again (for timing)."""
    return Embedder(cache_file=None) if no_cache else Embedder()


def cmd_index(no_cache: bool) -> None:
    """Build the index and print what it took."""
    started = time.perf_counter()
    pages = ingest()
    t_ingest = time.perf_counter() - started
    embedder = make_embedder(no_cache)
    started = time.perf_counter()
    dim = embedder.dim  # loads the embedding model now, so that its loading is timed apart
    t_model = time.perf_counter() - started
    report = build_index(pages, embedder, FileStore(INDEX_FILE))
    seconds = {"ingest": t_ingest, "load embedding model": t_model, **report.seconds}
    print(
        f"{report.pages} pages -> {report.chunks} chunks, {report.chunk_tokens:,} tokens, {dim} numbers per vector"
    )
    for stage, s in seconds.items():
        print(f"  {stage:22}{s:8.2f} s")
    print(f"  {'total':22}{sum(seconds.values()):8.2f} s")
    print(f"Index: {INDEX_FILE} and its card, {report.size_bytes / 1000:.0f} kB on disk")
    print(json.dumps(report.info, indent=2))


def make_pipeline(args, embedder=None) -> RagPipeline:
    """The pipeline of the product, from the command line's settings."""
    pages, embedder = ingest(), embedder or make_embedder()
    store = FileStore(INDEX_FILE)
    for warning in check_index(store, pages, embedder) if store.exists() else ["no index yet"]:
        print(f"WARNING: {warning}", file=sys.stderr)
    client = ModelClient(server=args.server) if args.server else ModelClient()
    k, budget = parse_setting(args.setting)
    return RagPipeline(
        Retriever(embedder, store),
        client,
        qwen_token_spans(),
        k,
        budget,
        log_file=LOG_FILE,
        prompt=getattr(args, "prompt", DEFAULT_PROMPT),
    )


def cmd_ask(args) -> None:
    """Answer one question; print the answer, its sources, and the time of each stage."""
    pipeline = make_pipeline(args)
    print(f"(start-up, not counted below: {pipeline.warm_up():.1f} s)")
    result = pipeline.answer(args.question)
    print(result.text, "\n")
    if result.check is not None:  # the grounded prompts: what the citation checker found
        if result.abstained:
            print("Abstained: the chunks did not hold the answer.")
        for label in result.check.cited:
            print(f"  cites [{label}] = {result.labelled[label].chunk.id}  (given)")
        for label in result.check.invented:
            print(f"  WARNING: cites [{label}], which was NOT among the chunks given")
        for sentence in result.check.uncited:
            print(f"  WARNING: no citation for: {sentence}")
        print()
    print("Read from:")
    for hit, source in zip(result.used, result.sources()):
        print(f"  {hit.rank:2}. {source}  (cosine {hit.score:.3f})")
    skipped = [h.chunk.id for h in result.retrieved if h not in result.used]
    if skipped:
        print(f"Found but over the budget: {', '.join(skipped)}")
    print(f"\n{result.context_tokens} context tokens, {result.prompt_tokens} prompt tokens")
    print("  ".join(f"{s}: {t * 1000:.1f} ms" for s, t in result.seconds.items()))
    if args.show_context:
        if args.prompt == "plain":
            messages = build_rag_messages(args.question, result.used)
        elif args.prompt == "grounded":
            messages = grounded.build_grounded_messages(args.question, result.used)
        else:
            messages = grounded.build_json_messages(args.question, result.used)[0]
        print("\n" + messages[0]["content"] + "\n\n" + messages[1]["content"])


def cmd_eval(args) -> None:
    """Every question in every setting and every prompt; two tables at the end.

    With --questions answerable (the measurement of 'The whole RAG pipeline'), only the
    answerable questions; by default, the unanswerable ones too."""
    questions = load_questions(kind="answerable" if args.questions == "answerable" else None)
    embedder = make_embedder()
    table = []
    for setting in args.settings.split(","):
        for prompt in args.prompts.split(","):
            args.setting, args.prompt = setting, prompt
            pipeline = make_pipeline(args, embedder)
            pipeline.warm_up()  # the first call of everything is slower: not counted
            print(f"=== setting {setting}, prompt {prompt}")
            table.append((f"{setting} {prompt}", evaluate(pipeline, questions)))
    print(
        f"\n{'setting':>16}{'right':>7}{'in prompt':>10}{'chunks':>7}{'context':>8}{'prompt':>7}"
        f"{'embed ms':>9}{'search ms':>10}{'budget ms':>10}{'generate s':>11}{'total s':>8}"
    )
    for setting, s in table:
        t = s["seconds"]
        print(
            f"{setting:>16}{s['right']:>4}/{s['n']}{s['in_prompt']:>7}/{s['n']}{s['chunks']:>7.0f}"
            f"{s['context_tokens']:>8.0f}{s['prompt_tokens']:>7.0f}"
            f"{t['embed question'] * 1e3:>9.1f}{t['search'] * 1e3:>10.2f}{t['budget'] * 1e3:>10.2f}"
            f"{t['generate']:>11.2f}{t['total']:>8.2f}"
        )
    # The second table: honesty and citations ('Grounded answers and citations').
    print(
        f"\n{'setting':>16}{'right':>7}{'wrong abstain':>14}{'cited':>7}{'right page':>11}"
        f"{'answer chunk':>13}{'abstained':>10}{'invented':>9}"
    )
    for setting, s in table:
        n, m = s["n"], s["n_unanswerable"]
        print(
            f"{setting:>16}{s['right']:>4}/{n}{s['wrong_abstain']:>11}/{n}{s['cited']:>4}/{n}"
            f"{s['right_page']:>8}/{n}{s['answer_chunk']:>10}/{n}{s['abstained']:>7}/{m}"
            f"{s['invented']:>6}/{n + m}"
        )


def main() -> None:
    """Read the command line and run the chosen command."""
    parser = argparse.ArgumentParser(description="Orbit's RAG pipeline over the handbook.")
    parser.add_argument("--server", default=None, help="the model server (default: port 8000)")
    commands = parser.add_subparsers(dest="command", required=True)
    index = commands.add_parser("index", help="build the index file from the handbook")
    index.add_argument("--no-cache", action="store_true", help="embed every chunk again")
    one = commands.add_parser("ask", help="answer one question")
    one.add_argument("question")
    one.add_argument(
        "--setting",
        default=f"{DEFAULT_K}/{DEFAULT_BUDGET}",
        help="chunks/budget, e.g. 5 or 10/1000",
    )
    one.add_argument("--show-context", action="store_true", help="print the prompt too")
    one.add_argument("--prompt", default=DEFAULT_PROMPT, choices=PROMPTS, help="the prompt")
    run = commands.add_parser("eval", help="every answerable question, in some settings")
    run.add_argument(
        "--settings",
        default=f"{DEFAULT_K}/{DEFAULT_BUDGET}",
        help="comma-separated, e.g. 3,5,10,10/500",
    )
    run.add_argument("--prompts", default=DEFAULT_PROMPT, help="e.g. plain,grounded,json")
    run.add_argument(
        "--questions",
        default="all",
        choices=("all", "answerable"),
        help="all: the unanswerable questions too",
    )
    args = parser.parse_args()

    if args.command == "index":
        return cmd_index(args.no_cache)
    if args.command == "ask":
        return cmd_ask(args)
    return cmd_eval(args)


if __name__ == "__main__":
    main()
