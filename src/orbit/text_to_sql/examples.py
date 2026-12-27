"""Examples that fit the question: show the model a few solved questions that resemble the new one.

A solved example is a question about the shop together with its verified SQL, taken from the
EXAMPLES half of the question library (the half kept out of the exam by 'An exam made of your
own queries'). Before the model writes a query, we put k of them into the prompt, so it can
copy their patterns: how this shop counts people, how a funnel is built, where the clock
changes. Which k we choose is the question of this module.

How to run it, from the project folder (~/orbit). The commands read the library and the split;
"meaning" needs the embedding model (about 1.5 GB on a graphics card, or the processor) the
first time, then reads its vectors from the cache file:

    # the examples each way of choosing picks for one question
    CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.text_to_sql.examples show "How many orders were canceled each month?"
    CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.text_to_sql.examples show --strategy words --k 5 "..."

    # for every exam question: which examples were chosen, and how many come from the same
    # page of 'Questions in SQL' (the same folder); --half examples does the same for the
    # examples half, each question leaving itself out
    CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.text_to_sql.examples neighbors
    CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.text_to_sql.examples neighbors --half examples

    # how many tokens k examples add to every request
    uv run python -m orbit.text_to_sql.examples budget

From Python (what the exam's variants do):

    from orbit.text_to_sql.examples import pool_from, select
    from orbit.text_to_sql.generate import ask
    _, solved, _ = halves()                          # orbit.evals.sql_exam: the examples half
    chosen = select(question, pool_from(solved), "meaning", k=3)
    answer = ask(question, examples=[(c.example.question, c.example.sql) for c in chosen])

What this script does:
    1. THE POOL. It turns the entries of the examples half into Examples (name, folder,
       question, SQL). Only that half: an exam query never enters the pool, so the exam
       cannot be passed by copying its own answer.
    2. LEAVE ONE OUT. Before choosing, it removes from the pool every example whose question
       is the question being asked (same words, case and spaces ignored). On the exam this
       removes nothing. On the examples half, which is also our development set, it stops a
       question from seeing its own answer.
    3. CHOOSING k EXAMPLES, in one of four ways (strategies):
         fixed    the same k for every question: the shortest query of each folder, folders
                  in order (ranking, running totals, period comparisons, ...)
         random   k drawn at random, with a generator started from the seed and the
                  question, so the same question always gets the same draw
         words    the k whose questions share the most words with the new question, with
                  the word cutter of the handbook's keyword search (stop words removed)
         meaning  the k whose questions are closest in meaning: the cosine of their
                  embeddings (Qwen3-Embedding-0.6B), the search of 'Search by meaning in
                  NumPy'; the vectors are kept in data/text_to_sql/question-vectors.npz
       An optional `exclude_folder` removes the examples of one folder first: the experiment
       "what if the pool had no sibling of this question?".
    4. THE TEMPLATE. generate.ask(examples=...) writes the chosen pairs as earlier turns of
       the chat (the user asks the example's question, the assistant answers with its SQL),
       before the real question, the most similar example last (nearest to the question). examples_block() writes them instead as one section at the
       end of the system prompt, the other form the page measures.
    5. COMMANDS: show, neighbors (with the share of same-folder examples) and budget.

Words used below:
    few-shot example  a solved task shown in the prompt before the real one ("shot" = example)
    pool            the examples one may choose from: here the 43 entries of the examples half
    k               how many examples go into the prompt
    strategy        a way of choosing the k examples
    dynamic example selection  choosing the examples per question, instead of the same ones
    similarity search  finding the stored items closest to a new one by a score of likeness
    embedding       a list of numbers that stands for the meaning of a text
    cosine          the closeness of two embeddings' directions, from -1 to 1
    stop word       a very common word ("the", "how") that is left out when words are compared
    leave-one-out   asking each question with every other example, never with itself
    folder          one page of 'Questions in SQL' (sql/038-.../): one pattern of SQL
    sibling         an example from the same folder as the question
    prompt template the fixed text around the parts that change, filled in for each question
"""

import argparse
import random
import statistics
import sys
from dataclasses import dataclass
from pathlib import Path

from orbit.data.question_library import LibraryQuery
from orbit.data.shop_db import PROJECT
from orbit.retrieval.embeddings import MODEL_DIR, Embedder, cached_embed
from orbit.retrieval.keyword_search import words
from orbit.retrieval.vector_search import VectorIndex

# ---------------------------------------------------------------------------------------------
# The settings.
# ---------------------------------------------------------------------------------------------

STRATEGIES = ("fixed", "random", "words", "meaning")
DEFAULT_K = 3  # the page measures k = 1, 3 and 5; 3 is where it starts
SEED = 111  # the seed of the random strategy: the number of the iteration that made it

# The cache of the question vectors (git does not keep data/). The pool's questions are
# embedded as documents and the new question as a query (with the model card's instruction
# in front), the form that found same-folder neighbors at least as well as the others on the
# examples half (see the page, theory part 4).
VECTOR_FILE = PROJECT / "data" / "text_to_sql" / "question-vectors.npz"


# ---------------------------------------------------------------------------------------------
# 1. The pool.
# ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Example:
    """One solved example: the library entry's name, its folder (its pattern), the question
    and the verified SQL."""

    name: str
    folder: str
    question: str
    sql: str


@dataclass(frozen=True)
class Choice:
    """One chosen example and the score that chose it (cosine, shared words, or 0)."""

    example: Example
    score: float


def pool_from(entries: list[LibraryQuery]) -> list[Example]:
    """Turn library entries into Examples.

    In:  the entries of the EXAMPLES half (sql_exam.halves()[1], or ctx.examples in a
         variant). Never pass exam entries: the tests check that the exam's names stay out.
    Out: one Example per entry, in the same order.
    """
    return [Example(e.name, Path(e.source).parent.name, e.question, e.sql) for e in entries]


def same_question(a: str, b: str) -> bool:
    """True when two questions are the same words: case and spaces do not count."""
    return " ".join(a.lower().split()) == " ".join(b.lower().split())


def leave_one_out(question: str, pool: list[Example]) -> list[Example]:
    """The pool without the question itself (the rule of the development runs).

    In:  the question being asked and the pool.
    Out: every example whose question is not this question. On the exam the pool holds no
         exam question, so nothing is removed; on the examples half exactly one is.
    """
    return [e for e in pool if not same_question(e.question, question)]


# ---------------------------------------------------------------------------------------------
# 2. Four ways of choosing.
# ---------------------------------------------------------------------------------------------


def pick_fixed(pool: list[Example], k: int) -> list[Choice]:
    """The same k examples for every question.

    In:  the pool and k.
    Out: the shortest query of each folder, folders in name order, the first k of them. One
         per folder, so the k examples show k different patterns; the shortest, so they cost
         few tokens. With k = 3: one of ranking, one of running totals, one of comparing rows in time.
    """
    shortest: dict[str, Example] = {}
    for example in pool:
        best = shortest.get(example.folder)
        if best is None or len(example.sql) < len(best.sql):
            shortest[example.folder] = example
    return [Choice(shortest[folder], 0.0) for folder in sorted(shortest)][:k]


def pick_random(question: str, pool: list[Example], k: int, seed: int = SEED) -> list[Choice]:
    """k examples drawn at random, the same draw for the same question every time.

    random.Random(text) starts a generator from a text: the seed and the question together,
    so two runs give the same examples, and the draw of one question does not depend on the
    questions asked before it.
    """
    rng = random.Random(f"{seed}:{question}")
    return [Choice(e, 0.0) for e in rng.sample(pool, min(k, len(pool)))]


def shared_words(question: str, example: Example) -> int:
    """How many different search words the two questions share.

    words() is the cutter of the handbook's keyword search ('What RAG is, and the simplest
    one'): lower case, stop words removed, a final "s" cut. Example: "How many orders were
    canceled each month?" and "What was the cancellation rate of each day?" share no word
    ("canceled" is not "cancellation"); with "How many orders were placed each month?" they
    share "order" and "month": 2.
    """
    return len(set(words(question)) & set(words(example.question)))


def pick_words(question: str, pool: list[Example], k: int) -> list[Choice]:
    """The k examples whose questions share the most words with the question.

    Equal counts are ordered by the length of the example's question (fewer words first: a
    short question that shares 2 words is more about them than a long one), then by name, so
    the result is the same every run. Every word counts the same: a rare word such as
    "funnel" no more than "revenue" ('Keyword search from scratch: BM25' weighs them).
    """
    ranked = sorted(
        pool, key=lambda e: (-shared_words(question, e), len(words(e.question)), e.name)
    )
    return [Choice(e, float(shared_words(question, e))) for e in ranked[:k]]


class QuestionIndex:
    """The embeddings of questions, with a cache file, for the "meaning" strategy.

    The pool's questions are embedded as documents (no instruction), a new question as a
    query (the model card's instruction in front), both through cached_embed() of the
    embeddings module, so a question embedded once is never embedded again: a repeated exam
    loads no model at all.
    """

    def __init__(self, embedder=None, cache_file: Path | None = VECTOR_FILE):
        """In: an embedder with embed_queries, embed_documents and name (None: the real
        Embedder, loaded only when a vector is missing; the tests pass a fake), and the
        cache file (None: no cache)."""
        self.embedder = embedder
        self.cache_file = cache_file
        # The model's name is part of every cache key; reading it loads no model.
        self.name = embedder.name if embedder is not None else MODEL_DIR.name

    def _embedder(self):
        if self.embedder is None:
            self.embedder = Embedder(cache_file=None)  # our own cache file is used below
        return self.embedder

    def _vectors(self, texts: list[str], kind: str):
        """The vectors of texts embedded as "query" or "document", from the cache if there.
        The kind is part of the cache key: the same text has two different vectors."""
        embed = (
            (lambda ts: self._embedder().embed_queries(ts))
            if kind == "query"
            else (lambda ts: self._embedder().embed_documents(ts))
        )
        return cached_embed(texts, embed, self.cache_file, f"{self.name}:{kind}")

    def search(self, question: str, pool: list[Example], k: int) -> list[Choice]:
        """The k examples of the pool whose questions are closest in meaning to the question.

        Out: Choices with their cosine (1 = same direction), best first. VectorIndex is the
        brute-force search of 'Search by meaning in NumPy': one dot product per example.
        """
        if not pool or k <= 0:
            return []
        documents = self._vectors([e.question for e in pool], "document")
        query = self._vectors([question], "query")[0]
        index = VectorIndex(documents, list(pool))
        return [Choice(r.item, r.score) for r in index.search(query, k)]


_DEFAULT_INDEX: QuestionIndex | None = None


def default_index() -> QuestionIndex:
    """One QuestionIndex for the whole program (the model is loaded at most once)."""
    global _DEFAULT_INDEX
    if _DEFAULT_INDEX is None:
        _DEFAULT_INDEX = QuestionIndex()
    return _DEFAULT_INDEX


def select(
    question: str,
    pool: list[Example],
    strategy: str = "meaning",
    k: int = DEFAULT_K,
    *,
    index: QuestionIndex | None = None,
    seed: int = SEED,
    exclude_folder: str | None = None,
) -> list[Choice]:
    """Choose k solved examples for a question.

    In:  the question; the pool (Examples of the examples half); the strategy (fixed, random,
         words, meaning); k; the QuestionIndex for "meaning" (None: default_index()); the seed
         of "random"; and exclude_folder: a folder whose examples are left out (the "no
         sibling" experiment of the page; None: none).
    Out: at most k Choices, best first (for fixed and random, in their own order).
    The question itself is always left out first (leave_one_out), whatever the strategy.
    """
    if strategy not in STRATEGIES:
        raise ValueError(f"unknown strategy {strategy!r}; choose one of {STRATEGIES}")
    pool = leave_one_out(question, pool)
    if exclude_folder is not None:
        pool = [e for e in pool if e.folder != exclude_folder]
    if strategy == "fixed":
        return pick_fixed(pool, k)
    if strategy == "random":
        return pick_random(question, pool, k, seed)
    if strategy == "words":
        return pick_words(question, pool, k)
    return (index or default_index()).search(question, pool, k)


def pairs(chosen: list[Choice]) -> list[tuple[str, str]]:
    """The chosen examples as (question, SQL) pairs, the form generate.ask(examples=) takes.

    The order is turned around: the best example comes LAST, right before the real
    question, because models use what stands at the end of a long prompt best ('Lost in the
    Middle', on the page of 'The schema as context'). select() returns the best first.
    """
    return [(c.example.question, c.example.sql) for c in reversed(chosen)]


# ---------------------------------------------------------------------------------------------
# 3. The other template: the examples as a section of the system prompt.
# ---------------------------------------------------------------------------------------------

BLOCK_HEADER = (
    "Solved examples: questions about this shop with a verified query for each. Use them for "
    "the shop's patterns; the question you get may need a different query."
)


def examples_block(chosen: list[Choice]) -> str:
    """The chosen examples as one section of text, to go after the schema in the system
    prompt (generate.ask(context=schema + "\\n\\n" + block)).

    Out: the header, then for each example "Question: ..." and its SQL in a ```sql block,
    the best example last, as in pairs(). Empty text when nothing was chosen.
    """
    if not chosen:
        return ""
    parts = [BLOCK_HEADER]
    for question, sql in pairs(chosen):
        parts.append(f"Question: {question}\n```sql\n{sql}\n```")
    return "\n\n".join(parts)


# ---------------------------------------------------------------------------------------------
# 4. The commands.
# ---------------------------------------------------------------------------------------------


def load_pool_and_exam() -> tuple[list[Example], list[Example]]:
    """(the pool = examples half, the exam half as Examples), read through the exam's split,
    which refuses to run if the library changed."""
    from orbit.evals.sql_exam import halves

    exam, solved, _ = halves()
    return pool_from(solved), pool_from(exam)


def cmd_show(args) -> None:
    """Print the examples one strategy chooses for one question."""
    pool, _ = load_pool_and_exam()
    for c in select(args.question, pool, args.strategy, args.k):
        print(
            f"{c.score:6.3f}  {c.example.folder[:3]}  {c.example.name}\n        {c.example.question}"
        )
        if args.sql:
            print("        " + c.example.sql.replace("\n", "\n        "))


def cmd_neighbors(args) -> None:
    """For every question of a half, the examples each strategy chooses, and the share that
    come from the question's own folder; for "meaning", also the best cosine."""
    pool, exam = load_pool_and_exam()
    asked = pool if args.half == "examples" else exam
    strategies = args.strategies.split(",")
    same = {s: [] for s in strategies}
    best_cosines = []
    for q in asked:
        line = [f"{q.folder[:3]}  {q.name}"]
        for s in strategies:
            chosen = select(q.question, pool, s, args.k)
            assert all(c.example.name != q.name for c in chosen)  # leave-one-out holds
            hits = sum(c.example.folder == q.folder for c in chosen)
            same[s].append(hits / max(1, len(chosen)))
            folders = " ".join(c.example.folder[:3] for c in chosen)
            line.append(f"    {s:<8} {hits}/{len(chosen)} same folder  [{folders}]")
            if s == "meaning":
                best_cosines.append((chosen[0].score, q.name))
                line[-1] += f"  best cosine {chosen[0].score:.3f}"
        if args.verbose:
            print("\n".join(line))
    print(f"\n{len(asked)} questions of the {args.half} half, k = {args.k}, pool of {len(pool)}")
    for s in strategies:
        print(
            f"  {s:<8} share of chosen examples from the same folder: {statistics.mean(same[s]):.3f}"
        )
    if best_cosines:
        best_cosines.sort()
        print("  lowest best cosines (the questions with no close example):")
        for score, name in best_cosines[:5]:
            print(f"    {score:.3f}  {name}")
        print(f"  median best cosine {statistics.median(s for s, _ in best_cosines):.3f}")


def cmd_budget(args) -> None:
    """Tokens that k examples add to a request, counted with the Qwen3-8B tokenizer, over the
    exam's questions with the "meaning" choice, in the chat-turn form."""
    from orbit.text_to_sql.generate import example_turns
    from orbit.text_to_sql.schema_context import qwen_counter

    count = qwen_counter()
    pool, exam = load_pool_and_exam()
    sizes = [count(e.question) + count(e.sql) for e in pool]
    print(f"pool of {len(pool)}: question + SQL tokens per example, median "
          f"{statistics.median(sizes):.0f}, smallest {min(sizes)}, largest {max(sizes)}")  # fmt: skip
    for k in (1, 3, 5):
        for s in ("fixed", "meaning"):
            totals = []
            for q in exam:
                turns = example_turns(pairs(select(q.question, pool, s, k)))
                totals.append(sum(count(m["content"]) for m in turns))
            print(f"k={k} {s:<8} tokens added per request: median {statistics.median(totals):.0f}")


def main() -> None:
    """Read the command line and run the chosen command."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    show = sub.add_parser("show", help="the examples chosen for one question")
    show.add_argument("question")
    show.add_argument("--strategy", choices=STRATEGIES, default="meaning")
    show.add_argument("--k", type=int, default=DEFAULT_K)
    show.add_argument("--sql", action="store_true", help="print the examples' SQL too")
    near = sub.add_parser("neighbors", help="every question's examples, and same-folder shares")
    near.add_argument("--half", choices=["exam", "examples"], default="exam")
    near.add_argument("--k", type=int, default=DEFAULT_K)
    near.add_argument("--strategies", default="fixed,random,words,meaning")
    near.add_argument("--verbose", action="store_true", help="one block per question")
    sub.add_parser("budget", help="tokens that k examples add")
    args = parser.parse_args()
    {"show": cmd_show, "neighbors": cmd_neighbors, "budget": cmd_budget}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
