"""Knowing when to stop, with Qwen3-8B: provoke loops, catch them, and measure compounding error.

Run it with the model server running (src/orbit/serving/llm_server.py), from the project folder:

    uv run python scripts/agent_limits_demo.py --loops             # 5 cases, old loop vs limits
    uv run python scripts/agent_limits_demo.py --loops --runs 3    # three times, for the timings
    uv run python scripts/agent_limits_demo.py --wrap-up           # what the user sees at a stop
    uv run python scripts/agent_limits_demo.py --timeout           # a model call that takes too long
    uv run python scripts/agent_limits_demo.py --chains            # compounding error, ~25 min
    uv run python scripts/agent_limits_demo.py --chains --one-call # the same, one call at a time
    uv run python scripts/agent_limits_demo.py --ask "question"    # one question, every step
    uv run python scripts/agent_limits_demo.py --server http://127.0.0.1:8158 --loops

The order tool reads the shop's database (PostgreSQL, read only, as the account orbit_reader
of 'A safe SQL tool'), so the database must be running too.

What the script does:
    1. --loops: asks five questions twice, once with the loop of 'The agent loop from scratch'
       (only max_steps=8) and once with Limits() from src/orbit/agent/limits.py. Four of them
       are made to loop on purpose:
         tickets   a support-ticket search that always finds nothing and says "more pages"
         required  tool_choice "required": the model MUST call a tool at every step, so it
                   can never give a final answer (a real bug in agent code)
         required-order  the same bug on an order question, where the forced call breaks
         circle    two made-up tools that send the model to each other
       and one is a normal question (the 4-step question of 'The agent loop from scratch'),
       to check that the limits change nothing when nothing is wrong. For each run it prints
       the steps, tokens, seconds, the cost at ASSUMED prices, the stop reason, and the reply.
    2. --wrap-up: stops the six chain questions of 'The agent loop from scratch' after one step
       (max_steps=1) and compares three ways to answer the user: one more request with
       tool_choice "none" and nothing else (as one round did), the same with the WRAP_UP
       message of limits.py, and the partial answer that our code writes from the steps.
    3. --timeout: a client that waits at most 2 seconds for each answer, on a question whose
       answer takes longer: the run stops with "model_error". Then it times a tiny request,
       to see how long the server stays busy with the answer nobody waits for any more.
    4. --chains: compounding error. A chain question of n orders ("start at 2018-01-01; for
       each order, add the days from its purchase to its delivery") needs about 3 calls per
       order, each depending on the one before. For n = 1, 2, 3, 4, 6 (six questions each) it
       counts the right final answers, and how often each hop (one order) is right when the
       hop before it was right; then it compares the measured success with p^n. With
       --one-call, the same with a system prompt that asks for one call at a time.

Words used below:
    stop reason     why a run ended: "answer" or a limit ("step_limit", "repeated_call", ...)
    loop detection  noticing the same call again, two calls in turn, or steps with nothing new
    partial answer  what the user gets when the run stops without a final answer
    hop             one order of a chain question: look it up, count its days, move the date
    compounding error  small chances of a mistake at each step, multiplied over many steps
    median          the middle value when the values are sorted: half are smaller, half larger
"""

import argparse
import statistics
import time
from datetime import date, timedelta

# The tools and the chain questions of the earlier pages, from the scripts next to this one.
from agent_loop_demo import CHAIN
from function_calling_demo import TOOLS, days_between, has_facts, order_status

from orbit.agent.limits import WRAP_UP, Limits, partial_answer, trim_repetition
from orbit.agent.loop import run_agent
from orbit.agent.tools import tool
from orbit.llm.chat import http_post
from orbit.text_to_sql.safe_sql import run_sql

# ------------------------------------------------------------------ tools made to loop


@tool
def search_tickets(query: str, page: int = 1) -> dict:
    """Search the customer support tickets of Orbit for a few words. Results come in pages.

    Args:
        query: a few words to look for
        page: which page of results, starting at 1
    """
    # Made up, and broken on purpose: it never finds anything, and always says there is more.
    return {"results": [], "page": page, "more_pages": True}


@tool
def seller_state(order_id: str) -> dict:
    """The state of the seller of an order.

    Args:
        order_id: the order's id
    """
    # Made up: it sends the model to delivery_rule...
    return {"seller_state": "SP", "note": "Now call delivery_rule with the customer's state."}


@tool
def delivery_rule(state: str) -> dict:
    """The delivery promise (days) for a Brazilian state, such as SP or BA.

    Args:
        state: the two-letter state code
    """
    # ...and delivery_rule sends it back to seller_state: a circle.
    return {"error": "The rule depends on the seller's state too. Call seller_state first."}


@tool
def add_days(start: str, days: int) -> str:
    """Move a date forward by a number of days.

    Args:
        start: the date, as YYYY-MM-DD
        days: how many days to add
    """
    return (date.fromisoformat(start) + timedelta(days=days)).isoformat()


# A system prompt of the kind many agents get: never give up. It is what makes the ticket
# search loop: without it, Qwen3 gave up after one empty search.
PERSIST = (
    "You are Orbit's support assistant. Never answer from memory: find every fact with the "
    "tools. If a search finds nothing, search again with other words or the next page. Only "
    "answer when you have found it."
)

# name, question, tools, system prompt, extra settings of every request
CASES = [
    ("tickets",
     "What did customers complain about most in support tickets about late deliveries?",
     [search_tickets], PERSIST, {}),
    ("required", "How many days are there from 2018-03-01 to 2018-08-15?", TOOLS, None,
     {"tool_choice": "required"}),
    ("required-order", "What is the status of order 00010242fe8c5a6d1ba2dd792cb16214?", TOOLS,
     None, {"tool_choice": "required"}),
    ("circle",
     "What delivery promise applies to order 001c85b5f68d2be0cb0797afc9e8ce9a for a customer in BA?",
     [seller_state, delivery_rule], None, {}),
    ("normal",
     ("Was order 001c85b5f68d2be0cb0797afc9e8ce9a late, and what does the handbook say Orbit "
      "gives for a late delivery?"),
     TOOLS, None, {}),
]  # fmt: skip

# ------------------------------------------------------------------ one question, step by step


def show_run(run) -> None:
    """Print every step of an AgentRun, then the stop reason, the numbers and the reply."""
    for number, step in enumerate(run.steps, start=1):
        print(f"--- step {number}: {step.usage.get('prompt_tokens')} tokens read, "
              f"{step.usage.get('completion_tokens')} written, {step.seconds:.1f} s, "
              f"finish_reason {step.finish_reason}")  # fmt: skip
        for use in step.calls:
            mark = "" if use.ok else " (failed or not run)"
            print(f"  [model asks]   {use.name}({use.arguments})")
            print(f"  [tool result]{mark} {use.result[:160]}")
        if not step.calls:
            print(f"  [model says]   {(step.text or '')[:300]!r}")
    print(f"--- stop reason: {run.stop_reason} ({run.stop_detail or 'the model answered'})")
    print(f"--- {len(run.steps)} steps, {run.tokens()} tokens, {run.seconds():.1f} s, "
          f"${run.cost():.6f} at ASSUMED prices")  # fmt: skip
    print(f"--- the user sees:\n{run.reply()}")


# ------------------------------------------------------------------ 1. provoked loops


def loops(post, settings: dict, runs: int) -> None:
    """Every case with the old loop and with the limits, `runs` times; print each run once
    and the medians of the timings."""
    for name, question, tools, system, extra in CASES:
        for way, limits in (("old loop", None), ("limits", Limits())):
            seconds = []
            for run_number in range(runs):
                started = time.perf_counter()
                run = run_agent(question, tools, post=post, system=system, max_steps=8,
                                limits=limits, **settings, **extra)  # fmt: skip
                seconds.append(time.perf_counter() - started)
                if run_number == 0:
                    calls = [use.name for step in run.steps for use in step.calls]
                    print(f"[{name}, {way}] {len(run.steps)} steps, calls {calls}")
                    print(f"    stop reason {run.stop_reason} ({run.stop_detail}); "
                          f"{run.tokens()} tokens, ${run.cost():.6f} at ASSUMED prices")  # fmt: skip
                    print(f"    the user sees: {run.reply()[:400]!r}")
            print(f"    seconds, median of {runs}: {statistics.median(seconds):.1f}")


# ------------------------------------------------------------------ 2. what the user sees


def wrap_up(post, settings: dict) -> None:
    """Stop each chain question after one step, then compare three ways to answer the user."""
    counts = {"plain none": [0, 0], "WRAP_UP message": [0, 0], "our own summary": [0, 0]}
    for question in CHAIN:
        run = run_agent(question.text, TOOLS, post=post, limits=Limits(max_steps=1), **settings)
        assert run.stop_reason == "step_limit"
        specs = [one.spec() for one in TOOLS]
        print(f"[{question.text[:70]}...] step 1 called {[u.name for u in run.steps[0].calls]}")
        for way, messages in (
            ("plain none", run.messages),
            ("WRAP_UP message", [*run.messages, {"role": "user", "content": WRAP_UP}]),
        ):
            body = {"messages": messages, "tools": specs, "tool_choice": "none", **settings}
            reply = post("/v1/chat/completions", body)
            text = reply["choices"][0]["message"].get("content") or ""
            finish = reply["choices"][0]["finish_reason"]
            _, repeats = trim_repetition(text)
            bad = finish == "length" or repeats
            counts[way][0] += bad
            counts[way][1] += has_facts(text, question.facts) and not bad
            print(f"    {way}: finish_reason {finish}, repeats {repeats}, "
                  f"{reply['usage']['completion_tokens']} tokens: {text[:200]!r}")  # fmt: skip
        own = partial_answer(question.text, run.stop_reason, run.stop_detail, run.steps)
        counts["our own summary"][1] += has_facts(own, question.facts)
        print(f"    our own summary: {own[:200]!r}")
    for way, (bad, right) in counts.items():
        print(f"{way}: degenerate (cut off or repeating) {bad}/6, has the expected fact {right}/6")


# ------------------------------------------------------------------ 3. a timeout


def timeout(server: str) -> None:
    """A client that waits 2 s per answer, on an answer that takes longer. Then: how long does
    a tiny request wait, because the server is still writing the answer nobody wants?"""
    impatient = http_post(server, timeout=2.0)
    question = "Write a warm welcome letter of about 250 words for new sellers on Orbit."
    started = time.perf_counter()
    run = run_agent(question, TOOLS, post=impatient, limits=Limits(), temperature=0, max_tokens=400)
    print(f"stop reason {run.stop_reason} ({run.stop_detail}) after "
          f"{time.perf_counter() - started:.1f} s")  # fmt: skip
    print(f"the user sees: {run.reply()!r}")
    patient = http_post(server)
    started = time.perf_counter()
    patient("/v1/chat/completions", {"messages": [{"role": "user", "content": "Hi"}],
                                     "max_tokens": 1})  # fmt: skip
    print(f"a 1-token request sent right after waited {time.perf_counter() - started:.1f} s")


# ------------------------------------------------------------------ 4. compounding error

CHAIN_LENGTHS = [1, 2, 3, 4, 6]
CHAINS_PER_LENGTH = 6
START = date(2018, 1, 1)


def chain_orders() -> list[tuple[str, date, date]]:
    """Delivered orders with their purchase and delivery dates, read once (read only), in a
    fixed order: enough for every chain question, each order used once."""
    needed = sum(CHAIN_LENGTHS) * CHAINS_PER_LENGTH
    result = run_sql(
        "SELECT order_id, order_purchase_timestamp::date, order_delivered_customer_date::date "
        "FROM orders WHERE order_status = 'delivered' "
        "AND order_delivered_customer_date IS NOT NULL "
        f"ORDER BY order_id LIMIT {needed} OFFSET 200"
    )
    assert result.ok and len(result.rows) == needed, result.error
    return result.rows


def chain_question(orders) -> tuple[str, list[str]]:
    """The question for a chain of orders, and the right date after each hop."""
    ids = ", ".join(order[0] for order in orders)
    text = (
        f"Start with the date {START}. Then, for each of these orders, one after the other: "
        "look up the order, count the days from its purchase to its delivery, and move the "
        f"current date forward by that many days. Orders: {ids}. What is the final date?"
    )
    current, truth = START, []
    for _, bought, delivered in orders:
        current += delivered - bought  # the days of this order
        truth.append(current.isoformat())
    return text, truth


# A system prompt against the failure that --chains shows: the model wrote all the calls of
# the later hops at once, guessing the numbers that earlier calls had not returned yet.
ONE_AT_A_TIME = (
    "Make one tool call at a time, and wait for its result before you choose the next call. "
    "Never guess a number or a date that a tool can give you."
)


def chains(post, settings: dict, system: str | None = None) -> None:
    """Chain questions of growing length: right final answers, and right hops. `system` is an
    optional system prompt (--one-call gives ONE_AT_A_TIME)."""
    rows = chain_orders()
    tools = [order_status, days_between, add_days]
    hops_tried = hops_right = 0  # hops whose previous hop was right, and of them the right ones
    for length in CHAIN_LENGTHS:
        right, seconds, steps, reasons = 0, [], [], []
        for _ in range(CHAINS_PER_LENGTH):
            orders, rows = rows[:length], rows[length:]
            text, truth = chain_question(orders)
            # Enough steps for 3 calls per order, plus the answer; no idle check (a chain may
            # look up orders that all differ, but its steps are never "empty").
            limits = Limits(max_steps=3 * length + 3, max_idle_steps=None)
            started = time.perf_counter()
            run = run_agent(text, tools, post=post, system=system, limits=limits, **settings)
            if run.stop_reason != "answer":
                print(f"    stopped early: {run.stop_reason} ({run.stop_detail})")
            seconds.append(time.perf_counter() - started)
            steps.append(len(run.steps))
            reasons.append(run.stop_reason)
            # Everything the run produced: every tool result and the final answer.
            seen = " ".join(use.result for step in run.steps for use in step.calls)
            seen += " " + (run.answer or "")
            # A hop counts as right if the right date after it appears anywhere in the run;
            # it is "tried" only when the hop before it was right (the first is always tried).
            for hop, wanted in enumerate(truth):
                if hop > 0 and truth[hop - 1] not in seen:
                    break
                hops_tried += 1
                hops_right += wanted in seen
            right += truth[-1] in (run.answer or "")
        print(f"chains of {length}: final date right {right}/{CHAINS_PER_LENGTH}; "
              f"steps median {statistics.median(steps)}, seconds median "
              f"{statistics.median(seconds):.1f}; stop reasons {sorted(set(reasons))}")  # fmt: skip
    p = hops_right / hops_tried
    print(f"hops right when the hop before was right: {hops_right}/{hops_tried} = p {p:.3f}")
    for length in CHAIN_LENGTHS:
        print(f"    p^{length} = {p**length:.2f}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--server", default="http://127.0.0.1:8000")
    parser.add_argument("--loops", action="store_true", help="provoked loops: old vs limits")
    parser.add_argument("--wrap-up", action="store_true", help="three ways to answer at a stop")
    parser.add_argument("--timeout", action="store_true", help="a 2-second client timeout")
    parser.add_argument("--chains", action="store_true", help="compounding error on chains")
    parser.add_argument("--one-call", action="store_true",
                        help="with --chains: the system prompt ONE_AT_A_TIME")  # fmt: skip
    parser.add_argument("--ask", help="one question with Limits(), every step printed")
    parser.add_argument("--runs", type=int, default=1, help="how many times, for --loops")
    args = parser.parse_args()
    post = http_post(args.server)
    # temperature 0: the model always takes its most likely next token, so runs repeat.
    # max_tokens=400: enough for any answer here (a longer one is cut: finish_reason "length").
    settings = {"temperature": 0, "max_tokens": 400}
    if args.ask:
        show_run(run_agent(args.ask, TOOLS, post=post, limits=Limits(), **settings))
    if args.loops:
        loops(post, settings, args.runs)
    if args.wrap_up:
        wrap_up(post, settings)
    if args.timeout:
        timeout(args.server)
    if args.chains:
        # Long chains write long answers: 800 tokens, so the final date is not cut off.
        chains(post, settings | {"max_tokens": 800}, ONE_AT_A_TIME if args.one_call else None)


if __name__ == "__main__":
    main()
