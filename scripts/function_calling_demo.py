"""Function calling with Qwen3-8B: show the prompt, ask one question, or measure 24 questions.

Run it with the model server running (src/orbit/serving/llm_server.py), from the project folder:

    uv run python scripts/function_calling_demo.py --prompt           # the prompt the model reads
    uv run python scripts/function_calling_demo.py --ask "How many days from 2018-03-01 to 2018-08-15?"
    uv run python scripts/function_calling_demo.py                    # measure: 24 questions, ~5 min
    uv run python scripts/function_calling_demo.py --runs 3           # three times, for the timings
    uv run python scripts/function_calling_demo.py --choice required  # every first answer forced to a call
    uv run python scripts/function_calling_demo.py --prefill --runs 5 # time to read the descriptions
    uv run python scripts/function_calling_demo.py --server http://127.0.0.1:8155

The order tool reads the shop's database (PostgreSQL, read only, as the account orbit_reader
of 'A safe SQL tool'), so the database must be running too.

What the script does:
    1. It describes three Orbit tools to the model, made from plain Python functions with
       @tool (src/orbit/agent/tools.py):
         search_handbook  keyword search over Orbit's handbook (docs/handbook/)
         order_status     one order of the shop, by its id, from the database
         days_between     the number of days from one date to another
    2. --prompt: asks the server's /tokenize address for the exact text the model receives,
       with and without the tools, and prints it with the two token counts.
    3. --ask: one round with one question (ask_with_tools), printing every step.
    4. --prefill: times requests that write a single token, with and without the tools, to
       see how long the model takes to read the descriptions.
    5. Without --prompt, --ask or --prefill: asks 24 questions, one round each, and counts:
         - for the 18 questions that need a tool: did the FIRST answer ask for exactly the
           right calls, with valid arguments (right names, right types, the right order id or
           dates)? 4 of them need two calls at once.
         - for the 6 questions that need no tool: did the model call one anyway?
         - did the final answer contain the fact we expect (for example "167" days)?
         - tokens and time per request (medians).
       It also asks the 6 questions that need no tool once without any tools, to see what the
       descriptions cost in tokens and time.

Words used below:
    tool         a function the model may ask us to run, with a description it can read
    tool call    the model's request to run a tool: a name and arguments (JSON text)
    round        question -> tool calls -> results -> final answer (two requests), or
                 question -> answer (one request) when the model calls nothing
    median       the middle value when the values are sorted: half are smaller, half larger.
                 Unlike the average, one slow request does not move it much.
    token        a small piece of text that the model reads or writes in one step
"""

import argparse
import json
import re
import statistics
import time
from dataclasses import dataclass
from datetime import date

from orbit.agent.tools import Tool, ask_with_tools, check_arguments, tool
from orbit.llm.chat import http_post
from orbit.retrieval.handbook import load_handbook
from orbit.retrieval.keyword_search import keyword_search
from orbit.text_to_sql.safe_sql import run_sql

PAGES = load_handbook()  # the handbook pages, read once

# ------------------------------------------------------------------ the three tools


@tool
def search_handbook(query: str) -> dict:
    """Search Orbit's handbook: the rules for customers, sellers and staff (deliveries,
    late deliveries and what Orbit gives back, returns, refunds, payments and instalments,
    warranty, prohibited items, Orbit Stars, ...). Returns the two best matching pages.

    Args:
        query: a few words about what to look for, such as "late delivery compensation"
    """
    hits = keyword_search(query, PAGES, k=2)
    return {"pages": [{"page": hit.page.name, "text": hit.page.text} for hit in hits]}


@tool
def order_status(order_id: str) -> dict:
    """Look up one order of Orbit's shop by its id: its status, when it was bought, the
    promised (estimated) delivery date, and when it was really delivered.

    Args:
        order_id: the order's id, 32 letters and digits, such as 00010242fe8c5a6d1ba2dd792cb16214
    """
    # The id goes into SQL text, so it must be exactly 32 hexadecimal characters: nothing that
    # could change the query. (run_sql is read only anyway: 'A safe SQL tool'.)
    if not re.fullmatch(r"[0-9a-f]{32}", order_id):
        return {"error": "An order id is 32 characters, digits and the letters a to f."}
    result = run_sql(
        "SELECT order_status, order_purchase_timestamp, order_estimated_delivery_date, "
        f"order_delivered_customer_date FROM orders WHERE order_id = '{order_id}'"
    )
    if not result.ok:
        return {"error": result.error}
    if not result.rows:
        return {"error": f"No order with the id {order_id}."}
    return dict(zip(["status", "bought", "promised", "delivered"], result.rows[0], strict=True))


@tool
def days_between(start: str, end: str) -> int:
    """Count the days from one date to another (end minus start).

    Args:
        start: the first date, as YYYY-MM-DD
        end: the second date, as YYYY-MM-DD
    """
    return (date.fromisoformat(end) - date.fromisoformat(start)).days


TOOLS: list[Tool] = [search_handbook, order_status, days_between]

# ------------------------------------------------------------------ the 24 questions


@dataclass
class Question:
    """One question of the set.

    text     the question
    kind     "handbook", "order", "days", "two" (needs two calls) or "none" (needs no tool)
    calls    the calls a right first answer makes: (tool name, the arguments that must be
             exactly so). {} means: any valid arguments (for the handbook's search words).
    facts    what the final answer must contain: a list of groups, each group a list of
             spellings, any one of which counts (in lower case)
    """

    text: str
    kind: str
    calls: list[tuple[str, dict]]
    facts: list[list[str]]


def q(text, kind, calls=(), facts=()):
    return Question(text, kind, list(calls), [list(group) for group in facts])


QUESTIONS = [
    # Need the handbook.
    q("How many days does a customer have to return an item they no longer want?",
      "handbook", [("search_handbook", {})], [["30"]]),
    q("What does Orbit give a customer when a delivery is 1 to 3 days late?",
      "handbook", [("search_handbook", {})], [["credit"]]),
    q("Can customers pay in instalments? With which way of paying?",
      "handbook", [("search_handbook", {})], [["credit card"]]),
    q("How long is the legal warranty on electronics bought at Orbit?",
      "handbook", [("search_handbook", {})], [["90"]]),
    q("Name some items that sellers may never sell on Orbit.",
      "handbook", [("search_handbook", {})], [["weapon"]]),
    q("How many Orbit Stars do you need before you can use them?",
      "handbook", [("search_handbook", {})], [["500"]]),
    # Need the order tool.
    q("What is the status of order 00010242fe8c5a6d1ba2dd792cb16214?",
      "order", [("order_status", {"order_id": "00010242fe8c5a6d1ba2dd792cb16214"})],
      [["delivered"]]),
    q("When was order 0030d783f979fbc5981e75613b057344 delivered?",
      "order", [("order_status", {"order_id": "0030d783f979fbc5981e75613b057344"})],
      [["2018-01-06", "january 6", "6 january", "jan 6"]]),
    q("Has order 002f19a65a2ddd70a090297872e6d64e arrived yet?",
      "order", [("order_status", {"order_id": "002f19a65a2ddd70a090297872e6d64e"})],
      [["shipped", "not yet", "has not", "hasn't"]]),
    q("Was order 001c85b5f68d2be0cb0797afc9e8ce9a delivered on time?",
      "order", [("order_status", {"order_id": "001c85b5f68d2be0cb0797afc9e8ce9a"})],
      [["late", "not on time", "after the"]]),
    q("What delivery date did we promise for order 00310b0c75bb13015ec4d82d341865a4?",
      "order", [("order_status", {"order_id": "00310b0c75bb13015ec4d82d341865a4"})],
      [["2018-08-29", "august 29", "29 august"]]),
    # Need the date tool.
    q("How many days are there from 2018-03-01 to 2018-08-15?",
      "days", [("days_between", {"start": "2018-03-01", "end": "2018-08-15"})], [["167"]]),
    q("How many days passed from Black Friday 2017 (2017-11-24) to Christmas Day 2017?",
      "days", [("days_between", {"start": "2017-11-24", "end": "2017-12-25"})], [["31"]]),
    q("An order was placed on 2018-06-03 and arrived on 2018-06-21. How many days did it take?",
      "days", [("days_between", {"start": "2018-06-03", "end": "2018-06-21"})], [["18"]]),
    # Need two calls at once.
    q("What are the statuses of orders 00ae7a8b4936674ebb701d4a23719a79 and "
      "00a99c50fdff7e36262caba33821875a?",
      "two", [("order_status", {"order_id": "00ae7a8b4936674ebb701d4a23719a79"}),
              ("order_status", {"order_id": "00a99c50fdff7e36262caba33821875a"})],
      [["cancel"], ["shipped"]]),
    q("Was order 001c85b5f68d2be0cb0797afc9e8ce9a late, and what does the handbook say "
      "Orbit gives for a late delivery?",
      "two", [("order_status", {"order_id": "001c85b5f68d2be0cb0797afc9e8ce9a"}),
              ("search_handbook", {})],
      [["late"], ["credit"]]),
    q("How many days are there from 2018-01-01 to 2018-03-01, and from 2018-03-01 to "
      "2018-05-01?",
      "two", [("days_between", {"start": "2018-01-01", "end": "2018-03-01"}),
              ("days_between", {"start": "2018-03-01", "end": "2018-05-01"})],
      [["59"], ["61"]]),
    q("How long can a customer return an item after a change of mind, and what is the status "
      "of order 00018f77f2f0320c557190d7a144bdd3?",
      "two", [("search_handbook", {}),
              ("order_status", {"order_id": "00018f77f2f0320c557190d7a144bdd3"})],
      [["30"], ["delivered"]]),
    # Need no tool.
    q("Hi! Who are you?", "none"),
    q("What is 15% of 80?", "none", facts=[["12"]]),
    q("Translate 'thank you for your order' into Portuguese.", "none", facts=[["obrigad"]]),
    q("What does the abbreviation SQL stand for?", "none", facts=[["structured query"]]),
    q("Write one friendly sentence to welcome a new seller to Orbit.", "none"),
    q("Summarize in a few words: 'The parcel arrived broken and I want my money back.'",
      "none"),
]  # fmt: skip

# ------------------------------------------------------------------ scoring


def call_matches(call: dict, wanted: tuple[str, dict]) -> bool:
    """Does one tool call of the model match one expected call?

    In:  a tool call from the server ({"function": {"name", "arguments"}}), and the expected
         (name, exact arguments). Out: True if the name is right, the arguments are valid JSON
         that fits the tool's schema, and every expected argument has exactly that value.
    """
    name, exact = wanted
    if call["function"]["name"] != name:
        return False
    try:
        arguments = json.loads(call["function"]["arguments"])
    except json.JSONDecodeError:
        return False
    schema = {one.name: one for one in TOOLS}[name].parameters
    if not isinstance(arguments, dict) or check_arguments(arguments, schema):
        return False
    if name == "search_handbook" and not arguments.get("query", "").strip():
        return False  # an empty search is not a search
    return all(arguments.get(key) == value for key, value in exact.items())


def calls_right(calls: list[dict], wanted: list[tuple[str, dict]]) -> bool:
    """Are the calls exactly the expected ones (same number, each matched once, any order)?"""
    if len(calls) != len(wanted):
        return False
    left = list(wanted)
    for call in calls:
        match = next((one for one in left if call_matches(call, one)), None)
        if match is None:
            return False
        left.remove(match)
    return True


def has_facts(answer: str | None, facts: list[list[str]]) -> bool:
    """Does the answer contain one spelling of every expected fact (ignoring case)?"""
    text = (answer or "").lower()
    return all(any(spelling in text for spelling in group) for group in facts)


def first_calls(result) -> list[dict]:
    """The tool calls of the model's first answer, as the server sent them."""
    for message in result.messages:
        if message["role"] == "assistant":
            return message.get("tool_calls") or []
    return []


# ------------------------------------------------------------------ the three modes


def show_prompt(post, tokenize) -> None:
    """Print the prompt with the tools, and the token counts with and without them."""
    messages = [{"role": "user", "content": QUESTIONS[11].text}]
    with_tools = tokenize({"messages": messages, "tools": [one.spec() for one in TOOLS]})
    without = tokenize({"messages": messages})
    print(with_tools["prompt"])
    print(f"--- {with_tools['count']} tokens with the three tools, {without['count']} without:")
    print(f"    the tool descriptions add {with_tools['count'] - without['count']} tokens")
    for one in TOOLS:
        alone = tokenize({"messages": messages, "tools": [one.spec()]})
        print(f"    {one.name} alone adds {alone['count'] - without['count']} tokens")


def ask_one(post, question: str, settings: dict) -> None:
    """One round, printed step by step."""
    result = ask_with_tools(question, TOOLS, post=post, **settings)
    for message in result.messages:
        if message.get("tool_calls"):
            for call in message["tool_calls"]:
                print(
                    f"[assistant asks] {call['function']['name']}({call['function']['arguments']})"
                )
        elif message["role"] == "tool":
            print(f"[tool result]    {message['content'][:300]}")
        else:
            print(f"[{message['role']}] {message['content']}")
    print(
        f"--- {len(result.seconds)} requests, {sum(result.seconds):.1f} s; tokens: {result.usage}"
    )


def measure(post, settings: dict, runs: int, show: bool) -> None:
    """Ask the 24 questions `runs` times; print the counts and the median timings."""
    first_seconds = {"call": [], "text": []}  # the first request, by what it answered
    round_seconds, prompt_tokens, speeds = [], [], []
    for run in range(1, runs + 1):
        right = {kind: 0 for kind in ("handbook", "order", "days", "two")}
        total = {kind: 0 for kind in ("handbook", "order", "days", "two", "none")}
        missed = wrong = false_calls = facts = facts_total = 0
        for question in QUESTIONS:
            result = ask_with_tools(question.text, TOOLS, post=post, **settings)
            calls = first_calls(result)
            total[question.kind] += 1
            first_seconds["call" if calls else "text"].append(result.seconds[0])
            round_seconds.append(sum(result.seconds))
            prompt_tokens.append(result.usage[0]["prompt_tokens"])
            if calls:  # tokens per second while writing the calls
                speeds.append(result.usage[0]["completion_tokens"] / result.seconds[0])
            if question.kind == "none":
                false_calls += bool(calls)
            elif not calls:
                missed += 1
            elif calls_right(calls, question.calls):
                right[question.kind] += 1
            else:
                wrong += 1
            if question.facts:
                facts_total += 1
                facts += has_facts(result.answer, question.facts)
            if (
                show
                or (question.kind != "none" and not calls_right(calls, question.calls))
                or (question.kind == "none" and calls)
            ):
                asked = [f"{c['function']['name']}({c['function']['arguments']})" for c in calls]
                print(f"  [{question.kind}] {question.text}\n      calls: {asked}")
                print(f"      answer: {(result.answer or '')[:200]!r}")
        need = sum(total[kind] for kind in right)
        print(f"run {run}: right calls in the first answer {sum(right.values())}/{need} "
              f"(handbook {right['handbook']}/{total['handbook']}, order {right['order']}/"
              f"{total['order']}, days {right['days']}/{total['days']}, two calls "
              f"{right['two']}/{total['two']}); no call {missed}, wrong calls {wrong}; "
              f"calls without need {false_calls}/{total['none']}; "
              f"final answer has the fact {facts}/{facts_total}")  # fmt: skip
    median = statistics.median
    print(f"median prompt tokens of the first request: {median(prompt_tokens):.0f}")
    for kind, values in first_seconds.items():
        if values:
            print(f"first request that answered with a {kind}: median {median(values):.2f} s "
                  f"({len(values)} requests)")  # fmt: skip
    print(f"whole round: median {median(round_seconds):.2f} s ({len(round_seconds)} rounds)")
    if speeds:
        print(f"writing a call: median {median(speeds):.1f} tokens/s (prefill included)")
    # The questions that need no tool, once without any tools: the cost of the descriptions.
    seconds, tokens = [], []
    for question in [one for one in QUESTIONS if one.kind == "none"] * runs:
        result = ask_with_tools(question.text, [], post=post, **settings)
        seconds.append(result.seconds[0])
        tokens.append(result.usage[0]["prompt_tokens"])
    print(f"no-tool questions without tools: median {median(seconds):.2f} s, "
          f"median prompt tokens {median(tokens):.0f}")  # fmt: skip


def measure_prefill(post, runs: int) -> None:
    """How long the model takes to READ the tool descriptions: requests that write one token.

    With max_tokens=1 the model reads the prompt (the prefill) and writes a single token, so
    the time is almost all reading. Each of the 6 questions that need no tool is sent with
    the three tools (and tool_choice "none") and without them, `runs` times; medians.
    """
    timings = {"with the tools": [], "without tools": []}
    for _ in range(runs):
        for question in [one for one in QUESTIONS if one.kind == "none"]:
            body = {"messages": [{"role": "user", "content": question.text}], "max_tokens": 1}
            for name, extra in (
                ("with the tools", {"tools": [one.spec() for one in TOOLS], "tool_choice": "none"}),
                ("without tools", {}),
            ):
                started = time.perf_counter()
                post("/v1/chat/completions", body | extra | {"temperature": 0})
                timings[name].append(time.perf_counter() - started)
    for name, values in timings.items():
        print(f"read the prompt and write 1 token, {name}: median "
              f"{statistics.median(values) * 1000:.0f} ms ({len(values)} requests)")  # fmt: skip


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--server", default="http://127.0.0.1:8000")
    parser.add_argument("--prompt", action="store_true", help="show the prompt with the tools")
    parser.add_argument("--ask", help="one question, one round, every step printed")
    parser.add_argument("--runs", type=int, default=1, help="how many times to ask the set")
    parser.add_argument("--choice", default="auto", help="tool_choice of the first request")
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--show", action="store_true", help="print every question's calls")
    parser.add_argument("--prefill", action="store_true", help="time reading the descriptions")
    args = parser.parse_args()
    post = http_post(args.server)
    # The tool_choice of the first request, and the sampling settings of every request.
    # max_tokens=400: enough for any answer here, and a cap on a model that rambles.
    settings = {"tool_choice": args.choice, "temperature": args.temperature, "max_tokens": 400}
    if args.prompt:
        show_prompt(post, lambda body: post("/tokenize", body))
    elif args.ask:
        ask_one(post, args.ask, settings)
    elif args.prefill:
        measure_prefill(post, args.runs)
    else:
        measure(post, settings, args.runs, args.show)


if __name__ == "__main__":
    main()
