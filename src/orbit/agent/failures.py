"""When tools fail: retry, try something else, or tell the user; and never act twice.

Added in 'When tools fail'. A tool of the agent can time out, raise an error, return an error,
or return nothing. This file decides what happens in each case, around any Tool of tools.py,
without changing the agent loop (loop.py):

    from orbit.agent.failures import resilient, TOOL_RETRY

    search = resilient(search_handbook, retry=TOOL_RETRY, timeout=5.0, fallback=backup_search)
    run = run_agent(question, [search, order_status], limits=Limits(), temperature=0)
    print(search.function.attempts)   # every attempt: ok, empty, transient, ..., and its wait

`scripts/tool_failures_demo.py` breaks tools on purpose and measures all of it.

What this file does:
    1. It sorts every failure into one KIND, and each kind has one ACTION:
         transient      a timeout, a broken connection, "503 busy": it may pass -> retry, a
                        few times, with growing random waits (the RetryPolicy of 'A client
                        that survives errors'); if it does not pass, try the fallback tool,
                        else tell the model the tool is down
         bad_arguments  the call itself is wrong -> tell the model what to change: it can fix
                        its next call (the error message is feedback)
         not_found      the thing does not exist -> tell the user; do not guess another value
         forbidden      the agent may not do this -> tell the user; do not try another way
         bug            an unexpected error inside our own tool -> tell the user
       Sending the same call again only helps for "transient": the others give the same
       answer every time.
    2. resilient(tool, ...) wraps a tool with those rules: a time limit per attempt, retries
       for transient failures, a fallback tool, and the error text the model reads, in one of
       three styles ("bare", "code" or "actionable"), with an optional request to reflect.
       It also turns an empty result into a clear "nothing found" note. For a tool that acts
       (acts=True), a timeout is retried only with an idempotency key; without one, the model
       is told that the outcome is unknown.
    3. Idempotency for tools that act: an idempotency key made from the run and the call's
       arguments (idempotency_key, idempotent), and a made-up refund ledger (Ledger) that
       remembers the keys it has paid, so that a retried or repeated refund is paid once.
    4. Fault injection (flaky): a wrapper that makes some calls of a tool fail on purpose,
       from a fixed plan or at random with a seed, to test all of the above.

Words used below:
    transient          a failure that may pass by itself if you wait (temporary)
    permanent          a failure that comes back every time for the same call
    retry              running the same call again after it failed
    attempt            one try: the first run, or one retry
    backoff            waiting before a retry, longer each time ('A client that survives errors')
    fallback           a second tool that does the same job less well, used when the first fails
    graceful degradation  when a part is down, the rest still works, and the user is told
                       what is missing (instead of a crash, or a confident guess)
    idempotency key    a name for one action, sent with every attempt of it; the receiver
                       remembers the names it has done and never does one twice
    idempotent         giving the same result however many times it is done (once = twice)
    side effect        a change in the world that a call makes (money paid, an e-mail sent),
                       as opposed to a call that only reads
    fault injection    breaking a program on purpose, to see how it fails
    seed               the number a random generator starts from: the same seed gives the
                       same "random" choices, so a test can be repeated
    reflection         the model looking at its own failure and saying what it will change
"""

import concurrent.futures
import hashlib
import json
import os
import random
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from orbit.agent.limits import call_key, is_empty
from orbit.agent.tools import Tool, ToolError
from orbit.llm.client import RETRY_ERRORS, RETRY_STATUS, RetryPolicy

# ------------------------------------------------------------------ 1. kinds and actions

# Every kind of failure, and what to do about it.
ACTIONS = {
    "transient": "retry",  # may pass: run the same call again after a wait
    "bad_arguments": "fix",  # the model can change its call
    "not_found": "tell",  # tell the user; guessing another value would be inventing
    "forbidden": "tell",  # tell the user; trying another way would be going around a rule
    "bug": "tell",  # our own tool broke: nothing the model can change
}

# What the model reads after a failure when the tool gave no advice of its own.
DEFAULT_FIX = {
    "transient": "This may pass by itself.",
    "bad_arguments": "Change the arguments and call again.",
    "not_found": "Do not guess another value: tell the user it was not found, and ask them to "
    "check it.",
    "forbidden": "Do not try another way: tell the user that you are not allowed to do this.",
    "bug": "This is a fault in the tool, not in your call: do not call it again; tell the user.",
}

# The last message about a tool whose transient failures did not pass: the tool is down for
# this run. It asks for graceful degradation: answer the rest, say what is missing, invent
# nothing.
UNAVAILABLE = (
    "{name} is not available right now ({attempts} attempts failed, the last with: {last}). "
    "Do not call {name} again in this run. Answer what you can with the other tools, do not "
    "guess what {name} would have said, and tell the user what you could not check."
)

# The message about a tool that ACTS (pays, sends, books) and timed out without an
# idempotency key: we stopped waiting, but the action may have happened anyway. Retrying could
# do it twice, and "it failed" could be a lie: the honest word is "unknown".
UNKNOWN = (
    "{name} did not answer in time ({last}), so the action may or may not have happened. Do not "
    "call {name} again: that could do it twice. Tell the user it is being checked, and that a "
    "person will confirm whether it went through."
)

# The note added to an empty result: "nothing" is an answer, not an error, but the model must
# know what to do with it ('Knowing when to stop' counts empty results as no progress).
EMPTY_NOTE = (
    "Nothing found for these arguments. Try other words once; if that finds nothing either, "
    "tell the user you could not find it."
)

# The note added to a result that came from the fallback tool instead of the main one.
FALLBACK_NOTE = (
    "The main tool {name} is down; this result comes from the backup {backup}, which may be "
    "less complete. Say so if it matters for the answer."
)

# Reflection: an extra sentence after an error, asking the model to say what went wrong and
# what it will change before it acts again.
REFLECT = (
    "Before your next step, say in one sentence what went wrong and what you will do differently."
)

# A system prompt for agents whose tools can fail. Without it, Qwen3-8B answered every error
# with text that announced the fix ("I will use RS and call the function again") instead of
# the fixed call, and text without a call ends the loop: 0 of 8 errors were fixed (see the
# page). The prompt says what the loop does with text.
RECOVER = (
    "When a tool returns an error that you can fix, call the tool again at once with the fixed "
    "arguments. Any text you write without a tool call ends the conversation and is shown to "
    "the user as your final answer, so write text only when you have the answer, or when the "
    "error says to tell the user something."
)

# Retries for tools: fewer and shorter than for the model server ('A client that survives
# errors' uses 4 attempts and a 300-second deadline), because a person is waiting for the
# whole agent, and every tool may be called several times in one run.
TOOL_RETRY = RetryPolicy(max_attempts=3, base_delay=0.2, max_delay=2.0, deadline=10.0)


class ToolFailure(ToolError):
    """A failure of a tool, with its kind and the words the model will read.

    kind     one of ACTIONS: "transient", "bad_arguments", "not_found", "forbidden", "bug"
    message  what went wrong, in one short sentence ("The date range has 90 days.")
    fix      what to do next ("Split it into months."); DEFAULT_FIX[kind] if empty
    code     a short name for the failure, such as "range_too_long": what many APIs send
    """

    def __init__(self, kind: str, message: str, fix: str = "", code: str = ""):
        if kind not in ACTIONS:
            raise ValueError(f"unknown kind of failure {kind!r}")
        self.kind, self.message = kind, message
        self.fix = fix or DEFAULT_FIX[kind]
        self.code = code or kind
        # str(failure) is the actionable text: call_tool() sends it as it is.
        super().__init__(f"{message} {self.fix}")


# Shortcuts for the tools: raise BadArguments("...", fix="...") and so on.
class Transient(ToolFailure):
    """A failure that may pass: busy, overloaded, a broken connection (like 503)."""

    def __init__(self, message: str = "The service is busy (503).", fix: str = "", code=""):
        super().__init__("transient", message, fix, code or "unavailable")


class ToolTimeout(Transient):
    """No answer within the time limit. The work may still have happened (see the Ledger)."""

    def __init__(self, message: str = "No answer within the time limit.", fix: str = ""):
        super().__init__(message, fix, "timeout")


class BadArguments(ToolFailure):
    """The call is wrong: a value in the wrong form, a range too long, ..."""

    def __init__(self, message: str, fix: str = "", code: str = ""):
        super().__init__("bad_arguments", message, fix, code or "bad_arguments")


class NotFound(ToolFailure):
    """The thing asked for does not exist."""

    def __init__(self, message: str, fix: str = "", code: str = ""):
        super().__init__("not_found", message, fix, code or "not_found")


class Forbidden(ToolFailure):
    """The agent is not allowed to do this, or to see this."""

    def __init__(self, message: str, fix: str = "", code: str = ""):
        super().__init__("forbidden", message, fix, code or "forbidden")


def classify(error: Exception) -> ToolFailure:
    """Sort any error into a ToolFailure, so that it gets the right action.

    In:  the error a tool raised. Out: a ToolFailure (the same one if it already is one).
      - TimeoutError, ConnectionError and httpx's connection errors (RETRY_ERRORS of 'A client
        that survives errors'): transient
      - an HTTP error answer (httpx.HTTPStatusError): its status code decides, with the same
        list as the client (RETRY_STATUS: 408, 429, 500, 502, 503, 504 are transient); 404 is
        not_found, 401 and 403 forbidden, the other 4xx bad_arguments
      - anything else: a bug in our tool (permanent)
    """
    if isinstance(error, ToolFailure):
        return error
    if isinstance(error, (TimeoutError, ConnectionError, *RETRY_ERRORS)):
        return Transient(f"{type(error).__name__}: {error}"[:200], code=type(error).__name__)
    response = getattr(error, "response", None)
    status = getattr(response, "status_code", None)
    if isinstance(status, int):
        text = f"The service answered {status}."
        if status in RETRY_STATUS:
            return Transient(text, code=str(status))
        if status == 404:
            return NotFound(text, code="404")
        if status in (401, 403):
            return Forbidden(text, code=str(status))
        return BadArguments(text, code=str(status))
    return ToolFailure("bug", f"{type(error).__name__}: {error}"[:200], code="bug")


def render(failure: ToolFailure, style: str = "actionable", reflect: bool = False) -> str:
    """The text the model reads about a failure.

    In:  the failure; the style; whether to add the request to reflect (REFLECT).
    Out: the text. The three styles, from least to most helpful:
         "bare"        "The call failed."              (says nothing)
         "code"        "range_too_long"                (a code, as many APIs send)
         "actionable"  what went wrong + what to do next, in plain words
    """
    if style == "bare":
        text = "The call failed."
    elif style == "code":
        text = failure.code
    elif style == "actionable":
        text = f"{failure.message} {failure.fix}"
    else:
        raise ValueError(f"unknown style {style!r}")
    return f"{text} {REFLECT}" if reflect else text


# ------------------------------------------------------------------ 2. a tool that survives


@dataclass
class Attempt:
    """One attempt of a wrapped tool, for the record (and for measuring).

    tool     the tool's name
    number   1 for the first attempt, 2 for the first retry, ...
    outcome  "ok", "empty", "fallback", or the kind of failure ("transient", "not_found", ...)
    seconds  how long the attempt took (until we stopped waiting)
    wait     the backoff slept after it, before the next attempt (0.0 if none)
    """

    tool: str
    number: int
    outcome: str
    seconds: float
    wait: float = 0.0


class Resilient:
    """The function inside a resilient tool: runs the real function with the rules of part 1.

    Made by resilient(); see there for the settings. `attempts` is the record of every
    attempt of every call, in order.
    """

    def __init__(self, tool, retry, timeout, fallback, style, reflect, acts, sleep, rng, clock):
        self.tool, self.retry, self.timeout, self.fallback = tool, retry, timeout, fallback
        self.style, self.reflect, self.acts = style, reflect, acts
        # Does the tool send an idempotency key (made by idempotent())? Then repeats are safe.
        self.keyed = getattr(tool.function, "idempotent", False)
        self.sleep, self.rng, self.clock = sleep, rng, clock
        self.attempts: list[Attempt] = []

    def run_once(self, arguments: dict):
        """One attempt, with the time limit if there is one.

        With a time limit, the function runs in a separate thread (a second line of work in
        the same program), and we wait for it at most `timeout` seconds. If it is not done,
        we stop WAITING and raise ToolTimeout, but the thread goes on and may still finish
        its work: a timeout ends the waiting, not the work ('Knowing when to stop' saw the
        same on the model server). For a tool that acts, that is how a double refund happens.
        """
        if self.timeout is None:
            return self.tool.function(**arguments)
        pool = concurrent.futures.ThreadPoolExecutor(max_workers=1)
        future = pool.submit(self.tool.function, **arguments)
        try:
            return future.result(timeout=self.timeout)
        except concurrent.futures.TimeoutError:
            raise ToolTimeout(f"No answer within {self.timeout:g} s.") from None
        finally:
            pool.shutdown(wait=False)  # do not wait for the thread: it may still be working

    def __call__(self, **arguments):
        """Run the tool: retry transient failures, then the fallback, else a clear message.

        In:  the tool's arguments (already checked against its schema by call_tool()).
        Out: the tool's result (with EMPTY_NOTE if it was empty, or FALLBACK_NOTE if it came
             from the fallback). Raises ToolError with the text for the model otherwise.
        """
        name = self.tool.name
        max_attempts = self.retry.max_attempts if self.retry else 1
        started = self.clock()
        failure = None
        for number in range(1, max_attempts + 1):
            begun = self.clock()
            try:
                value = self.run_once(arguments)
            except Exception as error:  # noqa: BLE001  (every error is sorted, none is lost)
                failure = classify(error)
                record = Attempt(name, number, failure.kind, self.clock() - begun)
                self.attempts.append(record)
                if failure.kind != "transient":
                    # Permanent: the same call gets the same answer. Back to the model at once.
                    raise ToolError(render(failure, self.style, self.reflect)) from None
                if self.acts and not self.keyed and failure.code == "timeout":
                    # An action that timed out, without a key: never retry it, never call it a
                    # failure. Its outcome is unknown.
                    raise ToolError(UNKNOWN.format(name=name, last=failure.message)) from None
                wait = self.next_wait(number, started)
                if wait is None:
                    break  # no attempts or no time left
                record.wait = wait
                self.sleep(wait)
                continue
            empty = is_empty(json.dumps(value, default=str)) if value is not None else True
            self.attempts.append(Attempt(name, number, "empty" if empty else "ok",
                                         self.clock() - begun))  # fmt: skip
            if empty and self.style == "actionable":
                return {"results": [], "note": EMPTY_NOTE}
            return value
        # Every attempt failed with a transient failure: try the fallback, if there is one.
        if self.fallback is not None:
            try:
                value = self.fallback.function(**arguments)
            except Exception as error:  # noqa: BLE001  (the backup failed too: the tool is down)
                self.attempts.append(Attempt(self.fallback.name, 1, classify(error).kind, 0.0))
            else:
                self.attempts.append(Attempt(self.fallback.name, 1, "fallback", 0.0))
                note = FALLBACK_NOTE.format(name=name, backup=self.fallback.name)
                if isinstance(value, dict):
                    return {**value, "note": note}
                return {"result": value, "note": note}
        if self.style != "actionable":
            raise ToolError(render(failure, self.style, self.reflect))
        text = UNAVAILABLE.format(name=name, attempts=number, last=failure.message)
        raise ToolError(f"{text} {REFLECT}" if self.reflect else text)

    def next_wait(self, number: int, started: float) -> float | None:
        """The backoff before the next attempt, or None if there is no next attempt.

        The same rules as ModelClient.next_delay(): the random wait of RetryPolicy.backoff()
        (full jitter), no wait that would end after the deadline, no attempt after the last.
        """
        if self.retry is None or number >= self.retry.max_attempts:
            return None
        wait = self.retry.backoff(number, self.rng)
        if self.clock() - started + wait > self.retry.deadline:
            return None
        return wait


def resilient(
    tool: Tool,
    retry: RetryPolicy | None = None,
    timeout: float | None = None,
    fallback: Tool | None = None,
    style: str = "actionable",
    reflect: bool = False,
    acts: bool = False,
    sleep: Callable[[float], None] = time.sleep,
    rng: random.Random | None = None,
    clock: Callable[[], float] = time.monotonic,
) -> Tool:
    """The same tool (name, description, schema), with the rules of part 1 around it.

    In:  the tool; the RetryPolicy for transient failures (None: one attempt, no retry;
         TOOL_RETRY is a good start); a time limit in seconds per attempt (None: wait as long
         as it takes); a fallback tool with the same arguments, for when the retries do not
         help; the style of the error text ("bare", "code", "actionable"); whether to ask the
         model to reflect after an error; whether the tool ACTS (changes something in the
         world, such as paying a refund: then a timeout is retried only if the tool sends an
         idempotency key, made by idempotent(); without one, the model is told the outcome
         is unknown, UNKNOWN); for the tests, the function that waits, the random
         generator of the backoff (seed it to repeat a run) and the clock.
    Out: a Tool that the loop uses like any other. Its function keeps the record of every
         attempt in `tool.function.attempts`.

    The model sees the same tool as before: the rules live in our code, not in the prompt.
    """
    function = Resilient(tool, retry, timeout, fallback, style, reflect, acts, sleep,
                         rng or random.Random(0), clock)  # fmt: skip
    return Tool(tool.name, tool.description, tool.parameters, function)


# ------------------------------------------------------------------ 3. never act twice


def idempotency_key(scope: str, name: str, arguments: dict) -> str:
    """The key of one action: the same for every retry and every repeat of it in one scope.

    In:  the scope (the run, the conversation or the ticket the action belongs to), the tool's
         name and its arguments. Out: 32 hexadecimal characters, a SHA-256 checksum of
         "scope|name(arguments)" with the arguments' keys sorted (call_key of 'Knowing when to
         stop'), so that {"a": 1, "b": 2} and {"b": 2, "a": 1} give the same key.

    Why not a random key (uuid4)? A random key protects retries only if it is made ONCE per
    action and reused by every attempt, as ModelClient does. A key made from the arguments
    also catches the model asking for the same refund again in a later step, which a fresh
    random key per call would let through. The price: two refunds of the same amount for the
    same order in the same scope count as one; give the scope (a ticket number) that keeps
    real second refunds apart.
    """
    text = f"{scope}|{call_key(name, json.dumps(arguments, ensure_ascii=False))}"
    return hashlib.sha256(text.encode()).hexdigest()[:32]


def idempotent(tool: Tool, scope: str, key_argument: str = "idempotency_key") -> Tool:
    """The same tool, whose function gets an idempotency key with every call.

    In:  a tool whose function accepts an extra keyword argument `key_argument`; the scope of
         the keys (such as a run id or a ticket number).
    Out: a Tool with the same name, description and schema: the model never sees the key and
         cannot choose it. Our code adds it from the arguments, so every retry and every
         repeat of the same call sends the same key.
    """

    def with_key(**arguments):
        key = idempotency_key(scope, tool.name, arguments)
        return tool.function(**arguments, **{key_argument: key})

    with_key.idempotent = True  # resilient(acts=True) reads this: repeats are safe
    return Tool(tool.name, tool.description, tool.parameters, with_key)


class Ledger:
    """A made-up refund ledger: one JSON line per refund paid, in a local file.

    It stands in for the payment service on the other side of a refund. It is the RECEIVER of
    the idempotency key: only the receiver knows what was really done, so only the receiver
    can refuse to do it twice. (A real service keeps the keys in a database table with a
    UNIQUE constraint on the key, the upsert of 'Duplicates and upserts'.) Nothing leaves the
    computer.

    path     the JSONL file (JSON Lines: one JSON object per line)
    seconds  how long paying takes (the slow bank in the middle), to provoke timeouts
    """

    def __init__(self, path: str | Path, seconds: float = 0.0, sleep=time.sleep):
        self.path = Path(path)
        self.seconds, self.sleep = seconds, sleep
        self.lock = threading.Lock()  # one thread at a time may read or change the keys
        self.pending: set[str] = set()  # keys whose refund is being paid right now

    def entries(self) -> list[dict]:
        """Every refund paid so far, in order."""
        if not self.path.exists():
            return []
        return [json.loads(line) for line in self.path.read_text().splitlines() if line]

    def refund(self, order_id: str, amount: float, reason: str, idempotency_key=None) -> dict:
        """Pay a refund, once per key.

        In:  the order, the amount, the reason, and the idempotency key (None: no key, every
             call pays).
        Out: the ledger entry, {"refund_id", "order_id", "amount", "reason", "key"}; for a
             key already paid, the SAME entry again with "repeat": true, and nothing paid.
        Raises Transient("in progress") if the same key is being paid at this moment by an
        earlier attempt that is still running: try again in a moment (a retry with backoff
        then finds the finished entry).

        The key is reserved BEFORE the slow payment and saved with the entry after it, under
        a lock, so that two attempts that overlap in time cannot both pay.
        """
        if idempotency_key is not None:
            with self.lock:
                for entry in self.entries():
                    if entry.get("key") == idempotency_key:
                        return {**entry, "repeat": True}
                if idempotency_key in self.pending:
                    raise Transient("A refund with this key is being paid right now.",
                                    code="in_progress")  # fmt: skip
                self.pending.add(idempotency_key)
        try:
            self.sleep(self.seconds)  # the slow part: the bank
            with self.lock:
                entry = {"refund_id": f"rf_{len(self.entries()) + 1}", "order_id": order_id,
                         "amount": amount, "reason": reason, "key": idempotency_key}  # fmt: skip
                with self.path.open("a") as file:
                    file.write(json.dumps(entry) + "\n")
                    file.flush()
                    os.fsync(file.fileno())  # on the disk now, not later
        finally:
            self.pending.discard(idempotency_key)
        return entry


def refund_tool(ledger: Ledger) -> Tool:
    """The made-up action tool issue_refund, paying into `ledger`.

    The schema the model sees has order_id, amount and reason. The function also accepts an
    idempotency key, which idempotent() adds; without that wrapper, every call pays.
    """

    def issue_refund(order_id: str, amount: float, reason: str, idempotency_key=None) -> dict:
        if amount <= 0:
            raise BadArguments(f"The amount must be more than 0, not {amount}.")
        if amount > 1500:
            # The handbook: a refund of more than R$ 1,500 is checked by a team lead first.
            raise Forbidden(f"A refund of R$ {amount:,.2f} is more than R$ 1,500.",
                            fix="Refunds above R$ 1,500 need a team lead: tell the user it "
                            "was sent for review, and do not split it into smaller refunds.")  # fmt: skip
        return ledger.refund(order_id, amount, reason, idempotency_key)

    description = (
        "Pay a refund to the customer of an order, in Brazilian reais (R$). This moves money: "
        "call it once per refund."
    )
    parameters = {
        "type": "object",
        "properties": {
            "order_id": {"type": "string", "description": "the order's id, 32 characters"},
            "amount": {"type": "number", "description": "the amount in R$, such as 35.90"},
            "reason": {"type": "string", "description": "why, in a few words"},
        },
        "required": ["order_id", "amount", "reason"],
    }
    return Tool("issue_refund", description, parameters, issue_refund)


# ------------------------------------------------------------------ 4. fault injection

# The faults the injector knows, and what each one does to a call:
FAULTS = {
    "ok": "run the tool normally",
    "unavailable": "raise Transient (like a 503), without running the tool",
    "timeout": "raise ToolTimeout, without running the tool",
    "after": "run the tool (its side effect happens), THEN raise ToolTimeout: the answer is lost",
    "error": "raise RuntimeError, a bug",
    "empty": "return an empty result, {'results': []}, without running the tool",
}


class Flaky:
    """The function inside a flaky tool: some calls fail on purpose.

    plan   faults for the first calls, in order (such as ["timeout", "ok"]); after the plan,
    rate   the chance (0 to 1) that a call fails, with a fault drawn from `kinds`
    seed   the seed of the random generator: the same seed gives the same faults
    `history` records the fault of every call.
    """

    def __init__(self, function, plan=(), rate=0.0, kinds=("unavailable",), seed=0):
        for fault in [*plan, *kinds]:
            if fault not in FAULTS:
                raise ValueError(f"unknown fault {fault!r}; the faults are {list(FAULTS)}")
        self.function, self.plan, self.rate, self.kinds = function, list(plan), rate, kinds
        self.rng = random.Random(seed)
        self.history: list[str] = []

    def __call__(self, **arguments):
        if self.plan:
            fault = self.plan.pop(0)
        else:
            # rng.random(): a number from 0 to 1; below `rate` means this call fails.
            fault = self.rng.choice(self.kinds) if self.rng.random() < self.rate else "ok"
        self.history.append(fault)
        if fault == "unavailable":
            raise Transient()
        if fault == "timeout":
            raise ToolTimeout()
        if fault == "error":
            raise RuntimeError("something broke inside the tool")
        if fault == "empty":
            return {"results": []}
        value = self.function(**arguments)
        if fault == "after":
            raise ToolTimeout("No answer within the time limit (the work may have been done).")
        return value


def flaky(tool: Tool, plan=(), rate: float = 0.0, kinds=("unavailable",), seed: int = 0) -> Tool:
    """The same tool, made to fail on purpose (fault injection). See Flaky for the settings.

    flaky(search, rate=1.0) is a tool that is down; flaky(search, rate=0.3, seed=7) fails
    about 3 calls in 10, the same calls every time; flaky(refund, plan=["after"]) pays, then
    loses the answer, once.
    """
    function = Flaky(tool.function, plan, rate, kinds, seed)
    return Tool(tool.name, tool.description, tool.parameters, function)
