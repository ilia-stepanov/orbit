"""The agent asks a model: the late-delivery prediction service as the agent's third tool.

Added in 'The agent asks a model'. The data agent of 'The data agent, version one' could read
the handbook and query the database. This file gives it a machine learning model as a tool:
the prediction service of 'A prediction service' (src/orbit/serving/delivery_service.py),
called over HTTP. The data agent imports it (data_agent.py, `predictor=`); the command line is
the data agent's:

    uv run uvicorn orbit.serving.delivery_service:app --port 8120          # terminal 1
    CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000   # terminal 2
    CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.agent.data_agent --steps \\
        "Which of today's orders will probably arrive late, and what did we promise those customers?"

From Python, the tool alone (no language model needed):

    from orbit.agent.model_tool import DeliveryService, PredictionTool
    tool = PredictionTool(DeliveryService("http://127.0.0.1:8120")).tool()
    print(tool.function(bought_on="2018-08-21", top=5))   # the five riskiest orders of that day

What this file does:
    1. The tool takes ORDER IDS or A DAY, never the model's inputs. The model writes
       predict_late_delivery(order_ids=[...]) or predict_late_delivery(bought_on="2018-08-21");
       our code looks up each order's facts in the database (read only, through run_sql() of
       'A safe SQL tool': the customer's zip code area, the purchase time, the promised date,
       and the seller and weight of every item) and builds the request the service expects.
       So the language model never types a zip code, a weight or a date that the prediction
       depends on: it cannot invent or mistype an input. (The page measures the other design,
       where the model fills the fields itself.)
    2. DeliveryService sends the orders to POST /predict/batch (up to 1,000 per request). If the
       service refuses some orders with 422 (an order outside the limits the service checks,
       such as a promised date 300 days away), they are taken out, named with the reason, and
       the rest is sent again: one odd order does not sink the whole answer.
    3. The result the model reads: the model's stamp (name and version), the orders sorted from
       the highest chance of being late, each with its chance as a percentage with one decimal
       ("31.2%"), its promised date and what the model saw; the call limit of Leo's team (a
       business decision, from threshold.py); and HOW_TO_READ: a chance is not a promise, how
       good the model is, and where it is known to be wrong (the summer of 2018).
    4. Failures follow 'When tools fail': a service or database that does not answer is
       transient (resilient() in data_agent.py retries it, then tells the model the tool is
       UNAVAILABLE); a malformed id or day is bad_arguments (the model can fix its call); an id
       or a day with no orders is not_found.
    5. Every call is recorded (PredictionCall): the arguments, every probability the model was
       shown, and the stamp. check_numbers() then checks the final answer BY CODE: every
       percentage in it must come from a tool result of this run. A percentage that no tool gave
       is an invented number, for example an invented probability.

Words used below:
    model as a tool      a trained machine learning model offered to the agent like any other
                         tool: a name, a description, a JSON schema, and code that calls it
    prediction service   the late-delivery model behind an HTTP address ('A prediction service'):
                         an order's facts go in, a probability of "late" comes out
    probability, chance  a number from 0 to 1 (or 0% to 100%) that says how likely something is;
                         31.2% means: of 1,000 orders like this one, about 312 would be late, IF
                         the model's chances are right (calibrated)
    calibrated           chances that mean what they say: of the orders given 20%, about 20 in
                         100 are late ('Is 70% really 70%? Calibration')
    stamp                the model's name, version and training run, sent with every prediction
                         ('Which model is the real one? A registry')
    threshold            the line above which someone acts; chosen by the business from costs
                         and capacity ('The threshold is a business decision'), not by the model
    422                  the HTTP status "I understood you, but the request is not valid"
    "today's orders"     the shop's data end in 2018, and its "today" (2018-09-01) has no new
                         orders; ORDERS_TODAY below is the day that stands in for "today"
"""

import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from typing import Any

import httpx

from orbit.agent.failures import BadArguments, NotFound, ToolFailure, Transient
from orbit.agent.tools import Tool
from orbit.models.delivery.threshold import CALL_SHARE
from orbit.text_to_sql.safe_sql import LAYER_CONNECTION, LAYER_TIMEOUT, SqlResult, run_sql

# ------------------------------------------------------------------ the settings

# Where the prediction service listens: the port of 'A prediction service'.
DEFAULT_SERVICE = "http://127.0.0.1:8120"
# How long to wait for the service. One batch of a day's orders takes about 20 ms inside it
# ('A prediction service' measured 8 ms for one order); 5 s means "it is not answering".
SERVICE_TIMEOUT_S = 5.0
# The day that stands in for "today". The shop's today is 2018-09-01 ('Text-to-SQL, version
# one'), but its data thin out at the end of August 2018 (243 orders on the 21st, then 187,
# 144, 99, ... and 0 on 2018-09-01). The rule, chosen before looking at any prediction: the
# last day with at least 200 orders. At the end of that day none of its orders had arrived.
ORDERS_TODAY = date(2018, 8, 21)
# The most order ids in one call (the model copies each id, 32 characters, by hand), and how
# many of a day's orders are shown back: 5 by default, at most 10. The first try allowed 50:
# the model asked for all 50 (and later for all 20, then all 10: it always took the most),
# and its answer, listing every one, ran into the length limit (see the page).
MAX_IDS = 50
DEFAULT_TOP = 5
MAX_TOP = 10
# An order id of the shop: 32 characters, each 0-9 or a-f.
ORDER_ID = re.compile(r"^[0-9a-f]{32}$")
# Orders that the shop still has to deliver: not canceled, not unavailable.
LEFT_OUT = ("canceled", "unavailable")

# The facts of the orders, one row per item, in the order of the items. {where} is filled in
# below with checked values only (ids that match ORDER_ID, a real date), never with the
# model's text as it came. Only facts known at the moment of the purchase are read: the
# delivery date (the answer) is never sent to the model.
FACTS_SQL = """
SELECT o.order_id, o.order_status, c.customer_zip_code_prefix AS customer_zip,
       o.order_purchase_timestamp AS purchase_time,
       o.order_estimated_delivery_date AS promised,
       s.seller_zip_code_prefix AS seller_zip, p.product_weight_g AS weight_g
FROM orders o
JOIN customers c   USING (customer_id)
JOIN order_items i USING (order_id)
JOIN products p    USING (product_id)
JOIN sellers s     USING (seller_id)
WHERE {where}
ORDER BY o.order_id, i.order_item_id
"""

# What the model reads next to every prediction: how to say a chance honestly. The numbers
# come from the model's exam ('A stronger model takes over', ADR 0005; checked again on the
# page): June to August 2018, 18,603 orders, 672 late (3.61%), average chance 8.96%,
# ROC-AUC 0.7343.
HOW_TO_READ = (
    "chance_late is the model's estimate, not a promise: of 100 orders with a chance of 20%, "
    "about 20 would arrive late and 80 on time, if the chances were right. 'Probably late' "
    "would mean a chance above 50%. This model learned from orders bought before June 2018. "
    "In the summer of 2018 the shop promised fewer days, and the model's chances were about "
    "2.5 times too high on average (8.96% predicted, 3.61% late, June to August 2018). It is "
    "better at putting orders in order of risk than at the size of the chance (ROC-AUC 0.73). "
    "Which orders to act on is a business decision, not the model's. In your answer: say "
    "'a chance of ...', never 'will be late'; name the model and its version; copy each "
    "chance exactly as given; never compute or guess a chance yourself."
)

# The last line of every result: what the result does NOT hold, and which tool has it. Without
# it, Qwen3-8B answered every question that also asked for a rule or another fact right after
# this tool, inventing the rest (see the page): the model decides its next step from the
# message it read last, and an actionable note there works better than one more rule in the
# system prompt, as the actionable error messages of 'When tools fail' did.
NEXT_STEP = (
    "This result holds only the model's chances, the promised dates and the model's version. "
    "If the question also asks for a rule or a promise (what Orbit gives back for a late "
    "order, what the customer can do), call search_handbook now; if it asks for other facts "
    "about these orders (the state, the product, the payment), call query_database with their "
    "order ids now. Answer only when you have every part."
)

# The tool's description: what the model reads to decide when to call it.
DESCRIPTION = (
    "Ask Orbit's late-delivery model (a machine learning model, not the database) for the "
    "chance that orders arrive after their promised date. Give EITHER order_ids (up to 50 "
    "order ids, copied exactly) OR bought_on (a day: every order bought that day that the "
    "shop still has to deliver; for today's orders use {today}). Returns the orders from the "
    "highest chance down, with each chance, the promised date, and the model's version. Only "
    "for orders that are not delivered yet: what really happened to past orders is in the "
    "database."
)


# ------------------------------------------------------------------ what one call records


@dataclass
class PredictionCall:
    """One call of predict_late_delivery, for the record and for the checks.

    arguments  the arguments as the model wrote them
    ok         True when predictions came back
    scored     how many orders the service judged
    shown      order id -> probability, for every order the model was SHOWN (the top of a
               day, or every id asked for)
    stamp      the model's stamp: {"model": "late-delivery", "version": "1", "run_id": ...}
    refused    order id -> why the service refused it (422)
    error      the error text the model read ("" when ok)
    """

    arguments: dict
    ok: bool = False
    scored: int = 0
    shown: dict[str, float] = field(default_factory=dict)
    stamp: dict[str, str] = field(default_factory=dict)
    refused: dict[str, str] = field(default_factory=dict)
    error: str = ""


# ------------------------------------------------------------------ 1. the service


class DeliveryService:
    """A small client of the prediction service: POST /predict/batch, over HTTP.

    base       the service's address, such as "http://127.0.0.1:8120"
    timeout    seconds to wait for an answer
    transport  for the tests: an httpx.MockTransport that answers without a network
    """

    def __init__(self, base: str = DEFAULT_SERVICE, timeout: float = SERVICE_TIMEOUT_S,
                 transport: httpx.BaseTransport | None = None):  # fmt: skip
        self.base = base.rstrip("/")
        self.client = httpx.Client(base_url=self.base, timeout=timeout, transport=transport)

    def predict(self, orders: list[dict]) -> tuple[list[dict], dict[str, str]]:
        """Judge orders with the service, leaving out the ones it refuses.

        In:  requests in the service's form (each with its order_id).
        Out: (the service's predictions, in the order sent; {order_id: why refused}).
        A connection error, a timeout or a 5xx answer raises httpx's error: resilient()
        sorts it as transient and retries. A 422 names the orders that are not valid
        ("loc": ["body", "orders", 3, ...]): they are taken out and the rest is sent again.
        """
        refused: dict[str, str] = {}
        while orders:
            response = self.client.post("/predict/batch", json={"orders": orders})
            if response.status_code != 422:
                response.raise_for_status()  # 5xx and other errors: raise, to be sorted
                return response.json()["predictions"], refused
            bad = invalid_orders(response.json(), len(orders))
            if not bad:  # a 422 that names no order: our request itself is wrong (a bug)
                raise ToolFailure("bug", f"The service refused the request: {response.text[:200]}")
            for number in sorted(bad, reverse=True):
                refused[orders[number]["order_id"]] = bad[number]
                del orders[number]
        return [], refused

    def model(self) -> dict:
        """GET /model: which version answers, from where."""
        response = self.client.get("/model")
        response.raise_for_status()
        return response.json()


def invalid_orders(body: dict, count: int) -> dict[int, str]:
    """Which orders of a batch a 422 answer refuses, and why.

    In:  the JSON of the 422 answer ({"detail": [{"loc": [...], "msg": ...}, ...]}), and how
         many orders were sent. Out: {position of the order: "field: message"}.
    """
    bad: dict[int, str] = {}
    for problem in body.get("detail", []):
        loc = problem.get("loc", [])
        if len(loc) < 3 or loc[:2] != ["body", "orders"] or not isinstance(loc[2], int):
            continue  # not about one order of the batch
        if 0 <= loc[2] < count:
            where = ".".join(str(part) for part in loc[3:]) or "order"
            bad.setdefault(loc[2], f"{where}: {problem.get('msg', 'not valid')}")
    return bad


# ------------------------------------------------------------------ 2. the facts of the orders


def order_requests(rows: list[tuple]) -> dict[str, dict]:
    """The rows of FACTS_SQL as requests for the service, by order id.

    In:  rows (order_id, status, customer_zip, purchase_time, promised, seller_zip, weight_g),
         one per item, sorted by order. Out: {order_id: {"order_id", "customer_zip",
         "purchase_time", "promised_date", "items": [{"seller_zip", "weight_g"}, ...]}}.
    An unknown weight stays null: the service then uses the training median and says so.
    """
    requests: dict[str, dict] = {}
    for order_id, _, customer, bought, promised, seller, grams in rows:
        if order_id not in requests:
            requests[order_id] = {
                "order_id": order_id,
                "customer_zip": customer,
                "purchase_time": bought.isoformat(),
                "promised_date": promised.date().isoformat(),
                "items": [],
            }
        weight = None if grams is None else float(grams)
        requests[order_id]["items"].append({"seller_zip": seller, "weight_g": weight})
    return requests


def facts_failure(result: SqlResult) -> ToolFailure:
    """The database could not give the facts: transient if it did not answer, else a bug."""
    if result.stopped_by in (LAYER_CONNECTION, LAYER_TIMEOUT):
        return Transient(f"The database did not answer ({result.error}).", code="database")
    return ToolFailure("bug", f"Looking up the orders failed: {result.error}")


def percent(probability: float) -> str:
    """0.31234 -> "31.2%": one decimal, enough to tell orders apart, no false precision."""
    return f"{probability * 100:.1f}%"


def stamp_text(stamp: dict) -> str:
    """{"model": "late-delivery", "version": "1", "run_id": "3ae9..."} -> a short line."""
    run = stamp.get("run_id", "")[:8]
    return f"{stamp.get('model', '?')} version {stamp.get('version', '?')} (run {run})"


# ------------------------------------------------------------------ 3. the tool


class PredictionTool:
    """predict_late_delivery: order ids or a day in, the model's chances out.

    service  a DeliveryService (the tests pass one with a MockTransport)
    runner   the function that runs one query safely (run_sql; the tests pass a fake)
    today    the day that stands in for "today" (ORDERS_TODAY)
    next_step  the last line of every result (NEXT_STEP; None leaves it out, as the first
             version did: the lab measures both)
    calls    every call of this tool, in order (PredictionCall), for the checks
    """

    def __init__(self, service: DeliveryService, runner: Callable[..., SqlResult] = run_sql,
                 today: date = ORDERS_TODAY, next_step: str | None = NEXT_STEP):  # fmt: skip
        self.service, self.runner, self.today = service, runner, today
        self.next_step = next_step
        self.calls: list[PredictionCall] = []

    def tool(self) -> Tool:
        """The Tool the agent loop uses: name, description, JSON schema, function."""
        parameters = {
            "type": "object",
            "properties": {
                "order_ids": {
                    "type": ["array", "null"],
                    "items": {"type": "string"},
                    "description": "order ids, 32 characters each, copied exactly (at most "
                    f"{MAX_IDS}); leave out when you give bought_on",
                },
                "bought_on": {
                    "type": ["string", "null"],
                    "description": "a day as 'YYYY-MM-DD': every order bought that day; for "
                    f"today's orders use '{self.today.isoformat()}'; leave out when you give "
                    "order_ids",
                },
                "top": {
                    "type": ["integer", "null"],
                    "description": f"with bought_on: how many of the riskiest orders to show "
                    f"(default {DEFAULT_TOP}, at most {MAX_TOP})",
                },
            },
        }
        description = DESCRIPTION.format(today=self.today.isoformat())
        return Tool("predict_late_delivery", description, parameters, self.predict)

    # ------------------------------------------------------------ the function itself

    def predict(self, order_ids: list | None = None, bought_on: str | None = None,
                top: int | None = DEFAULT_TOP) -> dict:  # fmt: skip
        """Run one call: check the arguments, look up the facts, ask the service.

        In:  the arguments the model wrote (already checked against the schema's types).
        Out: the result the model reads (see make_result()). Raises a ToolFailure of
             'When tools fail' when something is wrong; the call is recorded either way.
        """
        top = DEFAULT_TOP if top is None else top
        record = PredictionCall({"order_ids": order_ids, "bought_on": bought_on, "top": top})
        self.calls.append(record)
        try:
            result = self.answer(record, order_ids, bought_on, top)
        except Exception as error:
            record.error = str(error)
            raise
        record.ok = True
        return result

    def answer(self, record: PredictionCall, order_ids, bought_on, top) -> dict:
        """The steps of predict(): arguments, facts, service, result."""
        # 1. The arguments: exactly one of the two ways, each in the right form.
        if bool(order_ids) == bool(bought_on):
            raise BadArguments(
                "Give either order_ids or bought_on, not both and not neither.",
                fix=f"For today's orders call again with bought_on='{self.today.isoformat()}'.",
            )
        if not 1 <= top <= MAX_TOP:
            raise BadArguments(f"top is {top}; it must be from 1 to {MAX_TOP}.")
        if order_ids:
            ids = list(dict.fromkeys(str(one).strip().lower() for one in order_ids))
            wrong = [one for one in ids if not ORDER_ID.match(one)]
            if wrong or len(ids) > MAX_IDS:
                problem = (f"These are not order ids: {', '.join(wrong[:5])}." if wrong
                           else f"{len(ids)} ids; at most {MAX_IDS} per call.")  # fmt: skip
                raise BadArguments(
                    problem,
                    fix="An order id has exactly 32 characters, each 0-9 or a-f: copy it "
                    "exactly from the question or a tool result, and call again.",
                )
            where = "o.order_id IN (" + ", ".join(f"'{one}'" for one in ids) + ")"
        else:
            day = read_day(bought_on, self.today)
            where = (f"o.order_purchase_timestamp >= '{day.isoformat()}' AND "
                     f"o.order_purchase_timestamp < '{day.isoformat()}'::date + 1")  # fmt: skip

        # 2. The facts, from the database, read only.
        facts = self.runner(FACTS_SQL.format(where=where), timeout_s=15.0, limit=5000)
        if not facts.ok:
            raise facts_failure(facts)
        requests = order_requests(facts.rows)
        status = {row[0]: row[1] for row in facts.rows}  # order id -> status
        unknown: list[str] = []
        if order_ids:
            missing = [one for one in ids if one not in requests]
            if missing:  # most canceled orders have no items, so no rows above: ask again
                status.update(self.statuses(missing))
                unknown = [one for one in missing if one not in status]
        # Canceled and unavailable orders will never be delivered: nothing to predict.
        closed = [one for one, value in status.items() if value in LEFT_OUT]
        for one in closed:
            requests.pop(one, None)
        if not requests:
            if not order_ids:
                raise NotFound(
                    f"No orders that still had to be delivered were bought on {day.isoformat()}.",
                    fix=f"Today's orders are those bought on {self.today.isoformat()}.",
                )
            if closed:
                raise NotFound(
                    f"Canceled or unavailable, so nothing to predict: {', '.join(closed)}.",
                    fix="Tell the user these orders will not be delivered.",
                )
            raise NotFound(f"No order with these ids: {', '.join(unknown[:5])}.")

        # 3. The service.
        predictions, refused = self.service.predict(list(requests.values()))
        record.refused = refused
        if not predictions:
            raise BadArguments(
                f"The model refused every order: {json.dumps(refused)[:300]}",
                fix="Tell the user these orders cannot be scored, and why.",
            )
        return self.make_result(record, predictions, requests, order_ids, bought_on, top,
                                unknown, closed)  # fmt: skip

    def statuses(self, ids: list[str]) -> dict[str, str]:
        """The status of orders by id (checked ids only), for orders without items."""
        listed = ", ".join(f"'{one}'" for one in ids)
        found = self.runner(f"SELECT order_id, order_status FROM orders WHERE order_id IN "
                            f"({listed})", timeout_s=15.0, limit=MAX_IDS)  # fmt: skip
        if not found.ok:
            raise facts_failure(found)
        return {order_id: value for order_id, value in found.rows}

    def make_result(self, record, predictions, requests, order_ids, bought_on, top, unknown,
                    closed) -> dict:  # fmt: skip
        """What the model reads: the stamp, the orders by chance, the call limit, the note."""
        ranked = sorted(predictions, key=lambda one: one["late_probability"], reverse=True)
        shown = ranked if order_ids else ranked[:top]
        record.scored = len(predictions)
        record.stamp = ranked[0]["model"]
        record.shown = {one["order_id"]: one["late_probability"] for one in shown}
        orders = []
        for one in shown:
            request = requests[one["order_id"]]
            orders.append({
                "order_id": one["order_id"],
                "chance_late": percent(one["late_probability"]),
                "bought_at": request["purchase_time"].replace("T", " ")[:16],
                "promised_date": request["promised_date"],
                "items": len(request["items"]),
                "model_saw": inputs_text(one["inputs"]),
                **({"notes": one["notes"]} if one["notes"] else {}),
            })  # fmt: skip
        result: dict[str, Any] = {"model": stamp_text(record.stamp)}
        if bought_on:
            calls = max(1, round(CALL_SHARE * len(predictions)))
            above = sum(one["late_probability"] > 0.5 for one in predictions)
            result["bought_on"] = bought_on
            result["orders_scored"] = len(predictions)
            # Facts by code, so the model need not count: how many are "probably late".
            result["summary"] = (
                f"{above} of {len(predictions)} orders have a chance of being late above 50%; "
                f"the highest chance is {percent(ranked[0]['late_probability'])}."
            )
            result["riskiest_orders"] = orders
            result["call_limit"] = (
                f"Leo's support team calls the riskiest {CALL_SHARE:.0%} of a day's orders: "
                f"{calls} of these {len(predictions)}. That limit is a business decision "
                "(the team's time and the cost of a call), not the model's."
            )
        else:
            result["orders"] = orders
        if unknown:
            result["unknown_ids"] = unknown
        if closed:
            result["not_scored"] = {one: "canceled or unavailable" for one in closed}
        if record.refused:
            result.setdefault("not_scored", {}).update(record.refused)
        result["how_to_read"] = HOW_TO_READ
        if self.next_step:
            result["next_step"] = self.next_step
        return result


def inputs_text(inputs: dict) -> str:
    """What the model saw, in one short line: "2,272 km, 0.35 kg, 13 days promised"."""
    distance, weight = inputs.get("distance_km"), inputs.get("weight_kg")
    parts = [
        "distance unknown" if distance is None else f"{distance:,.0f} km",
        "weight unknown" if weight is None else f"{weight:g} kg",
        f"{inputs.get('promised_days', 0):g} days promised",
    ]
    return ", ".join(parts)


def read_day(text: str, today: date) -> date:
    """'2018-08-21' -> a date; BadArguments with the fix when it is not a day."""
    try:
        return date.fromisoformat(str(text).strip()[:10])
    except ValueError:
        raise BadArguments(
            f"bought_on {text!r} is not a day.",
            fix=f"Write it as 'YYYY-MM-DD'; today's orders: '{today.isoformat()}'.",
        ) from None


# ------------------------------------------------------------------ 4. the check of the answer

# A number written as a share: "31.2%", "31 %", "31.2 percent", or a probability "0.312".
PERCENT = re.compile(r"(\d+(?:\.\d+)?)\s*(?:%|percent\b)")
DECIMAL = re.compile(r"(?<![\d.])0\.(\d+)\b")


def shares_in(text: str) -> list[tuple[float, int]]:
    """Every share in a text, as (percent, decimals shown).

    "31.2%" -> (31.2, 1); "4 percent" -> (4.0, 0); "0.312" -> (31.2, 1): a probability
    written as a decimal counts with two fewer decimals, as a percentage.
    """
    found = []
    for match in PERCENT.finditer(text):
        number = match.group(1)
        decimals = len(number.split(".")[1]) if "." in number else 0
        found.append((float(number), decimals))
    for match in DECIMAL.finditer(text):
        digits = match.group(1)
        found.append((float("0." + digits) * 100, max(0, len(digits) - 2)))
    return found


@dataclass
class NumberCheck:
    """What check_numbers() found in an answer.

    traced    the shares of the answer that a tool result of this run gave
    invented  the shares no tool result gave: invented numbers
    """

    traced: list[str] = field(default_factory=list)
    invented: list[str] = field(default_factory=list)


def check_numbers(answer: str, tool_texts: list[str], probabilities: list[float],
                  question: str = "") -> NumberCheck:  # fmt: skip
    """Check, by code, that every share in the answer came from a tool of this run.

    In:  the final answer; the text of every tool result of the run; every probability the
         prediction tool showed the model; the question (a share the user wrote is allowed).
    Out: a NumberCheck. A share of the answer is traced when, at the precision it is written,
         it equals a share in a tool result or the question, or a probability shown (0.31234
         may be written 31.2%, 31%, 0.31 or 0.312: each is that number, rounded). Anything
         else is invented: the model wrote a share that no tool gave it.
    """
    known = [p * 100 for p in probabilities]
    for text in [*tool_texts, question]:
        known += [value for value, _ in shares_in(text)]
    check = NumberCheck()
    for value, decimals in shares_in(answer):
        tolerance = 0.5 * 10**-decimals + 1e-9  # what rounding to that many decimals can move
        shown = f"{value:.{decimals}f}%"
        if any(abs(value - one) <= tolerance for one in known):
            check.traced.append(shown)
        else:
            check.invented.append(shown)
    return check
