"""Seven Orbit tools, each written two ways: a poor description and a good one.

Not run on its own: measure.py and questions.py import it. Read it to see the two versions
of every tool side by side.

What this file does:
    1. It writes seven Python functions that do real work on Orbit's data (the handbook files
       and the shop's database, read only, through run_sql() of 'A safe SQL tool'):
         search_handbook     keyword search in the handbook (docs/handbook/)
         order_status        the status and dates of one order
         order_items         what one order contained: categories, prices, delivery fee
         days_between        the days from one date to another
         late_delivery_rate  the share of deliveries of one month that came late
         count_orders        how many orders were bought in one month (with one status)
         category_sales      items sold and revenue of one product category in one month
    2. For each tool it keeps two versions of everything the model reads: a poor one and a
       good one, split into five separate FACTORS, so that each change can be switched on or
       off on its own (an ablation, measure.py --descriptions):
         names         clear tool and argument names (search_handbook, order_id) instead of
                       vague ones (search, id)
         descriptions  what the tool does, when to use it, when NOT to use it, and what comes
                       back, instead of two words ("Gets order data.")
         params        a description of each argument with its format and an example
                       ("as YYYY-MM, such as 2018-03") instead of one word ("month")
         enums         a fixed list of allowed values for the arguments that have one (the
                       27 state codes, the 8 order statuses, the 71 categories), instead of
                       free text
         lean          only the arguments the tool needs, with the "required" list, instead
                       of extra optional knobs (format, verbose, ...) and no "required" list
    3. build_tools(good) makes the seven Tool objects (src/orbit/agent/tools.py) for one set
       of switched-on factors. The Python function under a tool is always the same: a poor
       name or a vague argument name is translated back to the real one before the call, and
       the extra knobs are dropped. Only what the model READS changes.

Words used below:
    tool         a function the model may ask our program to run, with a name, a description
                 and a JSON schema of its arguments ('Function calling')
    tool schema  the JSON schema of a tool's arguments: names, types, allowed values, meanings
    enum         short for enumeration: a fixed list of the values an argument may take, such
                 as ["SP", "RJ", ...]; with an enum in the schema the model sees every allowed
                 value, and check_arguments() refuses any other
    required     the list of arguments that must be given in every call
    factor       one of the five changes above, measured on its own
    ablation     a test that removes (or adds) one part at a time to see what each part is worth

The errors that the functions return are the same, short and plain, whatever the version:
how good an error message should be is the topic of 'When tools fail', not of this lab.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date

from orbit.agent.tools import Tool, result_text
from orbit.retrieval.handbook import load_handbook
from orbit.retrieval.keyword_search import keyword_search
from orbit.text_to_sql.safe_sql import run_sql

PAGES = load_handbook()  # the handbook pages, read once

FACTORS = ("names", "descriptions", "params", "enums", "lean")

# The 27 states of Brazil as two-letter codes (the shop's customers.customer_state).
STATES = [
    "AC", "AL", "AM", "AP", "BA", "CE", "DF", "ES", "GO", "MA", "MG", "MS", "MT", "PA",
    "PB", "PE", "PI", "PR", "RJ", "RN", "RO", "RR", "RS", "SC", "SE", "SP", "TO",
]  # fmt: skip

# The 8 values of orders.order_status in the shop's data, in its own spelling ("canceled").
STATUSES = [
    "delivered", "shipped", "canceled", "unavailable", "invoiced", "processing", "created",
    "approved",
]  # fmt: skip


def load_categories() -> list[str]:
    """The 71 product categories in English, from the table category_translation."""
    result = run_sql(
        "SELECT product_category_name_english FROM category_translation ORDER BY 1", limit=200
    )
    return [row[0] for row in result.rows]


CATEGORIES = load_categories()

# ------------------------------------------------------------------ 1. the real functions

HEX32 = re.compile(r"[0-9a-f]{32}")  # an order id: 32 characters, 0-9 and a-f
MONTH = re.compile(r"\d{4}-\d{2}")  # a month as YYYY-MM


def search_handbook(query: str) -> dict:
    """Keyword search in the handbook; the two best pages, whole."""
    hits = keyword_search(query, PAGES, k=2)
    return {"pages": [{"page": hit.page.name, "text": hit.page.text} for hit in hits]}


def order_status(order_id: str) -> dict:
    """The status and dates of one order, or an error."""
    # The id goes into SQL text, so it must be exactly 32 hexadecimal characters first.
    if not HEX32.fullmatch(order_id):
        return {"error": f"No order with the id {order_id!r}."}
    result = run_sql(
        "SELECT order_status, order_purchase_timestamp, order_estimated_delivery_date, "
        f"order_delivered_customer_date FROM orders WHERE order_id = '{order_id}'"
    )
    if not result.ok or not result.rows:
        return {"error": f"No order with the id {order_id!r}."}
    return dict(zip(["status", "bought", "promised", "delivered"], result.rows[0], strict=True))


def order_items(order_id: str) -> dict:
    """The items of one order (category, price, freight, seller) and the totals."""
    if not HEX32.fullmatch(order_id):
        return {"error": f"No order with the id {order_id!r}."}
    result = run_sql(
        "SELECT t.product_category_name_english, i.price, i.freight_value, i.seller_id "
        "FROM order_items i JOIN products p ON p.product_id = i.product_id "
        "LEFT JOIN category_translation t ON t.product_category_name = p.product_category_name "
        f"WHERE i.order_id = '{order_id}' ORDER BY i.order_item_id"
    )
    if not result.ok or not result.rows:
        return {"error": f"No order with the id {order_id!r}."}
    items = [
        {"category": cat, "price": float(price), "freight": float(freight), "seller_id": seller}
        for cat, price, freight, seller in result.rows
    ]
    return {
        "items": items,
        "number_of_items": len(items),
        "items_total": round(sum(item["price"] for item in items), 2),
        "freight_total": round(sum(item["freight"] for item in items), 2),
    }


def days_between(start: str, end: str) -> int | dict:
    """The days from start to end (end minus start); both dates as YYYY-MM-DD."""
    try:
        return (date.fromisoformat(end) - date.fromisoformat(start)).days
    except ValueError:
        return {"error": f"Cannot read the dates {start!r} and {end!r}."}


def late_delivery_rate(month: str, state: str | None = None) -> dict:
    """The late delivery rate of one month of DELIVERY, for Brazil or one customer state.

    The handbook's definition (definitions-of-numbers.md): a delivered order is late when its
    delivery DATE is after its estimated delivery date; the rate is counted in the month of
    the delivery.
    """
    if not MONTH.fullmatch(month):
        return {"error": f"Unknown month {month!r}."}
    if state is not None and state not in STATES:
        return {"error": f"Unknown state {state!r}."}
    where = f"AND c.customer_state = '{state}'" if state else ""
    result = run_sql(
        "SELECT count(*), count(*) FILTER (WHERE o.order_delivered_customer_date::date > "
        "o.order_estimated_delivery_date::date) FROM orders o "
        "JOIN customers c ON c.customer_id = o.customer_id "
        "WHERE o.order_status = 'delivered' AND o.order_delivered_customer_date IS NOT NULL "
        f"AND to_char(o.order_delivered_customer_date, 'YYYY-MM') = '{month}' {where}"
    )
    delivered, late = result.rows[0]
    if not delivered:
        return {"error": f"No deliveries in {month!r}."}
    return {
        "month": month,
        "state": state or "all of Brazil",
        "delivered_orders": delivered,
        "late_orders": late,
        "late_percent": round(100 * late / delivered, 1),
    }


def count_orders(month: str, status: str | None = None) -> dict:
    """How many orders were bought in one month, all of them or with one status."""
    if not MONTH.fullmatch(month):
        return {"error": f"Unknown month {month!r}."}
    if status is not None and status not in STATUSES:
        return {"error": f"Unknown status {status!r}."}
    where = f"AND order_status = '{status}'" if status else ""
    result = run_sql(
        "SELECT count(*) FROM orders "
        f"WHERE to_char(order_purchase_timestamp, 'YYYY-MM') = '{month}' {where}"
    )
    return {"month": month, "status": status or "any", "orders": result.rows[0][0]}


def category_sales(category: str, month: str) -> dict:
    """Items sold and revenue (sum of item prices, in reais) of one category in one month."""
    if category not in CATEGORIES:
        return {"error": f"Unknown category {category!r}."}
    if not MONTH.fullmatch(month):
        return {"error": f"Unknown month {month!r}."}
    result = run_sql(
        "SELECT count(*), coalesce(sum(i.price), 0) FROM order_items i "
        "JOIN orders o ON o.order_id = i.order_id "
        "JOIN products p ON p.product_id = i.product_id "
        "JOIN category_translation t ON t.product_category_name = p.product_category_name "
        f"WHERE t.product_category_name_english = '{category}' "
        f"AND to_char(o.order_purchase_timestamp, 'YYYY-MM') = '{month}'"
    )
    items, revenue = result.rows[0]
    return {
        "category": category,
        "month": month,
        "items_sold": items,
        "revenue_brl": round(float(revenue), 2),
    }


# ------------------------------------------------------------------ 2. what the model reads


@dataclass(frozen=True)
class Param:
    """One argument of a tool, in its poor and its good version.

    name       the real name, used by the Python function (and the good version)
    poor_name  the vague name of the poor version
    kind       the JSON type: "string" or "integer"
    good_doc   the good description: meaning, format, example
    poor_doc   the poor description: one word (or "" for none)
    enum       the allowed values, if the argument has a fixed list (else None)
    required   must the argument be given?
    """

    name: str
    poor_name: str
    kind: str
    good_doc: str
    poor_doc: str
    enum: list | None = None
    required: bool = True


@dataclass(frozen=True)
class ToolDef:
    """One tool, in its poor and its good version, with the function that does the work."""

    name: str
    poor_name: str
    good_doc: str
    poor_doc: str
    params: list[Param]
    noise: dict = field(default_factory=dict)  # the extra optional knobs of the poor version
    function: Callable = print


MONTH_DOC = "the month as YYYY-MM, such as 2018-03 for March 2018"
ORDER_ID_DOC = (
    "the order's id: exactly 32 characters, digits 0-9 and letters a-f, such as "
    "00010242fe8c5a6d1ba2dd792cb16214 (an order id, not a customer or seller id)"
)

TOOL_DEFS = [
    ToolDef(
        "search_handbook", "search",
        good_doc=(
            "Search Orbit's handbook, the written rules for customers, sellers and staff: "
            "deliveries and what Orbit gives for late ones, returns, refunds, payments and "
            "instalments, warranty, prohibited items, Orbit Stars, gift cards. Use it for any "
            "question about a rule, a policy or a promise. Do not use it for facts about one "
            "order, or for counts and shares of orders: those are in the database tools. "
            "Returns the two best matching pages."
        ),
        poor_doc="Search.",
        params=[Param("query", "q", "string",
                      "a few words about the rule you are looking for, such as "
                      "\"late delivery compensation\"", "query")],
        noise={"max_results": {"type": "integer"}, "language": {"type": "string"}},
        function=search_handbook,
    ),
    ToolDef(
        "order_status", "get_order",
        good_doc=(
            "Look up the status and the dates of ONE order by its order id: its status, when "
            "it was bought, the promised (estimated) delivery date and the real delivery date. "
            "Use it for 'where is my order', 'has it arrived', 'was it late', 'when was it "
            "delivered'. Not for what the order contained or cost: use order_items."
        ),
        poor_doc="Gets order data.",
        params=[Param("order_id", "id", "string", ORDER_ID_DOC, "id")],
        noise={"fields": {"type": "string"}, "include_history": {"type": "boolean"}},
        function=order_status,
    ),
    ToolDef(
        "order_items", "order_info",
        good_doc=(
            "List what ONE order contained, by its order id: for each item its product "
            "category (in English), its price and its freight (the delivery fee) in Brazilian "
            "reais, and the seller's id; plus the number of items and the totals. Use it for "
            "what an order contained, what it cost, or who sold it. Not for its status or "
            "dates: use order_status."
        ),
        poor_doc="Gets order information.",
        params=[Param("order_id", "id", "string", ORDER_ID_DOC, "id")],
        noise={"fields": {"type": "string"}, "currency": {"type": "string"}},
        function=order_items,
    ),
    ToolDef(
        "days_between", "calc",
        good_doc=(
            "Count the days from one date to another (end minus start; negative if end comes "
            "first). Use it whenever you need a number of days between two dates: never count "
            "days in your head."
        ),
        poor_doc="Calculates.",
        params=[
            Param("start", "a", "string", "the first date as YYYY-MM-DD, such as 2018-03-01",
                  "first"),
            Param("end", "b", "string", "the second date as YYYY-MM-DD, such as 2018-08-15",
                  "second"),
        ],
        noise={"unit": {"type": "string"}, "inclusive": {"type": "boolean"}},
        function=days_between,
    ),
    ToolDef(
        "late_delivery_rate", "stats",
        good_doc=(
            "The late delivery rate of one month: of the orders DELIVERED in that month, the "
            "share (in percent) that arrived after the promised date, for all of Brazil or for "
            "the customers of one state. Use it for 'what share' or 'what percent of orders "
            "were late' questions about a month. Not for one order: use order_status."
        ),
        poor_doc="Gets stats.",
        params=[
            Param("month", "period", "string", "the month of delivery as YYYY-MM, such as "
                  "2018-03 for March 2018", "month"),
            Param("state", "region", "string",
                  "the customers' state as its two-letter code, such as SP for Sao Paulo or "
                  "RJ for Rio de Janeiro; leave it out for all of Brazil", "state",
                  enum=STATES, required=False),
        ],
        noise={"group_by": {"type": "string"}, "format": {"type": "string"}},
        function=late_delivery_rate,
    ),
    ToolDef(
        "count_orders", "count",
        good_doc=(
            "Count the orders BOUGHT in one month: all of them, or only those that have one "
            "status now. Use it for 'how many orders' questions about a month. Not for shares "
            "of late deliveries: use late_delivery_rate."
        ),
        poor_doc="Counts.",
        params=[
            Param("month", "period", "string", "the month of purchase as YYYY-MM, such as "
                  "2018-03 for March 2018", "month"),
            Param("status", "kind", "string",
                  "count only the orders with this status (canceled is spelled with one l); "
                  "leave it out to count every order", "status", enum=STATUSES,
                  required=False),
        ],
        noise={"group_by": {"type": "string"}, "verbose": {"type": "boolean"}},
        function=count_orders,
    ),
    ToolDef(
        "category_sales", "sales",
        good_doc=(
            "Items sold and revenue (the sum of the item prices, in Brazilian reais) of one "
            "product category, for the orders bought in one month. Use it for questions about "
            "the sales of a kind of product. Not for one order: use order_items."
        ),
        poor_doc="Gets sales.",
        params=[
            Param("category", "cat", "string",
                  "the product category, in the shop's English spelling with underscores, "
                  "such as health_beauty or bed_bath_table", "category", enum=CATEGORIES),
            Param("month", "period", "string", "the month of purchase as YYYY-MM, such as "
                  "2018-03 for March 2018", "month"),
        ],
        noise={"group_by": {"type": "string"}, "format": {"type": "string"}},
        function=category_sales,
    ),
]  # fmt: skip

REAL_NAMES = [one.name for one in TOOL_DEFS]  # the seven real tools, by their good names


# ------------------------------------------------------------------ 3. one set of tools


def build_tool(one: ToolDef, good: set[str]) -> Tool:
    """Make the Tool that the model sees, for one set of switched-on factors.

    In:  the tool's two versions, and the factors that are good (a subset of FACTORS; an
         empty set is the all-poor version, set(FACTORS) the all-good one).
    Out: a Tool whose name, description and schema follow the factors, and whose function
         translates the arguments back to the real names and calls the real function.
    """

    def use(factor: str) -> bool:
        """Is this factor in its good version?"""
        return factor in good

    properties, required, renames = {}, [], {}
    for param in one.params:
        name = param.name if use("names") else param.poor_name
        renames[name] = param.name  # what the model writes -> what the function expects
        schema = {"type": param.kind}
        doc = param.good_doc if use("params") else param.poor_doc
        if doc:
            schema["description"] = doc
        if param.enum and use("enums"):
            schema["enum"] = list(param.enum)
        if not param.required:
            # May be left out, or null. A KNOWN BUG, kept as measured on the page: with an
            # enum, null is not in the list, so check_arguments() refuses "state": null (as
            # JSON schema says it must). The fix would be to add None to the enum, or to drop
            # "null" from the type. The page shows what the model did with this trap.
            schema["type"] = [param.kind, "null"]
        properties[name] = schema
        if param.required:
            required.append(name)
    parameters = {"type": "object", "properties": properties}
    if use("lean"):
        parameters["required"] = required
    else:
        properties.update(one.noise)  # extra knobs the function does not need

    def function(**arguments):
        """Translate the model's argument names to the real ones; drop the extra knobs."""
        real = {renames[key]: value for key, value in arguments.items() if key in renames}
        real = {key: value for key, value in real.items() if value is not None}
        return one.function(**real)

    name = one.name if use("names") else one.poor_name
    description = one.good_doc if use("descriptions") else one.poor_doc
    return Tool(name, description, parameters, function)


def build_tools(good: set[str]) -> list[Tool]:
    """The seven tools for one set of switched-on factors, in a fixed order."""
    return [build_tool(one, good) for one in TOOL_DEFS]


def real_name(tool_name: str) -> str:
    """The good name of a tool from either of its names (search -> search_handbook)."""
    for one in TOOL_DEFS:
        if tool_name in (one.name, one.poor_name):
            return one.name
    return tool_name


def real_arguments(tool_name: str, arguments: dict) -> dict:
    """The arguments under their real names (q -> query, id -> order_id, ...).
    Unknown names (extra knobs, invented ones) are kept as they are."""
    for one in TOOL_DEFS:
        if tool_name in (one.name, one.poor_name):
            renames = {param.poor_name: param.name for param in one.params}
            return {renames.get(key, key): value for key, value in arguments.items()}
    return arguments


def param_names(tool_name: str) -> set[str]:
    """The real argument names of a tool, by its good name (order_status -> {"order_id"})."""
    for one in TOOL_DEFS:
        if one.name == tool_name:
            return {param.name for param in one.params}
    return set()


def run_real(tool_name: str, **arguments) -> str:
    """Run a real tool by its good name with real arguments; the result as text (for
    questions.py, which works out the expected answers with the same functions)."""
    one = next(one for one in TOOL_DEFS if one.name == tool_name)
    return result_text(one.function(**arguments))
