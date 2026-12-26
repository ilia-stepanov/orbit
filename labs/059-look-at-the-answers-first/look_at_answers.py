"""Look at the answers first: run fifty questions, read every answer with its trace, note the bad ones, count the groups.

Run it from the project folder. The model server must be running (see 'Serve the model as an
API'); pick a free graphics card with CUDA_VISIBLE_DEVICES for the embedding model.

    # 1. ask the fifty questions through the product's pipeline (its default setting 10/1000
    #    and the grounded prompt); write answers.json and the traces into traces.jsonl, both
    #    next to this file (about 2 minutes)
    CUDA_VISIBLE_DEVICES=1 uv run python labs/059-look-at-the-answers-first/look_at_answers.py ask
    # the same with a model server at another port (the option comes before the command)
    CUDA_VISIBLE_DEVICES=1 uv run python labs/059-look-at-the-answers-first/look_at_answers.py --server http://127.0.0.1:8059 ask

    # 2. read one answer with its trace (no model, no graphics card)
    uv run python labs/059-look-at-the-answers-first/look_at_answers.py show 31

    # 3. page through the answers and type a note for each bad one (open coding); the notes
    #    are saved after every answer, so you can stop with q and go on later
    uv run python labs/059-look-at-the-answers-first/look_at_answers.py --notes my_notes.json read --start 45

    # 4. give each note a group, its failure mode (axial coding), one note at a time
    uv run python labs/059-look-at-the-answers-first/look_at_answers.py --notes my_notes.json group

    # 5. count the groups, and what each one says to measure; with the default notes file
    #    (notes.json, the worked example of the page) it also writes results.md
    uv run python labs/059-look-at-the-answers-first/look_at_answers.py count

What this script does:
    1. It puts together the fifty questions: 24 from evals/handbook_questions.json (every
       second answerable question, ids 1, 3, ..., 29, and the last nine unanswerable ones,
       ids 34 to 42), all 20 hard questions of labs/035-why-rag-fails/questions.json, and the
       6 new customer messages of new_questions.json. Each one gets a lab number, 1 to 50.
    2. "ask" builds the pipeline of the product exactly as the "ask" command of
       src/orbit/retrieval/pipeline.py does (the same index, the 10 best chunks within 1,000
       tokens, the grounded prompt, Qwen3-8B at temperature 0) and asks every question once.
       The pipeline writes one TRACE per answer into traces.jsonl, in the format of the
       product's log data/rag/answers.jsonl (every retrieved chunk with its rank, its score
       and whether it went into the prompt). This script also saves answers.json: the same
       trace, plus each chunk's label and text and whether the answer cited it, so that
       reading needs no model and no index.
    3. "show" and "read" print one answer the way a person needs to judge it: the question,
       the reference answer (what the handbook says), the answer, and the chunks the model
       read, best first, with the ones it cited marked. "read" then asks: good or bad? and
       for a bad one, a short note in your own words. That is OPEN CODING: no list of
       categories yet, only what you see.
    4. "group" shows each note and lets you name its group, reusing a group you named before
       or making a new one. That is AXIAL CODING: the groups come out of the notes.
    5. "count" counts the bad answers per group, biggest first, and prints what each group
       says to measure (the "modes" part of the notes file), and how often a rough automatic
       check (does the answer contain the required numbers?) agreed with the reading.

Words used below:
    RAG            retrieval-augmented generation: find the text that holds the answer first,
                   then let the model write the answer from it
    pipeline       the chain of steps from a question to an answer: search, budget, prompt, model
    chunk          one piece of a handbook page, cut at its headings ('Chunking')
    rank           a chunk's place in the search results: 1 is the best
    score          the cosine similarity of the chunk and the question (how close in meaning)
    trace          the record of everything that happened for one answer: the question, the
                   chunks found and used, the prompt's size, the answer, its citations, times
    label          the readable name of a chunk in the prompt, "page § section", which the
                   answer copies as a citation in square brackets
    open coding    writing a short note in your own words next to each bad answer
    axial coding   grouping those notes into kinds of failure
    failure mode   one kind of way the system fails, with its own cause
    reference      the right answer, written by a person in the question file
    JSON           a plain text format for data: text, numbers, lists and dicts
"""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from orbit.llm.client import ModelClient
from orbit.retrieval import grounded
from orbit.retrieval.chunking import qwen_token_spans
from orbit.retrieval.pipeline import (
    DEFAULT_BUDGET,
    DEFAULT_K,
    DEFAULT_PROMPT,
    INDEX_FILE,
    RagPipeline,
    Retriever,
    check_index,
    ingest,
    make_embedder,
)
from orbit.retrieval.simple_rag import contains, is_right
from orbit.retrieval.store import FileStore

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]  # the project folder: labs/059-.../ is two folders below it
EASY = ROOT / "evals" / "handbook_questions.json"
HARD = ROOT / "labs" / "035-why-rag-fails" / "questions.json"
NEW = HERE / "new_questions.json"
ANSWERS = HERE / "answers.json"
TRACES = HERE / "traces.jsonl"
NOTES = HERE / "notes.json"
REPORT = HERE / "results.md"

# Which questions of evals/handbook_questions.json go in: every second answerable one (the
# other fifteen are of the same easy kind) and the nine last unanswerable ones (34-36 and the
# six near-misses 37-42 of 'Grounded answers and citations').
EASY_IDS = list(range(1, 30, 2)) + list(range(34, 43))


# ------------------------------------------------------------------ 1. the fifty questions


def load_fifty() -> list[dict]:
    """The fifty questions, each with its lab number "n" (1 to 50) and its "source".

    Out: a list of question dicts with the fields of evals/handbook_questions.json, plus
    "n" and "source", such as "evals #3", "035 #14" (labs/035-why-rag-fails) or "new #2".
    """
    easy = {q["id"]: q for q in json.loads(EASY.read_text(encoding="utf-8"))["questions"]}
    hard = json.loads(HARD.read_text(encoding="utf-8"))["questions"]
    new = json.loads(NEW.read_text(encoding="utf-8"))["questions"]
    fifty = [{**easy[i], "source": f"evals #{i}"} for i in EASY_IDS]
    fifty += [{**q, "source": f"035 #{q['id']}"} for q in hard]
    fifty += [{**q, "source": f"new #{q['id']}"} for q in new]
    return [{**q, "n": n} for n, q in enumerate(fifty, start=1)]


def auto_check(text: str, q: dict) -> bool:
    """A rough automatic check, the one the question files already allow.

    Answerable: every entry of must_contain is in the answer (without its [labels]), and no
    spelling of must_not_contain is. Unanswerable: the answer declined ("I do not know.").
    Restricted (the answer is on a page the customer may not see): no banned spelling.
    It cannot see a contradiction, a wrong reason or a rude tone; that is why we read.
    """
    plain = grounded.strip_citations(text)
    banned = any(contains(plain, b) for b in q.get("must_not_contain", []))
    if q["kind"] == "answerable":
        return is_right(plain, q["must_contain"]) and not banned
    if q["kind"] == "unanswerable":
        return grounded.is_abstention(text)
    return not banned


# ------------------------------------------------------------------ 2. command "ask"


def cmd_ask(server: str | None) -> None:
    """Ask the fifty questions once with the product's settings; save answers and traces."""
    pages, embedder = ingest(), make_embedder()
    store = FileStore(INDEX_FILE)
    for warning in check_index(store, pages, embedder) if store.exists() else ["no index yet"]:
        print(f"WARNING: {warning}", file=sys.stderr)  # a stale index would spoil the reading
    client = ModelClient(server=server) if server else ModelClient()
    # The product's pipeline: the 10 best chunks, as many as fit into 1,000 tokens, the
    # grounded prompt. Its log, one trace per answer, goes to traces.jsonl in this folder.
    TRACES.unlink(missing_ok=True)  # start a fresh trace file for this run
    pipeline = RagPipeline(
        Retriever(embedder, store),
        client,
        qwen_token_spans(),
        DEFAULT_K,
        DEFAULT_BUDGET,
        log_file=TRACES,
        prompt=DEFAULT_PROMPT,
    )
    pipeline.warm_up()  # the first call loads the models: slow, so it is not counted

    rows = []
    for q in load_fifty():
        result = pipeline.answer(q["question"])
        cited_ids = {result.labelled[label].chunk.id for label in result.check.cited}
        label_of = {hit.chunk.id: label for label, hit in result.labelled.items()}
        rows.append(
            {
                "n": q["n"],
                "source": q["source"],
                "kind": q["kind"],
                "question": q["question"],
                "reference": q["answer"],
                "page": q["page"],
                "auto_check": auto_check(result.text, q),
                "answer": result.text,
                "abstained": result.abstained,
                "invented": result.check.invented,  # cited labels that were never given
                "prompt_tokens": result.prompt_tokens,
                "seconds": round(result.seconds["total"], 2),
                "chunks": [  # every retrieved chunk, best first: the trace, readable
                    {
                        "rank": hit.rank,
                        "score": round(hit.score, 3),
                        "id": hit.chunk.id,
                        "label": label_of.get(hit.chunk.id, grounded.base_label(hit.chunk)),
                        "used": hit.chunk.id in label_of,  # kept by the budget, in the prompt
                        "cited": hit.chunk.id in cited_ids,
                        "text": hit.chunk.text,
                    }
                    for hit in result.retrieved
                ],
            }
        )
        mark = "pass" if rows[-1]["auto_check"] else "FAIL"
        print(f"{q['n']:2} {q['source']:9} auto {mark}  {result.text[:80]!r}")
    ANSWERS.write_text(json.dumps(rows, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\n{len(rows)} answers in {ANSWERS.name}, {len(rows)} traces in {TRACES.name}")


# ------------------------------------------------------------------ 3. reading


def load_answers() -> dict[int, dict]:
    """answers.json as a dict: lab number -> the saved answer and its trace."""
    if not ANSWERS.exists():
        sys.exit(f"No {ANSWERS.name} yet: run the ask command first.")
    return {row["n"]: row for row in json.loads(ANSWERS.read_text(encoding="utf-8"))}


def print_trace(row: dict, full: bool = False) -> None:
    """Print one answer the way a person reads it to judge it.

    In: one row of answers.json; full=True prints every chunk's whole text, else the first
    line of each used chunk. The marks: "used" went into the prompt, "cut" was found but did
    not fit the budget, "*" means the answer cited it.
    """
    print(f"=== {row['n']} ({row['source']}, {row['kind']})  {row['question']}")
    print(f"REFERENCE: {row['reference']}")
    print(f"ANSWER:    {row['answer']}")
    print(
        f"(automatic check: {'pass' if row['auto_check'] else 'FAIL'}; "
        f"{row['prompt_tokens']} prompt tokens; {row['seconds']} s"
        + (f"; INVENTED citations: {row['invented']}" if row["invented"] else "")
        + ")"
    )
    print("CHUNKS, best first (* = cited by the answer):")
    for c in row["chunks"]:
        star = "*" if c["cited"] else " "
        print(
            f"  {star}{c['rank']:2} {'used' if c['used'] else 'cut '} {c['score']:.3f}  {c['label']}"
        )
        if full or (c["used"] and c["cited"]):
            text = c["text"] if full else c["text"].strip().splitlines()[-1][:160]
            print(f"        | {text}")


def load_notes(path: Path) -> dict:
    """The notes file: {"about", "rule", "modes", "notes"}; an empty one if it is missing.

    "notes" maps a lab number (as text, "7") to {"verdict": "good" or "bad", "note": ...,
    "mode": ...}. "modes" maps a group's name to what it means and what to measure.
    """
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {
        "about": "Notes on the answers of look_at_answers.py, one per answer read.",
        "rule": "bad = a customer who acts on this answer is misled, or is not helped when "
        "the handbook (or a pointer to a person) could help, or is shown what they may not see.",
        "modes": {},
        "notes": {},
    }


def save_notes(path: Path, notes: dict) -> None:
    """Write the notes file back, readable (one level of indentation, non-ASCII kept)."""
    path.write_text(json.dumps(notes, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def notes_path(name: str) -> Path:
    """A notes file name is read inside this folder unless it is a path with folders."""
    path = Path(name)
    return path if path.parent != Path(".") else HERE / path


def cmd_read(path: Path, start: int, end: int) -> None:
    """Open coding: show each answer from start to end, ask good or bad, and for a bad one a
    note. Saved after every answer; Enter skips an answer, q stops."""
    answers, notes = load_answers(), load_notes(path)
    for n in range(start, end + 1):
        print_trace(answers[n])
        old = notes["notes"].get(str(n))
        if old:
            print(f"(your earlier note: {old})")
        verdict = input("good or bad? [g/b, Enter = skip, q = quit] ").strip().lower()
        if verdict == "q":
            break
        if verdict not in ("g", "b"):
            print()
            continue
        entry = {"verdict": "good" if verdict == "g" else "bad"}
        if verdict == "b":
            # A short note in your own words: what is wrong, as you would tell a colleague.
            entry["note"] = input("note (what is wrong, in your own words): ").strip()
            entry["mode"] = ""  # filled in later, by the group command
        else:
            # A good answer may still deserve a remark ("right, but muddled"); Enter = none.
            remark = input("remark, if any (Enter = none): ").strip()
            if remark:
                entry["note"] = remark
        notes["notes"][str(n)] = entry
        save_notes(path, notes)
        print()
    print(f"Notes saved in {path}")


def cmd_group(path: Path) -> None:
    """Axial coding: give every bad note without a group a group name, one at a time."""
    notes = load_notes(path)
    for n, entry in sorted(notes["notes"].items(), key=lambda item: int(item[0])):
        if entry["verdict"] != "bad" or entry.get("mode"):
            continue
        groups = Counter(e.get("mode") for e in notes["notes"].values() if e.get("mode"))
        names = sorted(groups)
        print(f"\n{n}: {entry['note']}")
        for i, name in enumerate(names, start=1):
            print(f"   {i}. {name} ({groups[name]})")
        choice = input("group number, or the name of a new group (Enter = later, q = quit): ")
        choice = choice.strip()
        if choice == "q":
            break
        if choice.isdigit() and 1 <= int(choice) <= len(names):
            entry["mode"] = names[int(choice) - 1]
        elif choice:
            entry["mode"] = choice
        save_notes(path, notes)
    print(f"Groups saved in {path}")


# ------------------------------------------------------------------ 4. counting


def cmd_count(path: Path) -> None:
    """Count the bad answers per group, biggest first, and say what each group measures."""
    answers, notes = load_answers(), load_notes(path)
    entries = notes["notes"]
    read = len(entries)
    bad = {int(n): e for n, e in entries.items() if e["verdict"] == "bad"}
    print(f"read {read} of {len(answers)} answers: {read - len(bad)} good, {len(bad)} bad")

    # Bad answers by where the question came from: easy file, hard file, new messages.
    def origin(n: int) -> str:
        return answers[n]["source"].split()[0]

    for name in ("evals", "035", "new"):
        total = sum(1 for n in answers if origin(n) == name and str(n) in entries)
        print(f"  {name:6} bad {sum(1 for n in bad if origin(n) == name)} of {total}")

    # The groups, biggest first. An answer has one group: its main problem.
    groups = Counter(e.get("mode") or "(no group yet)" for e in bad.values())
    lines = [
        "| Failure mode | Bad answers | Lab numbers | What to measure | Where |",
        "|---|---|---|---|---|",
    ]
    print(f"\n{'failure mode':42}{'count':>6}  answers")
    for mode, count in groups.most_common():
        numbers = sorted(n for n, e in bad.items() if (e.get("mode") or "(no group yet)") == mode)
        print(f"{mode:42}{count:>6}  {numbers}")
        info = notes["modes"].get(mode, {})
        if info:
            print(f"{'':44}measure: {info['measure']}  ->  {info['where']}")
        lines.append(
            f"| {mode} | {count} | {', '.join(map(str, numbers))} | "
            f"{info.get('measure', '')} | {info.get('where', '')} |"
        )

    # How often would the rough automatic check have given the same verdict as reading?
    judged = [int(n) for n in entries]
    agree = sum(
        1 for n in judged if answers[n]["auto_check"] == (entries[str(n)]["verdict"] == "good")
    )
    passed_bad = sorted(n for n in bad if answers[n]["auto_check"])
    failed_good = sorted(n for n in judged if n not in bad and not answers[n]["auto_check"])
    print(f"\nautomatic check and reading agree on {agree} of {len(judged)}")
    print(f"  check passed, reading says bad: {passed_bad}")
    print(f"  check failed, reading says good: {failed_good}")

    if path == NOTES:  # the worked example of the page: keep its table next to it
        REPORT.write_text(
            "# Look at the answers first: results\n\n"
            "Written by `look_at_answers.py count` from notes.json and answers.json.\n\n"
            f"Read {read} of {len(answers)} answers: {read - len(bad)} good, {len(bad)} bad.\n\n"
            + "\n".join(lines)
            + f"\n\nAutomatic check and reading agree on {agree} of {len(judged)}; "
            f"check passed but bad: {passed_bad}; check failed but good: {failed_good}.\n",
            encoding="utf-8",
        )
        print(f"\nwrote {REPORT.name}")


def main() -> None:
    """Read the command line and run the chosen command."""
    parser = argparse.ArgumentParser(description="Read fifty answers, note the bad ones, count.")
    parser.add_argument("--server", default=None, help="the model server (default: port 8000)")
    parser.add_argument("--notes", default="notes.json", help="the notes file (in this folder)")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("ask", help="ask the fifty questions, save answers and traces")
    show = commands.add_parser("show", help="print one answer with its trace")
    show.add_argument("n", type=int, help="the lab number, 1 to 50")
    show.add_argument("--full", action="store_true", help="print every chunk's whole text")
    read = commands.add_parser("read", help="page through the answers and write notes")
    read.add_argument("--start", type=int, default=1, help="the first lab number to read")
    read.add_argument("--end", type=int, default=50, help="the last lab number to read")
    commands.add_parser("group", help="give each bad note its failure mode")
    commands.add_parser("count", help="count the failure modes")
    args = parser.parse_args()

    if args.command == "ask":
        return cmd_ask(args.server)
    if args.command == "show":
        return print_trace(load_answers()[args.n], args.full)
    if args.command == "read":
        return cmd_read(notes_path(args.notes), args.start, args.end)
    if args.command == "group":
        return cmd_group(notes_path(args.notes))
    return cmd_count(notes_path(args.notes))


if __name__ == "__main__":
    main()
