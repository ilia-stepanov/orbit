"""The agent loop: ask the model, run the tools it asks for, show it the results, repeat.

Added in 'The agent loop from scratch'. Use it from Python, with the model server running
(src/orbit/serving/llm_server.py):

    from orbit.agent.loop import run_agent

    run = run_agent("How many days late was order 001c85b5f68d2be0cb0797afc9e8ce9a?",
                    [order_status, days_between], temperature=0)
    print(run.answer)              # the final answer, written after the last tool result
    for step in run.steps:         # what happened, one model request at a time
        print(step.calls, step.usage, step.seconds)

or from the terminal: `uv run python scripts/agent_loop_demo.py --ask "question"`.

What this file does:
    1. It sends the conversation and the tools to the model, with tool_choice "auto": the
       model decides whether to call tools or to answer.
    2. If the answer asks for tool calls, it keeps the model's message, runs every call with
       call_tool() from tools.py (which never crashes: a failure becomes an error message for
       the model), adds one tool message per call, and goes back to 1.
    3. If the answer is text without calls, that text is the final answer: the loop ends.
    4. A guard: after max_steps requests without a final answer, it stops anyway, with no
       answer.
    It returns the final answer and the list of steps: what the model asked, what each tool
    gave back, the tokens and the seconds of each step.

Added in 'Knowing when to stop' (all of it optional: without `limits`, run_agent() behaves
exactly as before):
    5. With limits=Limits(...) (src/orbit/agent/limits.py), more rules can end the run: a time
       limit, a budget of tokens or dollars, the same call asked again and again, two calls in
       turn (ping-pong), steps that bring nothing new, an answer cut off at max_tokens, and a
       model server that does not answer (a timeout). Calls the model asked for after a stop
       rule fired are not run.
    6. Every run records WHY it stopped (AgentRun.stop_reason, such as "answer" or
       "step_limit", and stop_detail with the numbers), and a run without a final answer gets
       an honest partial answer (AgentRun.partial): what was found and why it stopped, written
       by our code from the steps, or by one last request to the model (Limits.wrap_up).
       AgentRun.reply() gives the user the final answer, or else the partial answer.

Added in 'See what the agent did: tracing' (optional too: without `tracer`, nothing changes):
    7. With tracer=Tracer() (src/orbit/agent/tracing.py), the same run is recorded as a
       trace: one span per model request and per tool call, with times, tokens, inputs,
       outputs and the assumed cost, written to data/traces/. The loop below does not change:
       the tracer wraps the `post` function and the tools, and hands them back to this loop.

Words used below:
    agent          a program in which the model chooses the next step: which tool to call,
                   with what, and when to stop. Our code only carries out its choices.
    agent loop     the loop above: model, tools, results, model again, until a final answer
    step           one request to the model, plus the tool calls it asked for and their
                   results. A question answered at once takes one step.
    observation    what the model sees after acting: here, the tool results
    final answer   the first answer that asks for no tool: the text for the user
    stop reason    why a run ended: "answer" (the normal end) or a limit (see limits.py)
    tool, tool call, tool result: see tools.py ('Function calling')

The loop is the orchestrator: the code that sends the requests, runs the tools and keeps
the conversation. It decides nothing about the question itself. The model decides.
"""

from dataclasses import dataclass, field

from orbit.agent.limits import (
    NOT_RUN,
    WRAP_UP,
    Limits,
    Watch,
    cost,
    old_guard,
    partial_answer,
    trim_repetition,
)
from orbit.agent.tools import Post, Tool, ToolUse, call_tool


@dataclass
class Step:
    """One step of the loop: one request to the model, and the tools it asked for.

    text          what the model wrote besides its calls (often None), or the final answer
    calls         the tool calls it asked for, in order, each with its result (empty on the
                  last step: no call means a final answer)
    usage         the token counts of this request, from the server ("prompt_tokens",
                  "completion_tokens", "total_tokens")
    seconds       how long the model took to answer this request
    tool_seconds  how long our code took to run the tools of this step
    finish_reason why the model's answer ended, from the server: "stop", "tool_calls", or
                  "length" (cut off at max_tokens)
    """

    text: str | None
    calls: list[ToolUse] = field(default_factory=list)
    usage: dict = field(default_factory=dict)
    seconds: float = 0.0
    tool_seconds: float = 0.0
    finish_reason: str | None = None


@dataclass
class AgentRun:
    """Everything about one run of the loop.

    answer       the final answer, or None if the loop stopped without one
    steps        the steps, in order
    messages     the whole conversation, ready to look at or to continue
    stop_reason  why the run ended: "answer", or a limit such as "step_limit", "time_limit",
                 "budget", "repeated_call", "ping_pong", "no_progress", "cut_off",
                 "model_error" (the list, with words for the user: limits.STOP_REASONS)
    stop_detail  the numbers behind the stop reason, such as "8 of 8 steps used"
    partial      the honest partial answer when there is no final answer (else None)
    wrap_up      the extra request that wrote the partial answer, if Limits.wrap_up asked for
                 one (else None)
    """

    answer: str | None
    steps: list[Step] = field(default_factory=list)
    messages: list[dict] = field(default_factory=list)
    stop_reason: str = ""
    stop_detail: str = ""
    partial: str | None = None
    wrap_up: Step | None = None

    def tokens(self) -> int:
        """All tokens of the run: every request's prompt and answer, added up."""
        return sum(step.usage.get("total_tokens", 0) for step in self.all_steps())

    def seconds(self) -> float:
        """The time of the whole run: the model's requests plus running the tools."""
        return sum(step.seconds + step.tool_seconds for step in self.all_steps())

    def cost(self, price: dict | None = None) -> float:
        """The run in dollars, at the given prices per million tokens (by default the
        ASSUMED_PRICE of limits.py, which is made up: our model has no price)."""
        return cost([step.usage for step in self.all_steps()], price)

    def reply(self) -> str:
        """What the user sees: the final answer, or else the honest partial answer."""
        return self.answer if self.answer is not None else (self.partial or "")

    def all_steps(self) -> list[Step]:
        """The steps, plus the wrap-up request if there was one (it costs tokens too)."""
        return self.steps + ([self.wrap_up] if self.wrap_up else [])


def run_agent(
    question: str,
    tools: list[Tool],
    post: Post | None = None,
    system: str | None = None,
    max_steps: int = 8,
    limits: Limits | None = None,
    tracer=None,
    **settings,
) -> AgentRun:
    """Answer a question with tools, in as many steps as the model wants, within the limits.

    In:  the question; the tools the model may use; the function that sends one request (by
         default a ModelClient for our server on port 8000); an optional system prompt; the
         most requests to send (the guard, used when no limits are given); the limits of
         'Knowing when to stop' (None: only max_steps, exactly as before); a Tracer of
         'See what the agent did: tracing' (None: no trace); and any other settings of every
         request, such as temperature=0 or max_tokens=400.
    Out: an AgentRun with the final answer (or a partial one), the steps and the stop reason.

    The server keeps nothing between requests (it is stateless), so every request carries
    the whole conversation: the question, every call of the model and every result so far.
    """
    if tracer is not None:  # the same run, recorded: the tracer wraps post and the tools
        return tracer.run(question, tools, post=post, system=system, max_steps=max_steps,
                          limits=limits, **settings)  # fmt: skip
    if post is None:
        from orbit.llm.client import ModelClient  # here, so the tests need no HTTP library

        post = ModelClient().post
    strict = limits is not None  # the new rules of 'Knowing when to stop' are switched on
    watch = Watch(limits if strict else old_guard(max_steps))
    clock = watch.limits.clock
    by_name = {one.name: one for one in tools}
    extra = {"tools": [one.spec() for one in tools], "tool_choice": "auto"} if tools else {}
    messages = [{"role": "system", "content": system}] if system else []
    messages.append({"role": "user", "content": question})
    run = AgentRun(answer=None, messages=messages)

    def stop(reason: str, detail: str) -> AgentRun:
        """End the run without a final answer: record why, and write the partial answer."""
        finish(run, question, reason, detail, post, {**extra, **settings}, watch.limits)
        return run

    while True:
        # 0. The limits: steps, time, budget (only max_steps without `limits`).
        reason = watch.before_request(run.steps)
        if reason:
            return stop(*reason)

        # 1. Ask the model, with the conversation so far and the tools. "auto": it decides.
        started = clock()
        try:
            reply = post("/v1/chat/completions", {"messages": messages, **extra, **settings})
        except Exception as error:  # a timeout, a refused request, a broken connection, ...
            if not strict:
                raise  # as before 'Knowing when to stop': the caller sees the error
            return stop("model_error", f"{type(error).__name__}: {error}"[:300])
        choice = reply["choices"][0]
        message = choice["message"]
        step = Step(message.get("content"), usage=reply.get("usage", {}))
        step.finish_reason = choice.get("finish_reason")
        step.seconds = clock() - started
        run.steps.append(step)
        calls = message.get("tool_calls") or []

        # 3. No call: the model has answered. This is the final answer, unless it was cut
        #    off at max_tokens (with limits, a cut answer is not a final answer).
        if not calls:
            messages.append({"role": "assistant", "content": message.get("content") or ""})
            if step.finish_reason == "length" and strict:
                return stop("cut_off", f"{step.usage.get('completion_tokens')} tokens written")
            run.answer = message.get("content")
            run.stop_reason = "cut_off" if step.finish_reason == "length" else "answer"
            return run

        # 2. Calls: keep the model's message exactly as it came; check them for loops BEFORE
        #    running them; then run each call in order (Qwen's template pairs results with
        #    calls by their order) and add its result. After a stop, a call is not run, but
        #    it still gets a tool message, so the conversation stays valid.
        messages.append({"role": "assistant", "content": step.text, "tool_calls": calls})
        reason = watch.check_calls(calls)
        started = clock()
        for call in calls:
            name, arguments = call["function"]["name"], call["function"]["arguments"]
            if reason:
                ok, content = False, NOT_RUN.format(reason=reason[0])
            else:
                ok, content = call_tool(name, arguments, by_name)
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": content})
            step.calls.append(ToolUse(name, arguments, ok, content))
        step.tool_seconds = clock() - started
        reason = reason or watch.after_tools(step.calls)
        if reason:
            return stop(*reason)
        # ...and back to the top: the model reads the results (its observations) and decides.


def finish(
    run: AgentRun,
    question: str,
    reason: str,
    detail: str,
    post: Post,
    body: dict,
    limits: Limits,
) -> None:
    """Record why the run stopped and write the partial answer that the user will see.

    In:  the run, the question, the stop reason and its detail, and, for the wrap-up, the
         function that sends a request, the tools and settings of the requests, and the limits.
    Out: nothing; fills run.stop_reason, run.stop_detail, run.partial (and run.wrap_up).

    Three cases:
      - cut_off: the model's answer ran into max_tokens. The partial answer is what it wrote,
        without a broken tool call and without a tail of the same words repeated over and
        over, marked as cut off (or, if nothing is left, what the tools found).
      - Limits.wrap_up: one more request, with tool_choice "none" (no tools) and the WRAP_UP
        message. If that answer is cut off or repeats itself, it is thrown away.
      - otherwise (or if the wrap-up failed): partial_answer() writes it from the tool results.
    """
    run.stop_reason, run.stop_detail = reason, detail
    if reason == "cut_off":
        # A broken call (a "<tool_call>" block cut in the middle) is not text for the user.
        text = (run.steps[-1].text or "").split("<tool_call>")[0]
        text, _ = trim_repetition(text)
        if text.strip():
            note = "(My answer ran into the length limit and was cut off here.)"
            run.partial = f"{text}\n\n{note}"
        else:
            run.partial = partial_answer(question, reason, detail, run.steps)
        return
    if limits.wrap_up and reason != "model_error" and body.get("tools"):
        messages = [*run.messages, {"role": "user", "content": WRAP_UP}]
        request = {**body, "messages": messages, "tool_choice": "none"}
        request["max_tokens"] = limits.wrap_up_tokens
        started = limits.clock()
        try:
            reply = post("/v1/chat/completions", request)
        except Exception:  # noqa: BLE001  (the server failed: fall back to our own summary)
            reply = None
        if reply is not None:
            choice = reply["choices"][0]
            text = choice["message"].get("content") or ""
            run.wrap_up = Step(text, usage=reply.get("usage", {}),
                               seconds=limits.clock() - started,
                               finish_reason=choice.get("finish_reason"))  # fmt: skip
            _, repeats = trim_repetition(text)
            if text.strip() and choice.get("finish_reason") != "length" and not repeats:
                run.partial = f"{text}\n\n(I stopped early: {detail}. This may be incomplete.)"
                return
    run.partial = partial_answer(question, reason, detail, run.steps)
