"""The simplest RAG: find a handbook page, paste it into the prompt, and let the model answer.

Run it with the model server running (src/orbit/serving/llm_server.py):

    # one question, four ways: no page, the page the search picks, the right page, everything
    uv run python -m orbit.retrieval.simple_rag ask "My blender arrived broken. How many days do I have to report it?"

    # only the search, no model and no graphics card needed
    uv run python -m orbit.retrieval.simple_rag search "How many days do I have to pay a boleto?"

    # the measurement of the page: every answerable question of evals/handbook_questions.json
    uv run python -m orbit.retrieval.simple_rag eval
    uv run python -m orbit.retrieval.simple_rag eval --modes search      # one mode only
    uv run python -m orbit.retrieval.simple_rag check-search             # the search alone

Add --server http://127.0.0.1:8061 (before the command name) to use a server at another port.

What this file does:
    1. It builds the messages for the model in one of four modes:
         none    the question alone: the model can only use what it learned in training
         page    the question with the page that holds the answer (we know it from the
                 question set): the best that one page can do
         search  the question with the page that the keyword search ranked first: a real RAG
         all     the question with the whole handbook: no search at all (long context)
    2. It sends them to the model server through ModelClient, the client of 'A client that
       survives errors', which waits a limited time and tries again when the server fails.
    3. It checks each answer against the right answer, with a simple automatic rule: every
       required number or phrase must appear in the answer.
    4. For the measurement it counts the right answers in each mode, and takes the median
       number of prompt tokens and the median time to answer.

Words used below:
    RAG        retrieval-augmented generation: first find (retrieve) the text that holds the
               answer, then let the model write (generate) the answer from it
    context    the text the model reads before it answers: here, the handbook pages
    grounding  giving the model the true facts in its prompt, so that it answers from them
    prompt     everything the model reads: the system message, the pages and the question
    token      a small piece of text (a word or a part of one) that the model reads as a unit
    median     the middle value when the values are sorted: half are smaller, half larger.
               One slow answer moves the average a lot, the median hardly at all.
    mode       one of the four ways above of building the prompt
"""

import argparse
import json
import re
import statistics
import time
from dataclasses import dataclass
from pathlib import Path

from orbit.llm.client import ModelClient
from orbit.retrieval.handbook import Page, find_page, load_handbook, whole_handbook
from orbit.retrieval.keyword_search import keyword_search

# The question set: three folders up from this file is the project folder.
QUESTIONS_FILE = Path(__file__).resolve().parents[3] / "evals" / "handbook_questions.json"

MODES = ("none", "search", "page", "all")

# The same short system message in every mode, so that the only difference between the
# modes is the context. It does NOT forbid guessing: this page wants to see what the model
# does on its own. ('Grounded answers and citations' adds the rules that make it honest.)
SYSTEM = (
    "You are the customer support assistant of Orbit, a company with an online shop in "
    "Brazil and a ride service in New York. Answer the question in one to three sentences."
)


# ------------------------------------------------------------------ building the prompt


def build_messages(question: str, pages: list[Page] | None = None) -> list[dict]:
    """The messages for one question, with or without handbook pages.

    In:  the question, and the pages to show the model (None or [] for no pages).
    Out: a list of two messages: the system message and the user message. With pages, the
         user message holds them first, each inside <page name="..."> ... </page> tags (the
         delimiters of 'Prompting techniques', which show where each page starts and ends),
         and then the question.
    """
    if not pages:
        user = question
    else:
        context = whole_handbook(pages)  # the pages glued together, each in its own tags
        user = (
            f"Here are pages from Orbit's handbook:\n\n{context}\n\n"
            f"Answer from the handbook pages above.\nQuestion: {question}"
        )
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]


def context_for(mode: str, question: dict, pages: list[Page]) -> list[Page]:
    """The pages to show the model in one mode.

    In:  the mode, one question from the question set (a dict with "question" and "page"),
         and all the handbook pages.
    Out: the list of pages: none, the right one, the search's first result, or all of them.
    """
    if mode == "none":
        return []
    if mode == "page":
        return [find_page(pages, question["page"])]
    if mode == "search":
        hits = keyword_search(question["question"], pages, k=1)
        return [hits[0].page] if hits else []  # no word in common: no page at all
    if mode == "all":
        return pages
    raise ValueError(f"Unknown mode {mode!r}; the modes are {MODES}")


# ------------------------------------------------------------------ asking the model


@dataclass
class Answer:
    """One answer of the model and its numbers."""

    text: str  # what the model wrote
    prompt_tokens: int  # how many tokens the model read (from the server's "usage")
    seconds: float  # how long the request took, from sending to the whole answer


def ask(client: ModelClient, messages: list[dict], max_tokens: int = 200) -> Answer:
    """Send the messages to the model server and time the answer.

    In:  the client (ModelClient, or anything with the same post(path, body) method), the
         messages, and the longest answer allowed, in tokens.
    Out: an Answer.
    temperature=0 means greedy decoding: the model always takes its most likely next token,
    so the same question gives the same answer, and the modes can be compared fairly.
    """
    body = {"messages": messages, "max_tokens": max_tokens, "temperature": 0}
    started = time.perf_counter()  # a precise clock for measuring durations
    reply = client.post("/v1/chat/completions", body)
    seconds = time.perf_counter() - started
    return Answer(
        text=reply["choices"][0]["message"]["content"].strip(),
        prompt_tokens=reply["usage"]["prompt_tokens"],
        seconds=seconds,
    )


# ------------------------------------------------------------------ checking an answer


def contains(text: str, phrase: str) -> bool:
    """Is the phrase in the text as a whole word or number?

    In:  the answer and one phrase, such as "3" or "19.90".
    Out: True if it appears, ignoring upper and lower case, and not as a part of a longer
         number or word: "3" is found in "within 3 days" but not in "30 days" or "13", and
         "500" is not found in "R$ 1,500" or "1.500" (a whole-number match).
    """
    # (?<![0-9a-z]) and (?![0-9a-z]): no letter or digit right before or after the phrase.
    # (?<![0-9][.,]) and (?![.,][0-9]): no digit with a separator before or after it either,
    # so the phrase is not the tail or the head of a longer number ("1,500", "500.75").
    # re.escape makes characters such as "." and "$" mean themselves, not regex commands.
    pattern = (
        r"(?<![0-9a-z])(?<![0-9][.,])" + re.escape(phrase.lower()) + r"(?![0-9a-z])(?![.,][0-9])"
    )
    return re.search(pattern, text.lower()) is not None


def is_right(text: str, must_contain: list[str]) -> bool:
    """Check an answer with the question's rule.

    In:  the answer, and the question's "must_contain": a list of entries, each entry one or
         more accepted spellings separated by "|", such as ["19.90|19,90"].
    Out: True when every entry has at least one spelling in the answer.
    This is a rough check: it can miss a right answer written another way, and it accepts a
    wrong answer that happens to contain the number. Read the answers too. 'Answer scores'
    and 'A model as the grader' build better checks.
    """
    return all(any(contains(text, s) for s in entry.split("|")) for entry in must_contain)


def load_questions(path: Path = QUESTIONS_FILE, kind: str | None = "answerable") -> list[dict]:
    """The questions of the question set.

    In:  the file, and which kind to keep ("answerable", "unanswerable", or None for all).
    Out: a list of dicts with "id", "question", "answer", "page", "must_contain" and more.
    """
    questions = json.loads(path.read_text(encoding="utf-8"))["questions"]
    return [q for q in questions if kind is None or q["kind"] == kind]


# ------------------------------------------------------------------ the commands


def cmd_search(question: str, pages: list[Page]) -> None:
    """Print the top three pages for a question, with their scores and matched words."""
    hits = keyword_search(question, pages, k=3)
    if not hits:
        print("No page shares a word with the question.")
    for rank, hit in enumerate(hits, start=1):
        print(f"{rank}. {hit.page.name:34} score {hit.score:2}   words: {', '.join(hit.matched)}")


def cmd_check_search(pages: list[Page]) -> None:
    """For every answerable question: is the right page the search's first result?"""
    questions = load_questions()
    first = in_top3 = 0
    for q in questions:
        hits = keyword_search(q["question"], pages, k=3)
        names = [hit.page.name for hit in hits]
        first += bool(names) and names[0] == q["page"]
        in_top3 += q["page"] in names
        mark = "ok  " if names and names[0] == q["page"] else "MISS"
        found = ", ".join(f"{hit.page.name} ({hit.score})" for hit in hits)
        print(f"{q['id']:2} {mark} right: {q['page']:34} found: {found}")
    n = len(questions)
    print(f"\nRight page first: {first} of {n}. Right page in the top 3: {in_top3} of {n}.")


def cmd_ask(client: ModelClient, question: str, pages: list[Page], page_name: str | None):
    """Ask one question in every mode and print the answers. With --page, the 'page' mode
    uses that page; without it, the 'page' mode is skipped (we do not know the right page)."""
    item = {"question": question, "page": page_name}
    for mode in MODES:
        if mode == "page" and page_name is None:
            continue
        context = context_for(mode, item, pages)
        answer = ask(client, build_messages(question, context))
        names = ", ".join(p.name for p in context) if mode != "all" else "all pages"
        print(
            f"--- {mode} ({names or 'no page'}): {answer.prompt_tokens} prompt tokens, "
            f"{answer.seconds:.1f} s"
        )
        print(answer.text, "\n")


def cmd_eval(client: ModelClient, pages: list[Page], modes: list[str]) -> None:
    """The measurement: every answerable question in every chosen mode.

    Prints one line per question and mode (right or wrong, tokens, seconds, the answer), then
    a summary table: right answers out of N, median prompt tokens, median seconds per answer.
    """
    questions = load_questions()
    # A warm-up request of one token first, as in 'Serve the model as an API': the very first
    # request after the server starts is slower, and it should not count in the times.
    ask(client, build_messages("Hi"), max_tokens=1)
    results = {mode: [] for mode in modes}  # mode -> list of (right?, Answer)
    for q in questions:
        for mode in modes:
            answer = ask(client, build_messages(q["question"], context_for(mode, q, pages)))
            right = is_right(answer.text, q["must_contain"])
            results[mode].append((right, answer))
            short = answer.text.replace("\n", " ")[:150]
            print(
                f"{q['id']:2} {mode:6} {'RIGHT' if right else 'wrong'} "
                f"{answer.prompt_tokens:6} tok {answer.seconds:5.1f} s  {short}"
            )
        print(f"   expected: {q['answer']}\n")
    n = len(questions)
    print(f"{'mode':8}{'right':>10}{'median prompt tokens':>24}{'median seconds':>18}")
    for mode in modes:
        right = sum(r for r, _ in results[mode])
        tokens = statistics.median(a.prompt_tokens for _, a in results[mode])
        seconds = statistics.median(a.seconds for _, a in results[mode])
        print(f"{mode:8}{f'{right}/{n}':>10}{tokens:>24.0f}{seconds:>18.2f}")


def main() -> None:
    """Read the command line and run the chosen command."""
    parser = argparse.ArgumentParser(description="The simplest RAG over Orbit's handbook.")
    parser.add_argument("--server", default=None, help="the model server (default: port 8000)")
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("ask", help="one question in every mode")
    one.add_argument("question")
    one.add_argument("--page", default=None, help="the right page, e.g. warranty.md")
    find = commands.add_parser("search", help="only the keyword search, no model")
    find.add_argument("question")
    commands.add_parser("check-search", help="the search on every question, no model")
    run = commands.add_parser("eval", help="every answerable question in every mode")
    run.add_argument("--modes", default=",".join(MODES), help="e.g. none,search")
    args = parser.parse_args()

    pages = load_handbook()
    if args.command == "search":
        return cmd_search(args.question, pages)
    if args.command == "check-search":
        return cmd_check_search(pages)
    # The other two commands need the model server. ModelClient() uses port 8000.
    client = ModelClient(server=args.server) if args.server else ModelClient()
    if args.command == "ask":
        return cmd_ask(client, args.question, pages, args.page)
    return cmd_eval(client, pages, args.modes.split(","))


if __name__ == "__main__":
    main()
