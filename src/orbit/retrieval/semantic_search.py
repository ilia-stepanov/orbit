"""Search Orbit's handbook by meaning: embed every page once, then find the pages closest to a
question. Compare it with the keyword search of 'What RAG is, and the simplest one'.

Run it (the embedding model needs about 1.5 GB on a graphics card; pick one that is free):

    # the five pages closest in meaning to one question, next to the keyword search's three
    CUDA_VISIBLE_DEVICES=1 uv run python -m orbit.retrieval.semantic_search search "How do I get my money back?"

    # every answerable question of evals/handbook_questions.json: is the right page first,
    # or in the top 3? By meaning and by keywords, side by side, and the time per question
    CUDA_VISIBLE_DEVICES=1 uv run python -m orbit.retrieval.semantic_search check-search
    CUDA_VISIBLE_DEVICES=1 uv run python -m orbit.retrieval.semantic_search check-search --query-prompt ""

    # with the model server running: the model answers from the page found by meaning
    CUDA_VISIBLE_DEVICES=1 uv run python -m orbit.retrieval.semantic_search --server http://127.0.0.1:8000 eval

What this file does:
    1. It embeds the text of every handbook page (no instruction in front; the vectors are
       kept in the cache file of embeddings.py, so this is done only once) and puts the
       vectors into a VectorIndex, the brute-force search of vector_search.py.
    2. For a question it embeds the question WITH the query instruction of the model card,
       and asks the index for the k closest pages.
    3. check-search runs this for every answerable question, runs the keyword search too,
       and prints both scores, the questions where each one wins, and the times.
    4. eval asks the model each question with the first page found by meaning, using the
       prompt and the automatic check of simple_rag.py, so its numbers sit next to 028's.

Words used below:
    embedding        a vector (list of numbers) that stands for the meaning of a text
    search by meaning  semantic search: rank pages by how close their embeddings are to
                     the question's embedding, not by shared words
    cosine           the closeness of two vectors' directions, from -1 to 1; our vectors
                     have length 1, so it is their dot product
    rank             the place of a page in the results: 1 is first
    top-k            the k results with the highest scores
"""

import argparse
import statistics
import time

from orbit.llm.client import ModelClient
from orbit.retrieval.embeddings import Embedder
from orbit.retrieval.handbook import Page, find_page, load_handbook
from orbit.retrieval.keyword_search import keyword_search
from orbit.retrieval.simple_rag import ask, build_messages, is_right, load_questions
from orbit.retrieval.vector_search import Result, VectorIndex


def build_page_index(pages: list[Page], embedder) -> VectorIndex:
    """Embed every page and put the vectors into an index.

    In:  the handbook pages, and an embedder (Embedder, or a fake with embed_documents).
    Out: a VectorIndex whose items are the page names, in the order of the pages.
    The whole text of each page is embedded, title included. Our longest page is 1,401
    tokens, far below the model's limit of 32,768. ('Chunking' cuts pages into pieces.)
    """
    vectors = embedder.embed_documents([page.text for page in pages])
    return VectorIndex(vectors, [page.name for page in pages])


def semantic_search(question: str, index: VectorIndex, embedder, k: int = 3) -> list[Result]:
    """The k pages closest in meaning to the question, best first.

    In:  the question, the index of the pages, the embedder that built it, and k.
    Out: a list of Results; result.item is the page name, result.score its cosine.
    """
    query = embedder.embed_queries([question])[0]  # one question in, one row out
    return index.search(query, k)


def rank_of(name: str, names: list[str]) -> int | None:
    """The place (1, 2, ...) of a page name in a list of results, or None if it is absent."""
    return names.index(name) + 1 if name in names else None


# ------------------------------------------------------------------ the commands


def cmd_search(question: str, pages: list[Page], embedder, k: int) -> None:
    """Print the k closest pages by meaning, then the keyword search's top three."""
    index = build_page_index(pages, embedder)
    print("By meaning (cosine):")
    for rank, result in enumerate(semantic_search(question, index, embedder, k), start=1):
        print(f"  {rank}. {result.item:34} {result.score:.3f}")
    print("By keywords (shared words):")
    for rank, hit in enumerate(keyword_search(question, pages, k=3), start=1):
        print(f"  {rank}. {hit.page.name:34} {hit.score}   words: {', '.join(hit.matched)}")


def cmd_check_search(pages: list[Page], embedder) -> None:
    """Every answerable question by meaning and by keywords: right page first, in the top 3.

    Prints one line per question (the rank of the right page in each search, and what each
    put first), the totals, the questions each search wins, the best cosine for answerable
    and unanswerable questions, and the times (medians over the questions).
    """
    started = time.perf_counter()
    index = build_page_index(pages, embedder)  # the first run embeds; later runs read the cache
    t_index = time.perf_counter() - started
    embedder.embed_queries(["warm-up"])  # the first call is slower (the card starts up)

    totals = {"meaning first": 0, "meaning top 3": 0, "keywords first": 0, "keywords top 3": 0}
    wins_meaning, wins_keywords, t_embed, t_search, best = [], [], [], [], {}
    for q in load_questions(kind=None):
        started = time.perf_counter()
        query = embedder.embed_queries([q["question"]])[0]
        t_embed.append(time.perf_counter() - started)
        started = time.perf_counter()
        results = index.search(query, k=3)
        t_search.append(time.perf_counter() - started)
        best.setdefault(q["kind"], []).append(results[0].score)
        if q["kind"] != "answerable":
            continue
        by_meaning = [r.item for r in results]
        by_keywords = [hit.page.name for hit in keyword_search(q["question"], pages, k=3)]
        r_m, r_k = rank_of(q["page"], by_meaning), rank_of(q["page"], by_keywords)
        totals["meaning first"] += r_m == 1
        totals["meaning top 3"] += r_m is not None
        totals["keywords first"] += r_k == 1
        totals["keywords top 3"] += r_k is not None
        if r_m == 1 and r_k != 1:
            wins_meaning.append(q["id"])
        if r_k == 1 and r_m != 1:
            wins_keywords.append(q["id"])
        print(
            f"{q['id']:2} right: {q['page']:30} meaning rank {r_m or '-'}  keywords rank "
            f"{r_k or '-'}   meaning first: {by_meaning[0]} ({results[0].score:.3f})"
        )
    n = sum(q["kind"] == "answerable" for q in load_questions(kind=None))
    print()
    for name, value in totals.items():
        print(f"{name:16} {value:2} of {n}")
    print(f"Only meaning puts the right page first: {wins_meaning or 'none'}")
    print(f"Only keywords put the right page first: {wins_keywords or 'none'}")
    for kind, scores in best.items():
        print(
            f"Best cosine, {kind} questions: median {statistics.median(scores):.3f}, "
            f"lowest {min(scores):.3f}, highest {max(scores):.3f}"
        )
    print(
        f"\nIndex of {len(index)} pages built in {t_index:.2f} s. Per question (median): "
        f"embedding {statistics.median(t_embed) * 1e3:.1f} ms, "
        f"search {statistics.median(t_search) * 1e6:.1f} µs"
    )


def cmd_eval(client: ModelClient, pages: list[Page], embedder) -> None:
    """The model answers every answerable question from the first page found by meaning.

    The same system message, prompt, greedy decoding and automatic check as 028's eval in
    simple_rag.py, so the result can be compared with its modes (search 27/30, page 30/30).
    """
    index = build_page_index(pages, embedder)
    ask(client, build_messages("Hi"), max_tokens=1)  # warm-up: the first request is slower
    right, tokens, seconds = 0, [], []
    for q in load_questions():
        top = semantic_search(q["question"], index, embedder, k=1)[0]
        answer = ask(client, build_messages(q["question"], [find_page(pages, top.item)]))
        ok = is_right(answer.text, q["must_contain"])
        right += ok
        tokens.append(answer.prompt_tokens)
        seconds.append(answer.seconds)
        short = answer.text.replace("\n", " ")[:120]
        print(f"{q['id']:2} {'RIGHT' if ok else 'wrong'} {top.item:30} {short}")
    n = len(load_questions())
    print(
        f"\nmeaning  {right}/{n} right, median prompt tokens {statistics.median(tokens):.0f}, "
        f"median seconds {statistics.median(seconds):.2f}"
    )


def main() -> None:
    """Read the command line and run the chosen command."""
    parser = argparse.ArgumentParser(description="Search Orbit's handbook by meaning.")
    parser.add_argument("--server", default=None, help="the model server (default: port 8000)")
    parser.add_argument(
        "--query-prompt",
        default=None,
        help="the instruction in front of questions; default: the model card's; '' for none",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    find = commands.add_parser("search", help="the closest pages for one question")
    find.add_argument("question")
    find.add_argument("--k", type=int, default=5, help="how many pages to show")
    commands.add_parser("check-search", help="both searches on every question")
    commands.add_parser("eval", help="the model answers from the page found by meaning")
    args = parser.parse_args()

    pages = load_handbook()
    embedder = Embedder(query_prompt=args.query_prompt)
    if args.command == "search":
        return cmd_search(args.question, pages, embedder, args.k)
    if args.command == "check-search":
        return cmd_check_search(pages, embedder)
    client = ModelClient(server=args.server) if args.server else ModelClient()
    return cmd_eval(client, pages, embedder)


if __name__ == "__main__":
    main()
