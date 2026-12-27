"""Tests for the solved examples chosen per question (src/orbit/text_to_sql/examples.py), and
for the small additions it made to generate.ask() (examples=) and to the exam's variants.

Run them with `uv run pytest -q tests/test_text_to_sql_examples.py`. They need no GPU, no
model and no database: a fake embedder turns texts into vectors by counting a few words, and
a fake client plays the model server. Two read the real split file and the library (files
only), and are skipped when the split is not made yet.
"""

import numpy as np
import pytest

from orbit.data.question_library import LibraryQuery
from orbit.evals import sql_exam
from orbit.text_to_sql import examples as ex
from orbit.text_to_sql.generate import Table, ask, example_turns, system_prompt
from orbit.text_to_sql.safe_sql import SqlResult

# A tiny library: three folders, short and long queries.
ENTRIES = [
    LibraryQuery("rev_day", "What was the revenue of each day?", None,
                 "SELECT day, sum(price) FROM t GROUP BY day", "sql/039-run/library.sql"),
    LibraryQuery("rev_month", "What was the revenue of each month?", None,
                 "SELECT 1", "sql/039-run/library.sql"),
    LibraryQuery("funnel", "How many visitors reached each funnel step?", None,
                 "SELECT step, count(*) FROM f GROUP BY step", "sql/043-fun/library.sql"),
    LibraryQuery("funnel_dev", "How many visitors reached each funnel step per device?", None,
                 "SELECT 2", "sql/043-fun/library.sql"),
    LibraryQuery("top_sellers", "Which sellers have the most orders in each city?", None,
                 "SELECT 3", "sql/038-rank/library.sql"),
]  # fmt: skip
POOL = ex.pool_from(ENTRIES)
VOCABULARY = ["revenue", "day", "month", "funnel", "visitor", "seller", "order", "device"]


class FakeEmbedder:
    """Plays the embedding model: a text's vector counts the VOCABULARY words in it. It
    counts how many texts it embedded, to test the cache."""

    name = "fake-embedder"

    def __init__(self):
        self.embedded = 0

    def _vectors(self, texts):
        self.embedded += len(texts)
        rows = [[t.lower().count(w) for w in VOCABULARY] for t in texts]
        return np.array(rows, dtype=np.float32) + 1e-3  # never a vector of zeros

    def embed_queries(self, texts):
        return self._vectors(texts)

    def embed_documents(self, texts):
        return self._vectors(texts)


def fake_index(cache_file=None):
    return ex.QuestionIndex(FakeEmbedder(), cache_file=cache_file)


# ---------------------------------------------------------------------------------------------
# The pool and leave-one-out.
# ---------------------------------------------------------------------------------------------


def test_pool_from_keeps_name_folder_question_and_sql():
    first = POOL[0]
    assert (first.name, first.folder) == ("rev_day", "039-run")
    assert first.question == ENTRIES[0].question and first.sql == ENTRIES[0].sql


def test_leave_one_out_removes_only_the_question_itself():
    kept = ex.leave_one_out("  what was the REVENUE of each day? ", POOL)
    assert [e.name for e in kept] == ["rev_month", "funnel", "funnel_dev", "top_sellers"]
    assert ex.leave_one_out("A question not in the pool?", POOL) == POOL


@pytest.mark.parametrize("strategy", ex.STRATEGIES)
def test_no_strategy_ever_shows_a_question_its_own_answer(strategy):
    for entry in POOL:
        chosen = ex.select(entry.question, POOL, strategy, k=len(POOL), index=fake_index())
        assert entry.name not in [c.example.name for c in chosen]
        if strategy != "fixed":  # fixed shows one example per folder, at most 3 here
            assert len(chosen) == len(POOL) - 1  # everything else may be chosen


def test_exclude_folder_leaves_out_the_siblings():
    chosen = ex.select("How many visitors reached each funnel step?", POOL, "meaning", k=5,
                       index=fake_index(), exclude_folder="043-fun")  # fmt: skip
    assert {c.example.folder for c in chosen} == {"039-run", "038-rank"}


def test_an_unknown_strategy_is_refused():
    with pytest.raises(ValueError):
        ex.select("q", POOL, "best")


# ---------------------------------------------------------------------------------------------
# The four strategies.
# ---------------------------------------------------------------------------------------------


def test_fixed_gives_the_same_shortest_query_of_each_folder_to_every_question():
    one = ex.select("What was the revenue of each day?", POOL, "fixed", k=3)
    two = ex.select("Which sellers have the most orders?", POOL, "fixed", k=3)
    # folders in order 038, 039, 043; the shortest query of each
    assert [c.example.name for c in two] == ["top_sellers", "rev_month", "funnel_dev"]
    # the first question leaves itself out, which changes nothing here (it is not shortest)
    assert [c.example.name for c in one] == ["top_sellers", "rev_month", "funnel_dev"]


def test_random_is_the_same_for_the_same_question_and_seed():
    a = ex.select("How many orders?", POOL, "random", k=2)
    b = ex.select("How many orders?", POOL, "random", k=2)
    assert [c.example.name for c in a] == [c.example.name for c in b]
    draws = {tuple(c.example.name for c in ex.select(f"question {i}?", POOL, "random", k=2))
             for i in range(20)}  # fmt: skip
    assert len(draws) > 1  # another question, another draw


def test_words_counts_shared_search_words():
    assert ex.shared_words("Revenue of each month", POOL[1]) == 2  # revenue, month
    chosen = ex.select("What was the revenue of each month in 2018?", POOL, "words", k=2)
    assert [c.example.name for c in chosen] == ["rev_month", "rev_day"]
    assert chosen[0].score == 2.0  # revenue and month ("each" is a stop word, "2018" unmatched)


def test_meaning_finds_the_closest_question_and_scores_by_cosine():
    chosen = ex.select("Funnel steps per device", POOL, "meaning", k=2, index=fake_index())
    assert chosen[0].example.name == "funnel_dev"
    assert chosen[0].score >= chosen[1].score
    assert -1.0 <= chosen[1].score <= 1.0 + 1e-6


def test_question_vectors_are_cached(tmp_path):
    index = fake_index(tmp_path / "vectors.npz")
    index.search("revenue per day", POOL, 2)
    first = index.embedder.embedded
    assert first == len(POOL) + 1
    again = ex.QuestionIndex(FakeEmbedder(), cache_file=tmp_path / "vectors.npz")
    again.search("revenue per day", POOL, 2)
    assert again.embedder.embedded == 0  # everything came from the file


# ---------------------------------------------------------------------------------------------
# The templates, and ask().
# ---------------------------------------------------------------------------------------------


class FakeModel:
    """Plays the model server: answers every request with one query, and keeps the bodies."""

    def __init__(self):
        self.bodies = []

    def post(self, path, body):
        self.bodies.append(body)
        return {"choices": [{"message": {"content": "```sql\nSELECT 1\n```"}, "finish_reason": "stop"}]}  # fmt: skip


def one_row(sql, timeout_s=30, limit=1000, conn=None):
    return SqlResult(True, sql, ["n"], [(1,)], 1)


SCHEMA = [Table("orders", (("order_id", "text"),))]


def test_example_turns_are_user_and_assistant_messages_in_the_reply_format():
    turns = example_turns([("Q1?", "SELECT 1"), ("Q2?", "SELECT 2")])
    assert [m["role"] for m in turns] == ["user", "assistant", "user", "assistant"]
    assert turns[1]["content"] == "```sql\nSELECT 1\n```"
    assert example_turns([("Q?", "SELECT 1")], "json")[1]["content"] == '{"sql":"SELECT 1"}'


def test_ask_without_examples_sends_exactly_the_earlier_prompt():
    for examples in (None, []):
        model = FakeModel()
        ask("How many orders?", model, schema=SCHEMA, runner=one_row, examples=examples)
        assert model.bodies[0]["messages"] == [
            {"role": "system", "content": system_prompt(SCHEMA)},
            {"role": "user", "content": "How many orders?"},
        ]


def test_ask_puts_the_examples_between_the_rules_and_the_question():
    model = FakeModel()
    ask("How many orders?", model, schema=SCHEMA, runner=one_row, examples=[("Q?", "SELECT 2")])
    messages = model.bodies[0]["messages"]
    assert [m["role"] for m in messages] == ["system", "user", "assistant", "user"]
    assert messages[1]["content"] == "Q?" and messages[-1]["content"] == "How many orders?"


def test_examples_block_lists_question_and_sql():
    chosen = ex.select("revenue", POOL, "fixed", k=2)
    block = ex.examples_block(chosen)
    assert block.startswith(ex.BLOCK_HEADER)
    assert (
        "Question: Which sellers have the most orders in each city?\n```sql\nSELECT 3\n```" in block
    )
    assert ex.examples_block([]) == ""


# ---------------------------------------------------------------------------------------------
# The exam's variants.
# ---------------------------------------------------------------------------------------------


def test_the_examples_variants_are_registered():
    for name in ("shots-fixed-3", "shots-random-3", "shots-words-3", "shots-embed-1",
                 "shots-embed-3", "shots-embed-5", "shots-embed-3-no-siblings"):  # fmt: skip
        assert name in sql_exam.VARIANTS
    assert sql_exam.SHOT_VARIANTS["shots-embed-3"] == ("meaning", 3, "turns", True)


def test_a_variant_on_the_examples_half_never_sees_the_question_itself(monkeypatch):
    monkeypatch.setattr(sql_exam, "schema_layers_text", lambda ctx, layers: "SCHEMA")
    model = FakeModel()
    ctx = sql_exam.Context(model, None, SCHEMA, one_row, examples=ENTRIES, index=fake_index())
    for entry in ENTRIES:  # the development run: the pool is asked, one question at a time
        for name in ("shots-embed-3", "shots-words-3", "shots-random-3", "shots-fixed-3"):
            model.bodies.clear()
            sql_exam.VARIANTS[name].answer(ctx, entry.question)
            messages = model.bodies[0]["messages"]
            shown = [m["content"] for m in messages[1:-1] if m["role"] == "user"]
            assert entry.question not in shown
            assert len(shown) == (
                3
                if name != "shots-fixed-3"
                else len({e.folder for e in ex.leave_one_out(entry.question, POOL)})
            )
            assert messages[-1]["content"] == entry.question


def test_the_block_variant_puts_the_examples_into_the_system_prompt(monkeypatch):
    monkeypatch.setattr(sql_exam, "schema_layers_text", lambda ctx, layers: "SCHEMA")
    model = FakeModel()
    ctx = sql_exam.Context(model, None, SCHEMA, one_row, examples=ENTRIES, index=fake_index())
    sql_exam.VARIANTS["shots-embed-3-block"].answer(ctx, "Funnel steps per device?")
    messages = model.bodies[0]["messages"]
    assert len(messages) == 2  # system and question only
    assert "SCHEMA\n\n" + ex.BLOCK_HEADER in messages[0]["content"]


# ---------------------------------------------------------------------------------------------
# The real split: the pool never holds an exam query.
# ---------------------------------------------------------------------------------------------


def real_halves():
    if not sql_exam.SPLIT_FILE.exists():
        pytest.skip("the split file is not made yet")
    return sql_exam.halves()


def test_the_real_pool_holds_no_exam_question():
    exam, solved, _ = real_halves()
    pool = ex.pool_from(solved)
    exam_names = {e.name for e in exam}
    assert len(pool) == len(solved) == 43
    assert not exam_names & {e.name for e in pool}
    assert not {e.sql for e in exam} & {e.sql for e in pool}
    exam_questions = [e.question for e in exam]
    assert not any(ex.same_question(q, e.question) for q in exam_questions for e in pool)


def test_on_the_real_exam_no_strategy_can_choose_an_exam_entry():
    exam, solved, _ = real_halves()
    pool, exam_names = ex.pool_from(solved), {e.name for e in exam}
    for entry in exam[:5]:
        for strategy in ("fixed", "random", "words"):
            chosen = ex.select(entry.question, pool, strategy, k=5)
            assert not exam_names & {c.example.name for c in chosen}


def test_the_most_similar_example_comes_last_next_to_the_question():
    chosen = ex.select("Funnel steps per device", POOL, "meaning", k=3, index=fake_index())
    assert chosen[0].example.name == "funnel_dev"  # select() gives the best first
    assert ex.pairs(chosen)[-1] == (chosen[0].example.question, chosen[0].example.sql)
