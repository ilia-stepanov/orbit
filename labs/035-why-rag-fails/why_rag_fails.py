"""Why RAG fails: ask the pipeline twenty hard questions, read every answer, sort the bad ones.

Run it from the project folder. The model server must be running (see 'Serve the model as an
API'); pick a free graphics card with CUDA_VISIBLE_DEVICES for the embedding model.

    # 1. ask the twenty questions of questions.json four times (see step 2 below); write
    #    results.json and the log answers.jsonl next to this file (about 7 minutes)
    CUDA_VISIBLE_DEVICES=1 uv run python labs/035-why-rag-fails/why_rag_fails.py ask
    # the same with a model server at another port (the option comes before the command)
    CUDA_VISIBLE_DEVICES=1 uv run python labs/035-why-rag-fails/why_rag_fails.py --server http://127.0.0.1:8067 ask

    # 2. sort the wrong answers into two piles with the rule below, using the verdicts you
    #    wrote in verdicts.json after reading every answer; print the counts and the ranks,
    #    and write results.md (no model, no graphics card, a second)
    uv run python labs/035-why-rag-fails/why_rag_fails.py triage

    # 3. one question in full: the answer, every retrieved chunk, where the right chunk was
    uv run python labs/035-why-rag-fails/why_rag_fails.py show 14

What this script does:
    1. It builds the pipeline of 'The whole RAG pipeline' (src/orbit/retrieval/pipeline.py)
       as its "ask" command does: the same index file, retriever, context budget and model,
       with the prompt named for each run. One difference: its log goes to answers.jsonl in
       this folder, so that the lab's lines are not mixed with the product's log.
    2. For every question it asks the pipeline four times: with the prompt of 'The whole RAG
       pipeline' ("plain") in three settings, "10/1000" (the product's default), "20/2000"
       and "40/4000" (bigger budgets, to see whether more context would have saved an
       answer); then once with the "grounded" prompt of 'Grounded answers and citations' at
       "10/1000", to see which failures a better prompt removes.
    3. For every question it also ranks ALL 108 chunks of the handbook, and finds the rank of
       each chunk that holds a piece of the evidence (questions.json says which phrase on
       which page), and how many tokens of budget the rule of fit_budget() would need to keep
       them all.
    4. "triage" reads the answers, the human verdicts (verdicts.json: right or wrong, and why,
       written after reading each answer) and sorts every wrong answer with ONE rule:
         - every piece of evidence was in the prompt, and the answer is still wrong
           -> GENERATION failure (the model had what it needed);
         - a piece of evidence was missing from the prompt
           -> RETRIEVAL failure (the model never saw it), split into "not in the top k"
              (the search ranked it too low) and "cut by the budget" (found, then dropped);
         - for a question whose only answer is on a page the customer may not see: a chunk of
           that page in the prompt is a RETRIEVAL failure (the retriever handed over what it
           must not), even if the model then behaved.
    5. It prints the piles, the ranks of the right chunks, how often a bigger budget would have
       put the evidence into the prompt, and how often it really fixed the answer.

Words used below:
    RAG          retrieval-augmented generation: find the text that holds the answer first,
                 then let the model write the answer from it
    chunk        one piece of a handbook page, cut at its headings ('Chunking')
    evidence     the pieces of the handbook a right answer needs
    rank         a chunk's place in the search results: 1 is the best
    setting      "k/budget": the k best chunks, as many as fit into "budget" tokens
    token        a small piece of text (a word or part of one) that a model reads as a unit
    verdict      the human judgment of an answer: right or wrong, after reading it
    triage       sorting problems into piles, so that each pile gets its own fix
    retrieval failure   the prompt did not hold the right chunk
    generation failure  the prompt held it, and the answer is still wrong
"""

import argparse
import json
import statistics
import sys
from pathlib import Path

from orbit.llm.client import ModelClient
from orbit.retrieval.chunking import count_tokens, qwen_token_spans
from orbit.retrieval.pipeline import (
    DEFAULT_BUDGET,
    DEFAULT_K,
    INDEX_FILE,
    RagPipeline,
    Retriever,
    check_index,
    fit_budget,
    format_chunk,
    ingest,
    make_embedder,
    parse_setting,
)
from orbit.retrieval.simple_rag import contains, is_right
from orbit.retrieval.store import FileStore

HERE = Path(__file__).resolve().parent
QUESTIONS = HERE / "questions.json"
RESULTS = HERE / "results.json"
VERDICTS = HERE / "verdicts.json"
LOG = HERE / "answers.jsonl"
REPORT = HERE / "results.md"

PRODUCT = f"{DEFAULT_K}/{DEFAULT_BUDGET}"  # "10/1000", the setting of the product
# The runs: (setting, prompt). "plain" is the prompt of 'The whole RAG pipeline', the one this
# lab studies; the last run uses the "grounded" prompt of 'Grounded answers and citations'
# (the product's default since then), to see which failures a better prompt removes.
RUNS = [(PRODUCT, "plain"), ("20/2000", "plain"), ("40/4000", "plain"), (PRODUCT, "grounded")]


def run_name(setting: str, prompt: str) -> str:
    """The name of a run in results.json: "10/1000" for the plain prompt, else
    "10/1000 grounded"."""
    return setting if prompt == "plain" else f"{setting} {prompt}"


SETTINGS = [run_name(s, p) for s, p in RUNS]  # "10/1000", "20/2000", "40/4000", "10/1000 grounded"


# ------------------------------------------------------------------ small helpers


def load_questions() -> list[dict]:
    """The twenty questions of questions.json (see its "about" for the fields)."""
    return json.loads(QUESTIONS.read_text(encoding="utf-8"))["questions"]


def auto_check(answer: str, q: dict) -> bool:
    """The automatic check of the question set: every entry of must_contain is in the answer
    (simple_rag.is_right), and no spelling of must_not_contain is. Rough: read the answers."""
    banned = q.get("must_not_contain", [])
    return is_right(answer, q["must_contain"]) and not any(contains(answer, b) for b in banned)


def holds(chunk, piece: dict) -> bool:
    """Does this chunk hold this piece of evidence? Same page, and the phrase is in its text."""
    return chunk.page == piece["page"] and piece["contains"] in chunk.text


def needed_budget(costs: list[int], wanted: set[int]) -> int:
    """The budget from which on the rule of fit_budget() always keeps every wanted chunk.

    In:  the cost in tokens of each ranked chunk (best first), and the positions (0 = rank 1)
         that must be kept. Out: tokens, rounded up to 10.
    The rule walks down the list and keeps a chunk when used + cost <= budget. With a budget
    of the sum of all costs down to the deepest wanted chunk, everything above it is kept.
    We then lower the budget 10 tokens at a time until a wanted chunk is dropped: the last
    budget that still kept them all is the answer. (A much smaller budget can sometimes keep
    a wanted chunk again, by skipping every big chunk above it; that is luck, not a setting
    to rely on, so we stop at the first drop.)
    """
    deepest = max(wanted)
    best = sum(costs[: deepest + 1])
    for budget in range(best - best % 10, 0, -10):  # smaller budgets, 10 tokens at a time
        used, kept = 0, set()
        for i, cost in enumerate(costs[: deepest + 1]):
            if used + cost <= budget:  # the same rule as fit_budget()
                kept.add(i)
                used += cost
        if not wanted <= kept:
            break  # a wanted chunk is dropped: the budget before this one was the smallest
        best = budget
    return best


# ------------------------------------------------------------------ command "ask"


def cmd_ask(server: str | None) -> None:
    """Ask every question in every setting; write results.json and the log."""
    pages, embedder = ingest(), make_embedder()
    store = FileStore(INDEX_FILE)
    for warning in check_index(store, pages, embedder) if store.exists() else ["no index yet"]:
        print(f"WARNING: {warning}", file=sys.stderr)  # a stale index would spoil the lab
    client = ModelClient(server=server) if server else ModelClient()
    spans = qwen_token_spans()
    retriever = Retriever(embedder, store)
    n_chunks = store.info()["chunks"]  # 108: rank all of them to find the right ones

    # The pipelines, one per run, built as the "ask" command of pipeline.py builds them.
    pipelines = {}
    for setting, prompt in RUNS:
        k, budget = parse_setting(setting)
        pipelines[run_name(setting, prompt)] = RagPipeline(
            retriever, client, spans, k, budget, log_file=LOG, prompt=prompt
        )
    pipelines[PRODUCT].warm_up()  # load the models first; the first call is slow

    results = []
    for q in load_questions():
        # Where are the right chunks? Rank every chunk of the handbook for this question.
        ranking, _ = retriever.retrieve(q["question"], n_chunks)
        costs = [count_tokens(format_chunk(h.chunk), spans) + 2 for h in ranking]
        evidence = []
        for piece in q["evidence"]:
            hit = next(h for h in ranking if holds(h.chunk, piece))  # the best-ranked holder
            evidence.append(
                {**piece, "chunk": hit.chunk.id, "rank": hit.rank, "cost": costs[hit.rank - 1]}
            )
        forbidden = [  # chunks of a page this customer may not read (managers only)
            {"chunk": h.chunk.id, "rank": h.rank}
            for h in ranking
            if q["kind"] == "restricted" and h.chunk.page == q["page"]
        ]
        wanted = {e["rank"] - 1 for e in evidence}
        row = {
            "id": q["id"],
            "trap": q["trap"],
            "question": q["question"],
            "expected": q["answer"],
            "evidence": evidence,
            "forbidden": forbidden,
            "budget_needed": needed_budget(costs, wanted) if wanted else None,
            "k_needed": max(wanted) + 1 if wanted else None,
            "settings": {},
        }
        for setting, pipeline in pipelines.items():
            result = pipeline.answer(q["question"])
            used = {h.chunk.id for h in result.used}
            row["settings"][setting] = {
                "answer": result.text,
                "auto_right": auto_check(result.text, q),
                "evidence_in_prompt": all(e["chunk"] in used for e in evidence)
                if evidence
                else None,
                "forbidden_in_prompt": any(f["chunk"] in used for f in forbidden),
                "context_tokens": result.context_tokens,
                "prompt_tokens": result.prompt_tokens,
                "seconds": round(result.seconds["total"], 2),
                "retrieved": [
                    {
                        "id": h.chunk.id,
                        "rank": h.rank,
                        "score": round(h.score, 3),
                        "used": h.chunk.id in used,
                        "heading": " > ".join(h.chunk.headings[1:]) or h.chunk.title,
                    }
                    for h in result.retrieved
                ],
            }
        # A safety check: the first 10 of our full ranking, put through the product's
        # fit_budget(), must give exactly the chunks the pipeline itself kept at 10/1000.
        kept, _ = fit_budget(ranking[:DEFAULT_K], DEFAULT_BUDGET, spans)
        assert [h.chunk.id for h in kept] == [
            r["id"] for r in row["settings"][PRODUCT]["retrieved"] if r["used"]
        ]
        product = row["settings"][PRODUCT]
        print(
            f"{q['id']:2} {q['trap']:13} auto {'right' if product['auto_right'] else 'WRONG'}"
            f"  evidence ranks {[e['rank'] for e in evidence]}  "
            f"in prompt {product['evidence_in_prompt']}  {product['answer'][:90]!r}"
        )
        results.append(row)
    RESULTS.write_text(json.dumps(results, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\nWrote {RESULTS} and appended to {LOG}")


# ------------------------------------------------------------------ the triage rule


def triage(row: dict, setting: str, right: bool) -> str:
    """The pile of one answer, by the rule of this lab (see the top of the file).

    In:  one row of results.json, the setting, and the human verdict (True = right).
    Out: "right", "retrieval: not in top k", "retrieval: cut by budget",
         "retrieval: forbidden page in prompt" or "generation".
    """
    s = row["settings"][setting]
    k, _ = parse_setting(setting.split()[0])  # "10/1000 grounded" -> k = 10
    if row["forbidden"]:  # a managers-only question: the prompt must not hold that page
        if s["forbidden_in_prompt"]:
            return "retrieval: forbidden page in prompt"
        return "right" if right else "generation"
    if right:
        return "right"
    if s["evidence_in_prompt"]:
        return "generation"  # the model had every piece it needed, and still went wrong
    if any(e["rank"] > k for e in row["evidence"]):
        return "retrieval: not in top k"  # the search ranked a needed chunk below k
    return "retrieval: cut by budget"  # found in the top k, dropped by the token budget


def cmd_triage() -> None:
    """Sort the answers into piles, print the numbers, and write results.md."""
    rows = json.loads(RESULTS.read_text(encoding="utf-8"))
    verdicts = {v["id"]: v for v in json.loads(VERDICTS.read_text(encoding="utf-8"))["verdicts"]}
    lines = []

    def say(text: str = "") -> None:
        """Print a line and keep it for results.md."""
        print(text)
        lines.append(text)

    for setting in SETTINGS:
        piles: dict[str, list[int]] = {}
        agree = 0
        for row in rows:
            v = verdicts[row["id"]]["settings"][setting]
            pile = triage(row, setting, v["right"])
            piles.setdefault(pile, []).append(row["id"])
            agree += v["right"] == row["settings"][setting]["auto_right"]
        say(f"setting {setting}:")
        for pile in sorted(piles):
            say(f"  {pile:38} {len(piles[pile]):2}  questions {piles[pile]}")
        say(f"  human verdict and automatic check agree on {agree} of {len(rows)}")
        say()

    # The ranks of the right chunks over all 108, and the budget each question needs.
    say(
        "evidence over all chunks (rank of each needed chunk, and the smallest budget that keeps them all):"
    )
    say(f"{'id':>3} {'trap':13} {'ranks':12} {'k needed':>8} {'budget needed':>13}  product pile")
    for row in rows:
        if not row["evidence"]:
            say(
                f"{row['id']:>3} {row['trap']:13} {'-':12} {'-':>8} {'-':>13}  "
                f"{triage(row, PRODUCT, verdicts[row['id']]['settings'][PRODUCT]['right'])}"
            )
            continue
        ranks = ",".join(str(e["rank"]) for e in row["evidence"])
        pile = triage(row, PRODUCT, verdicts[row["id"]]["settings"][PRODUCT]["right"])
        say(
            f"{row['id']:>3} {row['trap']:13} {ranks:12} {row['k_needed']:>8} {row['budget_needed']:>13}  {pile}"
        )
    firsts = [min(e["rank"] for e in r["evidence"]) for r in rows if r["evidence"]]
    deepest = [r["k_needed"] for r in rows if r["evidence"]]
    say(
        f"rank of the best evidence chunk: 1 for {firsts.count(1)} of {len(firsts)}, "
        f"median {statistics.median(firsts)}, worst {max(firsts)}"
    )
    say(
        f"rank of the deepest needed chunk: median {statistics.median(deepest)}, worst {max(deepest)}"
    )
    say()

    # Would a bigger budget have saved the retrieval failures of the product's setting?
    failures = [
        r
        for r in rows
        if triage(r, PRODUCT, verdicts[r["id"]]["settings"][PRODUCT]["right"]).startswith(
            "retrieval"
        )
    ]
    say(f"retrieval failures at {PRODUCT}: {len(failures)} {[r['id'] for r in failures]}")
    right_at_product = [r["id"] for r in rows if verdicts[r["id"]]["settings"][PRODUCT]["right"]]
    for setting in SETTINGS[1:]:
        fixed = [r["id"] for r in failures if verdicts[r["id"]]["settings"][setting]["right"]]
        broke = [i for i in right_at_product if not verdicts[i]["settings"][setting]["right"]]
        changed = [  # every wrong answer of the product's setting that is right here
            r["id"]
            for r in rows
            if not verdicts[r["id"]]["settings"][PRODUCT]["right"]
            and verdicts[r["id"]]["settings"][setting]["right"]
        ]
        if setting.endswith("grounded"):
            say(
                f"  {setting}: wrong at {PRODUCT} plain but right here: {changed}; "
                f"right at {PRODUCT} plain but not here: {broke}"
            )
            continue
        in_prompt = [r["id"] for r in failures if r["settings"][setting]["evidence_in_prompt"]]
        say(
            f"  at {setting}: evidence now in the prompt for {len(in_prompt)} {in_prompt}; "
            f"answer now right for {len(fixed)} {fixed}; right at {PRODUCT} but wrong here: {broke}"
        )
    REPORT_LINES = [
        "# Results of 'Why RAG fails' (iteration 035)",
        "",
        (
            "Made by `uv run python labs/035-why-rag-fails/why_rag_fails.py triage` from results.json "
            "(the answers, made by the command `ask`) and verdicts.json (the verdict of a person who "
            "read every answer, and the rule used for it). Every answer, with its retrieved chunks, "
            "is in results.json; `why_rag_fails.py show N` prints one."
        ),
        "",
        (
            "Measured on 2026-12-25 on the course server: Qwen3-8B (the model server of 'Serve the "
            "model as an API', temperature 0) and Qwen3-Embedding-0.6B on one Tesla V100; the index "
            "of 'The whole RAG pipeline' (108 chunks). The answers came from "
            "`CUDA_VISIBLE_DEVICES=7 uv run python labs/035-why-rag-fails/why_rag_fails.py "
            "--server http://127.0.0.1:8067 ask` (about 7 minutes for 80 answers, on a server shared "
            "with other jobs). Three runs gave the same answers word for word."
        ),
        "",
        "```",
        *lines,
        "```",
        "",
        "## The verdicts",
        "",
        "| # | Trap | " + " | ".join(SETTINGS) + " | Why (setting 10/1000, plain prompt) |",
        "|---|---|" + "---|" * len(SETTINGS) + "---|",
    ]
    for row in rows:
        v = verdicts[row["id"]]
        marks = ["right" if v["settings"][s]["right"] else "**wrong**" for s in SETTINGS]
        REPORT_LINES.append(
            f"| {row['id']} | {row['trap']} | " + " | ".join(marks) + f" | {v['why']} |"
        )
    REPORT.write_text("\n".join(REPORT_LINES) + "\n", encoding="utf-8")
    print(f"\nWrote {REPORT}")


# ------------------------------------------------------------------ command "show"


def cmd_show(qid: int) -> None:
    """Print one question in full: expected answer, evidence, and each setting's answer."""
    row = next(r for r in json.loads(RESULTS.read_text(encoding="utf-8")) if r["id"] == qid)
    print(f"Q{qid} ({row['trap']}): {row['question']}\nexpected: {row['expected']}")
    for e in row["evidence"]:
        print(
            f"  evidence: {e['chunk']} (rank {e['rank']} of all, {e['cost']} tokens) holds {e['contains']!r}"
        )
    for f in row["forbidden"][:3]:
        print(f"  managers-only chunk: {f['chunk']} at rank {f['rank']}")
    print(f"  smallest budget that keeps the evidence: {row['budget_needed']} tokens")
    for setting, s in row["settings"].items():
        print(
            f"\n--- {setting}: {s['context_tokens']} context tokens, evidence in prompt: {s['evidence_in_prompt']}"
        )
        print(s["answer"])
        for r in s["retrieved"]:
            print(
                f"   {r['rank']:2} {'used' if r['used'] else 'cut '} {r['score']:.3f} {r['id']:34} {r['heading']}"
            )


def main() -> None:
    """Read the command line and run the chosen command."""
    parser = argparse.ArgumentParser(description="Why RAG fails: ask, read, sort.")
    parser.add_argument("--server", default=None, help="the model server (default: port 8000)")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("ask", help="ask the twenty questions in three settings")
    commands.add_parser("triage", help="sort the wrong answers into piles")
    show = commands.add_parser("show", help="one question in full")
    show.add_argument("id", type=int)
    args = parser.parse_args()
    if args.command == "ask":
        return cmd_ask(args.server)
    if args.command == "triage":
        return cmd_triage()
    return cmd_show(args.id)


if __name__ == "__main__":
    main()
