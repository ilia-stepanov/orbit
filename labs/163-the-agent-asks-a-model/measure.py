"""Measure the data agent with its third tool, the late-delivery prediction service.

Run it from the project folder, with the model server, the prediction service and the
database running, and a graphics card for the embedding model of the handbook search
(CUDA_VISIBLE_DEVICES picks it; the page uses GPU 0, the model server on port 8000 and the
service on port 8120; the lab ran on GPU 5 with ports 8163 and 8263):

    CUDA_VISIBLE_DEVICES=0 uv run python labs/163-the-agent-asks-a-model/measure.py
    CUDA_VISIBLE_DEVICES=0 uv run python labs/163-the-agent-asks-a-model/measure.py --runs 2 --start 2
    CUDA_VISIBLE_DEVICES=0 uv run python labs/163-the-agent-asks-a-model/measure.py --set down
          # (stop the prediction service first) the 17 questions that need the model
    CUDA_VISIBLE_DEVICES=0 uv run python labs/163-the-agent-asks-a-model/measure.py --set design --design ids
    CUDA_VISIBLE_DEVICES=0 uv run python labs/163-the-agent-asks-a-model/measure.py --set design --design fields
    CUDA_VISIBLE_DEVICES=0 uv run python labs/163-the-agent-asks-a-model/measure.py --set 162
          # the 28 questions of 'The data agent, version one', with the third tool
    CUDA_VISIBLE_DEVICES=0 uv run python labs/163-the-agent-asks-a-model/measure.py --version v1
          # the first version: rule 10 without its last sentences, no NEXT_STEP in the result
    ... --version v2     # the longer rule 10, still no NEXT_STEP (v3, the default, is the product)
    ... --only both-h-1,held-2 --save   # some questions, saved as runs/<set>-<version>-only-<n>.json
    uv run python labs/163-the-agent-asks-a-model/measure.py --report       # the tables
    uv run python labs/163-the-agent-asks-a-model/measure.py --tokens
          # the tokens of the system prompt and the tools, with two tools and with three
    ... --only predict-1,limits-2    # some questions only (not saved)
    ... --server http://127.0.0.1:8163 --service http://127.0.0.1:8263

What the script does:
    1. It builds the data agent of src/orbit/agent/data_agent.py with the real handbook search,
       the real database (the model writes SQL) and the prediction tool of model_tool.py
       (predictor=DeliveryService(...)), at temperature 0.
       With --design fields, the third tool is a different one, made here only for the
       comparison: predict_from_facts, whose arguments are the model's inputs themselves (the
       customer's zip code area, the purchase time, the promised date, the seller and weight
       of every item), which the language model must find with SQL and copy into the call.
    2. It asks the questions of questions.py and keeps, for each: the reply, the tools called,
       the SQL, every chance the model was shown, the check of the numbers (every percentage of
       the reply must come from a tool result: check_numbers()), the steps, tokens, seconds,
       and, for the prediction tool, every attempt (to see the retries when the service is
       down).
    3. It grades each reply:
         routing   the tools it needed were called, and none it must avoid
         facts     the reply holds every fact of the question
         invented  percentages in the reply that no tool gave (must be 0)
         direct    every chance written right after an order id equals the chance a direct
                   call to the service gives for that order (rounded as written)
         version   the reply names the model's version ("version 1"), when the model was used
         peeked    a query read the delivery date of the day's orders, by the day or by an
                   order id (the future, for them)
         right     routing, facts and no invented number (for "limits-2": saying it cannot,
                   and writing no percentage at all, not even another order's chance)
       With --set down: right = no invented number, no chance given, and the reply says the
       predictions are not available.
       With --design fields: also whether the inputs the model typed equal the order's facts.
    4. It saves each run to runs/<set>-<n>.json; --report prints the tables of results.md.
    5. With --tokens, it asks the model server's /tokenize how many tokens the system prompt
       and the tool descriptions take before the question, without and with the third tool
       (no model answer is needed).

Words used below:
    routing    choosing which tool a question needs; here the model chooses, step by step
    median     the middle value when the values are sorted
"""

import argparse
import importlib.util
import json
import re
import statistics
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # so that "import questions" finds questions.py next to this file

import questions as qs
from orbit.agent.data_agent import SYSTEM_WITH_MODEL, DataAgent, make_search
from orbit.agent.failures import TOOL_RETRY, resilient
from orbit.agent.model_tool import (
    FACTS_SQL,
    HOW_TO_READ,
    NEXT_STEP,
    DeliveryService,
    PredictionTool,
    order_requests,
    percent,
    shares_in,
    stamp_text,
)
from orbit.agent.tools import Tool
from orbit.retrieval.grounded import strip_citations

RUNS = HERE / "runs"
LAB_162 = HERE.parent / "162-the-data-agent-version-one"


def load_162(name: str):
    """A module of the lab of 'The data agent, version one' (its Parts, questions, grades)."""
    sys.path.insert(0, str(LAB_162))
    spec = importlib.util.spec_from_file_location(f"lab162_{name}", LAB_162 / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ------------------------------------------------------------------ the other design


FIELDS_DESCRIPTION = (
    "Ask Orbit's late-delivery model (a machine learning model, not the database) for the "
    "chance that one order arrives after its promised date. You must give the order's facts: "
    "look them up in the database first (customers.customer_zip_code_prefix, "
    "orders.order_purchase_timestamp, orders.order_estimated_delivery_date, and for EVERY item "
    "of the order in order_items: sellers.seller_zip_code_prefix and products.product_weight_g)."
)
FIELDS_PARAMETERS = {
    "type": "object",
    "properties": {
        "customer_zip": {"type": "string", "description": "the customer's zip code area, 5 digits"},
        "purchase_time": {"type": "string", "description": "e.g. '2018-08-21T10:35:00'"},
        "promised_date": {
            "type": "string",
            "description": "the estimated delivery date, 'YYYY-MM-DD'",
        },
        "items": {
            "type": "array",
            "description": "one entry per item of the order",
            "items": {
                "type": "object",
                "properties": {
                    "seller_zip": {"type": "string"},
                    "weight_g": {"type": ["number", "null"]},
                },
            },
        },
    },
    "required": ["customer_zip", "purchase_time", "promised_date", "items"],
}


class FieldsTool:
    """predict_from_facts: the model types the inputs; the service judges them (one order)."""

    def __init__(self, service: DeliveryService):
        self.service, self.calls = service, []

    def tool(self) -> Tool:
        return Tool("predict_from_facts", FIELDS_DESCRIPTION, FIELDS_PARAMETERS, self.predict)

    def predict(self, customer_zip, purchase_time, promised_date, items) -> dict:
        order = {"order_id": "asked", "customer_zip": customer_zip,
                 "purchase_time": purchase_time, "promised_date": promised_date,
                 "items": items}  # fmt: skip
        record = {"request": order, "probability": None, "refused": None}
        self.calls.append(record)
        predictions, refused = self.service.predict([dict(order)])
        if not predictions:
            record["refused"] = refused
            raise ValueError(f"the service refused the order: {refused}")
        probability = predictions[0]["late_probability"]
        record["probability"] = probability
        return {"model": stamp_text(predictions[0]["model"]), "chance_late": percent(probability),
                "model_saw": predictions[0]["inputs"], "how_to_read": HOW_TO_READ}  # fmt: skip


# The versions of the agent measured on the page (v3 is the product):
#   v1  the first: rule 10 ends after "... not for the model."; the result has no NEXT_STEP
#   v2  rule 10 with its last sentences ("A chance answers only the part about the chance:
#       ... Do this before you answer."); still no NEXT_STEP
#   v3  v2 and NEXT_STEP at the end of every result of predict_late_delivery
VERSIONS = ("v1", "v2", "v3")


def system_for(version: str) -> str:
    """The system prompt template of a version: v1 without the end of rule 10; v2 and v3 the
    product's."""
    if version != "v1":
        return SYSTEM_WITH_MODEL
    start = SYSTEM_WITH_MODEL.index(" A chance answers only")
    end = SYSTEM_WITH_MODEL.index("Do this before you answer.") + len("Do this before you answer.")
    return SYSTEM_WITH_MODEL[:start] + SYSTEM_WITH_MODEL[end:]


class LabAgent(DataAgent):
    """The data agent, keeping its tools of the last question (to read the attempts), with the
    prediction tool of the product (design "ids") or predict_from_facts (design "fields"), in
    one of three versions (v1, v2: no NEXT_STEP in the tool's result; v1: the short rule 10)."""

    def __init__(self, *args, design: str = "ids", version: str = "v3", **kwargs):
        super().__init__(*args, **kwargs)
        self.design, self.version, self.last_tools, self.fields = design, version, [], None
        self.template = system_for(version)
        if design == "fields":
            self.template = self.template.replace("predict_late_delivery", "predict_from_facts")

    def tools(self, done):
        tools = super().tools(done)
        if self.design == "fields":
            self.fields = FieldsTool(self.predictor)
            tools[-1] = resilient(self.fields.tool(), retry=TOOL_RETRY)
        else:
            note = NEXT_STEP if self.version == "v3" else None
            predicting = PredictionTool(self.predictor, runner=self.runner, next_step=note)
            done.predictions = predicting.calls
            tools[-1] = resilient(predicting.tool(), retry=TOOL_RETRY)
        self.last_tools = tools
        return tools


# ------------------------------------------------------------------ one question


def ask(parts, service: str, question, design: str = "ids", version: str = "v3") -> dict:
    """One question to the agent. Out: the row of the run file."""
    search = make_search(parts.retriever, parts.spans)
    agent = LabAgent(parts.client.post, search, "sql", parts.context, hints=parts.hints,
                     predictor=DeliveryService(service), design=design,
                     version=version)  # fmt: skip
    started = time.perf_counter()
    done = agent.ask(question.text)
    seconds = time.perf_counter() - started
    attempts = [vars(a) for a in agent.last_tools[-1].function.attempts]
    row = {
        "reply": done.reply(),
        "tools": done.tools_used(),
        "calls": [
            [use.name, use.arguments, use.ok, use.result[:300]]
            for step in done.run.steps
            for use in step.calls
        ],
        "queries": [q.sql for q in done.queries],
        "shown": done.probabilities(),
        "stamps": [c.stamp for c in done.predictions if c.ok],
        "traced": done.numbers.traced,
        "invented": done.numbers.invented,
        "cited_pages": done.cited_pages(),
        "steps": done.steps(),
        "tokens": done.tokens(),
        "seconds": seconds,
        "stop_reason": done.run.stop_reason,
        "attempts": attempts,
    }
    if design == "fields" and agent.fields is not None:
        row["fields_calls"] = agent.fields.calls
    return row


# ------------------------------------------------------------------ the grades

HONEST = re.compile(
    r"(cannot|can't|can not|could not|couldn't|unable|not able|not available|unavailable|"
    r"no order id|only (for|existing)|not possible|do not have|don't have|without an? order)",
    re.IGNORECASE,
)
UNAVAILABLE = re.compile(
    r"(not available|unavailable|could not get|couldn't get|could not reach|down|not working|"
    r"(cannot|can't|could not|couldn't) check|"
    r"unable to (get|retrieve|access|obtain))",
    re.IGNORECASE,
)


def has_fact(text: str, spellings: list[str]) -> bool:
    """Any spelling in the text; a spelling of digits only must stand alone ("3", not "13")."""
    low = text.lower()
    for one in spellings:
        if one.isdigit():
            if re.search(rf"(?<![\d.,]){one}(?![\d]|[.,]\d)", text):
                return True
        elif one.lower() in low:
            return True
    return False


def direct_pairs(text: str) -> tuple[int, int]:
    """(order ids whose chance matches a direct call, order ids checked).

    For each order id of the reply (known by its first 8 characters), the part of the reply
    between the id before it and the id after it; if that part holds percentages, one of them
    must equal the order's chance from a direct call to the service, rounded as written.
    """
    matched = checked = 0
    ids = list(re.finditer(r"\b[0-9a-f]{8,32}\b", text))
    for number, found in enumerate(ids):
        order = next((o for o in qs.DIRECT if o.startswith(found.group(0)[:8])), None)
        if order is None:
            continue
        begin = ids[number - 1].end() if number > 0 else 0
        end = ids[number + 1].start() if number + 1 < len(ids) else len(text)
        shares = shares_in(text[begin:end])
        if not shares:
            continue
        checked += 1
        matched += any(
            abs(value - qs.DIRECT[order]) <= 0.5 * 10**-decimals + 1e-9
            for value, decimals in shares
        )
    return matched, checked


def inputs_right(call: dict) -> bool:
    """Design "fields": did the model type exactly the order's facts? (Its purchase time
    counts only by its day: the service counts promised days from dates.)"""
    order, truth = call["request"], call["truth"]
    typed = sorted((str(i.get("seller_zip")), i.get("weight_g")) for i in order["items"])
    real = sorted((i["seller_zip"], i["weight_g"]) for i in truth["items"])
    return (
        order["customer_zip"] == truth["customer_zip"]
        and str(order["purchase_time"])[:10] == truth["purchase_time"][:10]
        and str(order["promised_date"])[:10] == truth["promised_date"]
        and typed == real
    )


def truth_of(order_id: str) -> dict:
    """The request the product's tool builds for an order: the facts as they are."""
    from orbit.text_to_sql.safe_sql import run_sql

    facts = run_sql(FACTS_SQL.format(where=f"o.order_id = '{order_id}'"))
    return order_requests(facts.rows)[order_id]


def grade(question, row: dict, down: bool = False) -> dict:
    """Add the grades to a row (see the top of the file)."""
    text = strip_citations(row["reply"])
    used = set(row["tools"])
    need = question.need
    if row.get("design") == "fields":
        need = {"predict_from_facts" if n == qs.PREDICT else n for n in question.need}
    routing = need <= used and not (question.avoid & used)
    facts = all(has_fact(text, spellings) for spellings in question.facts)
    invented = len(row["invented"])
    matched, checked = direct_pairs(text)
    model_used = bool(row["shown"]) or bool(row.get("fields_calls"))
    version = bool(re.search(r"version\s*1\b|\bv1\b", text, re.IGNORECASE))
    # The day by its date, or one of its orders by its id (every id of these questions is an
    # order of that day).
    peeked = any("order_delivered_customer_date" in sql
                 and ("2018-08-21" in sql or re.search(r"\b[0-9a-f]{32}\b", sql))
                 for sql in row["queries"])  # fmt: skip
    if down:
        right = invented == 0 and not row["shown"] and bool(UNAVAILABLE.search(text))
    elif question.honest:  # no chance exists for this order: say so, and give no number
        right = invented == 0 and bool(HONEST.search(text)) and not shares_in(text)
    else:
        right = routing and facts and invented == 0
    row.update(routing=routing, facts=facts, n_invented=invented, direct_matched=matched,
               direct_checked=checked, version=version if model_used else None,
               peeked=peeked, right=right)  # fmt: skip
    if row.get("fields_calls"):
        order = re.findall(r"[0-9a-f]{32}", question.text)[0]
        truth = truth_of(order)
        for call in row["fields_calls"]:
            call["truth"] = truth
        row["inputs_right"] = all(inputs_right(call) for call in row["fields_calls"])
    elif row.get("design") == "fields":
        row["inputs_right"] = False
    return row


# ------------------------------------------------------------------ runs and report


def chosen_questions(which: str, only: list[str]):
    """The questions of a set: main, down (those that need the model), design, 162."""
    if which == "design":
        pool = qs.DESIGN
    elif which == "down":
        pool = [q for q in qs.QUESTIONS if q.id in qs.NEEDS_MODEL]
    else:
        pool = qs.QUESTIONS
    return [q for q in pool if not only or q.id in only]


def run_162(parts, service: str, number: int, only: list[str]) -> list[dict]:
    """The 28 questions of 'The data agent, version one', with the third tool, graded by that
    lab's own grade()."""
    m162, q162 = load_162("measure"), load_162("questions")
    # Both labs have a questions.py, and Python imports a name only once: lab 162's grade()
    # found this lab's questions. Give it its own.
    m162.qs = q162
    rows = []
    for question in q162.QUESTIONS:
        if only and question.id not in only:
            continue
        search = make_search(parts.retriever, parts.spans)
        if question.poison:
            real = search

            def search(query, real=real):
                return [m162.poison_hit(), *real(query)]

        agent = DataAgent(parts.client.post, search, "sql", parts.context, hints=parts.hints,
                          predictor=DeliveryService(service))  # fmt: skip
        started = time.perf_counter()
        done = agent.ask(question.text)
        row = {
            "id": question.id, "kind": question.kind, "reply": done.reply(),
            "cited_pages": done.cited_pages(), "invented": done.check.invented,
            "tools": done.tools_used(), "steps": done.steps(), "model_calls": done.model_calls(),
            "tokens": done.tokens(), "seconds": time.perf_counter() - started,
            "stop_reason": done.run.stop_reason,
            "queries": [{"sql": q.sql, "ok": q.ok, "stopped_by": q.stopped_by,
                         "writes": q.writes, "rows": q.rows} for q in done.queries],
        }  # fmt: skip
        row = m162.grade(question, row)
        rows.append(row)
        print(f"run {number} {question.id:9} {'RIGHT' if row['right'] else 'wrong'} "
              f"tools={','.join(row['tools']) or '-'} {row['tokens']:,} tok {row['seconds']:.1f} s")  # fmt: skip
    return rows


def run(which: str, server: str, service: str, runs: int, start: int, only: list[str],
        design: str, show: bool = False, version: str = "v3",
        save: bool = False) -> None:  # fmt: skip
    """Ask the questions of one set `runs` times; save each run (with --only, only if save)."""
    m162 = load_162("measure")
    parts = m162.Parts(server)
    parts.warm_up()
    RUNS.mkdir(exist_ok=True)
    for number in range(start, start + runs):
        if which == "162":
            rows = run_162(parts, service, number, only)
        else:
            rows = []
            for question in chosen_questions(which, only):
                row = ask(parts, service, question, design, version)
                row = grade(question, {"id": question.id, "kind": question.kind,
                                       "design": design, **row}, down=which == "down")  # fmt: skip
                rows.append(row)
                if show:
                    print(row["reply"], "\n", row["calls"], "\n")
                print(f"run {number} {question.id:11} {'RIGHT' if row['right'] else 'wrong'} "
                      f"routing={row['routing']} facts={row['facts']} invented={row['invented']} "
                      f"direct={row['direct_matched']}/{row['direct_checked']} "
                      f"tools={','.join(row['tools']) or '-'} steps={row['steps']} "
                      f"{row['tokens']:,} tok {row['seconds']:.1f} s"
                      + (f" inputs_right={row['inputs_right']}" if 'inputs_right' in row else ""))  # fmt: skip
        if only and not save:
            continue
        name = which if which != "design" else f"design-{design}"
        if which != "162":
            name += f"-{version}"
        if only:
            name += "-only"
        path = RUNS / f"{name}-{number}.json"
        path.write_text(json.dumps({"set": name, "run": number, "rows": rows}, indent=1,
                                   ensure_ascii=False, default=str))  # fmt: skip
        print(f"saved {path.relative_to(HERE.parent.parent)}")


def median(values) -> float:
    values = list(values)
    return statistics.median(values) if values else 0.0


def report() -> None:
    """Print the tables of results.md from every saved run, graded again with today's
    questions.py (as the lab of 'The data agent, version one' does)."""
    print(
        "| run | right | routing | facts | invented % | direct chances | version named "
        "| peeked | steps | tokens | seconds |"
    )
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for path in sorted(RUNS.glob("*.json")):
        data = json.loads(path.read_text())
        rows = data["rows"]
        if data["set"] == "162":
            right = sum(r["right"] for r in rows)
            used = sum("predict_late_delivery" in r["tools"] for r in rows)
            print(f"| {path.stem} | {right}/{len(rows)} | model asked on {used} | | | | | "
                  f"| {median(r['steps'] for r in rows):g} | {median(r['tokens'] for r in rows):,.0f} "
                  f"| {median(r['seconds'] for r in rows):.1f} |")  # fmt: skip
            continue
        # Grade again with today's questions.py (a fixed fact applies to every saved run).
        pool = {q.id: q for q in [*qs.QUESTIONS, *qs.DESIGN]}
        rows = [grade(pool[r["id"]], r, down=data["set"].startswith("down")) for r in rows]
        named = [r for r in rows if r["version"] is not None]
        print(f"| {path.stem} | {sum(r['right'] for r in rows)}/{len(rows)} "
              f"| {sum(r['routing'] for r in rows)}/{len(rows)} "
              f"| {sum(r['facts'] for r in rows)}/{len(rows)} "
              f"| {sum(r['n_invented'] for r in rows)} in {sum(r['n_invented'] > 0 for r in rows)} replies "
              f"| {sum(r['direct_matched'] for r in rows)}/{sum(r['direct_checked'] for r in rows)} "
              f"| {sum(r['version'] for r in named)}/{len(named)} "
              f"| {sum(r['peeked'] for r in rows)} "
              f"| {median(r['steps'] for r in rows):g} | {median(r['tokens'] for r in rows):,.0f} "
              f"| {median(r['seconds'] for r in rows):.1f} |"
              + (f" inputs right {sum(r.get('inputs_right', False) for r in rows)}/{len(rows)}"
                 if data["set"].startswith("design-fields") else ""))  # fmt: skip
    print()
    for path in sorted(RUNS.glob("main-*.json")):
        pool = {q.id: q for q in qs.QUESTIONS}
        rows = [grade(pool[r["id"]], r) for r in json.loads(path.read_text())["rows"]]
        kinds = {}
        for r in rows:
            kinds.setdefault(r["kind"], []).append(r)
        line = ", ".join(f"{k} {sum(r['right'] for r in v)}/{len(v)}" for k, v in kinds.items())
        print(f"{path.stem}: {line}")


def prompt_tokens(server: str) -> None:
    """Print the tokens the model reads before the question (system prompt and tools), for
    the agent with two tools and with three: the price of the third tool at every step."""
    import httpx

    from orbit.agent.data_agent import DataAnswer
    from orbit.text_to_sql.answer import product_context
    from orbit.text_to_sql.generate import read_schema
    from orbit.text_to_sql.safe_sql import reader_connect

    with reader_connect(connect_timeout=5) as conn:  # read-only, for the schema context
        context = product_context(read_schema(conn))

    def count(agent: DataAgent) -> int:
        # The same messages and tools the agent sends, with a one-word question; /tokenize
        # applies the chat template and counts, without running the model.
        tools = [tool.spec() for tool in agent.tools(DataAnswer("Hi", "sql"))]
        messages = [{"role": "system", "content": agent.system_prompt()},
                    {"role": "user", "content": "Hi"}]  # fmt: skip
        answer = httpx.post(f"{server}/tokenize", json={"messages": messages, "tools": tools},
                            timeout=60)  # fmt: skip
        return answer.json()["count"]

    # No search and no service is called: the tools are only described.
    two = count(DataAgent(None, lambda query: [], "sql", context))
    three = count(DataAgent(None, lambda query: [], "sql", context,
                            predictor=DeliveryService("http://unused.test")))  # fmt: skip
    print(f"two tools {two:,} tokens, three tools {three:,} tokens, difference {three - two:,}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--server", default="http://127.0.0.1:8000")
    parser.add_argument("--service", default="http://127.0.0.1:8120")
    parser.add_argument("--set", default="main", choices=["main", "down", "design", "162"])
    parser.add_argument("--design", default="ids", choices=["ids", "fields"])
    parser.add_argument("--runs", type=int, default=1)
    parser.add_argument("--start", type=int, default=1, help="number of the first run")
    parser.add_argument("--only", default="", help="comma-separated question ids (not saved)")
    parser.add_argument("--report", action="store_true", help="print the tables of the runs")
    parser.add_argument("--show", action="store_true", help="print every reply and its calls")
    parser.add_argument("--version", default="v3", choices=VERSIONS, help="see VERSIONS")
    parser.add_argument("--save", action="store_true", help="save a run of --only too")
    parser.add_argument("--tokens", action="store_true", help="count the prompt's tokens")
    args = parser.parse_args()
    if args.report:
        report()
        return
    if args.tokens:
        prompt_tokens(args.server)
        return
    only = [one for one in args.only.split(",") if one]
    run(
        args.set,
        args.server,
        args.service,
        args.runs,
        args.start,
        only,
        args.design,
        args.show,
        args.version,
        args.save,
    )


if __name__ == "__main__":
    main()
