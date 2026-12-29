"""Tools the model uses correctly: measure descriptions, the number of tools, and parallel calls.

Run it from the project folder, with the model server running (src/orbit/serving/llm_server.py)
and the database up (the tools read it, read only, as orbit_reader):

    uv run python labs/160-tools-the-model-uses-correctly/measure.py --prompt            # tokens
    uv run python labs/160-tools-the-model-uses-correctly/measure.py --descriptions --save desc
    uv run python labs/160-tools-the-model-uses-correctly/measure.py --many --save many
    CUDA_VISIBLE_DEVICES=0 uv run python labs/160-tools-the-model-uses-correctly/measure.py --retrieval --save retr
    uv run python labs/160-tools-the-model-uses-correctly/measure.py --parallel --runs 3 --save par
    uv run python labs/160-tools-the-model-uses-correctly/measure.py --report desc many retr par
    ... --server http://127.0.0.1:8160      (another address of the model server)

(--retrieval loads the embedding model Qwen3-Embedding-0.6B on a graphics card: choose it with
CUDA_VISIBLE_DEVICES, as for the model server.)

What the script does:
    1. --prompt: asks the server's /tokenize address how many tokens the seven tool
       descriptions take, poor and good, each factor alone, and with 15, 30 and 50 tools.
    2. --descriptions: the ablation. It asks the 36 questions of questions.py with the agent
       loop (src/orbit/agent/loop.py, with the limits of 'Knowing when to stop') and the
       seven tools of orbit_tools.py, in several versions (VARIANTS): all poor, all good,
       good with one factor made poor ("good-enums": everything good except the enums), and
       poor with one factor made good ("poor+enums"). For each answer it keeps:
         right tool   the FIRST answer called exactly the expected tool(s) (no call for the 4
                      questions that need none)
         right args   ... and with exactly the expected arguments ("2018-03", "SP",
                      "canceled", the order id), valid for the tool's schema
         right answer the final answer contains the expected fact ("13.1", "34", ...)
       plus the steps, tokens, seconds and failed calls of the run.
    3. --many: the 36 questions, FIRST request only, with 7, 15, 30 and 50 tools (the seven
       good tools plus distractors.py), and the time to read each prompt (a request that
       writes one token): right tool, right args, prompt tokens, seconds.
    4. --retrieval: from the 50 tools, choose the top k for each question (k = 3 and 5) by
       embeddings (Qwen3-Embedding-0.6B: the question's vector against each tool's
       description) or by keywords (the shared words, keyword_search() of the RAG phases),
       offer only those, and measure as in 3, plus the recall: was the right tool among the k?
    5. --parallel: 8 questions with independent parts and 4 with dependent parts, with the
       seven good tools and three system prompts (none, ONE_AT_A_TIME, PARALLEL): how many
       calls the first answer had, steps, seconds, tokens, right answers.
    6. --save NAME writes every answer to runs/NAME.json; --report NAME ... prints the tables
       from saved runs, without the model.

Words used below:
    variant      one version of the seven tool descriptions (which factors are good)
    first answer the model's answer to the first request of a run: the one that picks the tool
    recall@k     of the questions that need a tool, the share whose right tool is among the k
                 tools retrieval chose ("recall at k")
    median       the middle value when the values are sorted. Unlike the average, one slow
                 request does not move it much.
    temperature  how much randomness the model uses when it picks each next token: 0 means
                 always the most likely token, so a run can be repeated exactly
"""

import argparse
import json
import random
import re
import statistics
import sys
import time
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))  # orbit_tools.py, questions.py and distractors.py sit here

from distractors import many_tools
from orbit_tools import FACTORS, build_tools, param_names, real_arguments, real_name

from orbit.agent.limits import Limits
from orbit.agent.loop import run_agent
from orbit.agent.tools import check_arguments
from orbit.llm.chat import http_post
from orbit.retrieval.handbook import Page
from orbit.retrieval.keyword_search import keyword_search
from questions import PARALLEL, QUESTIONS

RUNS = LAB / "runs"

# A final answer that only announces a next step ("Let me try a different approach ...") is
# a promise, not an answer: the loop takes any text without a call as the final answer
# ('Knowing when to stop' found this open problem).
PROMISE = re.compile(
    r"\b(let me|i'll|i will) (try|check|use|look|search|correct|adjust)", re.IGNORECASE
)

# The versions of the tools: all poor, all good, good minus one factor, poor plus one factor.
VARIANTS = {"poor": set(), "good": set(FACTORS)}
VARIANTS |= {f"good-{factor}": set(FACTORS) - {factor} for factor in FACTORS}
VARIANTS |= {f"poor+{factor}": {factor} for factor in FACTORS}

# The system prompt of 'Knowing when to stop' against guessed dependent calls (copied from
# scripts/agent_limits_demo.py), and its opposite, which asks for parallel calls.
ONE_AT_A_TIME = (
    "Make one tool call at a time, and wait for its result before you choose the next call. "
    "Never guess a number or a date that a tool can give you."
)
PARALLEL_PROMPT = (
    "When a question needs several lookups that do not depend on each other, ask for all of "
    "them in one answer. When a lookup needs the result of another one, wait for that result "
    "first. Never guess a number or a date that a tool can give you."
)
SYSTEMS = {"none": None, "one_at_a_time": ONE_AT_A_TIME, "parallel": PARALLEL_PROMPT}

# ------------------------------------------------------------------ scoring


def call_ok(name: str, arguments_text: str, wanted: tuple[str, dict], tools: dict) -> bool:
    """Does one call match one expected call: the right tool, arguments that are valid JSON
    and fit the tool's schema, and every expected argument with exactly that value?"""
    tool_name, exact = wanted
    if real_name(name) != tool_name:
        return False
    try:
        arguments = json.loads(arguments_text)
    except json.JSONDecodeError:
        return False
    if not isinstance(arguments, dict) or name not in tools:
        return False
    if check_arguments(arguments, tools[name].parameters):
        return False  # missing, unknown, or of the wrong type
    real = {
        key: value for key, value in real_arguments(name, arguments).items() if value is not None
    }
    if tool_name == "search_handbook":
        return bool(str(real.get("query", "")).strip())  # any non-empty search
    # Exactly the expected arguments: none missing, none extra (the extra knobs of the poor
    # version may be given, so only the tool's real arguments are compared).
    real_keys = {key for key in real if key in param_names(tool_name)}
    return real_keys == set(exact) and all(real[key] == value for key, value in exact.items())


def score(calls: list[tuple[str, str]], wanted: list[tuple[str, dict]], tools: dict) -> tuple:
    """Score the calls of a first answer against the expected calls.

    In:  the calls as (name, arguments text), the expected (tool, arguments), the tools.
    Out: (right tool, right args): the same tools as expected (as many calls, any order), and
         also each call matched to one expected call with exact arguments.
    """
    names = sorted(real_name(name) for name, _ in calls)
    right_tool = names == sorted(tool for tool, _ in wanted)
    left = list(wanted)
    for name, arguments in calls:
        match = next((one for one in left if call_ok(name, arguments, one, tools)), None)
        if match is None:
            return right_tool, False
        left.remove(match)
    return right_tool, right_tool and not left


def has_facts(answer: str | None, facts: list[list[str]]) -> bool:
    """Does the answer contain one spelling of every expected fact (ignoring case)?"""
    text = (answer or "").lower()
    return all(any(spelling.lower() in text for spelling in group) for group in facts)


# ------------------------------------------------------------------ one question


def ask_first(post, question, tools, settings, system=None) -> dict:
    """Send only the FIRST request of a run and score its calls.

    In:  the function that posts, a Question, the tools to offer, the request settings, and
         an optional system prompt.
    Out: a row: the calls, right tool, right args, prompt tokens and seconds.
    """
    messages = [{"role": "system", "content": system}] if system else []
    messages.append({"role": "user", "content": question.text})
    body = {"messages": messages, **settings}
    if tools:
        body |= {"tools": [one.spec() for one in tools], "tool_choice": "auto"}
    started = time.perf_counter()
    reply = post("/v1/chat/completions", body)
    seconds = time.perf_counter() - started
    message = reply["choices"][0]["message"]
    calls = [
        (c["function"]["name"], c["function"]["arguments"]) for c in message.get("tool_calls") or []
    ]
    right_tool, right_args = score(calls, question.calls, {one.name: one for one in tools})
    return {
        "key": question.key, "kind": question.kind, "calls": calls,
        "text": (message.get("content") or "")[:300],
        "right_tool": right_tool, "right_args": right_args,
        "prompt_tokens": reply["usage"]["prompt_tokens"],
        "completion_tokens": reply["usage"]["completion_tokens"], "seconds": seconds,
        "offered": [one.name for one in tools],
    }  # fmt: skip


def step_numbers(step) -> tuple:
    """One step as (tokens read, tokens written, model seconds, tool seconds, calls)."""
    usage = step.usage
    return (usage.get("prompt_tokens"), usage.get("completion_tokens"), step.seconds,
            step.tool_seconds, len(step.calls))  # fmt: skip


def ask_loop(post, question, tools, settings, system=None) -> dict:
    """Run the whole agent loop on one question and score its first answer and final answer.

    The loop gets the limits of 'Knowing when to stop' (Limits(): 8 steps, loop detection),
    so that a confused run stops and says why instead of running on.
    """
    started = time.perf_counter()
    run = run_agent(question.text, tools, post=post, system=system, limits=Limits(), **settings)
    seconds = time.perf_counter() - started
    first = run.steps[0].calls if run.steps else []
    calls = [(use.name, use.arguments) for use in first]
    right_tool, right_args = score(calls, question.calls, {one.name: one for one in tools})
    # Every call of the run: name, arguments, did call_tool() run it, and the start of the
    # result. A tool can run and still answer with an error ("Unknown month 'March 2018'.").
    every = [
        (use.name, use.arguments, use.ok, use.result[:200])
        for step in run.steps
        for use in step.calls
    ]
    return {
        "key": question.key, "kind": question.kind, "calls": calls, "every_call": every,
        "right_tool": right_tool, "right_args": right_args,
        "answer": run.answer, "right_answer": has_facts(run.answer, question.facts)
        if question.facts else None,
        "stop_reason": run.stop_reason, "steps": len(run.steps),
        "first_calls": len(first), "failed": sum(not use[2] or '"error"' in use[3] for use in every),
        "promise": bool(PROMISE.search(run.answer or "")),
        "tokens": run.tokens(), "seconds": seconds,
        "prompt_tokens": run.steps[0].usage.get("prompt_tokens") if run.steps else None,
        # Each step: tokens read, tokens written, the model's seconds, the tools' seconds,
        # and how many calls it asked for.
        "step_usage": [step_numbers(st) for st in run.steps],
    }  # fmt: skip


# ------------------------------------------------------------------ the experiments


def tokens_report(post) -> None:
    """--prompt: the tokens of the tool descriptions, poor and good, and per factor."""
    messages = [{"role": "user", "content": QUESTIONS[0].text}]
    bare = post("/tokenize", {"messages": messages})["count"]

    def count(tools) -> int:
        return post("/tokenize", {"messages": messages, "tools": [t.spec() for t in tools]})[
            "count"
        ]

    print(f"prompt without tools: {bare} tokens")
    for name in ["poor", "good"] + [f"poor+{f}" for f in FACTORS]:
        print(f"  {name:16} seven tools add {count(build_tools(VARIANTS[name])) - bare} tokens")
    good = build_tools(VARIANTS["good"])
    for tool in good:
        print(f"  good {tool.name:20} alone adds {count([tool]) - bare} tokens")
    for total in (7, 15, 30, 50):
        print(
            f"  {total:2} tools (seven good + distractors) add {count(many_tools(good, total)) - bare}"
        )


def descriptions(post, settings, names, runs, shuffle=False) -> list[dict]:
    """--descriptions: every question with the loop, for each variant, `runs` times.
    shuffle=True offers the seven tools in another fixed order (the order of --many with 7
    tools), to see whether the ORDER of the tools changes the choices."""
    rows = []
    for run in range(1, runs + 1):
        for name in names:
            tools = build_tools(VARIANTS[name])
            label = f"{name} (shuffled)" if shuffle else name  # the label of the saved rows
            if shuffle:
                random.Random(160).shuffle(tools)  # the same order as many_tools(tools, 7)
            for question in QUESTIONS:
                row = ask_loop(post, question, tools, settings)
                rows.append(row | {"variant": label, "run": run})
            print_descriptions([r for r in rows if r["variant"] == label and r["run"] == run])
    return rows


def many(post, settings, sizes, runs, variant="good") -> list[dict]:
    """--many: the first request of every question with 7 to 50 tools; then the reading time."""
    good = build_tools(VARIANTS[variant])  # the seven real tools, good (or poor) version
    rows = []
    for total in sizes:
        tools = many_tools(good, total)
        for run in range(1, runs + 1):
            for question in QUESTIONS:
                rows.append(
                    ask_first(post, question, tools, settings) | {"size": total, "run": run}
                )
        # The time to READ the prompt: write one token, 5 times for each no-tool question.
        for _ in range(5):
            for question in [q for q in QUESTIONS if q.kind == "none"]:
                body = {"messages": [{"role": "user", "content": question.text}],
                        "tools": [one.spec() for one in tools], "tool_choice": "none",
                        "temperature": 0, "max_tokens": 1}  # fmt: skip
                started = time.perf_counter()
                post("/v1/chat/completions", body)
                rows.append({"size": total, "prefill": time.perf_counter() - started})
        print_many([r for r in rows if r.get("size") == total])
    return rows


def tool_text(tool) -> str:
    """The text that stands for a tool in retrieval: its name in words, its description,
    and the descriptions of its arguments."""
    params = tool.parameters.get("properties", {})
    args = "; ".join(f"{k}: {v.get('description', '')}" for k, v in params.items())
    return f"{tool.name.replace('_', ' ')}. {tool.description} Arguments: {args}"


# The instruction in front of a question for the embedding model. Qwen3-Embedding expects
# "Instruct: <task>\nQuery: <question>"; the default task in embeddings.py is web search, so
# we name ours.
TOOL_QUERY = "Instruct: Given a user's question, retrieve the tool that can answer it\nQuery: "


def retrieval(post, settings, ks, methods) -> list[dict]:
    """--retrieval: top-k tools of 50 per question, then measure the first request.

    The methods: "emb" (embeddings), "kw" (keywords), "hybrid" (both rankings merged by
    reciprocal rank fusion) and "pin" (the embedding top k, plus search_handbook always: a
    general tool that is offered on every request, whatever the ranking says).
    """
    pool = many_tools(build_tools(VARIANTS["good"]), 50)
    texts = [tool_text(tool) for tool in pool]
    rankings = {}
    need_emb = bool({"emb", "hybrid", "pin"} & set(methods))
    need_kw = bool({"kw", "hybrid"} & set(methods))
    if need_emb:
        from orbit.retrieval.embeddings import Embedder

        embedder = Embedder(query_prompt=TOOL_QUERY, cache_file=None)  # no shared cache file
        started = time.perf_counter()
        _ = embedder.model  # load the model first, so that the next timing is the embedding alone
        print(f"loaded the embedding model in {time.perf_counter() - started:.2f} s")
        started = time.perf_counter()
        documents = embedder.embed_documents(texts)
        print(f"embedded {len(texts)} tool descriptions in {time.perf_counter() - started:.2f} s")
        queries = embedder.embed_queries([q.text for q in QUESTIONS])
        scores = queries @ documents.T  # cosine similarity of every question with every tool
        rankings["emb"] = {
            q.key: [pool[j] for j in (-scores[n]).argsort()] for n, q in enumerate(QUESTIONS)
        }
        seconds = []
        for question in QUESTIONS:  # the time to embed one question, alone
            started = time.perf_counter()
            embedder.embed_queries([question.text])
            seconds.append(time.perf_counter() - started)
        print(f"embedding one question: median {statistics.median(seconds) * 1000:.0f} ms")
    if need_kw:
        pages = [Page(name=str(n), title=tool.name.replace("_", " "), text=text)
                 for n, (tool, text) in enumerate(zip(pool, texts, strict=True))]  # fmt: skip
        rankings["kw"] = {}
        for question in QUESTIONS:
            hits = keyword_search(question.text, pages, k=len(pages))
            ranked = [pool[int(hit.page.name)] for hit in hits]
            ranked += [tool for tool in pool if tool not in ranked]  # score 0: in list order
            rankings["kw"][question.key] = ranked
    if "hybrid" in methods:
        # Reciprocal rank fusion: each ranking gives a tool 1 / (60 + its rank), and the sums
        # are sorted. A tool near the top of either list rises; 60 is the usual constant.
        rankings["hybrid"] = {}
        for question in QUESTIONS:
            fused = {id(tool): 0.0 for tool in pool}
            for name in ("emb", "kw"):
                for rank, tool in enumerate(rankings[name][question.key], start=1):
                    fused[id(tool)] += 1 / (60 + rank)
            rankings["hybrid"][question.key] = sorted(pool, key=lambda t: -fused[id(t)])
    if "pin" in methods:
        handbook = next(tool for tool in pool if tool.name == "search_handbook")
        rankings["pin"] = {
            key: [handbook] + [tool for tool in ranked if tool is not handbook]
            for key, ranked in rankings["emb"].items()
        }
    rankings = {name: ranking for name, ranking in rankings.items() if name in methods}
    rows = []
    for method, ranking in rankings.items():
        for k in ks:
            for question in QUESTIONS:
                # "pin": the handbook tool plus the embedding top k (k + 1 tools in all)
                tools = ranking[question.key][: k + 1 if method == "pin" else k]
                needed = {tool for tool, _ in question.calls}
                found = needed <= {real_name(tool.name) for tool in tools}
                row = ask_first(post, question, tools, settings)
                rows.append(row | {"method": method, "k": k, "recall": found if needed else None})
            print_retrieval([r for r in rows if r["method"] == method and r["k"] == k])
    return rows


def parallel(post, settings, runs, systems) -> list[dict]:
    """--parallel: the 12 parallel and dependent questions with three system prompts."""
    tools = build_tools(VARIANTS["good"])
    rows = []
    for run in range(1, runs + 1):
        for system in systems:
            for question in PARALLEL:
                row = ask_loop(post, question, tools, settings, SYSTEMS[system])
                rows.append(row | {"system": system, "run": run})
        print_parallel([r for r in rows if r["run"] == run])
    return rows


# ------------------------------------------------------------------ the tables


def share(rows, key) -> str:
    """'a/b' for the rows whose `key` is True, of the rows where it is not None."""
    values = [row[key] for row in rows if row.get(key) is not None]
    return f"{sum(values)}/{len(values)}"


def med(values) -> float:
    values = [v for v in values if v is not None]
    return statistics.median(values) if values else float("nan")


def print_descriptions(rows) -> None:
    """One table row per variant (and run)."""
    print(
        "| variant | run | right tool | right args | right answer | calls without need | "
        "failed or error calls | ended on a promise | steps (median) | tokens (median) "
        "| s (median) | prompt tokens |"
    )
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    groups: dict[tuple, list] = {}
    for row in rows:
        groups.setdefault((row["variant"], row["run"]), []).append(row)
    for (variant, run), group in groups.items():
        need = [r for r in group if r["kind"] != "none"]
        none = [r for r in group if r["kind"] == "none"]
        print(f"| {variant} | {run} | {share(need, 'right_tool')} | {share(need, 'right_args')} "
              f"| {share(group, 'right_answer')} | {sum(bool(r['calls']) for r in none)}/{len(none)} "
              f"| {sum(r['failed'] for r in group)} | {sum(r.get('promise', False) for r in group)} "
              f"| {med(r['steps'] for r in group):.0f} "
              f"| {med(r['tokens'] for r in group):.0f} | {med(r['seconds'] for r in group):.2f} "
              f"| {med(r['prompt_tokens'] for r in group):.0f} |")  # fmt: skip


def print_kinds(rows, key: str = "right_args") -> None:
    """Right args (or right answers) by kind of question, per variant."""
    kinds = ["handbook", "status", "items", "days", "rate", "count", "sales", "none"]
    print(f"{key} by kind of question:")
    print("| variant | " + " | ".join(kinds) + " |")
    print("|---|" + "---|" * len(kinds))
    variants = list(dict.fromkeys(row["variant"] for row in rows))
    for variant in variants:
        cells = [share([r for r in rows if r["variant"] == variant and r["kind"] == k], key)
                 for k in kinds]  # fmt: skip
        print(f"| {variant} | " + " | ".join(cells) + " |")


def print_many(rows) -> None:
    """One table row per number of tools."""
    print(
        "| tools | right tool | right args | calls without need | picked a distractor | "
        "prompt tokens (median) | first request s (median) | read the prompt ms (median) |"
    )
    print("|---|---|---|---|---|---|---|---|")
    for size in sorted({row["size"] for row in rows}):
        group = [r for r in rows if r["size"] == size and "key" in r]
        need = [r for r in group if r["kind"] != "none"]
        none = [r for r in group if r["kind"] == "none"]
        distracted = sum(any(real_name(n) not in REAL for n, _ in r["calls"]) for r in group)
        prefill = [r["prefill"] for r in rows if r["size"] == size and "prefill" in r]
        print(f"| {size} | {share(need, 'right_tool')} | {share(need, 'right_args')} "
              f"| {sum(bool(r['calls']) for r in none)}/{len(none)} | {distracted} "
              f"| {med(r['prompt_tokens'] for r in group):.0f} | {med(r['seconds'] for r in group):.2f} "
              f"| {med(prefill) * 1000:.0f} |")  # fmt: skip


REAL = {"search_handbook", "order_status", "order_items", "days_between", "late_delivery_rate",
        "count_orders", "category_sales"}  # fmt: skip


def print_retrieval(rows) -> None:
    """One table row per retrieval method and k."""
    print(
        "| method | k | recall@k | right tool | right args | calls without need | "
        "prompt tokens (median) | first request s (median) |"
    )
    print("|---|---|---|---|---|---|---|---|")
    groups: dict[tuple, list] = {}
    for row in rows:
        groups.setdefault((row["method"], row["k"]), []).append(row)
    for (method, k), group in groups.items():
        need = [r for r in group if r["kind"] != "none"]
        none = [r for r in group if r["kind"] == "none"]
        print(f"| {method} | {k} | {share(need, 'recall')} | {share(need, 'right_tool')} "
              f"| {share(need, 'right_args')} | {sum(bool(r['calls']) for r in none)}/{len(none)} "
              f"| {med(r['prompt_tokens'] for r in group):.0f} | {med(r['seconds'] for r in group):.2f} |")  # fmt: skip


def print_parallel(rows) -> None:
    """One table row per system prompt and kind (parallel / dependent)."""
    print(
        "| system prompt | questions | first answer right (parallel: all calls; dependent: only "
        "the first) | first answer had 2+ calls "
        "| right answer | steps (median) | tokens (median) | s (median) |"
    )
    print("|---|---|---|---|---|---|---|---|")
    groups: dict[tuple, list] = {}
    for row in rows:
        groups.setdefault((row["system"], row["kind"]), []).append(row)
    for (system, kind), group in groups.items():
        print(f"| {system} | {kind} ({len(group)}) | {share(group, 'right_args')} "
              f"| {sum(r['first_calls'] >= 2 for r in group)}/{len(group)} "
              f"| {share(group, 'right_answer')} | {med(r['steps'] for r in group):.0f} "
              f"| {med(r['tokens'] for r in group):.0f} | {med(r['seconds'] for r in group):.2f} |")  # fmt: skip


def report(names) -> None:
    """--report: print the tables of saved runs."""
    for name in names:
        saved = json.loads((RUNS / f"{name}.json").read_text())
        rows = saved["rows"]
        print(f"\n## {name}: {saved['mode']}, settings {saved['settings']}")
        if saved["mode"] == "descriptions":
            print_descriptions(rows)
            print()
            print_kinds([r for r in rows if r["run"] == 1])
            print_kinds([r for r in rows if r["run"] == 1], "right_answer")
        elif saved["mode"] == "many":
            print_many(rows)
        elif saved["mode"] == "retrieval":
            print_retrieval(rows)
        elif saved["mode"] == "parallel":
            print_parallel(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--server", default="http://127.0.0.1:8000")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--prompt", action="store_true", help="tokens of the descriptions")
    mode.add_argument("--descriptions", action="store_true", help="poor against good")
    mode.add_argument("--many", action="store_true", help="7 to 50 tools")
    mode.add_argument("--retrieval", action="store_true", help="top-k tools of 50")
    mode.add_argument("--parallel", action="store_true", help="parallel and dependent calls")
    mode.add_argument("--report", nargs="+", metavar="NAME", help="tables of saved runs")
    # --descriptions: the versions to measure (all twelve if not given); --many: the version
    # of the seven real tools among the distractors (good if not given).
    parser.add_argument("--variants", nargs="+", choices=list(VARIANTS))
    parser.add_argument("--sizes", nargs="+", type=int, default=[7, 15, 30, 50])
    parser.add_argument("--k", nargs="+", type=int, default=[3, 5])
    parser.add_argument(
        "--methods", nargs="+", default=["emb", "kw"], choices=["emb", "kw", "hybrid", "pin"]
    )
    parser.add_argument("--systems", nargs="+", default=list(SYSTEMS), choices=list(SYSTEMS))
    parser.add_argument("--shuffle", action="store_true", help="tools in another fixed order")
    parser.add_argument("--runs", type=int, default=1, help="how many times to ask each set")
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--save", help="write the answers to runs/NAME.json")
    parser.add_argument(
        "--every", type=int, default=1, help="only every n-th question (a quick try)"
    )
    args = parser.parse_args()
    QUESTIONS[:] = QUESTIONS[:: args.every]  # [::1] keeps them all
    PARALLEL[:] = PARALLEL[:: args.every]
    if args.report:
        report(args.report)
        return
    post = http_post(args.server)
    # The settings of every request. temperature 0: always the most likely next token, so a
    # run can be repeated. max_tokens=400: enough for any answer here, and a cap on rambling.
    settings = {"temperature": args.temperature, "max_tokens": 400}
    if args.prompt:
        tokens_report(post)
        return
    if args.descriptions:
        mode = "descriptions"
        rows = descriptions(
            post, settings, args.variants or list(VARIANTS), args.runs, args.shuffle
        )
    elif args.many:
        mode, rows = (
            "many",
            many(post, settings, args.sizes, args.runs, (args.variants or ["good"])[0]),
        )
    elif args.retrieval:
        mode, rows = "retrieval", retrieval(post, settings, args.k, args.methods)
    else:
        mode, rows = "parallel", parallel(post, settings, args.runs, args.systems)
    if args.save:
        RUNS.mkdir(exist_ok=True)
        saved = {"mode": mode, "settings": settings, "argv": sys.argv[1:], "rows": rows}
        (RUNS / f"{args.save}.json").write_text(json.dumps(saved, indent=1, default=str))
        print(f"saved {len(rows)} rows to {RUNS / (args.save + '.json')}")


if __name__ == "__main__":
    main()
