"""Your task for 'Drill: build a RAG from an empty file': the heart of a RAG, against the clock.

A take-home task often says: "build a small question-answering system over these documents".
This file is that system for Orbit's handbook, written from an empty file: it imports nothing
from src/orbit/ to answer (only the question set and its grader, to measure). Everything that
is plumbing is given. Four gaps marked "# YOUR CODE" hold the heart of it: about 30 lines,
nine of them the text of the prompt.

Fill them in, then run, from the project folder (~/orbit):

    uv run pytest gym/036-drill-build-a-rag-from-an-empty-file

The tests use a tiny fake embedder and a fake model, so they need no graphics card. When they
pass, run the real thing: start the model server in another terminal (see the iteration page),
then

    CUDA_VISIBLE_DEVICES=0 uv run python gym/036-drill-build-a-rag-from-an-empty-file/task.py \
        ask "How much does it cost to send back an item I no longer want?"
    CUDA_VISIBLE_DEVICES=0 uv run python gym/036-drill-build-a-rag-from-an-empty-file/task.py eval

Add --server http://127.0.0.1:PORT before the command name for a server at another port, and
--fake to use the fake embedder instead of Qwen3-Embedding-0.6B. The solution is at the end of
the iteration page, under "Answers: practice".

What this file does:
    1. load_pages() reads every page of docs/handbook/ except the index page (given).
    2. split_by_headings() cuts one page at its Markdown headings.                    (gap 1)
       chunk_page() caps each section at CAP tokens and names each chunk (given).
    3. The embedders turn texts into vectors: FakeEmbedder counts words (for the tests),
       RealEmbedder runs Qwen3-Embedding-0.6B (given).
    4. normalize() gives every vector length 1; top_k() finds the k chunks with the
       highest cosine similarity to the question.                                     (gap 2)
    5. fit_budget() keeps the best chunks that fit into a budget of tokens.           (gap 3)
    6. SYSTEM and build_messages() are the grounded prompt with labelled chunks.      (gap 4)
    7. ask_model() calls the model server; answer() chains steps 4 to 7 and times them;
       main() has the commands "ask" and "eval" (given).

Words used below:
    RAG          retrieval-augmented generation: find the pieces of text that hold the answer
                 first, put them into the prompt, then let the model write the answer
    chunk        one piece of a page, here one section under one heading
    token        a small piece of text, a word or part of one; count_tokens() counts words and
                 punctuation marks, a rough stand-in for the model's own tokenizer
    cap          the most tokens one chunk may have; a longer section is cut into parts
    embedding    a list of numbers that stands for the meaning of a text (a vector)
    normalize    divide a vector by its length, so that its length is 1
    cosine similarity   how alike two directions are, from -1 to 1; for two vectors of
                 length 1 it is their dot product (multiply number by number, add up)
    top-k        the k best results
    context budget      the most tokens the chunks may take in the prompt
    label        the readable name of a chunk, "returns-and-refunds § What a return costs"
                 (§ is the section sign, read "section"); the model cites it in [brackets]
    abstention   declining to answer: exactly "I do not know."
    NumPy        Python's library for fast math on tables of numbers: m @ v multiplies the
                 table m by the vector v (one dot product per row); np.argsort(x) gives the
                 positions that would sort x from small to big
"""

import argparse
import re
import statistics
import sys
import time
import zlib
from dataclasses import dataclass
from pathlib import Path

import httpx
import numpy as np

ROOT = Path(__file__).resolve().parents[2]  # the project folder: two folders up from gym/036-...
HANDBOOK = ROOT / "docs" / "handbook"
EMBEDDING_MODEL = Path.home() / "models" / "Qwen3-Embedding-0.6B"

CAP = 256  # the most tokens in one chunk (the product's choice in 'Chunking')
K = 10  # how many chunks the search brings
BUDGET = 1000  # the most tokens the chunks may take in the prompt (setting "10/1000")
I_DO_NOT_KNOW = "I do not know."

# A Markdown heading: one to six "#", a space, the heading's text. In a regular expression
# (a small language for text patterns), ^ is the start of the line, #{1,6} one to six "#",
# \s+ one or more spaces, (.+?) the text we keep, \s*$ any spaces up to the end of the line.
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$")

# A rough token: a run of letters or digits, or one punctuation mark. "R$ 19.90" is 5 of them:
# "R", "$", "19", ".", "90".
ROUGH_TOKEN = re.compile(r"[^\W_]+|[^\w\s]|_")


def count_tokens(text: str) -> int:
    """How many rough tokens a text has. In: a text. Out: a whole number. "Day 30." -> 3."""
    return len(ROUGH_TOKEN.findall(text))


# ------------------------------------------------------------------ 1. load the pages (given)


def load_pages(folder: Path = HANDBOOK) -> dict[str, str]:
    """Every handbook page, by file name. In: the folder. Out: {"returns-and-refunds.md": text}.

    README.md, the index page, is left out: it names every topic in a few words, so a search
    would find it for almost any question, and it holds none of the rules.
    """
    return {
        path.name: path.read_text(encoding="utf-8")
        for path in sorted(folder.glob("*.md"))  # sorted: the same order on every run
        if path.name != "README.md"
    }


# ------------------------------------------------------------------ 2. chunks


@dataclass
class Chunk:
    """One piece of a page.

    page     the file name, "returns-and-refunds.md"
    title    the page's title, "Returns and refunds"
    heading  the heading above the piece, "What a return costs"
    text     the piece itself, its heading line included
    part     1, or 2, 3 ... when a long section was cut into several pieces
    """

    page: str
    title: str
    heading: str
    text: str
    part: int = 1

    @property
    def label(self) -> str:
        """The name the model cites: "returns-and-refunds § What a return costs" (part 1),
        "shipping-regions § Times and fees by region (part 2)" for the second part."""
        name = f"{self.page.removesuffix('.md')} § {self.heading}"
        return name if self.part == 1 else f"{name} (part {self.part})"

    def search_text(self) -> str:
        """What is embedded: the page title and the heading in front of the text, so that a
        short section ("Delivery fees") still says which page it belongs to."""
        return f"{self.title} > {self.heading}\n{self.text}"


def heading_of(line: str) -> str | None:
    """The text of a heading line, or None. "### What a return costs" -> "What a return costs"."""
    match = HEADING.match(line)
    return match.group(2) if match else None


def split_by_headings(text: str) -> list[tuple[str, str]]:
    """Cut a page at its headings.

    In:  the text of one page.
    Out: a list of (heading, section text) pairs, in page order. A section starts at its
         heading line (the line is kept in the section) and ends before the next heading
         line of any level. Text before the first heading gets the heading "". Every line of
         the page lands in exactly one section, and each section is stripped of blank lines
         at its start and end.
    Example: "# A\\nx\\n## B\\ny" -> [("A", "# A\\nx"), ("B", "## B\\ny")]
    """
    sections: list[tuple[str, str]] = []
    # YOUR CODE (gap 1, about 9 lines): start with heading, lines = "", [] (the heading of
    # the section being collected, and its lines). Walk through text.splitlines(). For each
    # line, ask heading_of(line). If it is a heading: when `lines` is not empty, close the
    # section being collected (append (heading, "\n".join(lines).strip()) to sections), then
    # start a new one (heading = the new heading, lines = []). Every line, heading or not,
    # goes into `lines`. After the loop, close the last section the same way.
    return sections


def cap_section(section: str, cap: int = CAP) -> list[str]:
    """Cut a section that is longer than the cap into parts of at most `cap` tokens (given).

    In:  one section and the cap.  Out: a list of parts, in order.
    It packs whole paragraphs (blocks between blank lines) into a part while they fit; a
    paragraph that alone is over the cap (a long table) is cut at line ends, and a line that
    alone is over the cap is cut every `cap` tokens' worth of words.
    """
    if count_tokens(section) <= cap:
        return [section]
    pieces: list[str] = []
    for block in re.split(r"\n\s*\n", section):  # paragraphs
        if count_tokens(block) <= cap:
            pieces.append(block)
            continue
        for line in block.splitlines():  # a long paragraph: line by line
            words = line.split(" ")
            while count_tokens(" ".join(words)) > cap:  # a very long line: by words
                cut = len(words)
                while count_tokens(" ".join(words[:cut])) > cap:
                    cut = max(1, cut * 3 // 4)
                pieces.append(" ".join(words[:cut]))
                words = words[cut:]
            pieces.append(" ".join(words))
    parts, current = [], ""
    for piece in pieces:  # pack the pieces back together while they fit under the cap
        joined = f"{current}\n\n{piece}" if current else piece
        if count_tokens(joined) <= cap:
            current = joined
        else:
            parts.append(current)
            current = piece
    parts.append(current)
    return [p for p in parts if p.strip()]


def chunk_page(name: str, text: str, cap: int = CAP) -> list[Chunk]:
    """One page -> its chunks (given). Sections that hold only their heading line (such as
    "## Change-of-mind returns" right above "### The time limit") are skipped: their words
    reach the search anyway, through the page title and the heading of each chunk."""
    sections = split_by_headings(text)
    title = next((h for h, _ in sections if h), name)  # the first heading is the page title
    chunks = []
    for heading, section in sections:
        if heading_of(section.splitlines()[0]) is not None and len(section.splitlines()) == 1:
            continue  # a heading with nothing under it
        for part, piece in enumerate(cap_section(section, cap), start=1):
            chunks.append(Chunk(name, title, heading or title, piece, part))
    return chunks


def chunk_pages(pages: dict[str, str], cap: int = CAP) -> list[Chunk]:
    """Every page -> one list of chunks, page after page (given)."""
    return [chunk for name, text in pages.items() for chunk in chunk_page(name, text, cap)]


# ------------------------------------------------------------------ 3. embedders (given)


class FakeEmbedder:
    """A tiny stand-in for an embedding model, for the tests: no graphics card, no download.

    Each word is sent to one of `dim` slots by a hash (a fixed number computed from the word;
    zlib.crc32 gives the same number on every run, unlike Python's own hash()), and the vector
    counts the words in each slot. Texts that share words get similar vectors: it finds
    pages by their words, not by their meaning. The vectors are NOT of length 1, on purpose:
    normalize() must do that.
    """

    name = "fake-word-counts"

    def __init__(self, dim: int = 512):
        self.dim = dim

    def _embed(self, texts: list[str]) -> np.ndarray:
        vectors = np.zeros((len(texts), self.dim), dtype=np.float32)
        for row, text in enumerate(texts):
            for word in re.findall(r"[a-z0-9]+", text.lower()):
                vectors[row, zlib.crc32(word.encode()) % self.dim] += 1.0
        return vectors

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        return self._embed(texts)

    def embed_queries(self, texts: list[str]) -> np.ndarray:
        return self._embed(texts)


class RealEmbedder:
    """Qwen3-Embedding-0.6B through sentence-transformers (the library that runs embedding
    models). Questions get the instruction of the model card in front ("Instruct: Given a web
    search query, retrieve relevant passages that answer the query\\nQuery: ..."); documents
    get nothing. Both sides must come from the same model."""

    name = "Qwen3-Embedding-0.6B"

    def __init__(self, folder: Path = EMBEDDING_MODEL):
        import torch  # imported here, so that the tests never load PyTorch
        from sentence_transformers import SentenceTransformer

        device = "cuda" if torch.cuda.is_available() else "cpu"
        dtype = torch.float16 if device == "cuda" else torch.float32  # the V100 has no bf16
        self.model = SentenceTransformer(
            str(folder), device=device, model_kwargs={"torch_dtype": dtype}
        )

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        # batch_size=8: eight texts go through the model together (faster than one by one)
        return np.asarray(self.model.encode_document(texts, batch_size=8), dtype=np.float32)

    def embed_queries(self, texts: list[str]) -> np.ndarray:
        # encode_query puts the model card's "query" instruction in front of each question
        return np.asarray(self.model.encode_query(texts), dtype=np.float32)


# ------------------------------------------------------------------ 4. search


def normalize(m: np.ndarray) -> np.ndarray:
    """Divide every row (or a single vector) by its length, so that its length is 1.

    In:  a vector of shape (d,) or a table of shape (n, d).  Out: the same shape, float32.
    A row of zeros has no direction: it stays zeros (dividing by 0 is not allowed).
    Example: [3, 4] -> [0.6, 0.8], because its length is sqrt(9 + 16) = 5.
    """
    m = np.asarray(m, dtype=np.float32)
    # YOUR CODE (gap 2a, 2 lines): the length of each row is np.linalg.norm(m, axis=-1,
    # keepdims=True) (axis=-1: along the last axis, so it works for one vector and for a
    # table; keepdims=True keeps a column that divides each row). Divide m by it, but divide
    # by 1.0 where the length is 0: np.where(lengths == 0, 1.0, lengths).
    return m


def top_k(vectors: np.ndarray, query: np.ndarray, k: int) -> list[tuple[int, float]]:
    """The k rows of `vectors` most similar in direction to `query`, best first.

    In:  vectors, shape (n, d), already normalized; query, shape (d,), maybe not normalized;
         k, how many to return (all n if k > n).
    Out: a list of (row number, cosine similarity) pairs, the highest cosine first; equal
         cosines keep the order of the rows.
    """
    # YOUR CODE (gap 2b, 3 lines): scores = vectors @ the normalized query (one cosine per
    # row). The best rows: np.argsort(-scores, kind="stable")[:k] (minus: the biggest first;
    # "stable": equal scores keep their order). Return [(int(i), float(scores[i])) ...].
    return []


@dataclass
class Index:
    """The searchable handbook: the chunks and their normalized vectors, row i for chunk i."""

    chunks: list[Chunk]
    vectors: np.ndarray


def build_index(pages: dict[str, str], embedder, cap: int = CAP) -> tuple[Index, dict]:
    """Chunk every page and embed every chunk (given). Out: the index and the seconds taken."""
    started = time.perf_counter()  # a precise clock for measuring durations
    chunks = chunk_pages(pages, cap)
    chunked = time.perf_counter()
    vectors = normalize(embedder.embed_documents([c.search_text() for c in chunks]))
    done = time.perf_counter()
    return Index(chunks, vectors), {"chunk": chunked - started, "embed": done - chunked}


def retrieve(question: str, index: Index, embedder, k: int = K) -> list[tuple[Chunk, float]]:
    """The k chunks closest in meaning to the question, best first, with their cosines."""
    query = embedder.embed_queries([question])[0]
    return [(index.chunks[i], score) for i, score in top_k(index.vectors, query, k)]


# ------------------------------------------------------------------ 5. the context budget


def format_chunk(chunk: Chunk) -> str:
    """One chunk as the prompt shows it: inside tags, with its label (given).

    <chunk label="returns-and-refunds § What a return costs">
    ### What a return costs
    ...
    </chunk>
    """
    return f'<chunk label="{chunk.label}">\n{chunk.text}\n</chunk>'


def chunk_cost(chunk: Chunk) -> int:
    """What one chunk costs in the prompt: its labelled text, plus 2 for the blank line that
    separates it from the next (given)."""
    return count_tokens(format_chunk(chunk)) + 2


def fit_budget(ranked: list[Chunk], budget: int = BUDGET, cost=chunk_cost) -> list[Chunk]:
    """Keep the best chunks that fit into the budget.

    In:  the chunks, best first; the budget in tokens; cost(chunk) -> tokens.
    Out: the kept chunks, in the same order. Walk down the list: keep a chunk if the tokens
         used so far plus its cost are at most the budget, and add its cost; if it does not
         fit, skip it and go on, because a smaller chunk further down may still fit.
    Example: costs 208, 320, 150 and a budget of 500 keep the first and the third (358).
    """
    kept = []
    # YOUR CODE (gap 3, about 6 lines): start with used = 0 (the tokens kept so far). For each
    # chunk in ranked, compute its cost once; if used + cost <= budget, keep it and add its
    # cost to used. Otherwise go on to the next chunk.
    return kept


# ------------------------------------------------------------------ 6. the grounded prompt

# The system message: three rules. 1: only the pieces, no guessing. 2: a citation after each
# sentence, the label in square brackets, shown with an example in the exact form. 3: the
# exact phrase I_DO_NOT_KNOW when the pieces do not answer.
# YOUR CODE (gap 4a, a few lines of text): one sentence that says who the assistant is, then
# the three rules, then "Answer in one to three sentences." Use I_DO_NOT_KNOW in rule 3, and
# give an example label in rule 2: [returns-and-refunds § What a return costs].
SYSTEM = ""


def build_messages(question: str, kept: list[Chunk]) -> list[dict]:
    """The two messages of the grounded prompt.

    In:  the question and the kept chunks, best first.
    Out: [{"role": "system", "content": SYSTEM}, {"role": "user", "content": ...}], where the
         user message is "Handbook pieces:", a blank line, the chunks as format_chunk() shows
         them separated by blank lines (or "(none were found)" when there are none), a blank
         line, and "Question: " with the question, last.
    """
    # YOUR CODE (gap 4b, 3 lines): join format_chunk(c) of every kept chunk with "\n\n" (or
    # use "(none were found)" when the list is empty), build the user message as described
    # above, and return the two messages.
    return []


# ------------------------------------------------------------------ 7. the model and the chain


def ask_model(messages: list[dict], server: str, max_tokens: int = 200) -> dict:
    """Send the messages to an OpenAI-compatible model server (given).

    In:  the messages, the server's address, the longest answer allowed in tokens.
    Out: {"text": the answer, "prompt_tokens": the tokens the model read (the server's own
         count, from "usage")}. temperature 0 means greedy decoding: always the most likely
         next token, so the same question gives the same answer. timeout=120: give up after
         two minutes.
    """
    body = {"messages": messages, "max_tokens": max_tokens, "temperature": 0}
    reply = httpx.post(f"{server}/v1/chat/completions", json=body, timeout=120).json()
    return {
        "text": reply["choices"][0]["message"]["content"].strip(),
        "prompt_tokens": reply["usage"]["prompt_tokens"],
    }


def answer(question: str, index: Index, embedder, model, k: int = K, budget: int = BUDGET):
    """The whole online half: retrieve, fit the budget, build the prompt, ask (given).

    In:  the question, the index, the embedder, and model(messages) -> {"text", "prompt_tokens"}.
    Out: a dict with the answer, the labels of the kept chunks, the hits with their cosines,
         the tokens, and the seconds of each stage.
    """
    t0 = time.perf_counter()
    hits = retrieve(question, index, embedder, k)
    t1 = time.perf_counter()
    kept = fit_budget([chunk for chunk, _ in hits], budget)
    messages = build_messages(question, kept)
    t2 = time.perf_counter()
    reply = model(messages)
    t3 = time.perf_counter()
    return {
        "text": reply["text"],
        "sources": [c.label for c in kept],
        "hits": hits,
        "prompt_tokens": reply["prompt_tokens"],
        "seconds": {"retrieve": t1 - t0, "budget+prompt": t2 - t1, "generate": t3 - t2},
    }


def make(args) -> tuple[Index, object, dict]:
    """Load the pages, start the embedder and build the index, timing each step."""
    started = time.perf_counter()
    embedder = FakeEmbedder() if args.fake else RealEmbedder()
    loaded = time.perf_counter() - started
    index, seconds = build_index(load_pages(), embedder)
    seconds = {"load embedder": loaded, **seconds}
    seconds["total"] = sum(seconds.values())
    print(f"{len(index.chunks)} chunks; " + "  ".join(f"{s} {v:.2f} s" for s, v in seconds.items()))
    return index, embedder, seconds


def cmd_ask(args) -> None:
    """Answer one question and show what the model read."""
    index, embedder, _ = make(args)
    result = answer(args.question, index, embedder, lambda m: ask_model(m, args.server))
    print(f"\n{result['text']}\n\nRead from:")
    for chunk, score in result["hits"]:
        mark = "  " if chunk.label in result["sources"] else "x "  # x: over the budget
        print(f"  {mark}{score:.3f}  {chunk.label}")
    print(
        f"\n{result['prompt_tokens']} prompt tokens; "
        + "  ".join(f"{s} {v * 1000:.1f} ms" for s, v in result["seconds"].items())
    )


def cmd_eval(args) -> None:
    """Ask every question of evals/handbook_questions.json and grade it with the product's
    grader (so the score can be compared with the product's): right answers, abstentions,
    citations of labels that were never given."""
    sys.path.insert(0, str(ROOT / "src"))  # the grader lives in src/orbit/retrieval/
    from orbit.retrieval.grounded import check_citations, is_abstention, strip_citations
    from orbit.retrieval.simple_rag import is_right, load_questions

    index, embedder, _ = make(args)

    def model(messages: list[dict]) -> dict:
        return ask_model(messages, args.server)

    answer("warm-up question", index, embedder, model)  # the first call is slow: not counted
    right = abstained = invented = 0
    tokens, times, stages = [], [], {}
    questions = load_questions(kind=None)
    for q in questions:
        result = answer(q["question"], index, embedder, model)
        text = result["text"]
        if check_citations(text, result["sources"]).invented:
            invented += 1
        if q["kind"] == "answerable":
            ok = is_right(strip_citations(text), q["must_contain"])
            right += ok
            tokens.append(result["prompt_tokens"])
            times.append(sum(result["seconds"].values()))
            for stage, seconds in result["seconds"].items():
                stages.setdefault(stage, []).append(seconds)
        else:
            ok = is_abstention(text)
            abstained += ok
        print(f"{q['id']:>3} {'ok ' if ok else 'BAD'} {text[:110]}")
    n_a = sum(q["kind"] == "answerable" for q in questions)
    print(
        f"\nright {right}/{n_a}   abstained {abstained}/{len(questions) - n_a}   "
        f"invented citations {invented}/{len(questions)}   "
        f"prompt tokens {statistics.median(tokens):.0f}   "
        f"time per answer {statistics.median(times):.2f} s (medians, answerable questions)"
    )
    print("  ".join(f"{s} {statistics.median(v) * 1000:.1f} ms" for s, v in stages.items()))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--server", default="http://127.0.0.1:8000", help="the model server")
    parser.add_argument("--fake", action="store_true", help="the fake embedder (no GPU)")
    commands = parser.add_subparsers(dest="command", required=True)
    ask = commands.add_parser("ask", help="answer one question")
    ask.add_argument("question")
    commands.add_parser("eval", help="every question of evals/handbook_questions.json")
    args = parser.parse_args()
    if args.command == "ask":
        cmd_ask(args)
    else:
        cmd_eval(args)


if __name__ == "__main__":
    main()
