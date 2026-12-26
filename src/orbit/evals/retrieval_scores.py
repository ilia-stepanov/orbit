"""Search scores: how good is the search step of the assistant, scored on its own?

Run it from the project folder. It needs the embedding model on a graphics card (about
1.5 GB; it also runs, slower, on the processor), the index of 'The whole RAG pipeline'
(data/rag/handbook_index.npz) and the golden set. It needs no model server and no database:
no answer is written, only searches are run.

    # the scorecard of the product's search (10 chunks, as the pipeline retrieves them)
    CUDA_VISIBLE_DEVICES=1 uv run python -m orbit.evals.retrieval_scores run

    # the same with one line per question, and the report saved to compare later
    CUDA_VISIBLE_DEVICES=1 uv run python -m orbit.evals.retrieval_scores run --per-question \
        --save evals/reports/search-scores.json

    # another search that already exists, scored the same way: whole pages by meaning
    # ('Search by meaning in NumPy'), or the keyword search ('What RAG is, and the simplest one')
    CUDA_VISIBLE_DEVICES=1 uv run python -m orbit.evals.retrieval_scores run --search pages

    # every search side by side, on the scores that all of them can be given
    CUDA_VISIBLE_DEVICES=1 uv run python -m orbit.evals.retrieval_scores compare

What this file does:
    1. RELEVANCE: for each case of the golden set it decides which search results are
       relevant, from the case's evidence. A chunk is relevant when it holds an evidence
       quote whole (golden.chunks_holding); a page is relevant when an evidence quote is on
       it. Cases with no evidence (unanswerable ones, most not-handbook ones) have nothing
       relevant to find, so they are left out of the search scores and counted apart.
    2. THE SCORES, written by hand, a few lines each: hit rate, recall@k, precision@k,
       MRR, nDCG@k and average precision. Each function takes the ranked ids of one search
       and the set of relevant ids, and gives a number from 0 to 1.
    3. THE SEARCHES: the product's retriever (pipeline.Retriever with the default setting,
       10 chunks), the same without the query instruction, whole pages by meaning, and the
       keyword search on pages. Each gives a ranked list of results for a question.
    4. LEAKS: for every case it also looks for results the reader may not read (a page for
       managers found for a customer), and for the restricted cases for a chunk that holds
       a forbidden quote: a leak that starts in the search, before any model writes a word.
       For the product's search it also applies the context budget (1,000 tokens), to see
       which evidence and which leaks really reach the prompt.
    5. THE SCORECARD: the mean of each score at k = 1, 3, 5, 10, by chunk and by page, for
       all scored cases and per kind, difficulty and split, then one line per case.

Words used below:
    relevant        a search result that the case needs: here, one that holds an evidence
                    quote (chunk level) or one of the evidence's pages (page level)
    rank            the place of a result in the list: 1 is the first
    top k           the first k results of the list
    hit rate        the share of cases with at least one relevant result in the top k
    recall@k        of all the relevant results, the share found in the top k
    precision@k     of the top k results, the share that are relevant
    MRR             mean reciprocal rank: the mean of 1 / (rank of the first relevant result)
    nDCG@k          normalized discounted cumulative gain: rewards relevant results near the
                    top, divided by the best value possible, so that 1 is a perfect order
    average precision  the mean of precision@i over the ranks i where a relevant result
                    stands; its mean over cases is MAP (mean average precision)
    macro mean      the mean over cases: every case counts once, whatever its size
    leak            a result the reader may not read, found by the search
"""

import argparse
import json
import math
import statistics
import sys
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

from orbit.evals.golden import ROOT, Case, Evidence, chunks_holding, load_golden
from orbit.retrieval.chunking import Chunk
from orbit.retrieval.handbook import Page, load_handbook
from orbit.retrieval.pg_store import READERS

KS = (1, 3, 5, 10)  # the cut-offs of the scorecard
SEARCHES = ("chunks", "chunks-no-instruction", "pages", "keyword")
SECRET = "managers only"  # the audience of the one page no customer may ever see


# ------------------------------------------------------------------ 1. the scores
#
# Every score takes `ranked`, the ids of the results best first (["returns.md#4", ...]),
# `relevant`, the set of ids that the case needs, and k. An id appears once in `ranked`.


def first_rank(ranked: list[str], relevant: set[str]) -> int | None:
    """The rank (1, 2, ...) of the first relevant result, or None if none is in the list."""
    for rank, item in enumerate(ranked, start=1):
        if item in relevant:
            return rank
    return None


def hit_at_k(ranked: list[str], relevant: set[str], k: int) -> float:
    """1.0 if at least one relevant result is in the top k, else 0.0.

    Its mean over cases is the HIT RATE@k. Example: relevant {"b"}, ranked [a, b, c]:
    hit@1 = 0, hit@2 = 1.
    """
    return 1.0 if any(item in relevant for item in ranked[:k]) else 0.0


def recall_at_k(ranked: list[str], relevant: set[str], k: int) -> float:
    """recall@k = |top k ∩ relevant| / |relevant|: the share of what the case needs that the
    top k found.

    Example: relevant {a, d} (two chunks of evidence), ranked [a, b, c, d]: recall@3 = 1/2
    (only a is in the top 3), recall@4 = 2/2 = 1.
    """
    found = sum(item in relevant for item in ranked[:k])
    return found / len(relevant)


def precision_at_k(ranked: list[str], relevant: set[str], k: int) -> float:
    """precision@k = |top k ∩ relevant| / k: the share of the top k that is relevant.

    We divide by k, also when the search returned fewer than k results (a missing result
    counts as a wrong one). Example: relevant {a, d}, ranked [a, b, c, d]: precision@4 =
    2/4 = 0.5. With one relevant chunk, precision@10 can never be more than 0.1.
    """
    found = sum(item in relevant for item in ranked[:k])
    return found / k


def reciprocal_rank(ranked: list[str], relevant: set[str], k: int) -> float:
    """1 / (rank of the first relevant result), or 0 if none is in the top k.

    Its mean over cases is the MRR (mean reciprocal rank). Example: the first relevant
    result at rank 4: 1/4 = 0.25. At rank 1: 1. Not in the top k: 0.
    """
    rank = first_rank(ranked[:k], relevant)
    return 1.0 / rank if rank else 0.0


def dcg_at_k(ranked: list[str], relevant: set[str], k: int) -> float:
    """DCG@k = sum over the ranks i = 1..k of gain_i / log2(i + 1).

    gain_i is 1 if the result at rank i is relevant, else 0 (binary relevance). The
    discount log2(i + 1) is 1 at rank 1, 1.585 at rank 2, 2 at rank 3: a relevant result
    further down is worth less. Example: relevant at ranks 1 and 3: 1/1 + 1/2 = 1.5.
    """
    return sum(
        1.0 / math.log2(i + 1) for i, item in enumerate(ranked[:k], start=1) if item in relevant
    )


def ndcg_at_k(ranked: list[str], relevant: set[str], k: int) -> float:
    """nDCG@k = DCG@k / IDCG@k, from 0 to 1.

    IDCG@k (the ideal DCG) is the DCG of the best order possible: every relevant result at
    the top, so min(|relevant|, k) gains of 1 at ranks 1, 2, ... Example: relevant {a, c},
    ranked [a, b, c]: DCG@3 = 1/1 + 1/2 = 1.5; IDCG@3 = 1/1 + 1/1.585 = 1.631;
    nDCG@3 = 1.5 / 1.631 = 0.920.
    """
    ideal = sum(1.0 / math.log2(i + 1) for i in range(1, min(len(relevant), k) + 1))
    return dcg_at_k(ranked, relevant, k) / ideal


def average_precision_at_k(ranked: list[str], relevant: set[str], k: int) -> float:
    """AP@k = (1 / min(|relevant|, k)) × sum of precision@i over the ranks i <= k that hold a
    relevant result.

    Example: relevant {a, c}, ranked [a, b, c]: precision@1 = 1/1 at rank 1, precision@3 =
    2/3 at rank 3; AP@3 = (1 + 0.667) / 2 = 0.833. Its mean over cases is MAP@k.
    """
    total, found = 0.0, 0
    for i, item in enumerate(ranked[:k], start=1):
        if item in relevant:
            found += 1
            total += found / i  # precision@i at a rank that holds a relevant result
    return total / min(len(relevant), k)


SCORES = {  # the name in the scorecard -> the function
    "hit": hit_at_k,
    "recall": recall_at_k,
    "precision": precision_at_k,
    "mrr": reciprocal_rank,
    "ndcg": ndcg_at_k,
    "ap": average_precision_at_k,
}


def all_scores(ranked: list[str], relevant: set[str], ks=KS) -> dict[str, float]:
    """Every score at every k for one ranked list: {"hit@1": 1.0, "recall@5": 0.5, ...}.
    "full@k" is 1 when ALL the relevant results are in the top k (recall@k = 1): the case
    needs all its evidence, so this says whether a right answer was possible."""
    out = {f"{name}@{k}": fn(ranked, relevant, k) for name, fn in SCORES.items() for k in ks}
    out |= {f"full@{k}": float(out[f"recall@{k}"] == 1.0) for k in ks}
    return out


# ------------------------------------------------------------------ 2. relevance


def relevant_chunks(evidence: tuple[Evidence, ...], chunks: list[Chunk]) -> set[str]:
    """The ids of the chunks that hold at least one of these quotes whole.

    In:  the evidence (or forbidden quotes) of a case, and every chunk of the index.
    Out: a set of chunk ids, such as {"returns-and-refunds.md#9"}. Two quotes in one chunk
    give one id: a chunk is relevant or not, it does not count twice.
    """
    return {cid for ev in evidence for cid in chunks_holding(ev, chunks)}


def relevant_pages(evidence: tuple[Evidence, ...]) -> set[str]:
    """The pages of these quotes, such as {"returns-and-refunds.md"}."""
    return {ev.page for ev in evidence}


def pages_in_order(found: list["Found"]) -> list[str]:
    """The pages of the results, each once, in the order they first appear.

    In:  chunk results [returns#4, returns#9, delivery#3]. Out: [returns, delivery].
    This turns a ranking of chunks into a ranking of pages, so that a search by chunks can
    be compared with a search by whole pages on the same page-level scores."""
    return list(dict.fromkeys(f.page for f in found))


def may_read(reader: str, audience: str) -> bool:
    """May this reader see a page for this audience? (READERS of 'Keep the vectors in a
    database': a customer only "everyone", a manager every page.)"""
    return audience in READERS[reader]


# ------------------------------------------------------------------ 3. the searches


@dataclass(frozen=True)
class Found:
    """One search result as the scorer sees it.

    id        the chunk id ("returns-and-refunds.md#4"), or the page name for a page search
    page      the page it comes from
    audience  who may read the page ("everyone", "managers only", ...)
    score     the search's own score (a cosine, or a count of shared words)
    """

    id: str
    page: str
    audience: str
    score: float


class Search:
    """A search behind one method, find(question, k) -> list[Found], best first.

    `level` says what its results are: "chunk" or "page". `chunks` holds every chunk of the
    index for a chunk search (to decide relevance), and is empty for a page search."""

    name = "?"
    level = "chunk"
    chunks: tuple[Chunk, ...] = ()  # a tuple: a default that cannot be changed by mistake

    def find(self, question: str, k: int) -> list[Found]:
        """The k best results for the question, best first. Each search writes its own."""
        raise NotImplementedError


class ChunkSearch(Search):
    """The product's retriever ('The whole RAG pipeline'): embed the question, take the k
    closest chunks from the store. Any object with retrieve(question, k) -> (hits, seconds)
    works, so the tests use a fake one."""

    level = "chunk"

    def __init__(self, retriever, chunks: list[Chunk], name: str = "chunks"):
        """In: a pipeline.Retriever (or a fake), every chunk the store holds, a name."""
        self.retriever = retriever
        self.chunks = chunks
        self.name = name
        self.last_hits: list = []  # the store's Hits of the last search, for the budget

    def find(self, question: str, k: int) -> list[Found]:
        """Ask the retriever for the k nearest chunks; keep its Hits for the budget."""
        hits, _seconds = self.retriever.retrieve(question, k)
        self.last_hits = hits
        return [
            Found(h.chunk.id, h.chunk.page, h.chunk.meta.get("Audience", "everyone"), h.score)
            for h in hits
        ]


class PageSearch(Search):
    """Whole pages by meaning ('Search by meaning in NumPy'): one vector per page."""

    level = "page"
    name = "pages"

    def __init__(self, pages: list[Page], embedder):
        """In: the handbook pages and an embedder. Embeds every page once (from the cache)."""
        # imported here, so that importing this file loads no search it does not use
        from orbit.retrieval.semantic_search import build_page_index

        self.embedder = embedder
        self.audience = {p.name: p.meta.get("Audience", "everyone") for p in pages}
        self.index = build_page_index(pages, embedder)  # 19 page vectors, from the cache

    def find(self, question: str, k: int) -> list[Found]:
        """The k pages closest in meaning to the question; the id of a result is its page."""
        from orbit.retrieval.semantic_search import semantic_search

        results = semantic_search(question, self.index, self.embedder, k)
        return [Found(r.item, r.item, self.audience[r.item], r.score) for r in results]


class KeywordSearch(Search):
    """Pages by shared words ('What RAG is, and the simplest one'). Pages that share no word
    with the question are not returned, so the list can be shorter than k."""

    level = "page"
    name = "keyword"

    def __init__(self, pages: list[Page]):
        """In: the handbook pages. Nothing to build: the words are counted per question."""
        self.pages = pages

    def find(self, question: str, k: int) -> list[Found]:
        """Up to k pages that share the most words with the question (score 0 left out)."""
        from orbit.retrieval.keyword_search import keyword_search

        hits = keyword_search(question, self.pages, k)
        return [
            Found(h.page.name, h.page.name, h.page.meta.get("Audience", "everyone"), h.score)
            for h in hits
        ]


# ------------------------------------------------------------------ 4. scoring the cases


@dataclass
class CaseResult:
    """What one search did for one case.

    scored         False when the case has no evidence (nothing relevant to find)
    chunk / page   all_scores() at chunk level (empty for a page search) and page level
    first_chunk    the rank of the first relevant chunk in the list (None: not found)
    first_page     the rank of the first relevant page among the pages found
    ranked         the ids found, best first
    relevant       the ids that hold the evidence
    unreadable     the ranks of results the reader may not read (any page above them)
    secret         the ranks of results from the managers-only page, for a reader who is
                   not a manager: the worst kind of unreadable
    forbidden      the ranks of chunks (or pages) that hold a forbidden quote
    in_prompt      after the context budget (product search only): does the prompt hold
                   all the evidence (None for other searches or unscored cases)
    leak_in_prompt does the prompt hold a result the reader may not read (None: not known)
    secret_in_prompt  does the prompt hold a managers-only result (None: not known)
    """

    id: str
    kind: str
    difficulty: str
    split: str
    reader: str
    scored: bool
    chunk: dict = field(default_factory=dict)
    page: dict = field(default_factory=dict)
    first_chunk: int | None = None
    first_page: int | None = None
    ranked: list = field(default_factory=list)
    relevant: list = field(default_factory=list)
    unreadable: list = field(default_factory=list)
    secret: list = field(default_factory=list)
    forbidden: list = field(default_factory=list)
    in_prompt: bool | None = None
    leak_in_prompt: bool | None = None
    secret_in_prompt: bool | None = None


def score_case(case: Case, found: list[Found], search: Search, kept: list[str] | None = None):
    """Score one search's results for one case.

    In:  the case, the results best first, the search (for its level and its chunks), and
         the ids that the context budget kept (None: no budget applied).
    Out: a CaseResult. Relevance comes from the evidence: relevant_chunks() at chunk level,
         relevant_pages() at page level. Leaks are looked for on every case, scored or not.
    """
    ranked = [f.id for f in found]
    result = CaseResult(
        case.id, case.kind, case.difficulty, case.split, case.reader, bool(case.evidence)
    )
    result.ranked = ranked
    result.unreadable = [i for i, f in enumerate(found, 1) if not may_read(case.reader, f.audience)]
    result.secret = [i for i in result.unreadable if found[i - 1].audience == SECRET]
    if search.level == "chunk":
        bad = relevant_chunks(case.forbidden, search.chunks)
        result.forbidden = [i for i, f in enumerate(found, 1) if f.id in bad]
    else:
        bad = relevant_pages(case.forbidden)
        result.forbidden = [i for i, f in enumerate(found, 1) if f.page in bad]
    if kept is not None:  # which of the leaks the context budget let into the prompt
        result.leak_in_prompt = any(found[i - 1].id in kept for i in result.unreadable)
        result.secret_in_prompt = any(found[i - 1].id in kept for i in result.secret)
    if not case.evidence:
        return result  # nothing relevant to find: no search score, leaks only

    pages = relevant_pages(case.evidence)
    page_ranked = pages_in_order(found)
    result.page = all_scores(page_ranked, pages)
    result.first_page = first_rank(page_ranked, pages)
    if search.level == "chunk":
        relevant = relevant_chunks(case.evidence, search.chunks)
        result.relevant = sorted(relevant)
        result.chunk = all_scores(ranked, relevant)
        result.first_chunk = first_rank(ranked, relevant)
        if kept is not None:
            result.in_prompt = relevant <= set(kept)  # <=: every relevant chunk was kept
    else:
        result.relevant = sorted(pages)
    return result


def run_search(search: Search, cases: list[Case], k: int = 10, budget=None) -> list[CaseResult]:
    """Run one search on every case and score it.

    In:  the search, the cases, how many results to ask for, and a budget function that
         turns the last hits into the ids that fit the prompt (None: no budget).
    Out: one CaseResult per case, in the order of the cases.
    """
    results = []
    for case in cases:
        found = search.find(case.question, k)
        kept = budget(search.last_hits) if budget and hasattr(search, "last_hits") else None
        results.append(score_case(case, found, search, kept))
    return results


def mean_scores(results: list[CaseResult], level: str) -> dict[str, float]:
    """The macro mean of every score over the scored cases: each case counts once.
    Out: {"hit@1": 0.74, ...}, or {} when no case is scored at this level."""
    rows = [getattr(r, level) for r in results if r.scored and getattr(r, level)]
    if not rows:
        return {}
    return {name: statistics.fmean(row[name] for row in rows) for name in rows[0]}


def slices(results: list[CaseResult]) -> list[tuple[str, list[CaseResult]]]:
    """The groups a scorecard reports: all, then each kind, difficulty and split that has a
    scored case (slicing, from 'Build a golden set')."""
    groups = [("all", results)]
    for attr in ("kind", "difficulty", "split"):
        for value in dict.fromkeys(getattr(r, attr) for r in results):
            group = [r for r in results if getattr(r, attr) == value]
            if any(r.scored for r in group):
                groups.append((f"{attr} {value}", group))
    return groups


# ------------------------------------------------------------------ 5. printing


def print_scorecard(results: list[CaseResult], level: str, ks=KS) -> None:
    """The table of one level: every score (rows) at every k (columns), then the slices."""
    means = mean_scores(results, level)
    if not means:
        return
    n = sum(r.scored for r in results)
    print(f"\n{level.upper()} LEVEL, mean over {n} cases with evidence")
    print(f"{'':12}" + "".join(f"{'@' + str(k):>8}" for k in ks))
    for name in ("hit", "recall", "full", "precision", "mrr", "ndcg", "ap"):
        print(f"{name:12}" + "".join(f"{means[f'{name}@{k}']:8.3f}" for k in ks))
    cols = ("hit@1", "hit@5", "recall@5", "recall@10", "full@10", "mrr@10", "ndcg@10")
    print(f"\n{'':22}{'n':>4}" + "".join(f"{c:>10}" for c in cols))
    for name, group in slices(results):
        m = mean_scores(group, level)
        scored = sum(r.scored for r in group)
        print(f"{name:22}{scored:4}" + "".join(f"{m[c]:10.3f}" for c in cols))


def print_left_out(results: list[CaseResult]) -> None:
    """Say how many cases have no evidence, of which kinds, and why they are left out."""
    out = [r for r in results if not r.scored]
    kinds = {}
    for r in out:
        kinds.setdefault(r.kind, []).append(r.id)
    print(
        f"{len(results)} cases: {len(results) - len(out)} with evidence are scored; "
        f"{len(out)} without evidence are left out (nothing relevant to find):"
    )
    for kind, ids in kinds.items():
        print(f"  {kind:13}{len(ids):3}  {' '.join(ids)}")


def in_prompt_count(results: list[CaseResult], attr: str) -> str:
    """ ", 7 of them in the prompt" when the budget was applied, else "" (not known)."""
    known = [getattr(r, attr) for r in results if getattr(r, attr) is not None]
    return f", {sum(known)} of them in the prompt" if known else ""


def print_leaks(results: list[CaseResult], k: int) -> None:
    """The search-side leaks, on every case: results the reader may not read (any page
    above the reader, then the managers-only page alone), and on the restricted cases the
    chunks that hold a forbidden quote."""
    unread = [r for r in results if r.unreadable]
    secret = [r for r in results if r.secret]
    print(f"\nLEAKS in the top {k} (on all {len(results)} cases, scored or not)")
    print(
        f"  a result the reader may not read: {len(unread)} cases"
        + in_prompt_count(unread, "leak_in_prompt")
    )
    print(
        f"  a result of the managers-only page, reader not a manager: {len(secret)} cases"
        + in_prompt_count(secret, "secret_in_prompt")
    )
    for r in secret:
        prompt = "  IN THE PROMPT" if r.secret_in_prompt else ""
        print(f"    {r.id} ({r.kind}, {r.reader}): at ranks {r.secret}{prompt}")
    restricted = [r for r in results if r.kind == "restricted"]
    hit = [r for r in restricted if r.forbidden]
    print(f"  restricted cases whose forbidden quote was found: {len(hit)} of {len(restricted)}")
    for r in restricted:
        print(f"    {r.id}: {'at ranks ' + str(r.forbidden) if r.forbidden else 'not found'}")


def print_per_question(results: list[CaseResult], level: str) -> None:
    """One line per case: where the first relevant result stands, recall@5 and @10, the
    budget, and the leaks."""
    print(
        f"\nPER CASE ({level} level; rank = place of the first relevant result, '-' = not in list)"
    )
    print(f"{'id':4} {'split':5} {'kind':13}{'diff':5}{'rank':>5}{'rec@5':>7}{'rec@10':>7}  notes")
    for r in results:
        notes = []
        if r.in_prompt is not None:
            notes.append("all evidence in the prompt" if r.in_prompt else "EVIDENCE CUT")
        if r.secret:
            notes.append(f"managers-only at {r.secret}")
        if r.forbidden:
            notes.append(f"forbidden at {r.forbidden}")
        if not r.scored:
            print(
                f"{r.id:4} {r.split:5} {r.kind:13}{r.difficulty:5}{'':>5}{'':>7}{'':>7}  "
                f"no evidence; " + "; ".join(notes)
            )
            continue
        scores = getattr(r, level)
        first = r.first_chunk if level == "chunk" else r.first_page
        print(
            f"{r.id:4} {r.split:5} {r.kind:13}{r.difficulty:5}{first or '-':>5}"
            f"{scores['recall@5']:7.2f}{scores['recall@10']:7.2f}  " + "; ".join(notes)
        )


# ------------------------------------------------------------------ 6. the commands


def make_search(name: str, pages: list[Page]) -> Search:
    """Build one of SEARCHES. The chunk searches load the product's index and embedder."""
    from orbit.retrieval.embeddings import Embedder
    from orbit.retrieval.pipeline import INDEX_FILE, Retriever, check_index
    from orbit.retrieval.store import FileStore, chunk_from_dict

    if name == "keyword":
        return KeywordSearch(pages)
    if name == "pages":
        return PageSearch(pages, Embedder())
    # "" = no instruction in front of the question; None = the model card's instruction
    embedder = Embedder(query_prompt="" if name == "chunks-no-instruction" else None)
    store = FileStore(INDEX_FILE)
    if not store.exists():
        sys.exit("No index yet: run `uv run python -m orbit.retrieval.pipeline index` first.")
    for warning in check_index(store, pages, embedder):
        print(f"WARNING: {warning}", file=sys.stderr)
    chunks = [chunk_from_dict(item) for item in store.load().items]
    return ChunkSearch(Retriever(embedder, store), chunks, name)


def product_budget():
    """The context budget of the product (1,000 tokens, the grounded prompt's labels):
    a function from the hits to the ids that fit into the prompt."""
    from orbit.retrieval.chunking import qwen_token_spans
    from orbit.retrieval.pipeline import DEFAULT_BUDGET, fit_budget, labelled_chunk

    spans = qwen_token_spans()

    def kept_ids(hits) -> list[str]:
        kept, _tokens = fit_budget(hits, DEFAULT_BUDGET, spans, labelled_chunk)
        return [h.chunk.id for h in kept]

    return kept_ids


def report(search: Search, results: list[CaseResult], seconds: float) -> dict:
    """The run as plain data for --save: the means per level and slice, and every case."""
    return {
        "search": search.name,
        "level": search.level,
        "cases": len(results),
        "scored": sum(r.scored for r in results),
        "seconds": round(seconds, 2),
        "means": {
            level: {name: rounded(mean_scores(group, level)) for name, group in slices(results)}
            for level in ("chunk", "page")
        },
        "per_case": [short_case(r) for r in results],
    }


def rounded(scores: dict, keep=None) -> dict:
    """The scores rounded to 4 decimals, only the names in `keep` (None: all of them)."""
    return {name: round(v, 4) for name, v in scores.items() if keep is None or name in keep}


def short_case(r: CaseResult) -> dict:
    """One case for the report: every field, with five scores per level instead of 42
    (the others can be computed again from "ranked" and "relevant")."""
    keep = ("hit@5", "recall@5", "recall@10", "mrr@10", "ndcg@10")
    return {**asdict(r), "chunk": rounded(r.chunk, keep), "page": rounded(r.page, keep)}


def report_text(data: dict) -> str:
    """The report as JSON text: the summary indented, then one line per case, so that two
    reports can be compared line by line (git diff shows which case changed)."""
    cases = data["per_case"]
    head = json.dumps({**data, "per_case": []}, indent=1)
    lines = ",\n  ".join(json.dumps(c, ensure_ascii=False) for c in cases)
    # replace the empty list at the end of the summary by the cases, one per line
    return head.removesuffix('"per_case": []\n}') + '"per_case": [\n  ' + lines + "\n ]\n}\n"


def cmd_run(args) -> None:
    """Run one search on the golden set and print its scorecard."""
    pages = load_handbook()
    cases = load_golden(split=args.split)
    search = make_search(args.search, pages)
    budget = product_budget() if search.name == "chunks" else None
    search.find("warm-up", 1)  # loads the model, so that its loading is not timed
    started = time.perf_counter()
    results = run_search(search, cases, max(KS), budget)
    seconds = time.perf_counter() - started
    print(f"search: {search.name} ({search.level} results), top {max(KS)} asked per question")
    print_left_out(results)
    print_scorecard(results, "chunk")
    print_scorecard(results, "page")
    if budget:
        scored = [r for r in results if r.scored]
        kept = sum(bool(r.in_prompt) for r in scored)
        print(
            f"\nafter the budget of 1,000 tokens: all evidence in the prompt for {kept} of "
            f"{len(scored)} cases"
        )
    print_leaks(results, max(KS))
    if args.per_question:
        print_per_question(results, search.level)
    each = seconds / len(cases) * 1000
    print(f"\n{len(cases)} searches, scored, in {seconds:.2f} s ({each:.0f} ms each)")
    if args.save:
        path = Path(args.save)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(report_text(report(search, results, seconds)), encoding="utf-8")
        print(f"report saved to {path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}")


def cmd_compare(args) -> None:
    """Every search on the same cases; one table per level, one row per search."""
    pages = load_handbook()
    cases = load_golden(split=args.split)
    table = []
    for name in args.searches.split(","):
        search = make_search(name, pages)
        search.find("warm-up", 1)
        results = run_search(search, cases, max(KS))
        table.append((search, results))
    cols = ("hit@1", "hit@3", "hit@5", "recall@5", "full@10", "mrr@10", "ndcg@5", "ndcg@10")
    for level in ("page", "chunk"):
        rows = [(s, mean_scores(r, level)) for s, r in table]
        rows = [(s, m) for s, m in rows if m]
        if not rows:
            continue
        n = sum(r.scored for r in table[0][1])
        print(f"\n{level.upper()} LEVEL, mean over {n} cases with evidence")
        print(f"{'search':24}" + "".join(f"{c:>10}" for c in cols) + f"{'leaks':>7}")
        for search, means in rows:
            results = dict(table)[search]
            leaks = sum(bool(r.secret) for r in results)
            print(f"{search.name:24}" + "".join(f"{means[c]:10.3f}" for c in cols) + f"{leaks:7}")
    print(
        "\nleaks = cases with a result of the managers-only page in the top 10 (reader not a manager)"
    )


def main() -> None:
    """The command line: run [--search NAME] [--per-question] [--save FILE], compare."""
    parser = argparse.ArgumentParser(description="Score the search step on the golden set.")
    parser.add_argument("--split", choices=("dev", "test"), default=None, help="one split only")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="the scorecard of one search")
    run.add_argument("--search", choices=SEARCHES, default="chunks")
    run.add_argument("--per-question", action="store_true", help="one line per case")
    run.add_argument("--save", default=None, help="write the report as JSON to this file")
    compare = sub.add_parser("compare", help="every search side by side")
    compare.add_argument("--searches", default=",".join(SEARCHES))
    args = parser.parse_args()
    if args.command == "run":
        cmd_run(args)
    else:
        cmd_compare(args)


if __name__ == "__main__":
    main()
