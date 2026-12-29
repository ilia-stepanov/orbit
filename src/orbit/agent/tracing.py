"""See what the agent did: a trace of every model request and every tool call of one run.

Added in 'See what the agent did: tracing'. Use it from Python, with the model server running
(src/orbit/serving/llm_server.py):

    from orbit.agent.loop import run_agent
    from orbit.agent.tracing import Tracer

    tracer = Tracer()                               # traces go to data/traces/
    run = run_agent(question, tools, tracer=tracer, temperature=0)
    print(tracer.last_path)                         # the file of this run, one span per line

or switch it on for the data agent: `uv run python -m orbit.agent.data_agent --trace "..."`.
Then look at a trace, or at all of them:

    uv run python -m orbit.agent.tracing show                 # the newest trace, as a timeline
    uv run python -m orbit.agent.tracing show FILE --full     # one trace, with every text
    uv run python -m orbit.agent.tracing stats                # every trace of data/traces/
    uv run python -m orbit.agent.tracing prune --days 30      # delete traces older than 30 days

What this file does:
    1. Tracer.run() runs the agent loop of loop.py unchanged, with two things wrapped around
       it: the function that sends a request to the model (wrap_post) and the function of
       every tool (wrap_tools). Each wrapper notes the time before and after, and what went
       in and came out. The loop itself does not know it is being watched.
    2. Every request to the model becomes one SPAN named "chat qwen3-8b": the token counts
       from the server's "usage" field, why the answer ended (finish reason), the settings
       (temperature, max_tokens, tool_choice), the calls the model asked for, the text it
       wrote, and its cost at the ASSUMED price of limits.py.
    3. Every tool call becomes one span named "execute_tool <tool>": the call's id (the one
       the model wrote), the arguments, the result (cut at max_chars characters), ok or
       error, and, for a tool wrapped by resilient() of 'When tools fail', every attempt
       (with a child span per attempt when there was more than one). A call that never ran
       (an unknown tool, wrong arguments, a call blocked by a stop rule) gets a span of zero
       length with the message the model read instead.
    4. One ROOT span, "invoke_agent <agent>", holds them all: the question, the system
       prompt's fingerprint, the stop reason, the tokens and the cost of the whole run. The
       spans of one run share one TRACE ID; each span points at its parent.
    5. When the run ends, the spans are written to data/traces/<time>-<trace id>.jsonl, one
       JSON object per line, sorted by their start time. What is written can be cut short
       (max_chars), masked (redact=mask_ids hides order ids) or left out (content=False
       keeps only names, times, sizes and tokens): traces hold the users' questions, the SQL,
       pieces of the handbook and order ids, so they need the same care as the data.
    6. show() prints one trace as a tree with a time bar and a token bar per span; stats()
       sums up many traces (time per run, tokens, cost, where the time goes, failing tools).

Words used below:
    trace          the record of one run of the agent: every step, in order, with its times
    span           one timed piece of work inside a trace: one model request, one tool call,
                   or the whole run. It has a name, a start and an end, a status (ok or
                   error), attributes, an id of its own and the id of its parent
    root span      the span with no parent: the whole run
    attribute      one named value on a span, such as gen_ai.usage.input_tokens = 3412
    trace id, span id  random names: 32 hexadecimal digits for a trace, 16 for a span (the
                   sizes of the W3C Trace Context standard that OpenTelemetry uses)
    observability  being able to tell what a running system did and why, from what it
                   records (traces, logs, metrics), without changing it or stopping it
    OpenTelemetry  an open standard and a set of libraries for traces, metrics and logs;
                   its GenAI semantic conventions name the attributes of model and tool spans
                   (gen_ai.*). They are marked "Development": names may still change
    JSONL          JSON Lines: a text file with one JSON object on each line
    latency        how long one thing took, from start to end
    cost per run   what one run of the agent costs: tokens times the price per token. Our
                   model has no price; ASSUMED_PRICE of limits.py is made up
    redaction      hiding sensitive values (here order ids) before a trace is written
    hexadecimal    written with the 16 digits 0-9 and a-f; two of them make one byte
    SHA-256        a function that turns any text into 64 hexadecimal digits: always the same
                   for the same text, practically never the same for two texts, and impossible
                   to turn back into the text (a fingerprint)
    retention      how long records are kept before they are deleted

This is a small tracer of our own, written with Python's standard library only. It uses the
field names of OpenTelemetry where they fit, so that the same records could later be sent to
a real tracing system: see the page for what the real OpenTelemetry SDK, an exporter and a
collector would add.
"""

import argparse
import hashlib
import json
import re
import secrets
import statistics
import sys
import time
from collections import Counter, defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from orbit.agent.limits import ASSUMED_PRICE, cost
from orbit.agent.tools import Post, Tool, ToolError, error_text, result_text

# ------------------------------------------------------------------ the settings

PROJECT = Path(__file__).resolve().parents[3]
# Where the traces go: data/ is git-ignored, and traces hold the users' questions and data.
TRACE_DIR = PROJECT / "data" / "traces"
# The longest text kept in one attribute, in characters. A handbook search result is about
# 4,000 characters and the system prompt about 13,000; 2,000 keeps the start of each, which
# is where the important part usually is, and keeps a trace of a typical run small.
MAX_CHARS = 2000
# The names OpenTelemetry's GenAI conventions give to the three kinds of operations we have.
INVOKE_AGENT, CHAT, EXECUTE_TOOL = "invoke_agent", "chat", "execute_tool"
# gen_ai.provider.name: who serves the model. Our own server is none of the well-known values
# of the convention (openai, anthropic, ...), which allows a value of one's own.
PROVIDER = "orbit"
# The settings of a request that a chat span records, and the convention's name for each.
REQUEST_SETTINGS = {
    "temperature": "gen_ai.request.temperature",
    "max_tokens": "gen_ai.request.max_tokens",
    "top_p": "gen_ai.request.top_p",
    "seed": "gen_ai.request.seed",
    "tool_choice": "orbit.request.tool_choice",  # no convention name for it yet: ours
}
# A 32-character hexadecimal id: the shape of every id of the shop (orders, customers, ...).
HEX_ID = re.compile(r"\b[0-9a-f]{32}\b")


# ------------------------------------------------------------------ one span


@dataclass
class Span:
    """One timed piece of work: a model request, a tool call, an attempt, or the whole run.

    trace_id    the run it belongs to (32 hexadecimal digits)
    span_id     its own id (16 hexadecimal digits)
    parent_id   the span it happened inside, or None for the root span
    name        "invoke_agent orbit-agent", "chat qwen3-8b", "execute_tool search_handbook"
    kind        "INTERNAL" (work inside our program) or "CLIENT" (a request to another
                program, here the model server), as in OpenTelemetry
    start_ns    when it started, in nanoseconds since 1 January 1970 (Unix time)
    end_ns      when it ended (None while it is running)
    status      "ok", "error", or "unset" while it is running
    message     what went wrong, for status "error"
    attributes  everything else, by name
    """

    trace_id: str
    span_id: str
    parent_id: str | None
    name: str
    kind: str = "INTERNAL"
    start_ns: int = 0
    end_ns: int | None = None
    status: str = "unset"
    message: str = ""
    attributes: dict = field(default_factory=dict)

    def fail(self, message: str, error_type: str = "") -> None:
        """Mark the span as failed, with a short message and the kind of error."""
        self.status, self.message = "error", message[:500]
        if error_type:
            self.attributes["error.type"] = error_type

    def record(self) -> dict:
        """The span as one JSON object (one line of the trace file)."""
        end = self.end_ns if self.end_ns is not None else self.start_ns
        return {
            "trace_id": self.trace_id,
            "span_id": self.span_id,
            "parent_id": self.parent_id,
            "name": self.name,
            "kind": self.kind,
            "start_ns": self.start_ns,
            "end_ns": end,
            "duration_ms": round((end - self.start_ns) / 1e6, 3),
            "status": self.status,
            "message": self.message,
            "attributes": self.attributes,
        }


# ------------------------------------------------------------------ what a trace may hold


def mask_ids(text: str) -> str:
    """Hide every 32-character id: "3e734ad65fdbca928a1a4de48d096ce4" becomes "id#c68fc2da".

    The mask is the start of the id's SHA-256 (a fingerprint: the same id always gives the
    same mask, and the mask cannot be turned back into the id), so one order can still be
    followed from span to span without its id being written down.
    """
    return HEX_ID.sub(lambda found: "id#" + hashlib.sha256(found[0].encode()).hexdigest()[:8], text)


def clip(text: str, limit: int) -> str:
    """Cut a text at `limit` characters, and say how much was cut."""
    if len(text) <= limit:
        return text
    return f"{text[:limit]} ... [cut: {len(text) - limit:,} more characters]"


def fingerprint(text: str) -> str:
    """The first 12 hexadecimal digits of a text's SHA-256: the same text, the same value.
    Two traces with the same fingerprint of the system prompt used the same prompt."""
    return hashlib.sha256(text.encode()).hexdigest()[:12]


# ------------------------------------------------------------------ the tracer


class Tracer:
    """Records the spans of agent runs and writes one JSONL file per run.

    folder     where the trace files go (TRACE_DIR); None: keep them in memory only
               (tracer.finished holds the records of the last trace, for the tests)
    content    True: keep the texts (question, prompts, answers, arguments, results), cut at
               max_chars; False: keep only names, times, sizes, tokens and statuses (the
               default of OpenTelemetry's instrumentations, for production)
    max_chars  the longest text kept in one attribute (MAX_CHARS)
    redact     a function text -> text applied to every text before it is kept, such as
               mask_ids; None: texts are kept as they are
    price      dollars per million tokens for the cost attributes (ASSUMED_PRICE: made up)
    agent      the agent's name, in the root span's name and gen_ai.agent.name
    clock      a clock in seconds for durations (time.perf_counter; a fake one in the tests)
    wall       the time of day in nanoseconds, read once per trace (time.time_ns)
    new_id     a function n -> n random bytes as hexadecimal digits (secrets.token_hex)

    One tracer runs one trace at a time, in one thread (the agent loop is sequential).
    """

    def __init__(
        self,
        folder: Path | str | None = TRACE_DIR,
        content: bool = True,
        max_chars: int = MAX_CHARS,
        redact: Callable[[str], str] | None = None,
        price: dict | None = None,
        agent: str = "orbit-agent",
        clock: Callable[[], float] = time.perf_counter,
        wall: Callable[[], int] = time.time_ns,
        new_id: Callable[[int], str] = secrets.token_hex,
    ):
        self.folder = Path(folder) if folder is not None else None
        self.content, self.max_chars, self.redact = content, max_chars, redact
        self.price = price or dict(ASSUMED_PRICE)
        self.agent, self.clock, self.wall, self.new_id = agent, clock, wall, new_id
        self.root: Span | None = None  # the root span of the trace in progress
        self.spans: list[Span] = []  # every span of the trace in progress
        self.stack: list[Span] = []  # the spans open right now: the last one is the parent
        self.pending: dict[str, dict] = {}  # tool calls the model asked for, by call id
        self.seen = 0  # how many messages of the loop's conversation are already recorded
        self.finished: list[dict] = []  # the records of the last finished trace
        self.last_path: Path | None = None  # its file

    # ------------------------------------------------------------ texts and times

    def text(self, value):
        """A value as a trace may keep it; None with content=False.

        Every text inside it (a text, or the texts inside a list or a dict, such as the
        messages or a tool's arguments) is redacted and cut at max_chars. Numbers and the
        shape of lists and dicts stay as they are.
        """
        if not self.content or value is None:
            return None
        if isinstance(value, str):
            return clip(self.redact(value) if self.redact else value, self.max_chars)
        if isinstance(value, list):
            return [self.text(item) for item in value]
        if isinstance(value, dict):
            return {key: self.text(item) for key, item in value.items()}
        return value

    def keep(self, span: Span, name: str, value) -> None:
        """Put a text on a span, if this tracer keeps texts (see text())."""
        kept = self.text(value)
        if kept is not None:
            span.attributes[name] = kept

    def now_ns(self) -> int:
        """The time now, in nanoseconds since 1970: the wall time read when the trace began,
        plus the seconds counted since then by the clock (which never jumps back)."""
        return self.wall0 + round((self.clock() - self.clock0) * 1e9)

    # ------------------------------------------------------------ spans

    def start(self, name: str, kind: str = "INTERNAL", attributes: dict | None = None) -> Span:
        """Open a span inside the span open right now, and make it the one open right now."""
        parent = self.stack[-1].span_id if self.stack else None
        span = Span(self.root.trace_id, self.new_id(8), parent, name, kind, self.now_ns(),
                    attributes=dict(attributes or {}))  # fmt: skip
        self.spans.append(span)
        self.stack.append(span)
        return span

    def finish(self, span: Span) -> None:
        """Close a span: note its end, mark it ok unless it failed, and take it off the stack."""
        span.end_ns = self.now_ns()
        if span.status == "unset":
            span.status = "ok"
        if self.stack and self.stack[-1] is span:
            self.stack.pop()

    def begin(self, question: str, system: str | None = None, attributes: dict | None = None):
        """Start a new trace with its root span, "invoke_agent <agent>".

        In:  the question, the system prompt (its fingerprint and size are always kept; its
             text only with content=True), and any other attributes for the root span.
        Out: the root span.
        """
        self.clock0, self.wall0 = self.clock(), self.wall()
        self.spans, self.stack, self.pending, self.seen = [], [], {}, 0
        root = Span(self.new_id(16), self.new_id(8), None, f"{INVOKE_AGENT} {self.agent}",
                    start_ns=self.now_ns())  # fmt: skip
        self.root = root
        self.spans.append(root)
        self.stack.append(root)
        root.attributes.update({"gen_ai.operation.name": INVOKE_AGENT,
                                "gen_ai.agent.name": self.agent})  # fmt: skip
        self.keep(root, "orbit.question", question)
        if system:
            root.attributes["orbit.system.fingerprint"] = fingerprint(system)
            root.attributes["orbit.system.chars"] = len(system)
            self.keep(root, "gen_ai.system_instructions", system)
        root.attributes.update(attributes or {})
        return root

    def end(self) -> Path | None:
        """End the trace: close the spans still open, add the totals, write the file.

        Out: the path of the trace file (None for a tracer without a folder). The records
        are also kept in self.finished.
        """
        root = self.root
        if root is None:
            return None
        while self.stack:  # spans left open by an error close now
            self.finish(self.stack[-1])
        chats = [s for s in self.spans if s.attributes.get("gen_ai.operation.name") == CHAT]
        usages = [s.attributes.get("orbit.usage", {}) for s in chats]
        root.attributes["orbit.model_requests"] = len(chats)
        root.attributes["orbit.tool_calls"] = sum(
            1 for s in self.spans if s.attributes.get("gen_ai.operation.name") == EXECUTE_TOOL
        )
        root.attributes["gen_ai.usage.input_tokens"] = sum(
            u.get("prompt_tokens", 0) for u in usages
        )
        root.attributes["gen_ai.usage.output_tokens"] = sum(
            u.get("completion_tokens", 0) for u in usages
        )
        root.attributes["orbit.cost.usd_assumed"] = round(cost(usages, self.price), 6)
        self.finished = [span.record() for span in sorted(self.spans, key=lambda s: s.start_ns)]
        self.last_path = None
        if self.folder is not None:
            self.folder.mkdir(parents=True, exist_ok=True)
            stamp = time.strftime("%Y%m%d-%H%M%S", time.localtime(root.start_ns / 1e9))
            self.last_path = self.folder / f"{stamp}-{root.trace_id[:8]}.jsonl"
            lines = [
                json.dumps(record, ensure_ascii=False, default=str) for record in self.finished
            ]
            self.last_path.write_text("\n".join(lines) + "\n")
        self.root, self.spans, self.stack = None, [], []
        return self.last_path

    # ------------------------------------------------------------ the model's requests

    def wrap_post(self, post: Post) -> Post:
        """The same `post` function, with a "chat" span around every request.

        Outside a trace (no begin() yet) it sends the request and records nothing. A function
        this tracer already wrapped is given back as it is, so nothing is counted twice.
        """
        if getattr(post, "traced_by", None) is self:
            return post

        def traced_post(path: str, body: dict) -> dict:
            if self.root is None:
                return post(path, body)
            span = self.start_chat(body)
            try:
                reply = post(path, body)
            except Exception as error:  # a timeout, a refused request, ...: noted, raised on
                span.fail(f"{type(error).__name__}: {error}", type(error).__name__)
                self.finish(span)
                raise
            self.end_chat(span, reply)
            self.finish(span)
            return reply

        traced_post.traced_by = self
        return traced_post

    def start_chat(self, body: dict) -> Span:
        """Open the span of one request: the settings, and the messages no other span holds."""
        model = body.get("model", "")
        span = self.start(f"{CHAT} {model}".strip(), "CLIENT")
        attributes = span.attributes
        attributes.update({"gen_ai.operation.name": CHAT, "gen_ai.provider.name": PROVIDER})
        if model:
            attributes["gen_ai.request.model"] = model
        for setting, name in REQUEST_SETTINGS.items():
            if setting in body:
                attributes[name] = body[setting]
        messages = body.get("messages", [])
        attributes["orbit.request.messages"] = len(messages)
        attributes["orbit.request.chars"] = sum(len(str(m.get("content") or "")) for m in messages)
        if body.get("tools"):
            attributes["orbit.request.tools"] = [t["function"]["name"] for t in body["tools"]]
        in_loop = span.parent_id == self.root.span_id
        if in_loop:  # a step of the loop: count it
            earlier = [s for s in self.spans[:-1] if s.parent_id == self.root.span_id]
            attributes["orbit.step"] = 1 + sum(
                1 for s in earlier if s.attributes.get("gen_ai.operation.name") == CHAT
            )
        # The loop sends the whole conversation every time. Keep only the messages that are
        # new since the last request and that no other span holds: the system prompt is on
        # the root span, each assistant message is the output of the span before, and each
        # tool result is on its tool span. What is left: the user's messages.
        new = messages[self.seen :] if in_loop else messages
        if in_loop:
            self.seen = len(messages)
        users = [as_parts(m) for m in new if m.get("role") == "user"]
        if users:
            self.keep(span, "gen_ai.input.messages", users)
        return span

    def end_chat(self, span: Span, reply: dict) -> None:
        """Fill the span of one request from the server's answer: tokens, finish reason, calls."""
        attributes = span.attributes
        choice = (reply.get("choices") or [{}])[0]
        message = choice.get("message") or {}
        usage = reply.get("usage") or {}
        if reply.get("id"):
            attributes["gen_ai.response.id"] = reply["id"]  # the server writes it in its log
        if reply.get("model"):
            attributes["gen_ai.response.model"] = reply["model"]
            if "gen_ai.request.model" not in attributes:
                span.name = f"{CHAT} {reply['model']}"
        attributes["gen_ai.response.finish_reasons"] = [choice.get("finish_reason") or "unknown"]
        attributes["gen_ai.usage.input_tokens"] = usage.get("prompt_tokens", 0)
        attributes["gen_ai.usage.output_tokens"] = usage.get("completion_tokens", 0)
        attributes["orbit.usage"] = usage  # kept whole, for the totals of the root span
        attributes["orbit.cost.usd_assumed"] = round(cost([usage], self.price), 6)
        calls = message.get("tool_calls") or []
        attributes["orbit.response.tool_calls"] = [c["function"]["name"] for c in calls]
        self.keep(span, "gen_ai.output.messages", [as_parts(message)])
        # Remember every call the model asked for: its tool span will need the call's id, and
        # a call that never runs gets a span of its own at the end (record_run).
        for call in calls:
            try:
                arguments = json.loads(call["function"]["arguments"])
            except (json.JSONDecodeError, TypeError):
                arguments = None
            self.pending[call["id"]] = {
                "name": call["function"]["name"],
                "arguments": arguments,  # read from JSON, to compare with what the tool gets
                "text": call["function"]["arguments"],  # as the model wrote it
                "at": span.end_ns or self.now_ns(),  # when it was asked for
                "matched": False,  # True once a tool run answered it
            }

    # ------------------------------------------------------------ the tools

    def wrap_tools(self, tools: list[Tool]) -> list[Tool]:
        """The same tools (name, description, schema), each with an "execute_tool" span around
        its function. The original Tool objects are not changed."""
        return [Tool(t.name, t.description, t.parameters, self.traced_function(t)) for t in tools]

    def traced_function(self, tool: Tool) -> Callable:
        """The tool's function, with a span around every call (see wrap_tools)."""
        inner = tool.function
        if getattr(inner, "traced_by", None) is self:
            return inner

        def traced(**arguments):
            if self.root is None:
                return inner(**arguments)
            span = self.start(f"{EXECUTE_TOOL} {tool.name}")
            span.attributes["gen_ai.operation.name"] = EXECUTE_TOOL
            span.attributes["gen_ai.tool.name"] = tool.name
            span.attributes["gen_ai.tool.type"] = "function"
            call_id = self.match_call(tool.name, arguments)
            if call_id:
                span.attributes["gen_ai.tool.call.id"] = call_id
            self.keep(span, "gen_ai.tool.call.arguments", arguments)
            attempts = getattr(inner, "attempts", None)  # resilient() keeps a record of tries
            before = len(attempts) if attempts is not None else 0
            try:
                value = inner(**arguments)
            except Exception as error:
                # The same text call_tool() will send to the model: ToolError as written.
                if isinstance(error, ToolError):
                    shown = error_text(str(error))
                else:
                    shown = error_text(f"{tool.name} failed: {type(error).__name__}: {error}")
                span.fail(self.text(str(error)) or "(text not kept)", type(error).__name__)
                self.tool_result(span, shown)
                self.attempt_spans(span, attempts, before)
                self.finish(span)
                raise
            self.tool_result(span, result_text(value))
            self.attempt_spans(span, attempts, before)
            self.finish(span)
            return value

        traced.traced_by = self
        return traced

    def match_call(self, name: str, arguments: dict) -> str | None:
        """The id of the call the model asked for that this run of a tool answers: the first
        call not answered yet with the same tool and the same arguments (None if none)."""
        for call_id, call in self.pending.items():
            if not call["matched"] and call["name"] == name and call["arguments"] == arguments:
                call["matched"] = True
                return call_id
        return None

    def tool_result(self, span: Span, shown: str) -> None:
        """Note a tool's result as the model reads it: its size always, its text if kept."""
        span.attributes["orbit.result.chars"] = len(shown)
        self.keep(span, "gen_ai.tool.call.result", shown)

    def attempt_spans(self, span: Span, attempts: list | None, before: int) -> None:
        """For a tool wrapped by resilient(): note every attempt of this call, and, when there
        was more than one, add a child span per attempt (placed in time from each attempt's
        seconds and the wait after it, which resilient() records)."""
        if attempts is None:
            return
        new = attempts[before:]
        span.attributes["orbit.attempts"] = len(new)
        span.attributes["orbit.attempt.outcomes"] = [a.outcome for a in new]
        if len(new) < 2:
            return
        at = span.start_ns
        for attempt in new:
            child = Span(span.trace_id, self.new_id(8), span.span_id,
                         f"attempt {attempt.number} {attempt.tool}", start_ns=at,
                         end_ns=at + round(attempt.seconds * 1e9))  # fmt: skip
            child.attributes = {"orbit.attempt.number": attempt.number,
                                "orbit.attempt.outcome": attempt.outcome,
                                "orbit.attempt.wait_s": round(attempt.wait, 3)}  # fmt: skip
            ok = attempt.outcome in ("ok", "empty", "fallback")
            child.status = "ok" if ok else "error"
            child.message = "" if ok else attempt.outcome
            self.spans.append(child)
            at = child.end_ns + round(attempt.wait * 1e9)

    # ------------------------------------------------------------ one run of the loop

    def run(self, question: str, tools: list[Tool], post: Post | None = None, **options):
        """Run the agent loop of loop.py with this tracer: the same AgentRun as without it.

        In:  what run_agent() takes (question, tools, post, system, max_steps, limits,
             settings). If a trace is already open (DataAgent.ask() opens one, to add its own
             checks), the run goes into it; otherwise this run is a trace of its own.
        Out: the AgentRun. The trace file is in self.last_path once the trace has ended.
        """
        from orbit.agent.loop import run_agent  # here: loop.py hands runs to this file

        if post is None:
            from orbit.llm.client import ModelClient

            post = ModelClient().post
        own = self.root is None
        if own:
            self.begin(question, options.get("system"))
        try:
            run = run_agent(question, self.wrap_tools(tools), post=self.wrap_post(post), **options)
        except Exception as error:  # the loop raised (no limits): the trace still gets written
            self.root.fail(f"{type(error).__name__}: {error}", type(error).__name__)
            if own:
                self.end()
            raise
        self.record_run(run)
        if own:
            self.end()
        return run

    def record_run(self, run) -> None:
        """Put the outcome of a run on the root span, and add a span for every call that the
        model asked for but that never reached its tool (from the tool messages it read)."""
        root = self.root
        root.attributes.update({"orbit.stop_reason": run.stop_reason,
                                "orbit.stop_detail": run.stop_detail,
                                "orbit.steps": len(run.steps)})  # fmt: skip
        self.keep(root, "orbit.answer", run.reply())
        if run.answer is None:
            root.fail(f"no final answer: {run.stop_reason} ({run.stop_detail})")
        for message in run.messages:
            call = self.pending.get(message.get("tool_call_id", ""))
            if message.get("role") != "tool" or call is None or call["matched"]:
                continue
            call["matched"] = True
            name = f"{EXECUTE_TOOL} {call['name']}"
            span = Span(root.trace_id, self.new_id(8), root.span_id, name,
                        start_ns=call["at"], end_ns=call["at"])  # fmt: skip
            span.attributes = {"gen_ai.operation.name": EXECUTE_TOOL,
                               "gen_ai.tool.name": call["name"],
                               "gen_ai.tool.call.id": message["tool_call_id"],
                               "orbit.not_run": True}  # fmt: skip
            content = message.get("content") or ""
            self.keep(span, "gen_ai.tool.call.arguments", call["text"])
            self.tool_result(span, content)
            span.fail("not run: " + (self.text(clip(error_of(content), 200)) or "(text not kept)"))
            self.spans.append(span)


def error_of(content: str) -> str:
    """The message of a tool message {"error": "..."}, or the content as it is."""
    try:
        return json.loads(content).get("error", content)
    except (json.JSONDecodeError, AttributeError):
        return content


def as_parts(message: dict) -> dict:
    """A chat message in the shape of OpenTelemetry's gen_ai.input/output.messages:
    {"role": ..., "parts": [{"type": "text", "content": ...}, {"type": "tool_call", ...}]}."""
    parts = []
    if message.get("role") == "tool":
        parts.append({"type": "tool_call_response", "id": message.get("tool_call_id"),
                      "response": message.get("content")})  # fmt: skip
    elif message.get("content"):
        parts.append({"type": "text", "content": message["content"]})
    for call in message.get("tool_calls") or []:
        parts.append({"type": "tool_call", "id": call.get("id"), "name": call["function"]["name"],
                      "arguments": call["function"]["arguments"]})  # fmt: skip
    return {"role": message.get("role", "assistant"), "parts": parts}


# ------------------------------------------------------------------ reading traces


def load(path: Path | str) -> list[dict]:
    """The spans of one trace file, sorted by start time."""
    lines = Path(path).read_text().splitlines()
    return sorted((json.loads(line) for line in lines if line.strip()), key=lambda s: s["start_ns"])


def children(spans: list[dict]) -> dict[str | None, list[dict]]:
    """The spans by their parent's id: children[None] is the root, children[id] its children."""
    found = defaultdict(list)
    for span in spans:
        found[span["parent_id"]].append(span)
    return found


def tokens_of(span: dict) -> int:
    """The tokens of one span (prompt and answer), 0 for a span that is not a model request."""
    attributes = span["attributes"]
    return attributes.get("gen_ai.usage.input_tokens", 0) + attributes.get(
        "gen_ai.usage.output_tokens", 0
    )


def one_line(value, width: int) -> str:
    """Any value as one line of at most `width` characters, for the timeline."""
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    text = " ".join(text.split())
    return text if len(text) <= width else text[: width - 3] + "..."


def detail(span: dict, width: int) -> str:
    """The one line under a span in the timeline: what went in and what came out."""
    a = span["attributes"]
    operation = a.get("gen_ai.operation.name")
    if operation == CHAT:
        reasons = ",".join(a.get("gen_ai.response.finish_reasons", []))
        prompt, answer = (
            a.get("gen_ai.usage.input_tokens", 0),
            a.get("gen_ai.usage.output_tokens", 0),
        )
        tokens = f"{prompt:,} in / {answer:,} out"
        output = a.get("gen_ai.output.messages", "")
        if isinstance(output, list):  # kept whole: show the calls, or the text
            parts = output[0]["parts"] if output else []
            calls = [f"{p['name']}({p['arguments']})" for p in parts if p["type"] == "tool_call"]
            texts = [p["content"] for p in parts if p["type"] == "text"]
            output = "asks " + "; ".join(calls) if calls else " ".join(texts)
        return one_line(f"{tokens}, {reasons}: {output}", width)
    if operation == EXECUTE_TOOL:
        arguments = a.get("gen_ai.tool.call.arguments", "")
        result = a.get(
            "gen_ai.tool.call.result", f"({a.get('orbit.result.chars', 0):,} characters)"
        )
        attempts = a.get("orbit.attempts")
        tries = f" [{attempts} attempts]" if attempts and attempts > 1 else ""
        return one_line(f"{one_line(arguments, 120)}{tries} -> {result}", width)
    if span["status"] == "error":
        return one_line(span["message"], width)
    return ""


def show(path: Path | str, width: int = 110, full: bool = False) -> None:
    """Print one trace as a timeline: a tree of spans, each with a bar for its place in time
    (from the start of the run to its end), a bar for its share of the run's tokens, its
    milliseconds, tokens and assumed cost, and one line of what went in and came out.
    With full=True, every attribute of every span is printed after the tree."""
    spans = load(path)
    tree = children(spans)
    roots = tree[None]
    if not roots:
        print(f"{path}: no root span")
        return
    root = roots[0]
    t0, total = root["start_ns"], max(root["end_ns"] - root["start_ns"], 1)
    run_tokens = max(root["attributes"].get("gen_ai.usage.input_tokens", 0)
                     + root["attributes"].get("gen_ai.usage.output_tokens", 0), 1)  # fmt: skip
    bar = 30  # characters of the time bar
    a = root["attributes"]
    print(f"trace {root['trace_id']}  ({Path(path).name})")
    if "orbit.question" in a:
        print(f"question: {one_line(a['orbit.question'], width - 10)}")
    print(f"stop reason: {a.get('orbit.stop_reason', '?')}; {a.get('orbit.steps', '?')} steps, "
          f"{a.get('orbit.model_requests', 0)} model requests, "
          f"{a.get('orbit.tool_calls', 0)} tool calls, "
          f"{total / 1e9:.2f} s, {run_tokens:,} tokens, "
          f"${a.get('orbit.cost.usd_assumed', 0):.4f} at the ASSUMED price\n")  # fmt: skip
    print(f"{'span':<38} {'time (0 to ' + format(total / 1e9, '.1f') + ' s)':<{bar + 2}} "
          f"{'ms':>8} {'tokens':>7} {'share':<10} {'cost $':>8}")  # fmt: skip

    def walk(span: dict, depth: int) -> None:
        begin = int((span["start_ns"] - t0) / total * bar)
        length = max(1, round((span["end_ns"] - span["start_ns"]) / total * bar))
        timeline = (" " * begin + "█" * length)[:bar].ljust(bar)
        tokens = tokens_of(span)
        share = "▇" * round(tokens / run_tokens * 10) if span is not root else ""
        price = span["attributes"].get("orbit.cost.usd_assumed")
        mark = "" if span["status"] == "ok" else "  ERROR"
        name = ("  " * depth + span["name"])[:38]
        money = "" if price is None else format(price, ".5f")
        print(f"{name:<38} |{timeline}| {span['duration_ms']:>8,.1f} "
              f"{tokens if tokens else '':>7} {share:<10} {money:>8}{mark}")  # fmt: skip
        line = detail(span, width - 4 - 2 * depth) if span is not root else ""
        if line:
            print(f"{'  ' * depth}    {line}")
        for child in tree.get(span["span_id"], []):
            walk(child, depth + 1)

    walk(root, 0)
    if "orbit.answer" in a:
        print(f"\nanswer: {one_line(a['orbit.answer'], 3 * width)}")
    if full:
        for span in spans:
            why = f": {span['message']}" if span["message"] else ""
            print(f"\n--- {span['name']} ({span['span_id']}, parent {span['parent_id']}, "
                  f"{span['status']}{why})")  # fmt: skip
            for name, value in span["attributes"].items():
                text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
                print(f"  {name} = {text}")


def stats(folder: Path | str = TRACE_DIR) -> dict:
    """Sum up every trace of a folder: what a dashboard of the agent would show.

    Out (and printed): the number of runs, the stop reasons, the median and the slowest run in
    seconds, the median tokens and assumed cost per run, the share of the time spent in model
    requests and in tools, and the calls of each tool with how many failed.
    """
    files = sorted(Path(folder).glob("*.jsonl"))
    runs, seconds, tokens, costs = 0, [], [], []
    reasons, tool_calls, tool_errors = Counter(), Counter(), Counter()
    in_model = in_tools = whole = 0.0
    for path in files:
        spans = load(path)
        tree = children(spans)
        if not tree[None]:
            continue
        root = tree[None][0]
        runs += 1
        a = root["attributes"]
        reasons[a.get("orbit.stop_reason", "?")] += 1
        seconds.append(root["duration_ms"] / 1000)
        tokens.append(
            a.get("gen_ai.usage.input_tokens", 0) + a.get("gen_ai.usage.output_tokens", 0)
        )
        costs.append(a.get("orbit.cost.usd_assumed", 0.0))
        whole += root["duration_ms"]
        for child in tree.get(root["span_id"], []):  # the steps of the loop, not nested work
            operation = child["attributes"].get("gen_ai.operation.name")
            if operation == CHAT:
                in_model += child["duration_ms"]
            elif operation == EXECUTE_TOOL:
                in_tools += child["duration_ms"]
        for span in spans:
            if span["attributes"].get("gen_ai.operation.name") == EXECUTE_TOOL:
                name = span["attributes"].get("gen_ai.tool.name", "?")
                tool_calls[name] += 1
                tool_errors[name] += span["status"] == "error"
    if not runs:
        print(f"no traces in {folder}")
        return {"runs": 0}
    summary = {
        "runs": runs,
        "stop_reasons": dict(reasons),
        "median_s": statistics.median(seconds),
        "slowest_s": max(seconds),
        "median_tokens": statistics.median(tokens),
        "median_cost_usd_assumed": statistics.median(costs),
        "total_cost_usd_assumed": sum(costs),
        "share_model": in_model / whole,
        "share_tools": in_tools / whole,
        "tools": {name: (tool_calls[name], tool_errors[name]) for name in tool_calls},
    }
    print(f"{runs} runs in {folder}")
    print(f"  stop reasons: {', '.join(f'{k} {v}' for k, v in reasons.most_common())}")
    print(
        f"  seconds per run: median {summary['median_s']:.1f}, slowest {summary['slowest_s']:.1f}"
    )
    print(f"  tokens per run: median {summary['median_tokens']:,.0f}")
    print(f"  cost per run at the ASSUMED price: median "
          f"${summary['median_cost_usd_assumed']:.4f}, "
          f"all runs ${summary['total_cost_usd_assumed']:.4f}")  # fmt: skip
    print(f"  time in model requests {summary['share_model']:.1%}, "
          f"in tools {summary['share_tools']:.1%}, "
          f"rest (our code) {1 - summary['share_model'] - summary['share_tools']:.1%}")  # fmt: skip
    for name, (calls, errors) in sorted(summary["tools"].items()):
        print(f"  {name}: {calls} calls, {errors} failed or not run")
    return summary


def prune(folder: Path | str = TRACE_DIR, days: float = 30, now: float | None = None) -> int:
    """Delete the trace files of a folder older than `days` days (a retention rule: traces
    hold users' data, so they are not kept forever). Out: how many files were deleted."""
    limit = (now if now is not None else time.time()) - days * 86400
    old = [path for path in Path(folder).glob("*.jsonl") if path.stat().st_mtime < limit]
    for path in old:
        path.unlink()
    return len(old)


# ------------------------------------------------------------------ the command line


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Look at the traces of the agent.")
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("show", help="one trace as a timeline (default: the newest)")
    one.add_argument("file", nargs="?", help="a trace file (default: the newest in data/traces/)")
    one.add_argument("--full", action="store_true", help="also print every attribute")
    one.add_argument("--width", type=int, default=110, help="characters per line")
    many = commands.add_parser("stats", help="sum up every trace of a folder")
    many.add_argument("folder", nargs="?", default=str(TRACE_DIR))
    old = commands.add_parser("prune", help="delete old traces")
    old.add_argument("--days", type=float, default=30)
    old.add_argument("--folder", default=str(TRACE_DIR))
    args = parser.parse_args(argv)
    if args.command == "show":
        path = args.file
        if path is None:
            files = sorted(TRACE_DIR.glob("*.jsonl"), key=lambda p: p.stat().st_mtime)
            if not files:
                sys.exit(f"no traces in {TRACE_DIR}: run the agent with --trace first")
            path = files[-1]
        show(path, args.width, args.full)
    elif args.command == "stats":
        stats(args.folder)
    else:
        print(f"deleted {prune(args.folder, args.days)} trace files older than {args.days:g} days")


if __name__ == "__main__":
    main()
