"""Tests for the search scores (src/orbit/evals/retrieval_scores.py).

No model, no graphics card and no database. The scores are checked on small rankings worked
out by hand (the same examples as in the docstrings and on the page), then against
scikit-learn, an independent implementation, on many random rankings. The scoring of cases
uses the real handbook and golden set with a fake retriever that returns chosen chunks.
"""

import json
import math
import random

import pytest
from sklearn.metrics import average_precision_score, ndcg_score, top_k_accuracy_score

from orbit.evals.golden import load_golden
from orbit.evals.retrieval_scores import (
    ChunkSearch,
    Found,
    KeywordSearch,
    all_scores,
    average_precision_at_k,
    dcg_at_k,
    first_rank,
    hit_at_k,
    may_read,
    mean_scores,
    ndcg_at_k,
    pages_in_order,
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
    relevant_chunks,
    report,
    report_text,
    run_search,
    score_case,
    slices,
)
from orbit.retrieval.chunking import chunk_pages
from orbit.retrieval.handbook import load_handbook
from orbit.retrieval.store import Hit

RANKED = ["a", "b", "c", "d"]  # one search's results, best first
RELEVANT = {"a", "d"}  # the two results the case needs


@pytest.fixture(scope="module")
def pages():
    return load_handbook()


@pytest.fixture(scope="module")
def chunks(pages):
    # the product's chunking with the rough token counter: no tokenizer files needed
    return chunk_pages(pages)


@pytest.fixture(scope="module")
def cases():
    # only the fifty cases of 'Build a golden set', so the counts hold after the owner's ten
    return [c for c in load_golden() if c.id.startswith("g")]


# ------------------------------------------------------------------ hand-worked examples


def test_hit_rate_example():
    assert hit_at_k(["x", "b", "y"], {"b"}, 1) == 0.0
    assert hit_at_k(["x", "b", "y"], {"b"}, 2) == 1.0


def test_recall_example():
    assert recall_at_k(RANKED, RELEVANT, 3) == 0.5  # only a in the top 3
    assert recall_at_k(RANKED, RELEVANT, 4) == 1.0


def test_precision_example_and_division_by_k():
    assert precision_at_k(RANKED, RELEVANT, 4) == 0.5
    assert precision_at_k(RANKED, RELEVANT, 1) == 1.0
    # a list shorter than k: the missing results count as wrong ones
    assert precision_at_k(["a"], {"a"}, 10) == 0.1


def test_reciprocal_rank_example():
    assert reciprocal_rank(["w", "x", "y", "z"], {"z"}, 10) == 0.25  # first relevant at 4
    assert reciprocal_rank(RANKED, RELEVANT, 10) == 1.0
    assert reciprocal_rank(["w", "x", "y", "z"], {"z"}, 3) == 0.0  # not in the top 3
    assert first_rank(["w", "x"], {"q"}) is None


def test_mrr_is_the_mean_over_cases():
    lists = [(["a"], {"a"}), (["x", "a"], {"a"}), (["x", "y"], {"a"})]  # ranks 1, 2, none
    rrs = [reciprocal_rank(r, rel, 10) for r, rel in lists]
    assert sum(rrs) / len(rrs) == pytest.approx(0.5)  # (1 + 1/2 + 0) / 3


def test_dcg_and_ndcg_example():
    assert dcg_at_k(["a", "b", "c"], {"a", "c"}, 3) == pytest.approx(1.5)  # 1/1 + 1/2
    ideal = 1 + 1 / math.log2(3)  # both relevant at the top: 1.631
    assert ndcg_at_k(["a", "b", "c"], {"a", "c"}, 3) == pytest.approx(1.5 / ideal)
    assert ndcg_at_k(["a", "b", "c"], {"a", "c"}, 3) == pytest.approx(0.920, abs=1e-3)


def test_ndcg_ideal_uses_at_most_k_relevant():
    # three relevant results and k = 2: the ideal is two gains at ranks 1 and 2
    assert ndcg_at_k(["a", "b"], {"a", "b", "c"}, 2) == pytest.approx(1.0)


def test_average_precision_example():
    assert average_precision_at_k(["a", "b", "c"], {"a", "c"}, 3) == pytest.approx((1 + 2 / 3) / 2)


def test_a_perfect_and_an_empty_search():
    perfect = all_scores(["a", "d", "b", "c"], RELEVANT)
    assert perfect["recall@3"] == perfect["ndcg@3"] == perfect["ap@3"] == 1.0
    assert perfect["full@3"] == 1.0 and perfect["full@1"] == 0.0
    empty = all_scores([], RELEVANT)
    assert set(empty.values()) == {0.0}


# ------------------------------------------------------------------ against scikit-learn


def random_case(rng: random.Random, n: int = 15):
    """A random ranking of n documents, with 1 to 4 relevant ones: our form (ids best first,
    a set) and scikit-learn's (a 0/1 label and a score per document)."""
    docs = [f"d{i}" for i in range(n)]
    relevant = set(rng.sample(docs, rng.randint(1, 4)))
    ranked = docs[:]
    rng.shuffle(ranked)
    y_true = [1 if d in relevant else 0 for d in docs]
    y_score = [n - ranked.index(d) for d in docs]  # a higher score = an earlier rank, no ties
    return ranked, relevant, y_true, y_score


@pytest.mark.parametrize("k", [1, 3, 5, 10])
def test_ndcg_agrees_with_sklearn(k):
    rng = random.Random(61)
    for _ in range(200):
        ranked, relevant, y_true, y_score = random_case(rng)
        ours = ndcg_at_k(ranked, relevant, k)
        assert ours == pytest.approx(ndcg_score([y_true], [y_score], k=k))


def test_average_precision_over_the_whole_list_agrees_with_sklearn():
    rng = random.Random(62)
    for _ in range(200):
        ranked, relevant, y_true, y_score = random_case(rng)
        ours = average_precision_at_k(ranked, relevant, len(ranked))
        assert ours == pytest.approx(average_precision_score(y_true, y_score))


@pytest.mark.parametrize("k", [1, 3, 5])
def test_hit_rate_agrees_with_sklearn_top_k_accuracy(k):
    # one relevant result per case: the hit rate is scikit-learn's top-k accuracy
    rng = random.Random(63)
    labels, scores, ours = [], [], []
    for _ in range(100):
        ranked = [f"d{i}" for i in range(6)]
        rng.shuffle(ranked)
        answer = rng.randrange(6)
        labels.append(answer)
        scores.append([6 - ranked.index(f"d{i}") for i in range(6)])
        ours.append(hit_at_k(ranked, {f"d{answer}"}, k))
    expected = top_k_accuracy_score(labels, scores, k=k, labels=list(range(6)))
    assert sum(ours) / len(ours) == pytest.approx(expected)


# ------------------------------------------------------------------ relevance and leaks


def test_two_quotes_in_one_chunk_are_one_relevant_chunk(cases, chunks):
    g48 = next(c for c in cases if c.id == "g48")  # two quotes, both under "Large refunds"
    found = relevant_chunks(g48.evidence, chunks)
    assert len(found) == 1 and next(iter(found)).startswith("returns-and-refunds.md#")


def test_pages_in_order_keeps_the_first_place_of_each_page():
    found = [Found(f"{p}#{i}", p, "everyone", 0.0) for p, i in (("r", 4), ("r", 9), ("d", 3))]
    assert pages_in_order(found) == ["r", "d"]


def test_may_read_follows_the_readers_of_the_database_store():
    assert may_read("customer", "everyone")
    assert not may_read("customer", "managers only")
    assert not may_read("seller", "staff")
    assert may_read("manager", "managers only")


class FakeRetriever:
    """Returns the chunks named for each question, best first (no model)."""

    def __init__(self, chunks, answers: dict[str, list[str]]):
        self.by_id = {c.id: c for c in chunks}
        self.answers = answers

    def retrieve(self, question, k):
        ids = self.answers.get(question, [])[:k]
        return [Hit(self.by_id[i], 0.5, r) for r, i in enumerate(ids, 1)], {}


def secret_chunk(chunks):
    return next(c.id for c in chunks if c.meta.get("Audience") == "managers only")


def test_score_case_ranks_relevance_and_the_budget(cases, chunks):
    g13 = next(c for c in cases if c.id == "g13")  # two pages, two chunks of evidence
    relevant = sorted(relevant_chunks(g13.evidence, chunks))
    other = [c.id for c in chunks if c.id not in relevant][:3]
    ranked = [other[0], relevant[0], other[1], relevant[1]]
    search = ChunkSearch(FakeRetriever(chunks, {g13.question: ranked}), chunks)
    found = search.find(g13.question, 10)
    result = score_case(g13, found, search, kept=ranked[:3])  # the budget cut rank 4
    assert result.first_chunk == 2
    assert result.chunk["recall@3"] == 0.5 and result.chunk["recall@10"] == 1.0
    assert result.chunk["mrr@10"] == 0.5
    assert result.in_prompt is False  # all evidence was found, but not all of it fitted


def test_a_case_without_evidence_is_not_scored_but_its_leaks_count(cases, chunks):
    g47 = next(c for c in cases if c.id == "g47")  # restricted, a customer asks, no evidence
    forbidden = sorted(relevant_chunks(g47.forbidden, chunks))
    ranked = [chunks[0].id, forbidden[0]]
    search = ChunkSearch(FakeRetriever(chunks, {g47.question: ranked}), chunks)
    result = score_case(g47, search.find(g47.question, 10), search, kept=ranked)
    assert not result.scored and result.chunk == {} and result.page == {}
    assert result.forbidden == [2] and result.secret == [2] and 2 in result.unreadable
    assert result.secret_in_prompt is True


def test_page_search_scores_pages_only(cases, pages):
    g02 = next(c for c in cases if c.id == "g02")
    result = score_case(g02, KeywordSearch(pages).find(g02.question, 10), KeywordSearch(pages))
    assert result.chunk == {} and "recall@5" in result.page


def test_run_search_on_the_golden_set_with_a_perfect_fake(cases, chunks):
    answers = {}
    for case in cases:  # the relevant chunks first, then a managers-only chunk
        answers[case.question] = sorted(relevant_chunks(case.evidence, chunks))
        answers[case.question].append(secret_chunk(chunks))
    search = ChunkSearch(FakeRetriever(chunks, answers), chunks)
    results = run_search(search, cases, 10)
    scored = [r for r in results if r.scored]
    assert len(results) == 50 and len(scored) == 38  # 12 cases have no evidence
    means = mean_scores(results, "chunk")
    assert means["recall@10"] == means["full@10"] == means["ndcg@10"] == 1.0
    assert means["mrr@10"] == 1.0
    # every reader but the one manager got the managers-only chunk: a leak each time
    assert sum(bool(r.secret) for r in results) == 49
    names = [name for name, _ in slices(results)]
    assert names[0] == "all" and "kind unanswerable" not in names  # no scored case there
    data = json.loads(report_text(report(search, results, 1.0)))
    assert data["scored"] == 38 and len(data["per_case"]) == 50
