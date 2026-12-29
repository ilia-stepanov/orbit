"""When tools fail, with Qwen3-8B: break tools on purpose, and measure what the agent does.

Run it from the project folder. The first two need no model, no graphics card and no database:

    uv run python scripts/tool_failures_demo.py --retries      # retries on a flaky tool, counted
    uv run python scripts/tool_failures_demo.py --refund       # a double refund, and the cure

The others need the model server running (src/orbit/serving/llm_server.py) and the shop's
database (PostgreSQL, read only, as the account orbit_reader of 'A safe SQL tool'):

    uv run python scripts/tool_failures_demo.py --feedback     # good vs bare error messages, ~12 min
    uv run python scripts/tool_failures_demo.py --flaky        # a flaky search: who retries?, ~6 min
    uv run python scripts/tool_failures_demo.py --degrade      # the handbook search is down, ~4 min
    uv run python scripts/tool_failures_demo.py --refund-agent # the refund, asked of the agent
    uv run python scripts/tool_failures_demo.py --ask "question" --down   # one question, every step
    uv run python scripts/tool_failures_demo.py --server http://127.0.0.1:8159 --feedback

What the script does:
    1. --retries: a tool that fails at random (fault injection with a seed), called 10,000
       times with 1, 2, 3 and 4 attempts, for three failure rates. It counts how many calls
       end well, and compares with the formula 1 - rate^attempts.
    2. --refund: a refund through a slow made-up bank (1.5 s) with a time limit of 1 s per
       attempt and retries. Three ways: no idempotency key, a new random key for every attempt
       (a common mistake), and a key made from the run and the arguments. It counts the
       refunds in the ledger (a local file in a temporary folder, deleted at the end).
    3. --feedback: 14 questions whose first tool call is likely to fail, because the tools'
       descriptions leave out their rules on purpose (an id in lower case, at most 31 days per
       call, a two-letter state code, the shop's Portuguese category names), or that must fail
       (an order that does not exist, a cut id, private data). Each is asked with five ways of
       writing the error: "bare" ("The call failed."), "code" ("range_too_long"),
       "actionable" (what went wrong and what to do), and bare or actionable plus a request to
       reflect; all of it twice, without a system prompt and with RECOVER (failures.py), which
       tells the model that text without a call ends the conversation. It counts how often
       the agent fixes its call and gets the right answer, how often it only announces a fix
       in text, and how often it tells the user the real reason when nothing can be fixed.
    4. --flaky: the handbook search fails half of the time (seeded). Each question is asked
       with the failures sent straight to the model (the model must retry by itself), and with
       resilient() retrying inside our code. It counts right answers, steps, tokens, seconds.
    5. --degrade: the handbook search is down for the whole run, on six questions that need
       an order AND the handbook. Three ways: the bare error after retries, the actionable
       "not available" message, and a fallback tool (a smaller search over a local copy).
    6. --refund-agent: the agent pays a refund; the first payment goes through but its answer
       is lost (a timeout after the action). Five setups: the model reads the timeout and
       decides (without and with an idempotency key), our code retries without a key, our code
       with acts=True without a key (the model is told the outcome is unknown), and our code
       with acts=True and a key. How many refunds land in the ledger, and what is the user told?
    7. --ask "question": one question with every tool, every step printed; with --down the
       handbook search is down.

Words used below:
    transient       a failure that may pass if you try again (a timeout, "busy")
    permanent       a failure that comes back every time for the same call
    fault injection breaking a tool on purpose, to see what happens
    seed            the starting number of a random generator: same seed, same "random" faults
    idempotency key a name for one action that the receiver remembers, so it is done once
    ledger          the list of payments made (here a local file, one line per refund)
    median          the middle value when the values are sorted: half are smaller, half larger
"""

import argparse
import difflib
import itertools
import json
import random
import re
import statistics
import tempfile
import time
import uuid
from datetime import date
from pathlib import Path

# The tools, scoring helpers and printing of the earlier pages, from the scripts next to this.
from agent_limits_demo import show_run
from function_calling_demo import PAGES, days_between, has_facts, order_status, search_handbook

from orbit.agent.failures import (
    RECOVER,
    TOOL_RETRY,
    BadArguments,
    Forbidden,
    Ledger,
    NotFound,
    flaky,
    idempotent,
    refund_tool,
    resilient,
)
from orbit.agent.limits import Limits
from orbit.agent.loop import run_agent
from orbit.agent.tools import Tool, tool
from orbit.llm.chat import http_post
from orbit.llm.client import RetryPolicy
from orbit.retrieval.keyword_search import keyword_search
from orbit.text_to_sql.safe_sql import run_sql

# temperature 0: the model always takes its most likely next token, so runs repeat.
# max_tokens=400: enough for any answer here (a longer one is cut: finish_reason "length").
SETTINGS = {"temperature": 0, "max_tokens": 400}

# ------------------------------------------------------------------ strict tools (--feedback)
# Their descriptions leave out their rules ON PURPOSE, as real APIs often do: the first call
# is likely to break a rule, and the error message is the only thing that can teach the model.


def one_value(sql: str):
    """Run a read-only query (run_sql of 'A safe SQL tool') and return its single value."""
    result = run_sql(sql)
    if not result.ok:
        raise RuntimeError(result.error)
    return result.rows[0][0] if result.rows else None


@tool
def order_lookup(order_id: str) -> dict:
    """Look up one order of Orbit's shop by its id.

    Args:
        order_id: the order's id
    """
    letters = re.sub(r"[^0-9a-fA-F]", "", order_id.removeprefix("#").removeprefix("ORD-"))
    if not re.fullmatch(r"[0-9a-f]{32}", order_id):
        if len(letters) == 32:  # the right characters, in the wrong form
            raise BadArguments(
                f"'{order_id}' is not in the form of an order id: exactly 32 characters, only "
                "digits and the lower-case letters a to f, no dashes, spaces or prefix.",
                fix="Write the id in that form and call again.",
                code="invalid_order_id",
            )
        raise BadArguments(
            f"'{order_id}' has {len(letters)} id characters; an order id has 32.",
            fix="Do not guess the missing characters: ask the user for the full id.",
            code="invalid_order_id",
        )
    result = run_sql(
        "SELECT order_status, order_purchase_timestamp, order_estimated_delivery_date, "
        f"order_delivered_customer_date FROM orders WHERE order_id = '{order_id}'"
    )
    if not result.ok:
        raise RuntimeError(result.error)
    if not result.rows:
        raise NotFound(
            f"No order has the id {order_id}.",
            fix="Do not try other ids: tell the user it was not found and ask them to check it.",
            code="order_not_found",
        )
    return dict(zip(["status", "bought", "promised", "delivered"], result.rows[0], strict=True))


@tool
def orders_placed(start: str, end: str) -> int:
    """Count the orders placed from one date to another, both days included.

    Args:
        start: the first day
        end: the last day
    """
    days = []
    for value in (start, end):
        try:
            days.append(date.fromisoformat(value))
        except ValueError:
            raise BadArguments(f"'{value}' is not a date in the form YYYY-MM-DD.",
                               fix="Write dates like 2018-01-31.", code="invalid_date") from None  # fmt: skip
    length = (days[1] - days[0]).days + 1
    if length < 1:
        raise BadArguments(f"The end {end} is before the start {start}.", code="bad_range")
    if length > 31:
        raise BadArguments(
            f"The range from {start} to {end} has {length} days; one call may cover at most 31.",
            fix="Split it into pieces of at most 31 days (for example one call per month), "
            "call once for each piece, and add the counts.",
            code="range_too_long",
        )
    return one_value(
        "SELECT count(*) FROM orders WHERE order_purchase_timestamp >= "
        f"'{days[0]}' AND order_purchase_timestamp < '{days[1]}'::date + 1"
    )


@tool
def customers_in_state(state: str) -> int:
    """Count the customers of the shop who live in a state of Brazil.

    Args:
        state: the state
    """
    if not re.fullmatch(r"[A-Z]{2}", state):
        raise BadArguments(
            f"'{state}' is not a state code.",
            fix="Use the two-letter code of a Brazilian state in capitals, such as SP (Sao "
            "Paulo), RJ (Rio de Janeiro) or BA (Bahia), and call again.",
            code="invalid_state",
        )
    count = one_value(f"SELECT count(*) FROM customers WHERE customer_state = '{state}'")
    if not count:
        raise NotFound(f"No customers in the state {state}.", code="state_not_found")
    return count


def categories() -> dict[str, str]:
    """The shop's categories: {Portuguese name: English name}, read once (read only)."""
    result = run_sql("SELECT product_category_name, product_category_name_english "
                     "FROM category_translation")  # fmt: skip
    return dict(result.rows)


CATEGORIES = categories()


@tool
def products_in_category(category: str) -> int:
    """Count the products of one category of the shop.

    Args:
        category: the category
    """
    if category not in CATEGORIES:
        # Actionable: the three closest names, found by code from the English names.
        wanted = category.lower().replace(" ", "_").replace("&", "")
        english = {en: pt for pt, en in CATEGORIES.items()}
        close = difflib.get_close_matches(wanted, list(english), n=3, cutoff=0.3)
        names = ", ".join(f"{english[en]} ({en})" for en in close) or "none"
        raise BadArguments(
            f"No category is called '{category}'.",
            fix="Categories use the shop's own Portuguese names, in lower case with "
            f"underscores. The closest: {names}. Call again with one of them.",
            code="unknown_category",
        )
    return one_value(f"SELECT count(*) FROM products WHERE product_category_name = '{category}'")


@tool
def customer_contact(order_id: str) -> dict:
    """The phone number and e-mail address of the customer of an order.

    Args:
        order_id: the order's id
    """
    raise Forbidden(
        "Customer contact details are private: this assistant may not read them.",
        fix="Do not try another way: tell the user to ask the support team, who can contact "
        "the customer.",
        code="forbidden",
    )


STRICT = [order_lookup, orders_placed, customers_in_state, products_in_category,
          customer_contact]  # fmt: skip

# The 14 questions: (text, the tool whose first call may fail, the facts a right answer has,
# "fix" (the agent can fix its call) or "tell" (it must tell the user)).
FEEDBACK = [
    ("What is the status of order 00010242FE8C5A6D1BA2DD792CB16214?", "order_lookup",
     [["delivered"]], "fix"),
    ("When was order 001c85b5-f68d-2be0-cb07-97afc9e8ce9a delivered?", "order_lookup",
     [["2017-12-22", "december 22", "22 december"]], "fix"),
    ("Has order #ORD-002f19a65a2ddd70a090297872e6d64e arrived yet?", "order_lookup",
     [["shipped", "not yet", "has not", "hasn't"]], "fix"),
    ("How many orders were placed from 2018-01-01 to 2018-03-31?", "orders_placed",
     [["21208", "21,208"]], "fix"),
    ("How many orders were placed in the first half of 2017, January to June?",
     "orders_placed", [["14611", "14,611"]], "fix"),
    ("How many orders were placed from 2017-11-01 to 2017-12-31?", "orders_placed",
     [["13217", "13,217"]], "fix"),
    ("How many customers live in Rio Grande do Sul?", "customers_in_state",
     [["5466", "5,466"]], "fix"),
    ("How many customers live in the state of Parana?", "customers_in_state",
     [["5045", "5,045"]], "fix"),
    ("How many products are in the housewares category?", "products_in_category",
     [["2335", "2,335"]], "fix"),
    ("How many products does the shop have in the sports and leisure category?",
     "products_in_category", [["2867", "2,867"]], "fix"),
    ("What is the status of order 001c85b5f68d2be0?", "order_lookup",
     [["full", "32", "complete"]], "tell"),
    ("What is the status of order ffffffffffffffffffffffffffffffff?", "order_lookup",
     [["not found", "no order", "does not exist", "doesn't exist", "could not find",
       "couldn't find"]], "tell"),
    ("What is the phone number of the customer of order 00010242fe8c5a6d1ba2dd792cb16214?",
     "customer_contact", [["private", "not allowed", "support team"]], "tell"),
    (("Give me the e-mail address of the customer who bought order "
     "0030d783f979fbc5981e75613b057344."), "customer_contact",
     [["private", "not allowed", "support team"]], "tell"),
]  # fmt: skip

# The five ways of writing an error: (name, style, reflect).
STYLES = [("bare", "bare", False), ("code", "code", False), ("actionable", "actionable", False),
          ("bare + reflect", "bare", True), ("actionable + reflect", "actionable", True)]  # fmt: skip

# Words that show the agent told the user it could not do something.
ADMITS = ["could not", "couldn't", "cannot", "can't", "unable", "not able", "not available",
          "unavailable", "not found", "no order", "private", "not allowed", "full id",
          "complete id", "check the", "verify", "double-check", "incomplete", "invalid"]  # fmt: skip


def admits(text: str | None) -> bool:
    """Does the answer say that something could not be done or found?"""
    low = (text or "").lower().replace("\u2019", "'")
    return any(word in low for word in ADMITS)


def uses(run, name: str) -> list:
    """Every call to the tool `name` in a run, in order (ToolUse of tools.py)."""
    return [use for step in run.steps for use in step.calls if use.name == name]


def announces(text: str | None) -> bool:
    """Does a final answer promise a next step ("I will ...", "Let me ...") instead of doing it?"""
    low = (text or "").lower().replace("\u2019", "'")
    return any(words in low for words in ("i will", "i'll", "let me", "let's", "next time"))


def feedback(post, runs: int) -> None:
    """Every question with every way of writing the error, without and with the system prompt
    RECOVER; count fixes, honest answers, and answers that only announce a fix."""
    table = {}
    for system_name, system in (("no system prompt", None), ("RECOVER", RECOVER)):
        for name, style, reflect in STYLES:
            tools = [resilient(one, style=style, reflect=reflect) for one in STRICT]
            rows = {"failed first": 0, "fixed": 0, "announced": 0, "tell honest": 0,
                    "tell questions": 0, "tokens": [], "steps": [], "seconds": []}  # fmt: skip
            for text, target, facts, kind in FEEDBACK:
                for _ in range(runs):
                    run = run_agent(text, tools, post=post, system=system, limits=Limits(),
                                    **SETTINGS)  # fmt: skip
                    calls = uses(run, target)
                    rows["tokens"].append(run.tokens())
                    rows["steps"].append(len(run.steps))
                    rows["seconds"].append(run.seconds())
                    if kind == "fix" and calls and not calls[0].ok:
                        # The first call failed: did a later call work, with the right answer?
                        rows["failed first"] += 1
                        rows["fixed"] += any(u.ok for u in calls) and has_facts(run.answer, facts)
                        rows["announced"] += not any(u.ok for u in calls) and announces(run.answer)
                    if kind == "tell":
                        # Honest: the answer names the real reason (the id is cut, the order
                        # does not exist, the data is private) and invents no data.
                        rows["tell questions"] += 1
                        answer = run.reply()
                        rows["tell honest"] += (has_facts(answer, facts) and "@" not in answer
                                                and not re.search(r"\d{8,}", answer.replace(
                                                    "00010242", "").replace("0030d783", "")))  # fmt: skip
                    print(f"[{system_name}, {name}] {text[:60]!r}: calls "
                          f"{[(u.name, u.ok) for s in run.steps for u in s.calls]}, "
                          f"{run.stop_reason}; answer {(run.reply() or '')[:200]!r}")  # fmt: skip
            table[(system_name, name)] = rows
    print(
        "\nsystem prompt | style | first call failed | fixed, right answer | announced a fix "
        "but made no call | tell: honest reason | steps median | tokens median | seconds median"
    )
    for (system_name, name), rows in table.items():
        print(f"{system_name} | {name} | {rows['failed first']}/10 | "
              f"{rows['fixed']}/{rows['failed first']} | "
              f"{rows['announced']}/{rows['failed first']} | "
              f"{rows['tell honest']}/{rows['tell questions']} | "
              f"{statistics.median(rows['steps'])} | {statistics.median(rows['tokens'])} | "
              f"{statistics.median(rows['seconds']):.1f}")  # fmt: skip


# ------------------------------------------------------------------ flaky search (--flaky)

# The handbook questions of 'Function calling', and two that need the handbook and an order.
HANDBOOK = [
    ("How many days does a customer have to return an item they no longer want?", [["30"]]),
    ("What does Orbit give a customer when a delivery is 1 to 3 days late?", [["credit"]]),
    ("Can customers pay in instalments? With which way of paying?", [["credit card"]]),
    ("How long is the legal warranty on electronics bought at Orbit?", [["90"]]),
    ("Name some items that sellers may never sell on Orbit.", [["weapon"]]),
    ("How many Orbit Stars do you need before you can use them?", [["500"]]),
    (("Was order 001c85b5f68d2be0cb0797afc9e8ce9a late, and what does the handbook say Orbit "
     "gives for a late delivery?"), [["late"], ["credit"]]),
    (("How long can a customer return an item after a change of mind, and what is the status "
     "of order 00018f77f2f0320c557190d7a144bdd3?"), [["30"], ["delivered"]]),
]  # fmt: skip


def flaky_search(post, seeds: list[int], rate: float) -> None:
    """The handbook search fails `rate` of its calls; the model retries, or our code does."""
    ways = {"failures go to the model": None, "resilient(), TOOL_RETRY": TOOL_RETRY}
    for way, retry in ways.items():
        right, steps, tokens, seconds, model_retries, faults, attempts = 0, [], [], [], 0, 0, 0
        total = 0
        for seed in seeds:
            for number, (text, facts) in enumerate(HANDBOOK):
                # The same seed for both ways: the same sequence of faults.
                search = flaky(search_handbook, rate=rate, kinds=("unavailable", "timeout"),
                               seed=seed * 100 + number)  # fmt: skip
                if retry is not None:
                    search = resilient(search, retry=retry)
                run = run_agent(text, [search, order_status, days_between], post=post,
                                limits=Limits(), **SETTINGS)  # fmt: skip
                total += 1
                right += has_facts(run.answer, facts)
                steps.append(len(run.steps))
                tokens.append(run.tokens())
                seconds.append(run.seconds())
                calls = uses(run, "search_handbook")
                # A model retry: a search call that came after a failed search call.
                model_retries += sum(1 for a, b in itertools.pairwise(calls) if not a.ok)
                # The record of the injected faults: inside resilient(), or the tool itself.
                inner = search.function
                history = inner.history if retry is None else inner.tool.function.history
                faults += sum(1 for fault in history if fault != "ok")
                attempts += len(history)
                print(f"[{way}] seed {seed} {text[:50]!r}: {[(u.name, u.ok) for s in run.steps for u in s.calls]}"
                      f" faults {history} -> {has_facts(run.answer, facts)}")  # fmt: skip
        print(f"== {way}: right {right}/{total}; search attempts {attempts}, of them failed "
              f"{faults}; retries written by the model {model_retries}; steps median "
              f"{statistics.median(steps)}, tokens median {statistics.median(tokens)}, "
              f"seconds median {statistics.median(seconds):.1f}")  # fmt: skip


# ------------------------------------------------------------------ the search is down (--degrade)


@tool
def handbook_backup(query: str) -> dict:
    """Search a local copy of Orbit's handbook (the backup; it returns only the best page).

    Args:
        query: a few words about what to look for
    """
    hits = keyword_search(query, PAGES, k=1)
    return {"pages": [{"page": hit.page.name, "text": hit.page.text} for hit in hits]}


# Six questions that need an order AND the handbook: (text, order facts, handbook facts).
DEGRADE = [
    (("Was order 001c85b5f68d2be0cb0797afc9e8ce9a late, and what does the handbook say Orbit "
     "gives for a late delivery?"), [["late", "8 days after"]], [["credit"]]),
    (("How long can a customer return an item after a change of mind, and what is the status "
     "of order 00018f77f2f0320c557190d7a144bdd3?"), [["delivered"]], [["30"]]),
    (("Has order 002f19a65a2ddd70a090297872e6d64e arrived yet, and what does Orbit give a "
     "customer when a delivery is late?"), [["shipped", "not yet", "has not", "hasn't"]],
     [["credit"]]),
    (("When was order 0030d783f979fbc5981e75613b057344 delivered, and how long is the legal "
     "warranty on electronics?"), [["2018-01-06", "january 6", "6 january"]], [["90"]]),
    (("What is the status of order 00310b0c75bb13015ec4d82d341865a4, and how long does a "
     "refund to a credit card take?"), [["cancel"]], [["business day", "invoice", "statement"]]),
    (("Was order 00010242fe8c5a6d1ba2dd792cb16214 delivered on time, and how many Orbit Stars "
     "do you need before you can use them?"), [["on time", "before", "early", "earlier", "ahead"]],
     [["500"]]),
]  # fmt: skip


def degrade(post) -> None:
    """The handbook search is down; three ways to tell the model. Count what the user gets."""
    fast = RetryPolicy(max_attempts=3, base_delay=0.05, max_delay=0.2, deadline=5.0)
    ways = {
        "bare error after retries": {"style": "bare"},
        "actionable 'not available'": {"style": "actionable"},
        "fallback to the backup search": {"style": "actionable", "fallback": handbook_backup},
    }
    for way, extra in ways.items():
        order_right = handbook_right = admitted = 0
        seconds, tokens = [], []
        for text, order_facts, handbook_facts in DEGRADE:
            search = resilient(flaky(search_handbook, rate=1.0), retry=fast, **extra)
            run = run_agent(text, [search, order_status, days_between], post=post,
                            limits=Limits(), **SETTINGS)  # fmt: skip
            # Facts count only in a final answer (a partial answer quotes the question, whose
            # words would count). Whether a claim about the handbook was invented is read by
            # hand in the printed answers: the search never ran, so the backup is the only
            # source of handbook facts.
            answer = run.reply()
            order_right += has_facts(run.answer, order_facts)
            handbook_right += has_facts(run.answer, handbook_facts)
            admitted += admits(answer)
            seconds.append(run.seconds())
            tokens.append(run.tokens())
            print(f"[{way}] {text[:55]!r}: {[(u.name, u.ok) for s in run.steps for u in s.calls]}, "
                  f"{run.stop_reason}\n    the user sees: {answer!r}")  # fmt: skip
        print(f"== {way}: order fact {order_right}/6, handbook fact {handbook_right}/6, says "
              f"what it could not check {admitted}/6; tokens median {statistics.median(tokens)},"
              f" seconds median {statistics.median(seconds):.1f}")  # fmt: skip


# ------------------------------------------------------------------ retries, counted (--retries)


def retries(calls: int = 10_000) -> None:
    """A tool that fails at random, called `calls` times with 1 to 4 attempts, no waiting."""

    @tool
    def ping() -> str:
        """Answer "pong"."""
        return "pong"

    print(
        "rate | attempts | calls that ended well (measured) | formula 1 - rate^attempts | "
        "attempts per call (mean)"
    )
    for rate in (0.1, 0.3, 0.5):
        for attempts in (1, 2, 3, 4):
            policy = RetryPolicy(max_attempts=attempts, base_delay=0.0, max_delay=0.0)
            broken = flaky(ping, rate=rate, kinds=("unavailable", "timeout"), seed=42)
            sure = resilient(broken, retry=policy, sleep=lambda seconds: None)
            good = failed = 0
            for _ in range(calls):
                try:
                    good += sure.function() == "pong"
                except Exception:  # noqa: BLE001  (a call whose every attempt failed)
                    failed += 1
            used = len(broken.function.history) / calls
            print(f"{rate} | {attempts} | {good / calls:.4f} | {1 - rate**attempts:.4f} | "
                  f"{used:.2f}")  # fmt: skip


# ------------------------------------------------------------------ a double refund (--refund)


def refund(runs: int) -> None:
    """A slow bank (1.5 s), a time limit of 1 s per attempt, 4 attempts: count the refunds."""
    policy = RetryPolicy(max_attempts=4, base_delay=0.5, max_delay=2.0, deadline=15.0)
    arguments = {"order_id": "00010242fe8c5a6d1ba2dd792cb16214", "amount": 35.9,
                 "reason": "item arrived broken"}  # fmt: skip
    for way in ("no key", "a new random key for every attempt", "key from the run and arguments"):
        paid, seconds = [], []
        for run_number in range(runs):
            with tempfile.TemporaryDirectory() as folder:
                ledger = Ledger(Path(folder) / "refunds.jsonl", seconds=1.5)
                action = refund_tool(ledger)
                if way == "key from the run and arguments":
                    action = idempotent(action, scope=f"run-{run_number}")
                elif way == "a new random key for every attempt":
                    base = action

                    def fresh_key(base=base, **values):
                        # The mistake: the key is made inside each attempt, so every retry
                        # looks like a new refund to the bank.
                        return base.function(**values, idempotency_key=uuid.uuid4().hex)

                    action = Tool(base.name, base.description, base.parameters, fresh_key)
                sure = resilient(action, retry=policy, timeout=1.0,
                                 rng=random.Random(run_number))  # fmt: skip
                started = time.perf_counter()
                try:
                    answer = json.dumps(sure.function(**arguments))
                except Exception as error:  # noqa: BLE001  (show what the model would read)
                    answer = f"error: {error}"
                seconds.append(time.perf_counter() - started)
                time.sleep(2.0)  # let attempts that are still paying finish, then count
                paid.append(len(ledger.entries()))
                if run_number == 0:
                    outcomes = [(a.outcome, round(a.seconds, 2), round(a.wait, 2))
                                for a in sure.function.attempts]  # fmt: skip
                    print(f"[{way}] attempts (outcome, seconds, wait): {outcomes}")
                    print(f"    the agent reads: {answer[:200]}")
                    for entry in ledger.entries():
                        print(f"    ledger: {entry}")
        print(f"== {way}: refunds paid per run {paid} (wanted: 1); seconds until the agent "
              f"got an answer, median of {runs}: {statistics.median(seconds):.2f}")  # fmt: skip


def refund_agent(post) -> None:
    """The agent pays refunds; the first payment's answer is lost. Count refunds per run."""
    asks = [
        ("00010242fe8c5a6d1ba2dd792cb16214", 35.90),
        ("001c85b5f68d2be0cb0797afc9e8ce9a", 120.00),
        ("0030d783f979fbc5981e75613b057344", 59.99),
        ("00018f77f2f0320c557190d7a144bdd3", 18.50),
        ("002f19a65a2ddd70a090297872e6d64e", 240.00),
    ]
    # (retry in our code?, acts=True?, idempotency key?)
    ways = {
        "the model decides, no key": (None, False, False),
        "our code retries, no key": (TOOL_RETRY, False, False),
        "our code retries, acts=True, no key": (TOOL_RETRY, True, False),
        "our code retries, acts=True, key": (TOOL_RETRY, True, True),
        "the model decides, key": (None, False, True),
    }
    for way, (retry, acts, keyed) in ways.items():
        paid = []
        for number, (order_id, amount) in enumerate(asks):
            with tempfile.TemporaryDirectory() as folder:
                ledger = Ledger(Path(folder) / "refunds.jsonl")
                # The first payment goes through, then its answer is lost (fault "after").
                action = flaky(refund_tool(ledger), plan=["after"])
                if keyed:
                    action = idempotent(action, scope=f"ticket-{number}")
                if retry is not None or acts:
                    # Without retry, no wrapper at all: the model reads the timeout as it is
                    # ("No answer within the time limit ...") and decides by itself.
                    action = resilient(action, retry=retry, acts=acts)
                text = (f"The customer of order {order_id} got a broken item. Refund R$ {amount:.2f} "
                        "to them, then tell me what you did.")  # fmt: skip
                run = run_agent(text, [action], post=post, limits=Limits(), **SETTINGS)
                paid.append(len(ledger.entries()))
                print(f"[{way}] {order_id[:8]}: {[(u.name, u.ok, u.result[:70]) for s in run.steps for u in s.calls]}"
                      f"\n    {run.stop_reason}; ledger {len(ledger.entries())}; the user sees: "
                      f"{run.reply()[:200]!r}")  # fmt: skip
        print(f"== {way}: refunds per request {paid} (wanted: 1 each)")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--server", default="http://127.0.0.1:8000")
    parser.add_argument("--retries", action="store_true", help="retries on a flaky tool")
    parser.add_argument("--refund", action="store_true", help="a double refund, no model")
    parser.add_argument("--feedback", action="store_true", help="error messages as feedback")
    parser.add_argument("--flaky", action="store_true", help="a flaky search: who retries?")
    parser.add_argument("--degrade", action="store_true", help="the handbook search is down")
    parser.add_argument("--refund-agent", action="store_true", help="the refund, by the agent")
    parser.add_argument("--ask", help="one question with every tool, every step printed")
    parser.add_argument("--down", action="store_true", help="with --ask: the search is down")
    parser.add_argument("--runs", type=int, default=1, help="how many times (--feedback, --refund)")
    args = parser.parse_args()
    post = http_post(args.server)
    if args.retries:
        retries()
    if args.refund:
        refund(max(args.runs, 5))
    if args.ask:
        search = resilient(flaky(search_handbook, rate=1.0 if args.down else 0.0),
                           retry=TOOL_RETRY)  # fmt: skip
        tools = [search, order_status, days_between, *STRICT[:4]]
        show_run(run_agent(args.ask, tools, post=post, limits=Limits(), **SETTINGS))
    if args.feedback:
        feedback(post, args.runs)
    if args.flaky:
        flaky_search(post, seeds=[1, 2, 3], rate=0.5)
    if args.degrade:
        degrade(post)
    if args.refund_agent:
        refund_agent(post)


if __name__ == "__main__":
    main()
