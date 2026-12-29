"""Workflow or agent? Ask 36 support questions with four designs, several times, and compare.

Run it from the project folder, with the model server running (src/orbit/serving/llm_server.py)
and the database up (the order tool reads it, read only, as orbit_reader):

    uv run python labs/157-workflow-or-agent/compare.py --ask "Was order 00685d31ae12e47470ba5c18ba74f22c late?"
    uv run python labs/157-workflow-or-agent/compare.py --only open               # 6 questions, ~3 min
    uv run python labs/157-workflow-or-agent/compare.py --runs 3 --temperature 0 --save t0
    uv run python labs/157-workflow-or-agent/compare.py --runs 3 --temperature 0.7 --save t07
    uv run python labs/157-workflow-or-agent/compare.py --report t0 t07           # the tables
    uv run python labs/157-workflow-or-agent/compare.py --server http://127.0.0.1:8157 ...

What the script does:
    1. It takes the 36 questions of questions.py (12 late, 6 order, 8 handbook, 4 none,
       6 open) and four designs from workflow.py:
         rules   the workflow with a router made of rules (no model call to route)
         routed  the workflow with a router that is one model call
         agent   the agent loop of 'The agent loop from scratch' with the three tools
         hybrid  the routed workflow, but the "other" route goes to the agent
    2. It asks every question with every design, `runs` times, at one temperature, and keeps
       for each answer: right or not (does it contain every expected fact?), the path (the
       steps, in order), the model calls, the tokens and the seconds.
    3. --save NAME writes every answer to labs/157-workflow-or-agent/runs/NAME.json.
    4. --report NAME ... reads saved runs and prints, per design and temperature:
         - right answers, in all and by kind of question
         - medians per question of model calls, tokens and seconds
         - predictability: for how many questions the path, the answer's text, or its
           rightness changed between the runs
    5. --ask: one question with all four designs, every path and answer printed.
    6. --route: one question through the two routers, with and without the check in code.

Words used below:
    run           one pass over all questions with all designs
    median        the middle value when the values are sorted: half are smaller, half larger.
                  Unlike the average, one slow question does not move it much.
    temperature   how much randomness the model uses when it picks each next token: 0 means
                  always the most likely token; 0.7 is our server's default
    predictable   asked the same question again, the system takes the same steps
"""

import argparse
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))  # questions.py and workflow.py sit next to this file

# These imports must come after the line above.
from workflow import (
    answer_by_agent,
    answer_by_workflow,
    check_route,
    route_by_model,
    route_by_rules,
)

from orbit.llm.chat import http_post
from questions import QUESTIONS

SYSTEMS = ["rules", "routed", "agent", "hybrid"]
# A check, not a design: the agent with no system prompt, as in 'The agent loop from scratch'.
CHECKS = ["agent0"]
KINDS = ["late", "order", "handbook", "none", "open"]


def plain(answer: str | None) -> str:
    """The answer in lower case, without Markdown marks: "**12 days** after" -> "12 days after".
    (The agent often writes bold text; the marks must not hide a fact.)"""
    return (answer or "").lower().replace("*", "").replace("`", "")


def has_facts(answer: str | None, facts: list[list[str]]) -> bool:
    """Does the answer contain one spelling of every expected fact (ignoring case)?
    (The same check as in scripts/function_calling_demo.py, on the plain text.)"""
    text = plain(answer)
    return all(any(spelling in text for spelling in fact) for fact in facts)


def is_right(answer: str | None, question) -> bool | None:
    """Right = every expected fact is there and no wrong promise is (None: nothing to check)."""
    if not question.facts:
        return None
    text = plain(answer)
    return has_facts(answer, question.facts) and not any(bad in text for bad in question.wrong)


def share_of_facts(answer: str | None, question) -> float:
    """The share of the expected facts that the answer contains: partial credit, used for
    the open questions, where an answer can be half right."""
    found = sum(has_facts(answer, [fact]) for fact in question.facts)
    return found / len(question.facts)


def ask(system: str, question: str, post, settings: dict):
    """Answer one question with one design; returns workflow.Outcome."""
    if system == "agent":
        return answer_by_agent(question, post, settings)
    if system == "agent0":
        return answer_by_agent(question, post, settings, system=None)
    router = "rules" if system == "rules" else "model"
    fallback = "agent" if system == "hybrid" else "refuse"
    return answer_by_workflow(question, post, settings, router=router, fallback=fallback)


def measure(
    post, settings: dict, runs: int, questions: list, systems: list, save: Path | None = None
) -> list[dict]:
    """Ask every question with every design, `runs` times. Returns one row per answer.

    The designs take turns on each question (rather than one design after the other), so
    that a slow minute of the shared server falls on all of them alike. With `save`, the rows
    so far are written to that file after every question, so a crash loses nothing.
    """
    rows = []
    for run in range(1, runs + 1):
        for question in questions:
            for system in systems:
                outcome = ask(system, question.text, post, settings)
                right = is_right(outcome.answer, question)
                rows.append(
                    {"system": system, "run": run, "temperature": settings["temperature"],
                     "id": question.id, "kind": question.kind, "right": right,
                     "path": outcome.path, "answer": outcome.answer, "calls": outcome.calls,
                     "tokens": outcome.tokens, "seconds": round(outcome.seconds, 3)}
                )  # fmt: skip
                mark = {True: "right", False: "WRONG", None: "-"}[right]
                print(f"run {run} {question.id:11} {system:6} {mark:5} {outcome.calls} calls "
                      f"{outcome.tokens:5} tokens {outcome.seconds:5.1f} s  "
                      f"{' > '.join(outcome.path)}", flush=True)  # fmt: skip
            if save:
                save.write_text(json.dumps(rows, indent=1, default=str))
    return rows


def report(rows: list[dict]) -> None:
    """Print the tables of the page from saved rows (see step 4 at the top).

    Rightness is checked again here, from the saved answer and the facts in questions.py as
    they are now, so a corrected fact applies to every saved answer of every design alike.
    """
    median = statistics.median
    by_id = {question.id: question for question in QUESTIONS}
    for row in rows:
        question = by_id[row["id"]]
        row["right"] = is_right(row["answer"], question)
        row["facts_only"] = has_facts(row["answer"], question.facts) if question.facts else None
        row["share"] = share_of_facts(row["answer"], question) if question.facts else None
    for temperature in sorted({row["temperature"] for row in rows}):
        at = [row for row in rows if row["temperature"] == temperature]
        runs = len({row["run"] for row in at})
        print(f"\n=== temperature {temperature}, {runs} runs ===")
        for system in [one for one in SYSTEMS + CHECKS if any(row["system"] == one for row in at)]:
            mine = [row for row in at if row["system"] == system]
            checked = [row for row in mine if row["right"] is not None]
            right = sum(row["right"] for row in checked)
            by_kind = []
            for kind in KINDS:
                some = [row for row in checked if row["kind"] == kind]
                if some:
                    by_kind.append(f"{kind} {sum(r['right'] for r in some)}/{len(some)}")
            print(f"{system:6} right {right}/{len(checked)} ({right / len(checked):.0%}): "
                  f"{', '.join(by_kind)}")  # fmt: skip
            facts_only = sum(row["facts_only"] for row in checked)
            promises = sum(row["facts_only"] and not row["right"] for row in checked)
            opened = [row["share"] for row in checked if row["kind"] == "open"]
            print(f"       facts present {facts_only}/{len(checked)}, of them with a wrong promise "
                  f"{promises}; open questions: mean share of facts found "
                  f"{statistics.mean(opened) if opened else 0:.2f}")  # fmt: skip
            for label, part in (("all", mine), ("routine", [r for r in mine if r["kind"] != "open"]),
                                ("open", [r for r in mine if r["kind"] == "open"])):  # fmt: skip
                print(f"       {label:7} median per question: calls {median(r['calls'] for r in part):.0f}"
                      f" (max {max(r['calls'] for r in part)}), tokens {median(r['tokens'] for r in part):.0f},"
                      f" seconds {median(r['seconds'] for r in part):.2f}; total tokens "
                      f"{sum(r['tokens'] for r in part) / runs:.0f}, total seconds "
                      f"{sum(r['seconds'] for r in part) / runs:.0f} per run")  # fmt: skip
            # Predictability: compare the runs of each question with each other.
            by_question: dict[str, list[dict]] = {}
            for row in mine:
                by_question.setdefault(row["id"], []).append(row)
            paths = sum(len({tuple(r["path"]) for r in some}) > 1 for some in by_question.values())
            texts = sum(len({r["answer"] for r in some}) > 1 for some in by_question.values())
            flips = sum(len({r["right"] for r in some}) > 1 for some in by_question.values())
            none_calls = sum(
                any(step not in ("answer", "route:none") for step in r["path"])
                for r in mine if r["kind"] == "none"
            )  # fmt: skip
            print(f"       across runs: path changed for {paths}/{len(by_question)} questions, "
                  f"answer text for {texts}, right/wrong for {flips}; "
                  f"'none' questions with a tool or a refusal: {none_calls}")  # fmt: skip
        # Which questions each design got wrong in run 1.
        for system in SYSTEMS + CHECKS:
            wrong = [
                r["id"]
                for r in at
                if r["system"] == system and r["run"] == 1 and r["right"] is False
            ]
            if wrong:
                print(f"  wrong in run 1, {system}: {', '.join(wrong)}")
        # Per kind of question: medians of calls, tokens and seconds, and the paths of run 1.
        print("  per kind (medians over all runs: calls, tokens, seconds; paths of run 1):")
        for kind in KINDS:
            for system in SYSTEMS + CHECKS:
                part = [r for r in at if r["system"] == system and r["kind"] == kind]
                if not part:
                    continue
                paths = Counter(" > ".join(r["path"]) for r in part if r["run"] == 1)
                print(f"    {kind:8} {system:6} {median(r['calls'] for r in part):.0f}, "
                      f"{median(r['tokens'] for r in part):.0f}, "
                      f"{median(r['seconds'] for r in part):.2f}  "
                      f"{'; '.join(f'{n}x {path}' for path, n in paths.most_common())}")  # fmt: skip


def show(question: str, post, settings: dict) -> None:
    """--ask: one question with all four designs, the path and the answer of each."""
    for system in SYSTEMS:
        outcome = ask(system, question, post, settings)
        print(f"--- {system}: {outcome.calls} model calls, {outcome.tokens} tokens, "
              f"{outcome.seconds:.1f} s\n    path: {' > '.join(outcome.path)}\n"
              f"    answer: {outcome.answer}")  # fmt: skip


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--server", default="http://127.0.0.1:8000")
    parser.add_argument("--ask", help="one question with all four designs")
    parser.add_argument("--route", help="one question: what each router chooses, and the check")
    parser.add_argument("--runs", type=int, default=1, help="how many times to ask the set")
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--only", help="only questions of this kind (late, open, ...)")
    parser.add_argument("--systems", default=",".join(SYSTEMS), help="which designs, with commas")
    parser.add_argument("--save", help="save every answer to runs/NAME.json")
    parser.add_argument("--report", nargs="+", help="print the tables from saved runs")
    args = parser.parse_args()
    if args.report:
        rows = []
        for name in args.report:
            rows += json.loads((LAB / "runs" / f"{name}.json").read_text())
        report(rows)
        return
    post = http_post(args.server)
    # The settings of every model request, for both designs alike. max_tokens=400: enough for
    # any answer here, and a cap on a model that rambles (as in 'The agent loop from scratch').
    settings = {"temperature": args.temperature, "max_tokens": 400}
    if args.ask:
        show(args.ask, post, settings)
        return
    if args.route:  # the two routers' own choices, before and after check_route()
        for name, route in (("rules", route_by_rules(args.route)),
                            ("model", route_by_model(args.route, post, settings))):  # fmt: skip
            print(f"{name} router: {route}, after the check: {check_route(route, args.route)}")
        return
    questions = [one for one in QUESTIONS if args.only in (None, one.kind)]
    save = None
    if args.save:
        (LAB / "runs").mkdir(exist_ok=True)
        save = LAB / "runs" / f"{args.save}.json"
    rows = measure(post, settings, args.runs, questions, args.systems.split(","), save)
    report(rows)


if __name__ == "__main__":
    main()
