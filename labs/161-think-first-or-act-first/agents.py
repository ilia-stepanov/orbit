"""Two ways to run an agent on the same question: act first (ReAct) or think first (plan-and-execute).

Used by compare.py (which measures them) and test_agents.py (which tests them with a fake model:
no graphics card, no database). To try one question, with the model server running on port
8000 and the database up:

    uv run python labs/161-think-first-or-act-first/compare.py --ask "Was order 00685d31ae12e47470ba5c18ba74f22c late?"

What this file does:
    1. REACT, "act first": run_agent() of 'The agent loop from scratch' with the limits of
       'Knowing when to stop'. The model decides ONE step at a time: it sees everything so far,
       asks for a tool call, reads the result (its observation), and decides again. Two
       versions: plain (the system prompt asks for one call at a time, as in 'Knowing when to
       stop'), and with a visible thought (it also asks for one short line "Thought: ..."
       before each call, the "Thought" of the ReAct paper).
    2. PLAN-AND-EXECUTE, "think first", three roles:
         planner    ONE request writes the whole plan before anything runs: a list of steps,
                    each with a tool and a task in words ("count the days from the purchase
                    date of step 1 to its delivery date"). The plan is structured output: the
                    server enforces its JSON shape ('Structured output'), and the tool of each
                    step must be one of ours.
         executor   carries out the plan step by step. For each step it sends a small request
                    whose tool_choice NAMES the step's tool, so the model's only job is to fill
                    in the arguments from the question and the results so far; the server
                    enforces their shape. Our code runs the tool.
         replanner  when a step fails (the tool returns an error even after one retry
                    with the error message) or returns nothing, the planner is asked again,
                    with what was done and what went wrong, for the remaining steps. At most
                    two replans.
       Then one last request writes the answer from the question and every result.
       The planner can think first: "think_plan=True" switches Qwen3's thinking on for the
       planning requests only ('Thinking models and choosing a model'), with the sampling the
       makers of Qwen3 recommend for thinking (temperature 0.6, top-p 0.95). Every other
       request stays as it was.
    3. PLAN-AND-FILL, plan-and-execute in the style of ReWOO (Xu and others, 2023): the
       planner writes every call WITH its arguments, and a value that comes from an earlier
       result is a placeholder, "#E1.delivered" (the field "delivered" of step 1's result).
       Our code (the "worker") fills in the placeholders and runs the calls: no model request
       per step. Replanning and the answer work as in 2.
    4. All designs count the same things through a Meter: model calls, tool calls, tokens (from the
       server's "usage" field), thinking tokens, and seconds.

Words used below:
    ReAct            "reasoning and acting": a loop of thought, action (a tool call) and
                     observation (its result), one step at a time (Yao and others, 2022)
    plan-and-execute write the whole plan first, then carry it out step by step
    planner          the request that writes the plan
    executor         the code and requests that carry out one step of the plan
    replanning       asking the planner again when a step went wrong or found something the
                     plan did not expect
    structured output an answer whose JSON shape the server enforces while the model writes
    named tool_choice tool_choice {"type": "function", "function": {"name": ...}}: the model
                     must call exactly that tool (the server prefills the call and enforces
                     the arguments, 'Function calling')
    thinking         Qwen3's reasoning between <think> and </think>, written before the answer;
                     switched on per request with "chat_template_kwargs" (our server, since
                     this lab)
"""

import json
import re
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # the project folder
sys.path.insert(0, str(ROOT / "scripts"))  # the tools of the earlier pages live there

# The four tools: the three of 'Function calling' and add_days of 'Knowing when to stop'.
# Both designs get the same four, for every question.
from agent_limits_demo import ONE_AT_A_TIME, add_days
from function_calling_demo import TOOLS

from orbit.agent.limits import Limits, is_empty
from orbit.agent.loop import run_agent
from orbit.agent.tools import Tool, call_tool

ALL_TOOLS: list[Tool] = [*TOOLS, add_days]  # search_handbook, order_status, days_between, add_days

# The same instruction for both designs (the system message of 'Workflow or agent?').
SYSTEM = (
    "You are the customer support assistant of Orbit, an online shop. Answer in a few sentences."
)
# ReAct: one call at a time (from 'Knowing when to stop'); and the visible thought.
REACT_SYSTEM = f"{SYSTEM} {ONE_AT_A_TIME}"
THOUGHT = (
    " In every reply that calls a tool, first write one short line that starts with "
    "'Thought:' and says what you know so far and what you need next, and then make the tool "
    "call in the same reply. When you have everything you need, reply with the final answer "
    "for the customer only, without a Thought line."
)
THINK_ON = {"enable_thinking": True}  # the per-request switch of our server (and of vLLM)
ANSWER_TOKENS = 800  # the longest final answer, for both designs
MAX_REPLANS = 2
MAX_PLAN_STEPS = 16  # the longest plan: a chain of 4 orders needs 12 steps

PLANNER = """You are the planner of Orbit's customer support assistant. Do not answer the question.
Write the plan: the tool calls needed to answer it, in order, one call per step. For each step
give the tool and the task in words, with the exact values to use (order ids, dates). When a
value comes from an earlier step, say which step, for example "the purchase date from step 1".
Every number and date must come from a tool, and every rule of Orbit from search_handbook.
If the question needs no tool, return an empty list of steps."""

EXECUTOR = """You carry out one step of a plan for Orbit's customer support assistant. Call the
tool with the right arguments for this step, taken from the question and the results so far.
Copy values exactly; dates are YYYY-MM-DD."""

FINAL = "Answer the question from these results only."


# ------------------------------------------------------------------ counting


class Meter:
    """Wraps the function that sends requests, and counts what the requests cost.

    calls           how many requests went to the model
    tokens          their prompt and answer tokens added up, from each answer's "usage"
    thinking        the thinking tokens among them ("reasoning_tokens", only with thinking on)
    by_role         the same counts per role ("plan", "execute", "answer", "react")
    Every request also goes into `log`, with its role, tokens and seconds.
    """

    def __init__(self, post):
        self.post = post
        self.calls = self.tokens = self.thinking = 0
        self.log: list[dict] = []
        self.role = "react"  # set by the code before each kind of request

    def __call__(self, path: str, body: dict) -> dict:
        started = time.perf_counter()
        reply = self.post(path, body)
        usage = reply.get("usage", {})
        thought = usage.get("completion_tokens_details", {}).get("reasoning_tokens", 0)
        self.calls += 1
        self.tokens += usage.get("total_tokens", 0)
        self.thinking += thought
        self.log.append({"role": self.role, "tokens": usage.get("total_tokens", 0),
                         "thinking": thought, "seconds": round(time.perf_counter() - started, 2),
                         "finish": reply["choices"][0].get("finish_reason")})  # fmt: skip
        return reply

    def by_role(self) -> dict:
        """Requests, tokens, thinking tokens and seconds, added up per role."""
        roles: dict[str, dict] = {}
        for entry in self.log:
            counts = roles.setdefault(entry["role"], {"calls": 0, "tokens": 0, "thinking": 0,
                                                      "seconds": 0.0})  # fmt: skip
            counts["calls"] += 1
            counts["tokens"] += entry["tokens"]
            counts["thinking"] += entry["thinking"]
            counts["seconds"] = round(counts["seconds"] + entry["seconds"], 2)
        return roles


@dataclass
class Outcome:
    """What one design did with one question.

    answer     the text for the customer ("" if there was none)
    path       the tool calls in the order they ran, such as ["order_status", "days_between"]
    calls      model requests; tools: tool calls run; tokens, thinking: from the server
    seconds    the whole question, tools and database included
    plans      plan-and-execute only: every plan written, as lists of {"tool", "task"}
    replans    plan-and-execute only: how many times the planner was asked again
    failed     the tool calls that returned an error (a retried call counts each time)
    stop       why it ended: "answer", or a stop reason of 'Knowing when to stop'
    roles      the Meter's counts per role
    """

    answer: str
    path: list[str] = field(default_factory=list)
    calls: int = 0
    tools: int = 0
    tokens: int = 0
    thinking: int = 0
    seconds: float = 0.0
    plans: list = field(default_factory=list)
    replans: int = 0
    failed: int = 0
    stop: str = "answer"
    roles: dict = field(default_factory=dict)


# ------------------------------------------------------------------ 1. ReAct: act first


def react(question: str, post, thought: bool = False, think: bool = False, **settings) -> Outcome:
    """Answer with the agent loop: one step at a time, the model choosing each step.

    In:  the question; the function that sends one request; thought=True to ask for a visible
         "Thought:" line before each call; think=True to switch thinking on for EVERY request
         (the expensive way); any settings for every request (temperature, max_tokens).
    Out: an Outcome.
    """
    meter, started = Meter(post), time.perf_counter()
    system = REACT_SYSTEM + (THOUGHT if thought else "")
    if think:
        settings = {**settings, "chat_template_kwargs": THINK_ON}
        settings.pop("temperature", None)  # the server's thinking defaults: 0.6, top-p 0.95
    # 16 steps: a chain of 4 orders needs 12 calls one at a time, plus the answer. No idle
    # check: a chain's steps all differ, but they are never "empty".
    limits = Limits(max_steps=16, max_idle_steps=None)
    run = run_agent(question, ALL_TOOLS, post=meter, system=system, limits=limits, **settings)
    uses = [use for step in run.steps for use in step.calls]
    return Outcome(
        answer=run.reply(),
        path=[use.name for use in uses],
        calls=meter.calls,
        tools=len(uses),
        tokens=meter.tokens,
        thinking=meter.thinking,
        seconds=time.perf_counter() - started,
        failed=sum(not use.ok for use in uses),
        stop=run.stop_reason,
        roles=meter.by_role(),
    )


# ------------------------------------------------------------------ 2. plan-and-execute


def plan_schema(tools: list[Tool]) -> dict:
    """The JSON schema of a plan: {"steps": [{"tool": one of our names, "task": "..."}]}.

    The server enforces it while the planner writes ('Structured output'), so a plan can
    never name a tool we do not have, and never has more than MAX_PLAN_STEPS steps."""
    step = {
        "type": "object",
        "properties": {"tool": {"enum": [one.name for one in tools]}, "task": {"type": "string"}},
    }
    steps = {"type": "array", "items": step, "maxItems": MAX_PLAN_STEPS}
    return {"type": "object", "properties": {"steps": steps}}


def ask_planner(
    content: str,
    post,
    tools: list[Tool],
    think: bool,
    settings: dict,
    system: str = PLANNER,
    schema: dict | None = None,
) -> tuple[list[dict] | None, str]:
    """One planning request: the planner's message in, the plan out.

    In:  the user message for the planner (the question, and for a replan what happened);
         the function that sends one request; the tools (their descriptions go into the
         prompt, as in ReAct, but no call is allowed: tool_choice "none"); think=True to
         switch thinking on; the settings of the other requests; and, for the ReWOO-style
         design, another system message and plan schema.
    Out: (the list of steps, "") or (None, why the plan could not be read).
    """
    body = {
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": content}],
        "tools": [one.spec() for one in tools],
        "tool_choice": "none",
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "plan", "schema": schema or plan_schema(tools)},
        },
        "max_tokens": 1200,
    }
    if think:
        # Thinking on for this request only, with the makers' sampling for thinking (the
        # server's default when temperature is left out). The thinking counts against
        # max_tokens, so it gets room: 4,096, the most our server allows.
        body |= {"chat_template_kwargs": THINK_ON, "max_tokens": 4096}
    else:
        body["temperature"] = settings.get("temperature", 0)
    reply = post("/v1/chat/completions", body)
    choice = reply["choices"][0]
    if choice.get("finish_reason") == "length":
        return None, "the plan was cut off at max_tokens"
    try:
        return json.loads(choice["message"]["content"])["steps"], ""
    except (json.JSONDecodeError, KeyError, TypeError) as error:
        return None, f"the plan could not be read: {error}"


def short(result: str, limit: int = 400) -> str:
    """A tool result cut to `limit` characters, for the executor's prompt. (The handbook
    search returns two whole pages; the executor only needs values to copy.)"""
    return result if len(result) <= limit else result[:limit] + " [...]"


def results_text(done: list[dict], limit: int | None = 400) -> str:
    """The steps run so far as text: "Step 1, order_status {...}: result" per line."""
    if not done:
        return "(none yet)"
    lines = []
    for number, step in enumerate(done, start=1):
        result = step["result"] if limit is None else short(step["result"], limit)
        lines.append(f"Step {number}, {step['tool']} {step['arguments']}: {result}")
    return "\n".join(lines)


def plan_text(steps: list[dict]) -> str:
    """A plan as numbered lines: "1. order_status: look up the order ..."."""
    return "\n".join(f"{n}. {s['tool']}: {s['task']}" for n, s in enumerate(steps, 1)) or "(empty)"


def went_wrong(ok: bool, result: str) -> str:
    """Why a step needs a replan: an error from the tool, or a result with nothing in it.
    "" means the step went as expected."""
    if not ok:
        return f"the tool returned an error: {short(result, 300)}"
    if is_empty(result):
        return "the tool returned nothing"
    return ""


def execute(
    request: str, name: str, post, tools: dict[str, Tool], settings: dict
) -> tuple[str, bool, str]:
    """One executor request and the tool call it writes.

    In:  the executor's message (question, plan, results so far, the step to do); the step's
         tool; the function that sends one request; the tools by name; the settings.
    Out: (the arguments as JSON text, did the tool work, its result or error as text).
    The request NAMES the tool (tool_choice), so the server writes the start of the call and
    enforces the arguments' shape: the model only fills in the values.
    """
    reply = post(
        "/v1/chat/completions",
        {
            "messages": [
                {"role": "system", "content": EXECUTOR},
                {"role": "user", "content": request},
            ],
            "tools": [tools[name].spec()],
            "tool_choice": {"type": "function", "function": {"name": name}},
            "temperature": settings.get("temperature", 0),
            "max_tokens": 300,
        },
    )
    calls = reply["choices"][0]["message"].get("tool_calls") or []
    if not calls:  # cannot happen with a named tool_choice, unless the call was cut off
        return "{}", False, json.dumps({"error": "no call was written"})
    arguments = calls[0]["function"]["arguments"]
    ok, result = call_tool(name, arguments, tools)
    return arguments, ok, result


def plan_and_execute(
    question: str, post, think_plan: bool = False, tools: list[Tool] | None = None, **settings
) -> Outcome:
    """Answer by writing a plan first, carrying it out step by step, replanning on trouble.

    In:  the question; the function that sends one request; think_plan=True to switch
         thinking on for the planning requests only; the tools (ALL_TOOLS by default); the
         settings of every other request (temperature, max_tokens of the answer).
    Out: an Outcome with the plans, the replans, and the counts.
    """
    tools = tools or ALL_TOOLS
    by_name = {one.name: one for one in tools}
    meter, started = Meter(post), time.perf_counter()
    outcome = Outcome(answer="")
    done: list[dict] = []  # the steps run so far: tool, arguments, ok, result

    # 1. The planner writes the whole plan before anything runs.
    meter.role = "plan"
    steps, problem = ask_planner(f"Question: {question}", meter, tools, think_plan, settings)
    outcome.plans.append(steps)
    queue = list(steps or [])

    # 2. The executor carries out the plan, one step at a time.
    while queue:
        step = queue.pop(0)
        meter.role = "execute"
        request = (
            f"Question: {question}\n\nThe plan:\n{plan_text([*done, step, *queue])}\n\n"
            f"Results so far:\n{results_text(done)}\n\n"
            f"Now do step {len(done) + 1}: {step['task']}"
        )
        arguments, ok, result = execute(request, step["tool"], meter, by_name, settings)
        if not ok:
            # One retry with the error message, as the ReAct loop would see it ('When tools
            # fail'): a wrong date format is fixed here, without asking the planner again.
            outcome.failed += 1
            retry = (
                f"{request}\n\nYour call {arguments} failed: {result}\nCall it again, corrected."
            )
            arguments, ok, result = execute(retry, step["tool"], meter, by_name, settings)
        done.append({"tool": step["tool"], "task": step["task"], "arguments": arguments,
                     "ok": ok, "result": result})  # fmt: skip
        outcome.path.append(step["tool"])
        outcome.failed += not ok

        # 3. Replanning: the step failed or found nothing. Ask the planner for the rest.
        problem = went_wrong(ok, result)
        if problem and outcome.replans < MAX_REPLANS:
            outcome.replans += 1
            meter.role = "plan"
            content = (
                f"Question: {question}\n\nSteps already run, with their results:\n"
                f"{results_text(done)}\n\nStep {len(done)} went wrong: {problem}.\n"
                "Write only the remaining steps, starting from step "
                f"{len(done) + 1}. You may repeat the failed step with corrected values."
            )
            new_steps, _ = ask_planner(content, meter, tools, think_plan, settings)
            outcome.plans.append(new_steps)
            queue = list(new_steps or [])

    return finish(outcome, meter, question, done, steps, problem, settings, started)


def finish(outcome, meter, question, done, steps, problem, settings, started) -> Outcome:
    """The last request of both plan-and-execute designs: the answer, written from the
    question and every result (whole, not cut), with the same system message as ReAct.
    Fills in the counts of the Outcome and gives it back."""
    meter.role = "answer"
    found = results_text(done, limit=None) if done else "(no tool was needed)"
    if steps is None:
        found = f"(no plan: {problem})"
    content = f"Question: {question}\n\nWhat the tools found:\n{found}\n\n{FINAL}"
    reply = meter(
        "/v1/chat/completions",
        {
            "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": content},
            ],
            "temperature": settings.get("temperature", 0),
            "max_tokens": settings.get("max_tokens", ANSWER_TOKENS),
        },
    )
    outcome.answer = reply["choices"][0]["message"].get("content") or ""
    if reply["choices"][0].get("finish_reason") == "length":
        outcome.stop = "cut_off"
    outcome.calls, outcome.tokens, outcome.thinking = meter.calls, meter.tokens, meter.thinking
    outcome.tools = len(done)
    outcome.seconds = time.perf_counter() - started
    outcome.roles = meter.by_role()
    return outcome


# ------------------------------------------------------------------ 3. ReWOO style: no executor model

FILL_PLANNER = """You are the planner of Orbit's customer support assistant. Do not answer the question.
Write the plan: the tool calls needed to answer it, in order, one call per step, each with its
exact arguments. Step 1's result is called #E1, step 2's #E2, and so on. When an argument
comes from an earlier result, write the placeholder instead of a value: "#E2" for the whole
result of step 2, or "#E1.delivered" for the field "delivered" of the result of step 1. Our
code puts the real value in before the call runs; dates are passed as YYYY-MM-DD.
What the tools return: order_status an object {"status", "bought", "promised", "delivered"};
days_between a number of days; add_days a date; search_handbook {"pages": [...]}.
Every number and date must come from a tool, and every rule of Orbit from search_handbook.
If the question needs no tool, return an empty list of steps."""

PLACEHOLDER = re.compile(r"#E(\d+)(?:\.(\w+))?")
TIMESTAMP = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$")  # "2018-01-03 10:21:00"


def fill_schema(tools: list[Tool]) -> dict:
    """The JSON schema of a ReWOO-style plan: each step a tool and its arguments (any JSON
    object; the placeholders are strings, so the arguments' own schema cannot be enforced
    here: call_tool() checks them before the tool runs)."""
    step = {
        "type": "object",
        "properties": {
            "tool": {"enum": [one.name for one in tools]},
            "arguments": {"type": "object"},
        },
    }
    return {
        "type": "object",
        "properties": {"steps": {"type": "array", "items": step, "maxItems": MAX_PLAN_STEPS}},
    }


def fill(value, results: list):
    """Put the earlier results into one argument.

    In:  the argument as the planner wrote it, such as "#E1.delivered", "#E2" or "2018-01-01",
         and the results so far, as Python values (results[0] is #E1).
    Out: the value to use. A whole placeholder keeps the result's type (#E2 = 8 stays the
         number 8); a placeholder inside a longer text is replaced as text. A timestamp
         becomes its date ("2018-01-03 10:21:00" -> "2018-01-03"), the rule the plan was told.
         An unknown placeholder stays as written, so the tool's own check reports it.
    """
    if not isinstance(value, str):
        return value

    def look_up(match: re.Match):
        number, name = int(match.group(1)), match.group(2)
        if not 1 <= number <= len(results):
            return None
        found = results[number - 1]
        if name is not None and isinstance(found, dict):
            found = found.get(name)  # a field of an object; a plain value has no fields,
            # so "#E2.days" of the number 8 is the number itself
        if isinstance(found, str) and TIMESTAMP.match(found):
            found = found[:10]
        return found

    whole = PLACEHOLDER.fullmatch(value)
    if whole:
        found = look_up(whole)
        return value if found is None else found
    return PLACEHOLDER.sub(
        lambda m: str(look_up(m)) if look_up(m) is not None else m.group(0), value
    )


def as_value(result: str):
    """A tool result (text) as a Python value: JSON is read, anything else stays text."""
    try:
        return json.loads(result)
    except json.JSONDecodeError:
        return result


def plan_and_fill(
    question: str, post, think_plan: bool = False, tools: list[Tool] | None = None, **settings
) -> Outcome:
    """Plan-and-execute in the style of ReWOO: the planner writes every call with its
    arguments, placeholders such as #E1.delivered stand for results not known yet, and our
    code (the "worker") fills them in and runs the calls. No model request per step: only the
    plan, any replans, and the answer.

    In and out: as plan_and_execute().
    """
    tools = tools or ALL_TOOLS
    by_name = {one.name: one for one in tools}
    meter, started = Meter(post), time.perf_counter()
    outcome = Outcome(answer="")
    done: list[dict] = []
    values: list = []  # the results as Python values, for the placeholders: values[0] is #E1
    schema = fill_schema(tools)

    def plan(content: str):
        meter.role = "plan"
        return ask_planner(content, meter, tools, think_plan, settings, FILL_PLANNER, schema)

    steps, problem = plan(f"Question: {question}")
    outcome.plans.append(steps)
    queue = list(steps or [])
    while queue:
        step = queue.pop(0)
        arguments = {
            key: fill(value, values) for key, value in (step.get("arguments") or {}).items()
        }
        text = json.dumps(arguments, ensure_ascii=False, default=str)
        ok, result = call_tool(step["tool"], text, by_name)
        done.append({"tool": step["tool"], "arguments": text, "ok": ok, "result": result})
        values.append(as_value(result))
        outcome.path.append(step["tool"])
        outcome.failed += not ok
        problem = went_wrong(ok, result)
        if problem and outcome.replans < MAX_REPLANS:
            outcome.replans += 1
            labeled = "\n".join(
                f"#E{n} = {one['tool']} {one['arguments']}: {short(one['result'])}"
                for n, one in enumerate(done, start=1)
            )
            content = (
                f"Question: {question}\n\nSteps already run, with their results (these keep "
                f"their names):\n{labeled}\n\nStep {len(done)} went wrong: {problem}.\n"
                f"Write only the remaining steps. Their results will be #E{len(done) + 1}, "
                f"#E{len(done) + 2}, and so on."
            )
            new_steps, _ = plan(content)
            outcome.plans.append(new_steps)
            queue = list(new_steps or [])

    return finish(outcome, meter, question, done, steps, problem, settings, started)
