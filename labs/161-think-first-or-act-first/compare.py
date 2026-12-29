"""Measure ReAct against plan-and-execute, with and without thinking for the planner.

Run it with the model server running (src/orbit/serving/llm_server.py) and the database up,
from the project folder:

    uv run python labs/161-think-first-or-act-first/compare.py --ask "question"     # one question, every design
    uv run python labs/161-think-first-or-act-first/compare.py --save t0            # 32 questions, 4 designs, once
    uv run python labs/161-think-first-or-act-first/compare.py --designs plan_think --runs 2 --first-run 2 --save think
    uv run python labs/161-think-first-or-act-first/compare.py --report t0 think    # the tables, from saved runs
    uv run python labs/161-think-first-or-act-first/compare.py --server http://127.0.0.1:8161 ...

What the script does:
    1. It loads the 32 questions of question_set.py: 10 easy, 10 multi-step, 12 chains.
    2. It answers each question with each design, the designs taking turns on each question
       (so a slow moment of the server does not hit one design only):
         react          the agent loop, one call at a time (agents.react)
         react_thought  the same, with a visible "Thought:" line asked for before each call
         plan           plan-and-execute, planner without thinking (agents.plan_and_execute)
         plan_think     plan-and-execute, thinking switched on for the planner only
         plan_t06       a check: the planner without thinking, but sampled like plan_think
                        (temperature 0.6, top-p 0.95), to tell thinking from randomness
         react_think    a check: ReAct with thinking on for EVERY request
         plan_fill      plan-and-execute in the style of ReWOO: the plan holds every call's
                        arguments, with placeholders (#E1.delivered) that code fills in, so
                        no model request per step (agents.plan_and_fill)
         plan_fill_think  the same, with thinking on for the planner only
       Every request except the thinking ones uses temperature 0 (always the most likely
       token), so those runs repeat word for word on our server ('Workflow or agent?').
    3. For each answer it records: right or wrong (the facts of question_set.py), the tool
       calls in order, model requests, tool calls, tokens and thinking tokens (from the
       server's "usage" field), seconds, replans, failed tool calls, and why it stopped.
       --save writes all of it to runs/NAME.json, after every question.
    4. --report prints, per design and group: right answers, and the medians of requests,
       tool calls, tokens, thinking tokens and seconds; the totals; the chains by length; the
       late-order questions' use of the date tool and the handbook; for plan designs, the rule
       questions that got an empty first plan and the median planning seconds per group; the
       calls, tokens and seconds per role (plan, execute, answer, react); and, over several
       runs, how often an answer flipped between right and wrong.

Words used below:
    design   one way of running the agent (the list above)
    median   the middle value when the values are sorted: half are smaller, half larger
    flip     a question answered right in one run and wrong in another
"""

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))  # agents.py and question_set.py sit next to this file

from agents import plan_and_execute, plan_and_fill, react
from question_set import is_right, load

from orbit.llm.chat import http_post

RUNS = LAB / "runs"
GROUPS = ["easy", "multi", "hard"]
DESIGNS = {
    "react": lambda q, post: react(q, post, temperature=0, max_tokens=800),
    "react_thought": lambda q, post: react(q, post, thought=True, temperature=0, max_tokens=800),
    "plan": lambda q, post: plan_and_execute(q, post, temperature=0),
    "plan_think": lambda q, post: plan_and_execute(q, post, think_plan=True, temperature=0),
    "react_think": lambda q, post: react(q, post, think=True, max_tokens=2500),
    "plan_fill": lambda q, post: plan_and_fill(q, post, temperature=0),
    "plan_fill_think": lambda q, post: plan_and_fill(q, post, think_plan=True, temperature=0),
}
MAIN = ["react", "react_thought", "plan", "plan_think"]


def plan_t06(question, post):
    """The check: the planner without thinking, sampled at 0.6 / 0.95 like the thinking one.
    Only the planner's requests are sampled; executor and answer stay at temperature 0."""

    def sampled(path: str, body: dict) -> dict:
        if body.get("response_format"):  # only the planner asks for a JSON plan
            body = {**body, "temperature": 0.6, "top_p": 0.95}
        return post(path, body)

    return plan_and_execute(question, sampled, temperature=0)


DESIGNS["plan_t06"] = plan_t06


def answer(design: str, item, post) -> dict:
    """Answer one question with one design; one row of results."""
    outcome = DESIGNS[design](item.text, post)
    return {
        "design": design,
        "id": item.id,
        "group": item.group,
        "right": is_right(outcome.answer, item),
        "answer": outcome.answer,
        "path": outcome.path,
        "calls": outcome.calls,
        "tools": outcome.tools,
        "tokens": outcome.tokens,
        "thinking": outcome.thinking,
        "seconds": round(outcome.seconds, 2),
        "replans": outcome.replans,
        "failed": outcome.failed,
        "stop": outcome.stop,
        "plans": outcome.plans,
        "roles": outcome.roles,
    }


def measure(
    post, designs: list[str], runs: int, only: list[str], save: str | None, first: int = 1
) -> list[dict]:
    """Every question with every design, `runs` times (numbered from `first`); saved after
    every question."""
    items = [item for item in load() if not only or item.id in only or item.group in only]
    rows = []
    for run in range(first, first + runs):
        for item in items:
            for design in designs:  # the designs take turns on each question
                row = answer(design, item, post) | {"run": run}
                rows.append(row)
                mark = {True: "right", False: "WRONG", None: "-"}[row["right"]]
                print(f"run {run} {item.id:10} {design:13} {mark:5} calls {row['calls']:2} "
                      f"tokens {row['tokens']:6} thinking {row['thinking']:5} "
                      f"{row['seconds']:6.1f} s  {' > '.join(row['path'])}", flush=True)  # fmt: skip
            if save:
                RUNS.mkdir(exist_ok=True)
                (RUNS / f"{save}.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))
    return rows


def median(values: list) -> float:
    return statistics.median(values) if values else 0


def report(rows: list[dict]) -> None:
    """Print the tables of the page from saved rows."""
    designs = list(dict.fromkeys(row["design"] for row in rows))
    runs = max(row["run"] for row in rows)
    print(f"=== {len(rows)} answers, {runs} run(s) ===")
    for design in designs:
        mine = [row for row in rows if row["design"] == design]
        n_runs = len({row["run"] for row in mine})
        print(f"\n{design} ({n_runs} run(s))")
        for group in [*GROUPS, "all"]:
            part = [row for row in mine if group in ("all", row["group"])]
            if not part:
                continue
            checked = [row for row in part if row["right"] is not None]
            right = sum(row["right"] for row in checked)
            print(
                f"  {group:5} right {right}/{len(checked)}; median calls {median([r['calls'] for r in part])}, "
                f"tools {median([r['tools'] for r in part])}, tokens {median([r['tokens'] for r in part]):.0f}, "
                f"thinking {median([r['thinking'] for r in part]):.0f}, seconds {median([r['seconds'] for r in part]):.1f}; "
                f"total tokens {sum(r['tokens'] for r in part) / n_runs:.0f}, seconds {sum(r['seconds'] for r in part) / n_runs:.0f} per run"
            )  # fmt: skip
        for length in (2, 3, 4):
            part = [row for row in mine if row["id"].startswith(f"chain{length}-")]
            if part:
                right = sum(bool(row["right"]) for row in part)
                # Plan-and-execute only: how many steps the FIRST plan had (a full plan of a
                # chain has 3 per order: look up, count, move the date).
                first = [len(r["plans"][0] or []) for r in part if r["plans"]]
                plans = (
                    f", first plan's steps {sorted(first)} (full: {3 * length})" if first else ""
                )
                print(f"        chains of {length}: right {right}/{len(part)}, median calls "
                      f"{median([r['calls'] for r in part])}, tokens {median([r['tokens'] for r in part]):.0f}, "
                      f"seconds {median([r['seconds'] for r in part]):.1f}{plans}")  # fmt: skip
        chains = [row for row in mine if row["id"].startswith("chain")]
        if chains:  # did the model move the date with the tool, or in its head?
            used = sum("add_days" in row["path"] for row in chains)
            print(f"        chains that called add_days: {used}/{len(chains)}")
        late = [row for row in mine if row["id"].startswith("late-")]
        if late:
            dates = sum("days_between" in row["path"] for row in late)
            book = sum("search_handbook" in row["path"] for row in late)
            print(
                f"  late questions: used days_between {dates}/{len(late)}, searched the handbook {book}/{len(late)}"
            )
        # Plan designs only: the rule questions that got an empty first plan (no search).
        empty = [r["id"] for r in mine if r["id"].startswith("handbook") and r["plans"][:1] == [[]]]
        if any(r["plans"] for r in mine):
            print(f"  empty first plans on rule questions: {len(empty)} {empty}")
        # Where the time and tokens went, per role (plan, execute, answer, react), per run.
        roles: dict[str, list] = {}
        for row in mine:
            for role, counts in row["roles"].items():
                total = roles.setdefault(role, [0, 0, 0.0])
                total[0] += counts["calls"]
                total[1] += counts["tokens"]
                total[2] += counts["seconds"]
        print("  per role, per run: " + "; ".join(
            f"{role} {calls / n_runs:.0f} calls, {tokens / n_runs:.0f} tokens, {seconds / n_runs:.0f} s"
            for role, (calls, tokens, seconds) in roles.items()))  # fmt: skip
        stops = sorted({row["stop"] for row in mine})
        replans = sum(row["replans"] for row in mine)
        failed = sum(row["failed"] for row in mine)
        print(f"  stops {stops}; replans {replans}; failed tool calls {failed}")
        thinking = [
            r["roles"].get("plan", {}).get("thinking", 0) for r in mine if r["roles"].get("plan")
        ]
        if any(r["roles"].get("plan") for r in mine):
            by_group = ", ".join(
                f"{group} {median([r['roles']['plan']['seconds'] for r in mine if r['group'] == group]):.1f}"
                for group in GROUPS if any(r["group"] == group for r in mine))  # fmt: skip
            print(f"  median planning seconds per group: {by_group}")
        if any(thinking):
            plan_seconds = [r["roles"]["plan"]["seconds"] for r in mine if r["roles"].get("plan")]
            print(f"  planner: median thinking tokens {median(thinking):.0f} (most {max(thinking)}), "
                  f"median planning seconds {median(plan_seconds):.1f} (most {max(plan_seconds):.1f})")  # fmt: skip
        if n_runs > 1:
            by_id: dict[str, set] = {}
            for row in mine:
                if row["right"] is not None:
                    by_id.setdefault(row["id"], set()).add(row["right"])
            flips = sorted(qid for qid, seen in by_id.items() if len(seen) > 1)
            print(f"  right in one run and wrong in another: {len(flips)} {flips}")


def show(question: str, post, designs: list[str]) -> None:
    """One question through each design, with every step."""
    for design in designs:
        started = time.perf_counter()
        outcome = DESIGNS[design](question, post)
        print(f"--- {design}: {outcome.calls} model calls, {outcome.tools} tool calls, "
              f"{outcome.tokens} tokens ({outcome.thinking} thinking), "
              f"{time.perf_counter() - started:.1f} s, stop {outcome.stop}")  # fmt: skip
        for number, plan in enumerate(outcome.plans):
            label = "plan" if number == 0 else f"replan {number}"
            for step_number, step in enumerate(plan or [], 1):
                detail = step.get("task") or json.dumps(step.get("arguments"))
                print(f"    {label} {step_number}. {step['tool']}: {detail}")
        print(f"    path: {' > '.join(outcome.path)}")
        print(f"    answer: {outcome.answer}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--server", default="http://127.0.0.1:8000")
    parser.add_argument("--designs", nargs="+", default=MAIN, choices=list(DESIGNS))
    parser.add_argument("--runs", type=int, default=1)
    parser.add_argument("--first-run", type=int, default=1, help="the number of the first run")
    parser.add_argument("--only", nargs="*", default=[], help="question ids or groups")
    parser.add_argument("--save", help="write the answers to runs/NAME.json")
    parser.add_argument("--report", nargs="*", help="print the tables from runs/NAME.json")
    parser.add_argument("--ask", help="one question through every design, step by step")
    args = parser.parse_args()
    if args.report:
        rows = []
        for name in args.report:
            rows += json.loads((RUNS / f"{name}.json").read_text())
        report(rows)
        return
    post = http_post(args.server, timeout=600)
    if args.ask:
        show(args.ask, post, args.designs)
        return
    report(measure(post, args.designs, args.runs, args.only, args.save, args.first_run))


if __name__ == "__main__":
    main()
