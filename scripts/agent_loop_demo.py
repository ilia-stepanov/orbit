"""The agent loop with Qwen3-8B: answer one question step by step, or compare it with one round.

Run it with the model server running (src/orbit/serving/llm_server.py), from the project folder:

    uv run python scripts/agent_loop_demo.py --ask "How many days late was order 001c85b5f68d2be0cb0797afc9e8ce9a?"
    uv run python scripts/agent_loop_demo.py                 # 30 questions, one round and loop
    uv run python scripts/agent_loop_demo.py --runs 3        # three times, for the timings
    uv run python scripts/agent_loop_demo.py --only chain    # only the six questions that need a chain
    uv run python scripts/agent_loop_demo.py --server http://127.0.0.1:8156

The order tool reads the shop's database (PostgreSQL, read only, as the account orbit_reader
of 'A safe SQL tool'), so the database must be running too.

What the script does:
    1. It takes the three tools of 'Function calling' (search_handbook, order_status,
       days_between) and its 24 questions from scripts/function_calling_demo.py, and adds 6
       questions that need a CHAIN of calls: the second call needs the result of the first
       (first look the order up, then count the days between the dates it gave back).
    2. --ask: runs the agent loop (src/orbit/agent/loop.py) on one question and prints every
       step: what the model asked, what each tool gave back, the tokens and the seconds.
    3. Without --ask: asks every question twice, once with ONE ROUND (ask_with_tools from
       'Function calling': at most one batch of calls, then a forced text answer) and once
       with THE LOOP (the model may call again and again, up to 8 steps). For each way it
       counts:
         - final answers that contain the expected fact (for example "8 days")
         - steps (requests to the model) and tool calls per question
         - tool calls that failed (unknown tool, wrong arguments, the tool raised an error),
           and questions that needed no tool but got a call
         - tokens (prompt and answer of every request, added up) and seconds per question
       and prints the medians, and the questions whose answer missed the fact.

Words used below:
    agent loop   ask the model; if it asks for tools, run them and show it the results; repeat
                 until it answers without asking for a tool (the final answer)
    round        one batch of tool calls and one answer: question -> calls -> results ->
                 answer, two requests (or one request if the model calls nothing)
    step         one request to the model, with the tool calls it asked for
    chain        calls that must come one after the other, because the second needs what the
                 first gave back
    median       the middle value when the values are sorted: half are smaller, half larger.
                 Unlike the average, one slow question does not move it much.
    token        a small piece of text that the model reads or writes in one step
"""

import argparse
import statistics
import time

# The tools and the 24 questions of 'Function calling', from the script next to this one.
# (Python finds it because a script's own folder is searched first for imports.)
from function_calling_demo import QUESTIONS, TOOLS, has_facts, q

from orbit.agent.loop import run_agent
from orbit.agent.tools import ask_with_tools
from orbit.llm.chat import http_post

# ------------------------------------------------------------------ six questions that need a chain

# Each one needs order_status first, and then days_between with the dates it gave back (or
# the handbook for the rule that fits). One round cannot do that: the model does not know
# the dates before the first result comes back. The facts were checked in the database:
# 001c85b5... promised 2017-12-14, delivered 2017-12-22 (8 days late); 0030d783... bought
# 2017-11-24, delivered 2018-01-06 (43 days); 00010242... promised 2017-09-29, delivered
# 2017-09-20 (9 days early); 0032d074... promised 2018-04-17, delivered 2018-04-29 (12 days
# late: more than 10, so the customer may cancel for a full refund); 003a94f7... 2018-08-03 to
# 2018-08-24 (21 days) and 00130c0e... 2018-06-11 to 2018-06-13 (2 days): 19 days apart.
CHAIN = [
    q("How many days late was order 001c85b5f68d2be0cb0797afc9e8ce9a?",
      "chain", facts=[["8 day", "eight day"]]),
    q("How many days did order 0030d783f979fbc5981e75613b057344 take from purchase to delivery?",
      "chain", facts=[["43 day", "forty-three day"]]),
    q("How many days before the promised date did order 00010242fe8c5a6d1ba2dd792cb16214 arrive?",
      "chain", facts=[["9 day", "nine day"]]),
    q("How many days late was order 0032d07457ae9c806c79368d7d9ce96b, and what does Orbit's "
      "handbook say the customer gets for a delay that long?",
      "chain", facts=[["12 day", "twelve day"], ["cancel", "full refund"]]),
    q("Was order 001c85b5f68d2be0cb0797afc9e8ce9a late? If so, by how many days, and what does "
      "the handbook say the customer gets for that?",
      "chain", facts=[["8 day", "eight day"], ["discount code", "r$ 20", "r$20"]]),
    q("Which order took longer from purchase to delivery, 003a94f778ef8cfd50247c8c1b582257 or "
      "00130c0eee84a3d909e75bc08c5c3ca1, and by how many days?",
      "chain", facts=[["003a94f7"], ["19 day", "nineteen day"]]),
]  # fmt: skip

ALL = QUESTIONS + CHAIN  # 30 questions: 24 of 'Function calling' and the 6 above

# ------------------------------------------------------------------ one question, step by step


def show_run(run) -> None:
    """Print every step of an AgentRun: the calls, the results, tokens and seconds."""
    for number, step in enumerate(run.steps, start=1):
        usage = step.usage
        print(
            f"--- step {number}: {usage.get('prompt_tokens')} tokens read, "
            f"{usage.get('completion_tokens')} written, {step.seconds:.1f} s"
        )
        if step.calls:
            if step.text:  # what the model wrote next to its calls, if anything
                print(f"  [model says]   {step.text}")
            for use in step.calls:
                print(f"  [model asks]   {use.name}({use.arguments})")
                mark = "" if use.ok else " (failed)"
                print(f"  [tool result]{mark} {use.result[:240]}")
        else:
            print(f"  [final answer] {step.text}")
    if run.answer is None:
        print(f"--- no final answer after {len(run.steps)} steps (the max_steps guard)")
    print(f"--- {len(run.steps)} steps, {run.tokens()} tokens, {run.seconds():.1f} s in all")


# ------------------------------------------------------------------ one round against the loop


def one_round(question, post, settings) -> dict:
    """Ask with ONE round ('Function calling'); return what we count."""
    result = ask_with_tools(question.text, TOOLS, post=post, **settings)
    return {
        "answer": result.answer,
        "steps": len(result.seconds),
        "calls": len(result.calls),
        "failed": sum(not use.ok for use in result.calls),
        "tokens": sum(usage.get("total_tokens", 0) for usage in result.usage),
        "seconds": sum(result.seconds),
        "stopped": False,  # one round always ends with an answer
    }


def loop(question, post, settings) -> dict:
    """Ask with THE LOOP (up to 8 steps); return what we count."""
    started = time.perf_counter()
    run = run_agent(question.text, TOOLS, post=post, max_steps=8, **settings)
    return {
        "answer": run.answer,
        "steps": len(run.steps),
        "calls": sum(len(step.calls) for step in run.steps),
        "failed": sum(not use.ok for step in run.steps for use in step.calls),
        "tokens": run.tokens(),
        "seconds": time.perf_counter() - started,  # the model and the tools together
        "stopped": run.answer is None,  # the max_steps guard ended it
    }


def measure(post, settings: dict, runs: int, questions: list) -> None:
    """Ask every question with both ways, `runs` times; print counts and medians."""
    median = statistics.median
    for name, ask in (("one round", one_round), ("loop", loop)):
        rows = []
        for run in range(1, runs + 1):
            right = with_facts = 0
            right_by_kind: dict[str, list[int]] = {}
            for question in questions:
                row = ask(question, post, settings)
                rows.append(row)
                row["kind"] = question.kind
                if question.facts:
                    ok = has_facts(row["answer"], question.facts)
                    with_facts += 1
                    right += ok
                    counts = right_by_kind.setdefault(question.kind, [0, 0])
                    counts[0] += ok
                    counts[1] += 1
                    if not ok and run == 1:
                        print(f"  [{name}, {question.kind}] {question.text}")
                        print(f"      {row['steps']} steps, {row['calls']} calls; answer: "
                              f"{(row['answer'] or '')[:200]!r}")  # fmt: skip
            kinds = ", ".join(f"{kind} {a}/{b}" for kind, (a, b) in right_by_kind.items())
            print(f"{name}, run {run}: final answer has the fact {right}/{with_facts} ({kinds})")
        need_none = [row for row in rows if row["kind"] == "none"]
        print(
            f"{name}: per question, median over {len(rows)} answers: "
            f"steps {median(r['steps'] for r in rows):.0f} (max {max(r['steps'] for r in rows)}), "
            f"tool calls {median(r['calls'] for r in rows):.0f}, "
            f"tokens {median(r['tokens'] for r in rows):.0f}, "
            f"seconds {median(r['seconds'] for r in rows):.2f}"
        )
        chain = [row for row in rows if row["kind"] in ("two", "chain")]
        if chain:
            print(
                f"{name}: questions that need two or more calls ({len(chain)} answers): "
                f"steps {median(r['steps'] for r in chain):.0f}, "
                f"tool calls {median(r['calls'] for r in chain):.0f}, "
                f"tokens {median(r['tokens'] for r in chain):.0f}, "
                f"seconds {median(r['seconds'] for r in chain):.2f}"
            )
        print(
            f"{name}: failed tool calls {sum(r['failed'] for r in rows)}, "
            f"stopped by the guard {sum(r['stopped'] for r in rows)}, "
            f"calls without need {sum(r['calls'] > 0 for r in need_none)}/{len(need_none)}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--server", default="http://127.0.0.1:8000")
    parser.add_argument("--ask", help="one question with the loop, every step printed")
    parser.add_argument("--runs", type=int, default=1, help="how many times to ask the set")
    parser.add_argument("--only", help="only questions of this kind (chain, two, handbook, ...)")
    parser.add_argument("--temperature", type=float, default=0.0)
    args = parser.parse_args()
    post = http_post(args.server)
    # The settings of every request. temperature 0: the model always takes its most likely
    # next token, so a run can be repeated. max_tokens=400: enough for any answer here.
    settings = {"temperature": args.temperature, "max_tokens": 400}
    if args.ask:
        show_run(run_agent(args.ask, TOOLS, post=post, **settings))
    else:
        questions = [one for one in ALL if args.only in (None, one.kind)]
        measure(post, settings, args.runs, questions)


if __name__ == "__main__":
    main()
