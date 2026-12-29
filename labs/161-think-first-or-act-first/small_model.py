"""Routing: Qwen3-8B plans, the small Qwen3-1.7B carries the plan out and writes the answer.

Run it with the server running the small model (small_server.py) and the database up, from
the project folder:

    uv run python labs/161-think-first-or-act-first/small_model.py --save small
    uv run python labs/161-think-first-or-act-first/compare.py --report small
    uv run python labs/161-think-first-or-act-first/small_model.py --server http://127.0.0.1:8161 ...

What the script does:
    1. It reads the plans that Qwen3-8B wrote in the main run (runs/main.json): the first
       plan of the design "plan" (no thinking) and of "plan_think" (thinking on), for each
       of the 32 questions.
    2. It answers every question with three designs, on whatever model the server runs
       (Qwen3-1.7B for the run on the page):
         react_small       the whole ReAct loop on the small model (agents.react)
         plan_small        8B's plan without thinking, carried out and answered by the small model
         plan_think_small  8B's thinking plan, carried out and answered by the small model
    3. For the two plan designs, the planner's request is not sent to the server: a stand-in
       answers it with the saved plan, at once and with no tokens (the planner's real cost
       is in runs/main.json). A replan has no saved answer: the stand-in returns the steps of
       the saved plan that have not run yet (the replan request says "starting from step N"),
       so the small model goes on with the large model's plan.
    4. It saves the rows in the format of compare.py, so `compare.py --report NAME` prints
       the same tables.

Words used below:
    stand-in   a function that answers in place of the model, from saved data
    routing    sending each kind of request to the model that suits it: here the planning
               to the large model, the steps and the answer to the small one
"""

import argparse
import json
import re
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))  # agents.py, compare.py and question_set.py sit next to this file

import compare
from agents import plan_and_execute, react
from question_set import load

from orbit.llm.chat import http_post

DESIGNS = {"react_small": None, "plan_small": "plan", "plan_think_small": "plan_think"}


def saved_plans(name: str = "main") -> dict:
    """The first plan of each (design, question text) in runs/NAME.json."""
    text_of = {item.id: item.text for item in load()}
    rows = json.loads((compare.RUNS / f"{name}.json").read_text())
    return {
        (row["design"], text_of[row["id"]]): row["plans"][0] if row["plans"] else None
        for row in rows
        if row["design"] in ("plan", "plan_think")
    }


def with_saved_plan(plan, post):
    """Wrap `post` so that planner requests get `plan` and every other request goes on.

    The planner's requests are the only ones with a "response_format" (they ask for a JSON
    plan). The first one gets the saved plan. A replan ("Write only the remaining steps,
    starting from step N") gets the saved plan from step N on: the rest of the same plan."""

    def routed(path: str, body: dict) -> dict:
        if not body.get("response_format"):
            return post(path, body)  # executor and answer: the model on the server
        if plan is None:  # the saved plan had been cut off at max_tokens
            return {"choices": [{"message": {"content": ""}, "finish_reason": "length"}]}
        asked = body["messages"][-1]["content"]
        start = re.search(r"starting from step (\d+)", asked)
        steps = plan[int(start.group(1)) - 1 :] if start else plan
        content = json.dumps({"steps": steps})
        return {"choices": [{"message": {"content": content}, "finish_reason": "stop"}]}

    return routed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--server", default="http://127.0.0.1:8000")
    parser.add_argument("--designs", nargs="+", default=list(DESIGNS), choices=list(DESIGNS))
    parser.add_argument("--only", nargs="*", default=[], help="question ids or groups")
    parser.add_argument("--plans-from", default="main", help="runs/NAME.json with the plans")
    parser.add_argument("--save", help="write the answers to runs/NAME.json")
    args = parser.parse_args()
    plans = saved_plans(args.plans_from)

    # The three designs, in the form compare.measure() expects: (question, post) -> Outcome.
    def plan_design(source: str):
        def run(question: str, post):
            routed = with_saved_plan(plans[(source, question)], post)
            return plan_and_execute(question, routed, temperature=0)

        return run

    compare.DESIGNS["react_small"] = lambda q, post: react(q, post, temperature=0, max_tokens=800)
    for design, source in DESIGNS.items():
        if source:
            compare.DESIGNS[design] = plan_design(source)
    post = http_post(args.server, timeout=600)
    compare.report(compare.measure(post, args.designs, 1, args.only, args.save))


if __name__ == "__main__":
    main()
