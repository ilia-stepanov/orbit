"""Which texts should the search compare: the questions, or the SQL of the examples?

Before the model writes anything, the "meaning" strategy of 'Examples that fit the question'
must find the solved examples that resemble a new question. This script measures, without the
language model, how often each way of searching finds examples from the question's own folder
(the same page of 'Questions in SQL', so the same pattern of SQL): a cheap stand-in for "a
useful example". It also measures the word-overlap search and pure chance.

How to run it, from the project folder (~/orbit); it loads the embedding model, about 1.5 GB,
on the graphics card you name (or the processor, slower):

    CUDA_VISIBLE_DEVICES=0 uv run python labs/111-examples-that-fit-the-question/embedding_forms.py

What this script does:
    1. It reads both halves of the library through the exam's split.
    2. For each way of searching it embeds the new questions and the pool's texts:
         question as query  -> pool question as document   (the form the product uses)
         question as query  -> pool question as query      (the instruction on both sides)
         question as document -> pool question as document (no instruction at all)
         question as query  -> pool SQL as document        (search over the SQL)
         question as query  -> pool question + SQL         (both in one text)
       "as query" means with the model card's instruction in front ('Embeddings: meaning as
       numbers'); "as document" means without.
    3. For every new question it takes the 1 and the 3 pool entries with the highest cosine
       and counts the share that come from the question's own folder. On the examples half
       (the development set) a question never counts itself (leave-one-out).
    4. It does the same with the word overlap of examples.pick_words(), and prints the share
       a random draw would give (chance).

Words used below:
    embedding   a list of numbers that stands for the meaning of a text
    cosine      how close two embeddings point (our vectors have length 1: their dot product)
    folder      one page of 'Questions in SQL' (sql/038-.../): one pattern of SQL
    leave-one-out  scoring each question against every other entry, never against itself
"""

import numpy as np

from orbit.retrieval.embeddings import Embedder
from orbit.text_to_sql import examples as ex


def same_folder_share(asked, pool, scores: np.ndarray, k: int) -> float:
    """The mean share of same-folder entries among the k best of each row of scores.

    In:  the asked questions and the pool (Examples), a matrix of scores (one row per asked
         question, one column per pool entry), and k.
    Out: a number from 0 to 1. An entry with the asked question's own name is never counted
         (leave-one-out on the examples half; on the exam no name is shared).
    """
    shares = []
    for i, q in enumerate(asked):
        row = scores[i].copy()
        for j, e in enumerate(pool):
            if e.name == q.name:
                row[j] = -np.inf  # never choose the question itself
        best = np.argsort(-row, kind="stable")[:k]
        shares.append(np.mean([pool[j].folder == q.folder for j in best]))
    return float(np.mean(shares))


def main() -> None:
    pool, exam = ex.load_pool_and_exam()
    embedder = Embedder(cache_file=None)  # no cache: every form is embedded fresh

    def embed(texts, kind):
        """Texts as "query" (instruction in front) or "document" (none); normalized rows."""
        if kind == "query":
            return embedder.embed_queries(texts)
        return embedder.embed_documents(texts)

    forms = [
        ("question as query -> question as document", "query", "document", "question"),
        ("question as query -> question as query", "query", "query", "question"),
        ("question as document -> question as document", "document", "document", "question"),
        ("question as query -> SQL as document", "query", "document", "sql"),
        ("question as query -> question + SQL as document", "query", "document", "both"),
    ]
    for half, asked in (("examples half (dev, leave-one-out)", pool), ("exam half", exam)):
        print(f"\n{half}: {len(asked)} questions, pool of {len(pool)}")
        print(f"  {'form':<50} {'same folder @1':>15} {'@3':>6}")
        for label, ask_kind, pool_kind, target in forms:
            texts = {
                "question": [e.question for e in pool],
                "sql": [e.sql for e in pool],
                "both": [e.question + "\n" + e.sql for e in pool],
            }[target]
            scores = embed([q.question for q in asked], ask_kind) @ embed(texts, pool_kind).T
            at1 = same_folder_share(asked, pool, scores, 1)
            at3 = same_folder_share(asked, pool, scores, 3)
            print(f"  {label:<50} {at1:>15.3f} {at3:>6.3f}")
        # Word overlap: the very choice of the product's "words" strategy (select() leaves
        # the question itself out and breaks ties as pick_words() does).
        at1, at3 = (
            float(np.mean([
                np.mean([c.example.folder == q.folder for c in ex.select(q.question, pool, "words", k)])
                for q in asked
            ]))
            for k in (1, 3)
        )  # fmt: skip
        print(f"  {'word overlap (examples.pick_words)':<50} {at1:>15.3f} {at3:>6.3f}")
        chance = np.mean(
            [
                sum(e.folder == q.folder for e in pool if e.name != q.name)
                / sum(e.name != q.name for e in pool)
                for q in asked
            ]
        )
        print(f"  {'chance (a random example)':<50} {chance:>15.3f} {chance:>6.3f}")


if __name__ == "__main__":
    main()
