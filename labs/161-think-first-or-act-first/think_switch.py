"""Thinking on and off for one request: what the prompt, the answer and the bill look like.

Run it with the model server running (src/orbit/serving/llm_server.py), from the project folder:

    uv run python labs/161-think-first-or-act-first/think_switch.py
    uv run python labs/161-think-first-or-act-first/think_switch.py --runs 3 --server http://127.0.0.1:8161

What the script does:
    1. It asks the server's /tokenize address for the prompt of one question twice, without
       and with "chat_template_kwargs": {"enable_thinking": true}, and prints how the two
       prompts end: with thinking off, Qwen3's chat template writes an empty thinking block
       for the model; with thinking on, it does not, and the model starts with <think>.
    2. It asks the planner of agents.py for the plan of one chain question (two orders, six
       calls), with thinking off and on, `--runs` times each, and prints for every answer: the
       steps of the plan, the tokens (and how many of them were thinking), the seconds, and
       the first lines of the reasoning, which the server sends apart from the answer in
       message["reasoning"].

Words used below:
    thinking         Qwen3's reasoning between <think> and </think>, written before the answer
    reasoning tokens the tokens of that reasoning; they are answer tokens, and are paid for
    chat template    the recipe that turns the messages into the one text the model reads
"""

import argparse
import statistics
import sys
import time
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from agents import ALL_TOOLS, THINK_ON, ask_planner

from orbit.llm.chat import http_post

QUESTION = (
    "Start with the date 2018-01-01. Then, for each of these orders, one after the other: look "
    "up the order, count the days from its purchase to its delivery, and move the current date "
    "forward by that many days. Orders: 00bf1320ffb5fe47a845feca16c0e0b4, "
    "00e054d0da011d5016f31011af488f4f. What is the final date?"
)


class Keep:
    """Wraps the function that sends requests and keeps the last answer, to read its numbers."""

    def __init__(self, post):
        self.post, self.last = post, None

    def __call__(self, path: str, body: dict) -> dict:
        self.last = self.post(path, body)
        return self.last


def show_prompts(post) -> None:
    """Step 1: how the prompt ends with thinking off and on."""
    messages = [{"role": "user", "content": "What is 17 * 23?"}]
    for label, extra in (("off", {}), ("on", {"chat_template_kwargs": THINK_ON})):
        answer = post("/tokenize", {"messages": messages, **extra})
        print(f"thinking {label:3}: {answer['count']} tokens, the prompt ends with "
              f"{answer['prompt'][-45:]!r}")  # fmt: skip


def plan_both_ways(post, runs: int) -> None:
    """Step 2: the planner with thinking off and on, `runs` times each."""
    for think in (False, True):
        seconds, tokens, thought = [], [], []
        for run in range(1, runs + 1):
            keep = Keep(post)
            started = time.perf_counter()
            steps, problem = ask_planner(f"Question: {QUESTION}", keep, ALL_TOOLS, think, {})
            seconds.append(time.perf_counter() - started)
            usage = keep.last["usage"]
            tokens.append(usage["total_tokens"])
            thought.append(usage.get("completion_tokens_details", {}).get("reasoning_tokens", 0))
            label = "on " if think else "off"
            print(f"\nthinking {label} run {run}: {len(steps or [])} steps, "
                  f"{usage['completion_tokens']} answer tokens ({thought[-1]} thinking), "
                  f"{seconds[-1]:.1f} s {problem}")  # fmt: skip
            for number, step in enumerate(steps or [], 1):
                print(f"    {number}. {step['tool']}: {step['task'][:110]}")
            reasoning = keep.last["choices"][0]["message"].get("reasoning")
            if reasoning:
                print("    reasoning starts: " + reasoning[:300].replace("\n", " ") + " ...")
        print(f"thinking {'on' if think else 'off'}: median {statistics.median(seconds):.1f} s, "
              f"{statistics.median(tokens):.0f} tokens, {statistics.median(thought):.0f} thinking")  # fmt: skip


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--server", default="http://127.0.0.1:8000")
    parser.add_argument("--runs", type=int, default=1)
    args = parser.parse_args()
    post = http_post(args.server, timeout=600)
    show_prompts(post)
    plan_both_ways(post, args.runs)


if __name__ == "__main__":
    main()
