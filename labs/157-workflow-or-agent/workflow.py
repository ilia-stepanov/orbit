"""One support task, two designs: a workflow with fixed steps, and the agent of 156's loop.

Used by compare.py (which measures both) and test_workflow.py (which tests the workflow with
no model, no database and no graphics card). To try one question, with the model server
running on port 8000 and the database up:

    uv run python labs/157-workflow-or-agent/compare.py --ask "Was order 00685d31ae12e47470ba5c18ba74f22c late?"

What this file does:
    1. THE WORKFLOW. Our code decides every step; the model only fills in text.
       a. Route: decide which fixed path a question takes, either by RULES (an order id and a
          few words, no model) or by ONE MODEL CALL that fills in a one-field form (the
          route, enforced by the server's structured output, 'Structured output').
       b. Follow the path. Each path is a short chain of steps written in code:
            late      look the order up (code) -> count the days late (code) -> the model
                      writes the answer from the facts and the handbook's late-delivery rules
                      -> a check in code (the GATE): does the answer say the right number of
                      days? If not, the model gets one more try with a note.
            order     look the order up (code) -> the model writes the answer from it
            handbook  search the handbook (code) -> the model writes the answer from the pages
            none      the model answers with no tools
            other     a question that fits no path. The plain workflow says so and asks the
                      customer to split the question. The HYBRID hands it to the agent.
    2. THE AGENT. run_agent() of 'The agent loop from scratch' with the three tools of
       'Function calling' (search_handbook, order_status, days_between): the model chooses
       the tools, their order and when to stop.
    3. Both count the same things: model calls, tokens (from the server's "usage" field) and
       the path taken (the steps, in order), so compare.py can put them side by side.

Words used below:
    workflow        a program in which the code fixes the steps in advance and the model
                    fills in parts of them ("predefined code paths", Anthropic)
    prompt chaining a workflow pattern: a task cut into fixed steps, each step's output the
                    next step's input, with checks in code between the steps
    routing         a workflow pattern: one step sorts the input, and each kind goes down its
                    own fixed path
    gate            a check in code between two steps of a chain; if it fails, the chain
                    repairs or stops
    path            the steps one question took, in order, such as
                    ["route:late", "order_status", "answer"]
    hybrid          the workflow for the kinds it knows, the agent for everything else
"""

import json
import re
import sys
import time
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ValidationError

ROOT = Path(__file__).resolve().parents[2]  # the project folder
sys.path.insert(
    0, str(ROOT / "scripts")
)  # the three tools live in scripts/function_calling_demo.py

# These imports must come after the line above. The tools are the same Tool objects the agent
# gets; the workflow calls their Python functions directly (.function), with no model choosing.
from function_calling_demo import TOOLS, order_status, search_handbook

from orbit.agent.loop import run_agent
from orbit.llm.structured import response_format

# The same instruction for both designs, so neither gets a better prompt.
SYSTEM = (
    "You are the customer support assistant of Orbit, an online shop. Answer in a few sentences."
)

# What the answer step of the workflow adds: stay with the facts it is given.
ANSWER_RULES = (
    " Answer only from the facts and the handbook text below. Copy dates and numbers exactly"
    " as they are written there."
)

ORDER_ID = re.compile(r"\b[0-9a-f]{32}\b")  # an order id: 32 digits and letters a to f


def handbook_sections(page: str, titles: list[str]) -> str:
    """The sections of one handbook page with the given headings, as one text.

    In:  a page's file name in docs/handbook/ and the headings to keep ("## What counts as
         late", ...). Out: those sections, heading and text, joined.
    The workflow reads the rules from the handbook at the start, instead of copying them into
    the code, so a change of the handbook (the R$ 15 code became R$ 20 in July 2026) reaches
    the answers without a change of code.
    """
    text = (ROOT / "docs" / "handbook" / page).read_text()
    parts = re.split(r"(?m)^(?=## )", text)  # cut the page before every "## " heading
    return "\n".join(part.strip() for part in parts if part.splitlines()[0][3:] in titles)


# The late path's rules: what counts as late, and what Orbit gives back. (The programmer knew
# in advance which part of the handbook this kind of question needs: that is a workflow.)
LATE_RULES = handbook_sections(
    "delivery-and-late-deliveries.md",
    ["What counts as late", "What Orbit gives back for a late order"],
)

# ------------------------------------------------------------------ counting model calls


class Counter:
    """Wraps the function that sends requests, and counts the model calls and their tokens.

    Both designs send their requests through a Counter, so the counts are made the same way.
    calls   how many requests went to the model
    tokens  their prompt and answer tokens added up, from each answer's "usage" field
    """

    def __init__(self, post):
        self.post, self.calls, self.tokens = post, 0, 0

    def __call__(self, path: str, body: dict) -> dict:
        reply = self.post(path, body)
        self.calls += 1
        self.tokens += reply.get("usage", {}).get("total_tokens", 0)
        return reply


@dataclass
class Outcome:
    """What one design did with one question.

    answer   the text for the customer (None if the agent stopped without one)
    path     the steps, in order (see "path" above)
    calls    model calls; tokens: their tokens; seconds: the whole question, tools included
    """

    answer: str | None
    path: list[str] = field(default_factory=list)
    calls: int = 0
    tokens: int = 0
    seconds: float = 0.0


# ------------------------------------------------------------------ 1a. two routers

Route = Literal["late", "order", "handbook", "none", "other"]

# Words written before the first run and not tuned afterwards.
LATE_WORDS = ("late", "compensation", "entitled", "on time", "delay", "give me", "get for")
ORBIT_WORDS = (
    "orbit", "order", "deliver", "parcel", "courier", "return", "refund", "credit", "gift card",
    "cancel", "claim", "warranty", "seller", "pay", "instal", "stars", "broken", "damaged",
)  # fmt: skip


def route_by_rules(question: str) -> Route:
    """Pick a path with rules, no model: count the order ids, then look for a few words.

    Two or more ids: "other". One id: "late" if a late word is there, else "order". No id:
    "handbook" if a word about Orbit's business is there, else "none".
    """
    text = question.lower()
    ids = ORDER_ID.findall(text)
    if len(ids) > 1:
        return "other"
    if ids:
        return "late" if any(word in text for word in LATE_WORDS) else "order"
    return "handbook" if any(word in text for word in ORBIT_WORDS) else "none"


class RouteForm(BaseModel):
    """The form the model fills in to route a question: one field, one of five words."""

    route: Route


ROUTER_PROMPT = """Sort a customer's message to Orbit's support into one route:
late: about ONE order: was it late, or what does the customer get for a late delivery
order: about ONE order: its status or one of its dates
handbook: a question about Orbit's rules, with no order id
none: nothing to look up at Orbit: a greeting, a translation, arithmetic, a text to write
other: anything else, for example two or more orders, a date to compare with the order's \
dates, or a special case that needs several steps
Answer with the JSON object only."""


def route_by_model(question: str, post, settings: dict) -> Route:
    """Pick a path with ONE model call: the model fills in RouteForm.

    In:  the question, the function that sends a request, the sampling settings.
    Out: the route. The server enforces the form's JSON schema while the model writes
         (constrained decoding), so the answer is one of the five words; if it still cannot
         be read (cut off, say), the question goes to "other", the safe side.
    """
    body = {
        "messages": [
            {"role": "system", "content": ROUTER_PROMPT},
            {"role": "user", "content": question},
        ],
        "response_format": response_format(RouteForm, "schema"),  # the form's JSON schema
        "temperature": settings.get("temperature", 0),
        "max_tokens": 30,  # {"route": "handbook"} needs about 10 tokens
    }
    reply = post("/v1/chat/completions", body)
    try:
        return RouteForm.model_validate(json.loads(reply["choices"][0]["message"]["content"])).route
    except (json.JSONDecodeError, ValidationError, TypeError):
        return "other"


# ------------------------------------------------------------------ 1b. the fixed paths


def write_answer(question: str, context: str, post, settings: dict) -> str:
    """The model's one job in a path: write the answer from the context our code gathered."""
    system = SYSTEM + (ANSWER_RULES if context else "")
    user = f"{context}\n\nCustomer's message: {question}" if context else question
    body = {"messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    reply = post("/v1/chat/completions", body | settings)
    return reply["choices"][0]["message"]["content"] or ""


def day(value) -> date:
    """The calendar day of a timestamp from the database ("2017-12-22 18:37:40" -> 2017-12-22)."""
    return date.fromisoformat(str(value)[:10])


def order_facts(order_id: str, row: dict) -> tuple[str, int | None]:
    """Turn the order's row into facts written out for the model, and the days late.

    In:  the order id and order_status()'s row ({"status", "bought", "promised", "delivered"}).
    Out: the facts as text, and the days late (None if not delivered). Code does the date
         arithmetic, the same subtraction as days_between: the model only copies the number.
    """
    facts = (
        f"Order {order_id}: status {row['status']}, bought {row['bought']}, "
        f"promised (estimated delivery date) {day(row['promised'])}, "
        f"delivered {row['delivered'] or 'not yet'}."
    )
    if row["delivered"] is None:
        return facts + " The order has not been delivered yet.", None
    late = (day(row["delivered"]) - day(row["promised"])).days
    if late > 0:
        facts += f" Computed by Orbit's system: the order was {late} days late."
    elif late == 0:
        facts += " Computed by Orbit's system: delivered on the promised day, so it was on time."
    else:
        facts += f" Computed by Orbit's system: on time, {-late} days before the promised date."
    return facts, late


def check_route(route: Route, question: str) -> Route:
    """A gate after the router: code checks the model's choice before any path runs.

    The late and order paths need exactly one order id. The model router once sent "My food
    delivery came late. When do I get the delivery fee back?" to "late", with no id at all.
    No id: the question is about a rule, so it goes to "handbook". Two or more ids: "other".
    The rules router never breaks this, but the check costs nothing.
    """
    if route in ("late", "order"):
        count = len(ORDER_ID.findall(question.lower()))
        if count == 0:
            return "handbook"
        if count > 1:
            return "other"
    return route


def run_path(route: Route, question: str, post, settings: dict, lookup, search) -> tuple[str, list]:
    """Follow one fixed path. Returns the answer and the steps taken after the route.

    lookup and search are the functions of the order tool and the handbook tool (the tests
    pass fakes). `post` is the Counter, so every model call here is counted.
    """
    steps: list[str] = []
    if route in ("late", "order"):
        order_id = ORDER_ID.search(question.lower()).group()  # the router saw exactly one id
        row = lookup(order_id)
        steps.append("order_status")
        if "error" in row:  # no such order: say so, without a model call
            return f"I could not find the order {order_id}. Please check the number.", steps
        facts, late = order_facts(order_id, row)
        if route == "order":
            steps.append("answer")
            return write_answer(question, facts, post, settings), steps
        context = facts + "\n\nFrom Orbit's handbook:\n" + LATE_RULES
        answer = write_answer(question, context, post, settings)
        steps.append("answer")
        # The gate: a late answer must say the number of days our code computed. One retry.
        if late and late > 0 and f"{late} day" not in answer.lower():
            steps.append("gate failed: answer again")
            note = f"\n\nYour answer must say that the order was {late} days late."
            answer = write_answer(question, context + note, post, settings)
        return answer, steps
    if route == "handbook":
        pages = search(question)["pages"]  # the two best pages, by keyword search
        steps += ["search_handbook", "answer"]
        context = "\n\n".join(page["text"] for page in pages)
        return write_answer(question, "From Orbit's handbook:\n" + context, post, settings), steps
    if route == "none":
        steps.append("answer")
        return write_answer(question, "", post, settings), steps
    # route == "other": the plain workflow does not guess.
    steps.append("refuse")
    return (
        "I can answer questions about one order at a time, or about one of Orbit's rules. "
        "Please ask about each order separately, or contact a member of our support team."
    ), steps


def answer_by_workflow(
    question: str,
    post,
    settings: dict,
    router: str = "model",
    fallback: str = "refuse",
    lookup=None,
    search=None,
) -> Outcome:
    """The workflow: route, then follow the fixed path.

    In:  the question; the function that sends one request; the sampling settings (such as
         {"temperature": 0, "max_tokens": 400}); router "rules" or "model"; fallback for the
         "other" route: "refuse" (the plain workflow) or "agent" (the hybrid); the tool
         functions (default: the real order lookup and handbook search).
    Out: an Outcome with the answer, the path and the counts.
    """
    lookup = lookup or order_status.function
    search = search or search_handbook.function
    started, counter = time.perf_counter(), Counter(post)
    route = (
        route_by_rules(question)
        if router == "rules"
        else route_by_model(question, counter, settings)
    )
    route = check_route(route, question)
    if route == "other" and fallback == "agent":
        outcome = answer_by_agent(question, counter, settings)
        outcome.path = ["route:other", "agent:", *outcome.path]
    else:
        answer, steps = run_path(route, question, counter, settings, lookup, search)
        outcome = Outcome(answer, [f"route:{route}", *steps])
    outcome.calls, outcome.tokens = counter.calls, counter.tokens
    outcome.seconds = time.perf_counter() - started
    return outcome


# ------------------------------------------------------------------ 2. the agent


def answer_by_agent(question: str, post, settings: dict, system: str | None = SYSTEM) -> Outcome:
    """The agent: run_agent() with the three tools; the model chooses every step.

    system: the system prompt (the same SYSTEM as the workflow by default; None sends none,
    as on the page 'The agent loop from scratch').

    The path is the tool names of each step, in order ("order_status+search_handbook" for two
    calls in one step), then "answer" (or "stopped" if the max_steps guard ended it).
    """
    started, counter = time.perf_counter(), Counter(post)
    run = run_agent(question, TOOLS, post=counter, system=system, max_steps=8, **settings)
    path = ["+".join(use.name for use in step.calls) for step in run.steps if step.calls]
    path.append("answer" if run.answer is not None else "stopped")
    return Outcome(run.answer, path, counter.calls, counter.tokens, time.perf_counter() - started)
