"""Knowing when to stop: limits, loop detection and an honest answer when the agent stops.

Added in 'Knowing when to stop'. The agent loop (loop.py) uses it when you give it limits:

    from orbit.agent.limits import Limits
    from orbit.agent.loop import run_agent

    run = run_agent(question, tools, limits=Limits(max_steps=8, max_seconds=60,
                                                   token_budget=20_000), temperature=0)
    print(run.stop_reason)   # "answer", or why it stopped: "step_limit", "repeated_call", ...
    print(run.reply())       # the final answer, or an honest partial answer: never silence
    print(run.cost())        # dollars, at the ASSUMED prices below

What this file does:
    1. Limits: the settings. How many steps, seconds, tokens and dollars a run may use, how
       often the same call may come back, and how many steps in a row may bring nothing new.
    2. Watch: the checks, kept for one run. Before each request: are the steps, the time or
       the budget used up, or would the next step cross the line? Before running the calls the
       model asked for: is a call the same as before, too often (repeated call), or are the
       last four steps a back-and-forth between two calls (ping-pong)? After the tools ran:
       did this step bring anything new (no progress)?
    3. What the user sees when the run stops without a final answer: a partial answer built
       by our code from the steps (partial_answer), or one last request that asks the model to
       sum up what it found (WRAP_UP), checked for a cut or repeating answer (trim_repetition).
    4. cost(): tokens turned into dollars, at prices that are MADE UP for the arithmetic.

Words used below:
    termination condition  a rule that ends the loop. The model's final answer is the normal
                           one; the others below are guards for when the model does not stop.
    step limit             the most requests to the model in one run (max_steps)
    time limit             the most seconds on the clock (wall-clock time) for one run
    budget                 the most tokens, or dollars, one run may spend
    loop detection         noticing that the agent goes round in circles: the same call with
                           the same arguments again, two calls in turn (ping-pong), or steps
                           that bring nothing new
    timeout                the longest wait for one thing, here one answer of the model server
    stop reason            the word that says why a run ended, kept in AgentRun.stop_reason
    partial answer         what the user gets when the run stops early: what was found, what
                           was not, and why it stopped
    wall clock             the clock on the wall: real seconds, including every wait
"""

import json
import re
import time
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field

# ------------------------------------------------------------------ 1. the settings

# Every reason a run can end, and the words the user reads for it.
STOP_REASONS = {
    "answer": "the model gave a final answer",
    "step_limit": "I used all the steps I am allowed",
    "time_limit": "I ran out of the time I am allowed",
    "budget": "I used up the token or money budget of this question",
    "repeated_call": "I asked for the same lookup with the same values again and again",
    "ping_pong": "I went back and forth between the same two lookups",
    "no_progress": "several steps in a row brought nothing new",
    "cut_off": "my answer ran into the length limit and was cut off",
    "model_error": "the model server did not answer in time, or failed",
}

# ASSUMED prices, in dollars per million tokens. Our model runs on our own card and has no
# price; these numbers are MADE UP, round and easy to calculate with, so that a token budget
# can be said in money too. Prompt tokens (read) are usually cheaper than completion tokens
# (written) on paid services, so they get different prices here as well.
ASSUMED_PRICE = {"prompt": 0.50, "completion": 2.00}


@dataclass
class Limits:
    """When a run of the agent must stop, besides the model's own final answer.

    max_steps       the most requests to the model (the step limit of 'The agent loop from
                    scratch')
    max_seconds     the most wall-clock seconds for the run, or None for no time limit
    token_budget    the most tokens (prompt and completion of every request, added up), or None
    money_budget    the most dollars at `price`, or None
    price           dollars per million tokens, {"prompt": ..., "completion": ...}: ASSUMED
    max_same_call   how many times one call (the same tool with the same arguments) may run;
                    the next time it is asked for, the run stops. None: no check
    ping_pong       stop when the last four steps go A, B, A, B (two calls in turn)
    max_idle_steps  stop after this many steps in a row that brought nothing new (only errors,
                    empty results or results seen before). None: no check
    wrap_up         when the run stops without an answer, ask the model once more, without
                    tools, to sum up what it found (one more request); False: our code writes
                    the partial answer from the steps (free, and it cannot make anything up)
    wrap_up_tokens  the most tokens the wrap-up answer may have
    clock           the function that reads the time in seconds (a fake clock in the tests)
    """

    max_steps: int = 8
    max_seconds: float | None = None
    token_budget: int | None = None
    money_budget: float | None = None
    price: dict = field(default_factory=lambda: dict(ASSUMED_PRICE))
    max_same_call: int | None = 2
    ping_pong: bool = True
    max_idle_steps: int | None = 3
    wrap_up: bool = False
    wrap_up_tokens: int = 400
    clock: Callable[[], float] = time.monotonic


def old_guard(max_steps: int) -> Limits:
    """The only rule of 'The agent loop from scratch': max_steps, and nothing else.

    run_agent() uses it when it gets no limits, so that old calls behave exactly as before."""
    return Limits(
        max_steps=max_steps,
        max_same_call=None,
        ping_pong=False,
        max_idle_steps=None,
        clock=time.perf_counter,
    )


# ------------------------------------------------------------------ 4. tokens into dollars


def cost(usages: list[dict], price: dict | None = None) -> float:
    """The dollars of some requests: prompt tokens × prompt price + completion tokens ×
    completion price, with the prices per million tokens (ASSUMED_PRICE if none given)."""
    price = price or ASSUMED_PRICE
    prompt = sum(usage.get("prompt_tokens", 0) for usage in usages)
    completion = sum(usage.get("completion_tokens", 0) for usage in usages)
    return (prompt * price["prompt"] + completion * price["completion"]) / 1_000_000


# ------------------------------------------------------------------ 2. the checks


def call_key(name: str, arguments: str) -> str:
    """One call as a fixed text, so that two equal calls give the same text.

    {"b": 1, "a": 2} and {"a":2,"b":1} are the same arguments written differently: the JSON is
    read and written again with its keys sorted. Arguments that are not JSON stay as written.
    """
    try:
        arguments = json.dumps(json.loads(arguments), sort_keys=True, ensure_ascii=False)
    except json.JSONDecodeError:
        pass
    return f"{name}({arguments})"


def is_empty(result: str) -> bool:
    """Does a tool result carry no data? "", [], {}, null, or JSON whose lists are all empty
    (such as {"results": [], "page": 2}): a search that found nothing."""
    try:
        value = json.loads(result)
    except json.JSONDecodeError:
        return not result.strip()
    if value in (None, "", [], {}):
        return True
    if isinstance(value, dict):
        lists = [item for item in value.values() if isinstance(item, list)]
        return bool(lists) and all(not item for item in lists)
    return False


class Watch:
    """The checks of one run. Made fresh for every run, because it remembers what it saw."""

    def __init__(self, limits: Limits):
        self.limits = limits
        self.started = limits.clock()
        self.calls_seen: Counter[str] = Counter()  # how often each call (call_key) ran
        self.step_keys: list[tuple] = []  # the calls of each step, for the ping-pong check
        self.results_seen: set[str] = set()  # every tool result so far
        self.idle = 0  # steps in a row with nothing new

    def elapsed(self) -> float:
        """Seconds on the clock since the run started."""
        return self.limits.clock() - self.started

    def before_request(self, steps: list) -> tuple[str, str] | None:
        """Check the limits before the next request. Out: (reason, detail), or None to go on.

        The time and the budget are checked twice: is the limit already reached, and would
        the next step cross it? The next request re-reads the whole conversation, so it costs
        at least as many tokens as the last request read and wrote (prompt + completion), and
        it takes about as long. Stopping before a step we cannot afford beats stopping after.
        """
        limits = self.limits
        if len(steps) >= limits.max_steps:
            return "step_limit", f"{len(steps)} of {limits.max_steps} steps used"
        last = steps[-1] if steps else None
        if limits.max_seconds is not None:
            spent, next_step = self.elapsed(), last.seconds if last else 0.0
            if spent + next_step > limits.max_seconds:
                return "time_limit", (
                    f"{spent:.1f} s used, the next step needs about {next_step:.1f} s more, "
                    f"the limit is {limits.max_seconds:g} s"
                )
        if last is None:
            return None
        usages = [step.usage for step in steps]
        # The next request reads at least what the last one read and wrote.
        next_usage = {"prompt_tokens": last.usage.get("prompt_tokens", 0)
                      + last.usage.get("completion_tokens", 0)}  # fmt: skip
        if limits.token_budget is not None:
            spent = sum(usage.get("total_tokens", 0) for usage in usages)
            if spent + next_usage["prompt_tokens"] > limits.token_budget:
                return "budget", (
                    f"{spent:,} tokens used, the next step reads at least "
                    f"{next_usage['prompt_tokens']:,} more, the budget is {limits.token_budget:,}"
                )
        if limits.money_budget is not None:
            spent, next_cost = cost(usages, limits.price), cost([next_usage], limits.price)
            if spent + next_cost > limits.money_budget:
                return "budget", (
                    f"${spent:.6f} used, the next step costs at least ${next_cost:.6f} more, "
                    f"the budget is ${limits.money_budget:g} (at ASSUMED prices)"
                )
        return None

    def check_calls(self, calls: list[dict]) -> tuple[str, str] | None:
        """Check the calls the model asks for, BEFORE they run. Out: (reason, detail) or None.

        repeated_call  one of them already ran max_same_call times with these arguments
        ping_pong      the last four steps are A, B, A, B: two different steps in turn
        """
        keys = [call_key(call["function"]["name"], call["function"]["arguments"]) for call in calls]
        self.step_keys.append(tuple(sorted(keys)))
        limit = self.limits.max_same_call
        for key in keys:
            self.calls_seen[key] += 1
            if limit is not None and self.calls_seen[key] > limit:
                return "repeated_call", f"{key} asked for the {nth(self.calls_seen[key])} time"
        last4 = self.step_keys[-4:]
        if self.limits.ping_pong and len(last4) == 4:
            a, b, c, d = last4
            if a == c and b == d and a != b:
                return "ping_pong", f"{' + '.join(a)} and {' + '.join(b)} in turn, twice"
        return None

    def after_tools(self, uses: list) -> tuple[str, str] | None:
        """Check the results of one step (a list of ToolUse). Out: (reason, detail) or None.

        A step brings something new if at least one call worked, gave a result that is not
        empty, and gave a result never seen before in this run. After max_idle_steps steps in
        a row without anything new, the run stops: the agent is busy, but not getting closer.
        """
        new = [
            use
            for use in uses
            if use.ok and not is_empty(use.result) and use.result not in self.results_seen
        ]
        self.results_seen.update(use.result for use in uses)
        self.idle = 0 if new else self.idle + 1
        limit = self.limits.max_idle_steps
        if limit is not None and self.idle >= limit:
            return (
                "no_progress",
                f"{self.idle} steps in a row with only errors, empty or old results",
            )
        return None


def nth(number: int) -> str:
    """1 -> "1st", 2 -> "2nd", 3 -> "3rd", 4 -> "4th", ..."""
    suffix = {1: "st", 2: "nd", 3: "rd"}.get(number if number < 20 else number % 10, "th")
    return f"{number}{suffix}"


# ------------------------------------------------------------------ 3. what the user sees

# The last request when a run stops without an answer (Limits.wrap_up): no more tools, and
# an explicit request for an honest summary. Without this message, a request with
# tool_choice "none" can make Qwen3 write nonsense until max_tokens (see the page).
WRAP_UP = (
    "Stop calling tools now. Using only the tool results above, answer the question as far as "
    "you can, and say clearly what you could not find out."
)

# Text the loop sends back instead of a result, for a call it did not run because it stopped.
NOT_RUN = "Not run: the agent stopped here ({reason})."


def trim_repetition(text: str, min_repeats: int = 5, min_words: int = 12) -> tuple[str, bool]:
    """Cut a tail where the same few words repeat over and over (a degenerate answer).

    In:  the text; how many repeats, and how many repeated words in all, count as degenerate.
    Out: (the text without that tail, True if something was cut).

    For a group of n words (n from 1 to 6), it counts how many times the last n words repeat,
    one right after the other, going backwards from the end. " touchdowns" written 158 times
    is a group of one word repeated 158 times: everything from the first of them is cut.
    """
    words = list(re.finditer(r"\S+", text))  # each word, with where it starts in the text
    for size in range(1, 7):
        if len(words) < size * min_repeats:
            break
        tail = [w.group() for w in words[-size:]]
        repeats, start = 1, len(words) - size
        while start - size >= 0 and [w.group() for w in words[start - size : start]] == tail:
            repeats, start = repeats + 1, start - size
        if repeats >= min_repeats and repeats * size >= min_words:
            return text[: words[start].start()].rstrip(), True
    return text, False


def partial_answer(question: str, reason: str, detail: str, steps: list) -> str:
    """The honest partial answer, written by our code from the steps (no model, no cost).

    In:  the question, the stop reason and its detail, and the steps of the run.
    Out: a short text: that the agent stopped and why, what each lookup found (results cut to
         200 characters), and what is missing. It never invents: every fact in it is a tool
         result that came back.
    """
    found = [use for step in steps for use in step.calls if use.ok and not is_empty(use.result)]
    lines = [f"I could not finish this question: {STOP_REASONS[reason]} ({detail})."]
    if found:
        lines.append("What I found before stopping:")
        unique = {call_key(use.name, use.arguments): use for use in found}  # each call once
        for key, use in unique.items():
            result = use.result if len(use.result) <= 200 else use.result[:200] + " ..."
            lines.append(f"- {key}: {result}")
        lines.append("I did not get to a final answer from these results.")
    else:
        lines.append("None of my lookups found anything useful, so I have no answer.")
    lines.append(f'Question: "{question}". You can ask again with more detail, or ask a person.')
    return "\n".join(lines)
