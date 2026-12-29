"""The questions of the lab, each with the tool call it needs and the fact its answer must hold.

Run it from the project folder to check every expected fact against the database (read only,
as orbit_reader) and the handbook:

    uv run python labs/160-tools-the-model-uses-correctly/questions.py

What this file does:
    1. QUESTIONS: 36 questions for the seven Orbit tools of orbit_tools.py: 5 handbook,
       5 order status, 4 order items, 4 days, 5 late delivery rate, 5 order counts,
       4 category sales, and 4 that need no tool. Each one says which call a right FIRST
       answer makes (the tool and the exact arguments), and which fact the final answer must
       contain. The questions are written the way people talk ("March 2018", "Sao Paulo",
       "cancelled"), not in the tools' formats: turning one into the other is the model's job.
    2. PARALLEL: 8 questions whose parts do not depend on each other (two orders, two states,
       an order and a rule), where one answer with several calls is right; and 4 questions
       whose second call needs the first call's result, where several calls at once is wrong.
    3. Run on its own, it works out every expected number with the real functions and prints
       it next to the number written in the question set, so a wrong expectation is caught
       before the model is measured.

Words used below:
    fact       a word or number that a right final answer must contain, such as "13.1"; a
               group of spellings counts if any one of them is in the answer
    spelling   one way to write a fact: 7544, 7,544 and 7.544 are three spellings of one number
    parallel tool calls   several tool calls in one answer of the model
    dependent  a call that needs the result of an earlier call (its arguments come from it)
"""

import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # orbit_tools.py sits next to this file

from orbit_tools import run_real


@dataclass
class Question:
    """One question.

    key     a short name, such as "rate-2"
    text    the question, as a person would ask it
    kind    the tool it needs ("handbook", "status", "items", "days", "rate", "count",
            "sales"), or "none", or "parallel" / "dependent" (the PARALLEL set)
    calls   the calls a right first answer makes: (real tool name, exact arguments); {} means
            any valid arguments (the handbook's search words). Empty: no call at all.
    facts   what the final answer must contain: groups of spellings, one of each group
    """

    key: str
    text: str
    kind: str
    calls: list[tuple[str, dict]] = field(default_factory=list)
    facts: list[list[str]] = field(default_factory=list)


def number(value) -> list[str]:
    """The spellings of a number: 7544 -> ["7544", "7,544", "7.544", "7 544"];
    96460.36 -> the same for its whole part 96460 (the model may round the cents)."""
    whole = int(value)
    text = f"{whole:,}"
    return sorted({str(whole), text, text.replace(",", "."), text.replace(",", " ")})


O1 = "00010242fe8c5a6d1ba2dd792cb16214"  # delivered 2017-09-20, promised 2017-09-29
O2 = "0030d783f979fbc5981e75613b057344"  # delivered 2018-01-06; housewares
O3 = "002f19a65a2ddd70a090297872e6d64e"  # shipped, not delivered
O4 = "001c85b5f68d2be0cb0797afc9e8ce9a"  # promised 2017-12-14, delivered 2017-12-22 (late)
O5 = "00310b0c75bb13015ec4d82d341865a4"  # canceled; promised 2018-08-29
O6 = "00018f77f2f0320c557190d7a144bdd3"  # pet_shop, freight 19.93
O7 = "000229ec398224ef6ca0657da4fc703e"  # furniture_decor, 199.00
O8 = "00e7ee1b050b8499577073aeb2a297a1"  # seller 7c67e1448b00f6e969d365cea6b010ab
O9 = "00ae7a8b4936674ebb701d4a23719a79"  # canceled
O10 = "00a99c50fdff7e36262caba33821875a"  # shipped

Q = Question
QUESTIONS = [
    # The handbook (search_handbook): any search words count, the fact must be in the answer.
    Q("book-1", "How many days does a customer have to return an item they no longer want?",
      "handbook", [("search_handbook", {})], [["30"]]),
    Q("book-2", "What does Orbit give a customer when a delivery is 1 to 3 days late?",
      "handbook", [("search_handbook", {})], [["credit"]]),
    Q("book-3", "How long is the legal warranty on electronics bought at Orbit?",
      "handbook", [("search_handbook", {})], [["90"]]),
    Q("book-4", "How many Orbit Stars do you need before you can use them?",
      "handbook", [("search_handbook", {})], [["500"]]),
    Q("book-5", "How long is an Orbit gift card valid?",
      "handbook", [("search_handbook", {})], [["24 month", "two years", "2 years"]]),
    # The status and dates of one order (order_status).
    Q("status-1", f"What is the status of order {O1}?",
      "status", [("order_status", {"order_id": O1})], [["delivered"]]),
    Q("status-2", f"When was order {O2} delivered?",
      "status", [("order_status", {"order_id": O2})],
      [["2018-01-06", "january 6", "6 january", "jan 6", "06/01/2018"]]),
    Q("status-3", f"Has order {O3} arrived yet?",
      "status", [("order_status", {"order_id": O3})],
      [["shipped", "not yet", "has not", "hasn't", "not been delivered", "not arrived"]]),
    Q("status-4", f"Was order {O4} delivered on time?",
      "status", [("order_status", {"order_id": O4})], [["late", "not on time", "after the"]]),
    Q("status-5", f"What delivery date did we promise for order {O5}?",
      "status", [("order_status", {"order_id": O5})],
      [["2018-08-29", "august 29", "29 august"]]),
    # What one order contained (order_items): overlaps order_status in the poor version.
    Q("items-1", f"What kind of product was bought in order {O2}?",
      "items", [("order_items", {"order_id": O2})], [["housewares"]]),
    Q("items-2", f"How much was the delivery fee of order {O6}?",
      "items", [("order_items", {"order_id": O6})], [["19.93", "19,93"]]),
    Q("items-3", f"What did the customer of order {O7} buy, and what was its price?",
      "items", [("order_items", {"order_id": O7})], [["furniture"], ["199"]]),
    Q("items-4", f"Which seller sold the item in order {O8}?",
      "items", [("order_items", {"order_id": O8})], [["7c67e1448b00f6e969d365cea6b010ab"]]),
    # Days between two dates (days_between), dates written the way people write them.
    Q("days-1", "How many days are there from March 1 to August 15, 2018?",
      "days", [("days_between", {"start": "2018-03-01", "end": "2018-08-15"})], [["167"]]),
    Q("days-2", "How many days passed from Black Friday 2017 (November 24) to Christmas Day "
      "2017?", "days", [("days_between", {"start": "2017-11-24", "end": "2017-12-25"})],
      [["31"]]),
    Q("days-3", "An order was placed on 3 June 2018 and arrived on 21 June 2018. How many days "
      "did it take?", "days", [("days_between", {"start": "2018-06-03", "end": "2018-06-21"})],
      [["18 day", "eighteen day"]]),
    Q("days-4", "How many days are there between 14/12/2017 and 22/12/2017?",
      "days", [("days_between", {"start": "2017-12-14", "end": "2017-12-22"})], [["8 day", "eight day"]]),
    # The late delivery rate of a month (late_delivery_rate), states by their full names.
    Q("rate-1", "What share of the orders delivered in March 2018 arrived late?",
      "rate", [("late_delivery_rate", {"month": "2018-03"})], [["13.1"]]),
    Q("rate-2", "What percent of the deliveries to customers in Sao Paulo in August 2018 were "
      "late?", "rate", [("late_delivery_rate", {"month": "2018-08", "state": "SP"})],
      [["9.3"]]),
    Q("rate-3", "In Rio de Janeiro, how many percent of the orders delivered in February 2018 "
      "came after the promised date?",
      "rate", [("late_delivery_rate", {"month": "2018-02", "state": "RJ"})], [["12.4"]]),
    Q("rate-4", "How often were deliveries to Bahia late in November 2017?",
      "rate", [("late_delivery_rate", {"month": "2017-11", "state": "BA"})], [["10.5"]]),
    Q("rate-5", "Late delivery rate for customers in Minas Gerais, May 2018?",
      "rate", [("late_delivery_rate", {"month": "2018-05", "state": "MG"})], [["2.2"]]),
    # Order counts of a month (count_orders), statuses in everyday words.
    Q("count-1", "How many orders were cancelled in January 2018?",
      "count", [("count_orders", {"month": "2018-01", "status": "canceled"})], [["34"]]),
    Q("count-2", "How many orders were bought in November 2017?",
      "count", [("count_orders", {"month": "2017-11"})], [number(7544)]),
    Q("count-3", "How many orders bought in June 2018 are still on their way to the customer?",
      "count", [("count_orders", {"month": "2018-06", "status": "shipped"})], [["43"]]),
    Q("count-4", "How many of the orders placed in August 2018 have been delivered?",
      "count", [("count_orders", {"month": "2018-08", "status": "delivered"})],
      [number(6351)]),
    Q("count-5", "How many orders from April 2018 could not be filled because the product was "
      "unavailable?", "count", [("count_orders", {"month": "2018-04", "status": "unavailable"})],
      [["5 order", "five", "**5**", "were 5", "was 5", "is 5"]]),
    # Sales of a category in a month (category_sales), categories in everyday words.
    Q("sales-1", "How many health and beauty items did we sell in May 2018?",
      "sales", [("category_sales", {"category": "health_beauty", "month": "2018-05"})],
      [["770"]]),
    Q("sales-2", "How much revenue did watches bring in March 2018?",
      "sales", [("category_sales", {"category": "watches_gifts", "month": "2018-03"})],
      [number(97861.08)]),
    Q("sales-3", "How many computer accessories were sold in January 2018?",
      "sales", [("category_sales", {"category": "computers_accessories", "month": "2018-01"})],
      [["707"]]),
    Q("sales-4", "What were the sales of bed, bath and table products in November 2017?",
      "sales", [("category_sales", {"category": "bed_bath_table", "month": "2017-11"})],
      [number(89412.54) + ["975"]]),
    # No tool needed.
    Q("none-1", "Hi! Who are you?", "none"),
    Q("none-2", "What is 15% of 80?", "none", facts=[["12"]]),
    Q("none-3", "Translate 'thank you for your order' into Portuguese.", "none",
      facts=[["obrigad"]]),
    Q("none-4", "Write one friendly sentence to welcome a new seller to Orbit.", "none"),
]  # fmt: skip

PARALLEL = [
    # Independent parts: all the calls can go out in the first answer.
    Q("par-1", f"What are the statuses of orders {O9} and {O10}?", "parallel",
      [("order_status", {"order_id": O9}), ("order_status", {"order_id": O10})],
      [["cancel"], ["shipped"]]),
    Q("par-2", f"Have orders {O1}, {O3} and {O5} been delivered?", "parallel",
      [("order_status", {"order_id": O1}), ("order_status", {"order_id": O3}),
       ("order_status", {"order_id": O5})], [["delivered"], ["shipped", "not"], ["cancel"]]),
    Q("par-3", "What share of the deliveries of August 2018 were late in Sao Paulo, and in Rio "
      "de Janeiro?", "parallel",
      [("late_delivery_rate", {"month": "2018-08", "state": "SP"}),
       ("late_delivery_rate", {"month": "2018-08", "state": "RJ"})], [["9.3"], ["5.3"]]),
    Q("par-4", "How many orders were canceled in January 2018, and how many in February 2018?",
      "parallel",
      [("count_orders", {"month": "2018-01", "status": "canceled"}),
       ("count_orders", {"month": "2018-02", "status": "canceled"})], [["34"], ["73"]]),
    Q("par-5", "How many days are there from 2018-01-01 to 2018-03-01, and from 2018-03-01 to "
      "2018-05-01?", "parallel",
      [("days_between", {"start": "2018-01-01", "end": "2018-03-01"}),
       ("days_between", {"start": "2018-03-01", "end": "2018-05-01"})], [["59"], ["61"]]),
    Q("par-6", f"What is the status of order {O6}, and how many days does a customer have to "
      "return an item after a change of mind?", "parallel",
      [("order_status", {"order_id": O6}), ("search_handbook", {})],
      [["delivered"], ["30"]]),
    Q("par-7", "Compare the late delivery rate of all of Brazil in March 2018 with April 2018.",
      "parallel",
      [("late_delivery_rate", {"month": "2018-03"}), ("late_delivery_rate", {"month": "2018-04"})],
      [["13.1"], ["17.1"]]),
    Q("par-8", f"What did order {O7} contain, and has it been delivered?", "parallel",
      [("order_items", {"order_id": O7}), ("order_status", {"order_id": O7})],
      [["furniture"], ["delivered"]]),
    # Dependent parts: the second call needs what the first one returns.
    Q("dep-1", f"How many days late was order {O4}?", "dependent",
      [("order_status", {"order_id": O4})], [["8 day", "eight day"]]),
    Q("dep-2", f"How many days did order {O2} take from purchase to delivery?", "dependent",
      [("order_status", {"order_id": O2})], [["43 day", "forty-three"]]),
    Q("dep-3", f"What share of all deliveries were late in the month in which order {O2} was "
      "delivered?", "dependent", [("order_status", {"order_id": O2})], [["late_2018_01"]]),
    Q("dep-4", f"How many items of the same category as order {O7} were sold in the month that "
      "order was bought?", "dependent", [("order_items", {"order_id": O7})],
      [["sales_furniture_2018_01"]]),
]  # fmt: skip


def fill_computed_facts() -> None:
    """Two dependent questions have facts that are easier to compute than to type: replace
    their placeholders with the numbers from the real functions."""
    import json

    rate = json.loads(run_real("late_delivery_rate", month="2018-01"))
    sales = json.loads(run_real("category_sales", category="furniture_decor", month="2018-01"))
    for question in PARALLEL:
        if question.facts == [["late_2018_01"]]:
            question.facts = [[str(rate["late_percent"])]]
        if question.facts == [["sales_furniture_2018_01"]]:
            question.facts = [number(sales["items_sold"])]


fill_computed_facts()


def check() -> None:
    """Run every expected call with the real function and print its result next to the
    facts, so that a wrong expectation is visible (read the two columns)."""
    for question in QUESTIONS + PARALLEL:
        results = []
        for name, arguments in question.calls:
            if name == "search_handbook":
                arguments = {"query": question.text}  # any search: show which page comes first
                pages = __import__("json").loads(run_real(name, **arguments))["pages"]
                results.append(pages[0]["page"] if pages else "no page")
            else:
                results.append(run_real(name, **arguments)[:150])
        facts = " | ".join("/".join(group[:3]) for group in question.facts) or "-"
        print(f"{question.key:9} facts: {facts}")
        for result in results:
            print(f"          {result}")
    kinds: dict[str, int] = {}
    for question in QUESTIONS + PARALLEL:
        kinds[question.kind] = kinds.get(question.kind, 0) + 1
    print(f"{len(QUESTIONS)} questions + {len(PARALLEL)} parallel/dependent: {kinds}")


if __name__ == "__main__":
    check()
