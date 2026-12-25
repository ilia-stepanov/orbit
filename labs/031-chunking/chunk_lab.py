"""The chunking lab: which way of cutting the handbook lets the search find the answer?

Run it from the project folder:

    # every chunking setting, with keyword search only: no model, no graphics card, seconds
    uv run python labs/031-chunking/chunk_lab.py measure --no-embed

    # the same, plus search by meaning with Qwen3-Embedding-0.6B on graphics card 4
    CUDA_VISIBLE_DEVICES=4 uv run python labs/031-chunking/chunk_lab.py measure

    # one question under three settings: where the cut falls, and what the search returns
    CUDA_VISIBLE_DEVICES=4 uv run python labs/031-chunking/chunk_lab.py case 20

    # answers of Qwen3-8B from the top 5 chunks (needs the model server, here on port 8064)
    CUDA_VISIBLE_DEVICES=4 uv run python labs/031-chunking/chunk_lab.py answers --server http://127.0.0.1:8064

What this script does:
    1. It loads the handbook and the 30 answerable questions of evals/handbook_questions.json.
    2. It cuts the handbook in many ways (the SETTINGS below): whole pages, fixed-size chunks
       of 64, 128, 256 and 512 tokens with and without overlap, and chunks by headings with a
       size cap, with and without the heading path added to the text.
    3. For every setting and every question it ranks all chunks two ways: with the keyword
       search of 'What RAG is, and the simplest one' (shared words), and by meaning (the
       closest embeddings).
    4. It counts, for each setting: how many chunks there are; how often a chunk of the right
       page is among the first 3 and the first 5 results; how often one of the first 5 chunks
       comes from the right page AND contains the answer (the check of the question set); and
       how many tokens the first 5 chunks would add to a prompt.
    5. The command "answers" sends the first 5 chunks to the model and checks its answers.

Words used below:
    chunk        one piece of a handbook page (see src/orbit/retrieval/chunking.py)
    setting      one way of chunking: a strategy, a size, an overlap, headings or not
    embedding    a list of numbers that stands for the meaning of a text; texts with a
                 similar meaning get lists that point in a similar direction
    cosine similarity  how closely two embeddings point the same way: 1 means the same
                 direction. With embeddings of length 1 it is their dot product
    query prompt the instruction that Qwen3-Embedding wants in front of a question (its model
                 card: "Instruct: Given a web search query, retrieve relevant passages that
                 answer the query\\nQuery:"); the chunks get no instruction
    top-k        the k best-ranked results
    page@3       a chunk of the right page is among the first 3 results
    answer@5     one of the first 5 chunks is from the right page and passes the question's
                 check (holds every required number or phrase)
"""

import argparse
import re
import statistics
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from orbit.retrieval.chunking import Chunk, chunk_pages, fixed_size_chunks, qwen_token_spans
from orbit.retrieval.handbook import Page, find_page, load_handbook
from orbit.retrieval.keyword_search import score_page, words
from orbit.retrieval.simple_rag import ask, build_messages, is_right, load_questions

EMBEDDING_MODEL = Path.home() / "models" / "Qwen3-Embedding-0.6B"


@dataclass(frozen=True)
class Setting:
    """One way of chunking the handbook.

    name      the label in the tables, such as "fixed 128 / 19"
    strategy  "page" (one chunk per page body), "fixed" or "sections"
    size      the chunk size (fixed) or the size cap (sections), in tokens
    overlap   shared tokens between neighbouring fixed-size chunks
    headings  whether the search reads the heading path in front of each chunk
    """

    name: str
    strategy: str
    size: int = 0
    overlap: int = 0
    headings: bool = False


def overlap_for(size: int) -> int:
    """15% of the chunk size, rounded: 64 -> 10, 128 -> 19, 256 -> 38, 512 -> 77."""
    return round(size * 0.15)


SETTINGS = (
    [Setting("whole pages", "page")]
    + [
        Setting(f"fixed {size} / {overlap}", "fixed", size, overlap)
        for size in (64, 128, 256, 512)
        for overlap in (0, overlap_for(size))
    ]
    + [Setting(f"sections cap {cap}", "sections", cap) for cap in (128, 256, 512)]
    + [Setting(f"sections cap {cap} + headings", "sections", cap, 0, True) for cap in (128, 256)]
    + [Setting("sections cap 512 + headings", "sections", 512, 0, True)]
    + [Setting("fixed 128 / 19 + headings", "fixed", 128, 19, True)]
)


def make_chunks(setting: Setting, pages: list[Page], spans) -> list[Chunk]:
    """Cut every page with one setting. "page" is a fixed window larger than any page."""
    if setting.strategy == "page":
        return [c for p in pages for c in fixed_size_chunks(p, 100_000, 0, spans)]
    return chunk_pages(pages, setting.strategy, setting.size, setting.overlap, spans)


# ------------------------------------------------------------------ the two searches


def keyword_ranking(question: str, chunks: list[Chunk], headings: bool) -> list[int]:
    """The chunks ranked by the keyword search of 'What RAG is, and the simplest one'.

    In:  the question, the chunks, and whether the heading path is part of each chunk's text.
    Out: the positions of the chunks in the list, best first. Each chunk is wrapped as a Page
         (name = its id, title = the page title, text = what the search reads), so the score
         is the same as before: shared words, plus one for each shared word in the title.
         Chunks with score 0 go last; ties are ordered by the chunk id.
    """
    question_words = set(words(question))
    scores = []
    for i, chunk in enumerate(chunks):
        as_page = Page(name=chunk.id, title=chunk.title, text=chunk.search_text(headings))
        scores.append((-score_page(question_words, as_page).score, chunk.id, i))
    return [i for _, _, i in sorted(scores)]


class MeaningSearch:
    """Search by meaning with Qwen3-Embedding-0.6B, loaded once.

    It needs a graphics card; CUDA_VISIBLE_DEVICES chooses which one. fp16 (16-bit numbers)
    halves the memory, and the V100 supports it (it has no bf16).
    """

    def __init__(self, folder: Path = EMBEDDING_MODEL):
        import torch  # imported here: "measure --no-embed" needs neither of them
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(
            str(folder), device="cuda", model_kwargs={"torch_dtype": torch.float16}
        )

    def embed(self, texts: list[str], query: bool = False) -> np.ndarray:
        """Embeddings of the texts, one row each, scaled to length 1.

        prompt_name="query" puts the model card's instruction in front of each question;
        normalize_embeddings=True scales every row to length 1, so a dot product of two rows
        is their cosine similarity.
        """
        return self.model.encode(
            texts,
            prompt_name="query" if query else None,
            normalize_embeddings=True,
            batch_size=16,
            convert_to_numpy=True,
        )

    def rankings(self, questions: list[str], chunks: list[Chunk], headings: bool):
        """For every question, the chunk positions ordered from most to least similar."""
        doc = self.embed([c.search_text(headings) for c in chunks])
        q = self.embed(questions, query=True)
        similarity = q @ doc.T  # one row per question, one column per chunk
        return [list(np.argsort(-row, kind="stable")) for row in similarity]


# ------------------------------------------------------------------ the measurement


def pages_of(ranking: list[int], chunks: list[Chunk], k: int) -> list[str]:
    """The page names of the first k chunks of a ranking (a page may appear twice)."""
    return [chunks[i].page for i in ranking[:k]]


def answer_found(ranking, chunks, question: dict, k: int = 5) -> bool:
    """Is one of the first k chunks from the right page, and does it hold the answer?"""
    return any(
        chunks[i].page == question["page"] and is_right(chunks[i].text, question["must_contain"])
        for i in ranking[:k]
    )


# A sentence ends at ".", "!" or "?" followed by a space; a line of a table or a list ends
# at the end of its line. These are the "rules" whose cutting we look for.
SENTENCE_END = re.compile(r"(?<=[.!?])\s+|\n")


def rule_spans(page: Page, must_contain: list[str]) -> list[tuple[int, int]]:
    """Where the answer's sentence sits in the page: (start, end) of every sentence that
    passes the question's check by itself, such as "**Since 1 March 2026, a change-of-mind
    return costs R$ 19.90**, taken from the refund." for the question about the return fee."""
    spans, start = [], 0
    for match in [*SENTENCE_END.finditer(page.text), None]:
        end = match.start() if match else len(page.text)
        if is_right(page.text[start:end], must_contain):
            spans.append((start, end))
        start = match.end() if match else end
    return spans


def rule_kept_whole(chunks: list[Chunk], page: Page, question: dict) -> bool:
    """Does at least one chunk hold a whole sentence that answers the question? False means
    every such sentence was cut by a chunk boundary."""
    mine = [c for c in chunks if c.page == page.name]
    return any(
        c.start <= a and b <= c.end
        for a, b in rule_spans(page, question["must_contain"])
        for c in mine
    )


def top_tokens(ranking, chunks, spans, headings: bool, k: int = 5) -> int:
    """How many tokens the first k chunks add to a prompt (the text the search read)."""
    return sum(len(spans(chunks[i].search_text(headings))) for i in ranking[:k])


def summarize(rankings, chunks, questions, spans, headings) -> dict:
    """The numbers of one setting and one search, over all questions."""
    return {
        "page@1": sum(q["page"] in pages_of(r, chunks, 1) for r, q in zip(rankings, questions)),
        "page@3": sum(q["page"] in pages_of(r, chunks, 3) for r, q in zip(rankings, questions)),
        "page@5": sum(q["page"] in pages_of(r, chunks, 5) for r, q in zip(rankings, questions)),
        "answer@5": sum(answer_found(r, chunks, q) for r, q in zip(rankings, questions)),
        "tokens@5": statistics.median(top_tokens(r, chunks, spans, headings) for r in rankings),
    }


def cmd_measure(embed: bool) -> None:
    """Print one table row per setting: chunk counts, then each search's numbers."""
    pages, spans = load_handbook(), qwen_token_spans()
    questions = load_questions()
    texts = [q["question"] for q in questions]
    meaning = MeaningSearch() if embed else None
    n = len(questions)
    print(f"{n} questions. page@k: right page among the first k chunks; answer@5: a chunk of")
    print("the right page that holds the answer is among the first 5; tokens@5: median tokens")
    print("of the first 5 chunks; whole: questions whose answer sentence sits whole in a chunk.\n")
    head = f"{'setting':32}{'chunks':>7}{'median tok':>11}{'whole':>6}"
    for search in ["keyword"] + (["meaning"] if embed else []):
        head += f" | {search[:4]} p@1 p@3 p@5 ans@5 tok@5"
    print(head)
    for setting in SETTINGS:
        chunks = make_chunks(setting, pages, spans)
        whole = sum(rule_kept_whole(chunks, find_page(pages, q["page"]), q) for q in questions)
        sizes = statistics.median(c.tokens for c in chunks)
        line = f"{setting.name:32}{len(chunks):>7}{sizes:>11.0f}{whole:>6}"
        searches = [[keyword_ranking(t, chunks, setting.headings) for t in texts]]
        if meaning:
            searches.append(meaning.rankings(texts, chunks, setting.headings))
        for rankings in searches:
            s = summarize(rankings, chunks, questions, spans, setting.headings)
            line += (
                f" |     {s['page@1']:>4}{s['page@3']:>4}{s['page@5']:>4}"
                f"{s['answer@5']:>6}{s['tokens@5']:>6.0f}"
            )
        print(line, flush=True)


def cmd_case(question_id: int, names: list[str], embed: bool) -> None:
    """Show, for one question, the chunks that hold its answer and what each search returns."""
    pages, spans = load_handbook(), qwen_token_spans()
    question = next(q for q in load_questions() if q["id"] == question_id)
    meaning = MeaningSearch() if embed else None
    print(f"Q{question_id}: {question['question']}\nRight page: {question['page']}; ")
    print(f"answer: {question['answer']}; check: {question['must_contain']}\n")
    for setting in (s for s in SETTINGS if s.name in names):
        chunks = make_chunks(setting, pages, spans)
        print(f"================ {setting.name}: {len(chunks)} chunks")
        for c in chunks:
            if c.page == question["page"] and any(
                is_right(c.text, [entry]) for entry in question["must_contain"]
            ):
                mark = "WHOLE ANSWER" if is_right(c.text, question["must_contain"]) else "part"
                print(f"--- {c.id} ({c.tokens} tokens, {mark}) {' > '.join(c.headings)}")
                print(c.text, "\n")
        rankings = {"keyword": keyword_ranking(question["question"], chunks, setting.headings)}
        if meaning:
            rankings["meaning"] = meaning.rankings(
                [question["question"]], chunks, setting.headings
            )[0]
        for search, ranking in rankings.items():
            top = ", ".join(chunks[i].id for i in ranking[:5])
            found = "yes" if answer_found(ranking, chunks, question) else "NO"
            print(f"{search} top 5: {top}  -> answer in the top 5: {found}")
        print()


def cmd_answers(server: str, names: list[str]) -> None:
    """Search by meaning, paste the first 5 chunks, and check Qwen3-8B's answers."""
    from orbit.llm.client import ModelClient

    pages, spans = load_handbook(), qwen_token_spans()
    questions = load_questions()
    meaning = MeaningSearch()
    client = ModelClient(server=server)
    ask(client, build_messages("Hi"), max_tokens=1)  # warm-up, not counted
    print(f"{'setting':32}{'right':>7}{'median prompt tokens':>22}{'median s':>10}")
    for setting in (s for s in SETTINGS if s.name in names):
        chunks = make_chunks(setting, pages, spans)
        rankings = meaning.rankings([q["question"] for q in questions], chunks, setting.headings)
        right, tokens, seconds = 0, [], []
        for q, ranking in zip(questions, rankings):
            # each chunk is shown as a "page" named by its id, inside <page name="..."> tags
            shown = [
                Page(
                    name=chunks[i].id,
                    title=chunks[i].title,
                    text=chunks[i].search_text(setting.headings),
                )
                for i in ranking[:5]
            ]
            answer = ask(client, build_messages(q["question"], shown))
            ok = is_right(answer.text, q["must_contain"])
            right += ok
            tokens.append(answer.prompt_tokens)
            seconds.append(answer.seconds)
            if not ok:
                print(f"   wrong Q{q['id']}: {answer.text[:120]!r}", file=sys.stderr)
        print(
            f"{setting.name:32}{f'{right}/{len(questions)}':>7}"
            f"{statistics.median(tokens):>22.0f}{statistics.median(seconds):>10.2f}",
            flush=True,
        )


def main() -> None:
    """Read the command line and run the chosen command."""
    parser = argparse.ArgumentParser(description="The chunking lab of iteration 031.")
    commands = parser.add_subparsers(dest="command", required=True)
    m = commands.add_parser("measure", help="every setting, both searches")
    m.add_argument("--no-embed", action="store_true", help="keyword search only, no GPU")
    c = commands.add_parser("case", help="one question under a few settings")
    c.add_argument("question", type=int)
    c.add_argument("--settings", default="fixed 64 / 0,fixed 64 / 10,sections cap 256")
    c.add_argument("--no-embed", action="store_true")
    a = commands.add_parser("answers", help="Qwen3-8B answers from the top 5 chunks")
    a.add_argument("--server", default="http://127.0.0.1:8000")
    a.add_argument(
        "--settings", default="whole pages,fixed 64 / 0,fixed 128 / 19,sections cap 256 + headings"
    )
    args = parser.parse_args()
    if args.command == "measure":
        return cmd_measure(embed=not args.no_embed)
    if args.command == "case":
        return cmd_case(args.question, args.settings.split(","), embed=not args.no_embed)
    return cmd_answers(args.server, args.settings.split(","))


if __name__ == "__main__":
    main()
