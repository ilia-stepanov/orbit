"""Tracing the data agent: what a trace costs, how big it is, and where the time of a run goes.

Run it from the project folder, with the model server, the prediction service and the database
running, and a free graphics card for the embedding model of the handbook search:

    CUDA_VISIBLE_DEVICES=0 uv run python scripts/agent_tracing_demo.py       # 6 questions x 3 runs
    CUDA_VISIBLE_DEVICES=0 uv run python scripts/agent_tracing_demo.py --runs 1 --redact
    CUDA_VISIBLE_DEVICES=0 uv run python scripts/agent_tracing_demo.py --runs 1 --no-content
    uv run python scripts/agent_tracing_demo.py --micro                           # no model needed
    ... --server http://127.0.0.1:8164 --service http://127.0.0.1:8264            # other ports

What the script does:
    1. It builds the data agent of 'The data agent, version one' with the prediction tool of
       'The agent asks a model' (make_agent), and a second agent with the SAME parts plus a
       Tracer (src/orbit/agent/tracing.py) that writes one trace per question to data/traces/.
    2. It warms up first: one handbook search, so that loading the embedding model (several
       seconds, once per program) is not counted in the first question.
    3. It asks 6 questions, taken from the question sets of 'The data agent, version one'
       (labs/162-...) and 'The agent asks a model' (labs/163-...), to both agents, --runs
       times. The order alternates (without tracer first in odd runs, with tracer first in
       even runs), so that neither always gets the warmer server.
    4. For every question it prints the seconds without and with the tracer, the tokens of
       both (they must be equal: the tracer must not change what the model sees), whether the
       replies are the same, the size of the trace file, and the trace's own figures: the
       share of the time spent in model requests and in tools, and the cost of the run at
       the ASSUMED price of limits.py.
    5. At the end: the medians over all questions and runs, and stats() of tracing.py over
       the traces written in this run.
    6. --micro: the cost of the tracer alone, without a model: a scripted fake model answers
       a run of 3 requests and 2 tool calls instantly, 2,000 times without and 2,000 times
       with the tracer (writing its files), and the difference per run is printed in
       milliseconds.

Words used below:
    trace       the record of one run of the agent: every model request and tool call, with
                its times, inputs, outputs, tokens and cost
    span        one timed piece of a trace (one request, one tool call, or the whole run)
    overhead    the extra time the tracer adds to a run
    median      the middle value when the values are sorted: half are smaller, half larger.
                One slow run does not move it much, unlike the average
    warm-up     doing something once before measuring, so that one-time costs (loading a
                model) do not land in the first measurement
"""

import argparse
import json
import statistics
import tempfile
import time
from pathlib import Path

from orbit.agent.data_agent import DataAgent, make_agent
from orbit.agent.loop import run_agent
from orbit.agent.tools import tool
from orbit.agent.tracing import TRACE_DIR, Tracer, load, mask_ids, stats

# ------------------------------------------------------------------ the questions

# (where it comes from, the question). The ids are those of the two labs' question files.
QUESTIONS = [
    ("162 both-1", "Did we keep our delivery promise last month?"),
    ("162 both-4", ("What was our late delivery rate in July 2018, counted the way our reports "
                    "define it?")),
    ("162 hb-1", "What does Orbit give a customer whose order arrives 4 to 10 days late?"),
    ("162 db-1", "How many orders were placed in August 2018?"),
    ("163 predict-1", "Which of today's orders will probably arrive late?"),
    ("163 both-h-2", ("What is the chance that order 3e734ad65fdbca928a1a4de48d096ce4 arrives "
                      "late, and what does Orbit give the customer if it arrives 5 days late?")),
]  # fmt: skip


def shares(path: Path) -> tuple[float, float, float]:
    """From one trace file: the share of the run's time in model requests and in tools (the
    spans right under the root), and the run's cost at the assumed price."""
    spans = load(path)
    root = next(s for s in spans if s["parent_id"] is None)
    top = [s for s in spans if s["parent_id"] == root["span_id"]]
    model = sum(
        s["duration_ms"] for s in top if s["attributes"].get("gen_ai.operation.name") == "chat"
    )
    tools = sum(
        s["duration_ms"]
        for s in top
        if s["attributes"].get("gen_ai.operation.name") == "execute_tool"
    )
    whole = root["duration_ms"]
    return model / whole, tools / whole, root["attributes"]["orbit.cost.usd_assumed"]


def measure(args: argparse.Namespace) -> None:
    """Steps 1 to 5: both agents, every question, --runs times; then the medians."""
    started = time.perf_counter()
    # Step 1: the agent of the product, and the same parts again with a tracer.
    plain = make_agent(args.server, service=args.service)
    tracer = Tracer(
        folder=Path(args.folder),
        content=not args.no_content,  # --no-content: names, times, sizes and tokens only
        redact=mask_ids if args.redact else None,  # --redact: order ids masked
        agent="orbit-data-agent",
    )
    traced = DataAgent(plain.post, plain.search, plain.db_tool, plain.schema_context,
                       runner=plain.runner, hints=plain.hints, predictor=plain.predictor,
                       tracer=tracer, **plain.settings)  # fmt: skip
    # Step 2: the warm-up: the first search loads the embedding model.
    plain.search("warm up")
    print(f"(start-up and warm-up: {time.perf_counter() - started:.1f} s)\n")
    rows, written = [], []
    for run in range(1, args.runs + 1):
        for source, question in QUESTIONS:
            # Step 3: both agents, in turns.
            order = [("plain", plain), ("traced", traced)]
            if run % 2 == 0:
                order.reverse()
            done, seconds = {}, {}
            for name, agent in order:
                begun = time.perf_counter()
                done[name] = agent.ask(question)
                seconds[name] = time.perf_counter() - begun
            path = tracer.last_path
            written.append(path)
            model, tools, price = shares(path)
            row = {
                "run": run,
                "source": source,
                "plain_s": seconds["plain"],
                "traced_s": seconds["traced"],
                "plain_tokens": done["plain"].tokens(),
                "traced_tokens": done["traced"].tokens(),
                "same_reply": done["plain"].reply() == done["traced"].reply(),
                "bytes": path.stat().st_size,
                "spans": len(path.read_text().splitlines()),
                "model_share": model,
                "tool_share": tools,
                "cost": price,
                "trace": path.name,
            }
            rows.append(row)
            # Step 4: one line per question.
            print(f"run {run} {source:<14} plain {row['plain_s']:5.1f} s, "
                  f"traced {row['traced_s']:5.1f} s; "
                  f"tokens {row['plain_tokens']:,} / {row['traced_tokens']:,}; "
                  f"same reply: {row['same_reply']}; "
                  f"trace {row['bytes']:,} bytes, {row['spans']} spans; "
                  f"model {model:.0%}, tools {tools:.0%}; ${price:.4f}; {path.name}")  # fmt: skip
    # Step 5: the medians, and the summary of the traces of this run.
    differences = [r["traced_s"] - r["plain_s"] for r in rows]

    def median(key: str) -> float:
        """The median of one column of the rows, such as "plain_s"."""
        return statistics.median(r[key] for r in rows)

    print(f"\n{len(rows)} pairs of runs ({len(QUESTIONS)} questions x {args.runs} runs)")
    print(f"  seconds per question: plain median {median('plain_s'):.2f}, "
          f"traced median {median('traced_s'):.2f}; "
          f"difference traced - plain: median {statistics.median(differences):+.3f} s, "
          f"from {min(differences):+.2f} to {max(differences):+.2f}")  # fmt: skip
    same_tokens = sum(r["plain_tokens"] == r["traced_tokens"] for r in rows)
    same_reply = sum(r["same_reply"] for r in rows)
    print(f"  equal tokens in {same_tokens} of {len(rows)} pairs, equal replies in {same_reply}")
    print(f"  trace size: median {median('bytes'):,.0f} bytes, "
          f"from {min(r['bytes'] for r in rows):,} to {max(r['bytes'] for r in rows):,}; "
          f"spans per trace: median {median('spans'):.0f}")  # fmt: skip
    print(f"  share of a run in model requests: median {median('model_share'):.1%}; "
          f"in tools: median {median('tool_share'):.1%}")  # fmt: skip
    print(f"  cost per run at the ASSUMED price: median ${median('cost'):.4f}")
    print()
    with tempfile.TemporaryDirectory() as folder:  # stats() over the traces of this run only
        for path in written:
            (Path(folder) / path.name).write_text(path.read_text())
        stats(folder)
    out = Path(args.folder) / f"demo-{time.strftime('%Y%m%d-%H%M%S')}.json"
    out.write_text(json.dumps(rows, indent=1))
    print(f"\nthe numbers of every pair: {out}")


# ------------------------------------------------------------------ step 6: the tracer alone


@tool
def lookup(order_id: str) -> dict:
    """Look up one order (a fake: the same answer for any id).

    Args:
        order_id: the order's id
    """
    return {"status": "delivered", "promised": "2017-12-14", "delivered": "2017-12-22"}


def fake_model():
    """A post function that answers instantly: two calls of lookup, then a final answer."""
    replies = [
        {"role": "assistant", "content": None, "tool_calls": [
            {"id": f"call_{n}", "type": "function",
             "function": {"name": "lookup", "arguments": json.dumps({"order_id": "o1"})}}]}
        for n in range(2)
    ] + [{"role": "assistant", "content": "It was 8 days late."}]  # fmt: skip
    state = {"n": 0}

    def post(path, body):
        message = replies[state["n"] % 3]
        state["n"] += 1
        usage = {"prompt_tokens": 1000, "completion_tokens": 20, "total_tokens": 1020}
        return {"id": "chatcmpl-x", "model": "qwen3-8b", "usage": usage,
                "choices": [{"message": message, "finish_reason": "stop"}]}  # fmt: skip

    return post


def micro(times: int = 2000) -> None:
    """The cost of the tracer alone: `times` runs without, `times` with, on a fake model."""
    with tempfile.TemporaryDirectory() as folder:
        tracer = Tracer(folder=folder)
        results = {}
        for name, extra in [("plain", {}), ("traced", {"tracer": tracer})] * 2:  # twice each
            post = fake_model()
            begun = time.perf_counter()
            for _ in range(times):
                run_agent("How late was o1?", [lookup], post=post, **extra)
            results.setdefault(name, []).append((time.perf_counter() - begun) / times * 1000)
        size = statistics.median(p.stat().st_size for p in Path(folder).glob("*.jsonl"))
    plain, traced = min(results["plain"]), min(results["traced"])  # the faster of two rounds
    print(f"{times} runs of 3 requests and 2 tool calls on an instant fake model:")
    print(f"  without tracer {plain:.3f} ms per run, with tracer {traced:.3f} ms per run "
          f"(a file of {size:,.0f} bytes each)")  # fmt: skip
    per_span = (traced - plain) / 6 * 1000  # 6 spans: the run, 3 requests, 2 tool calls
    print(f"  the tracer adds {traced - plain:.3f} ms per run, {per_span:.0f} µs per span")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--server", default=None, help="the model server (default: port 8000)")
    parser.add_argument("--service", default="http://127.0.0.1:8120", help="the prediction service")
    parser.add_argument("--runs", type=int, default=3, help="how many times each question")
    parser.add_argument("--folder", default=str(TRACE_DIR), help="where the traces go")
    parser.add_argument("--redact", action="store_true", help="mask order ids in the traces")
    parser.add_argument("--no-content", action="store_true", help="keep no texts in the traces")
    parser.add_argument("--micro", action="store_true", help="the tracer alone, on a fake model")
    args = parser.parse_args()
    if args.micro:
        micro()
    else:
        measure(args)


if __name__ == "__main__":
    main()
