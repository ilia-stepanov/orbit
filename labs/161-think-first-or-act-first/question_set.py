"""The 32 questions of 'Think first or act first?': easy, multi-step and long chains.

Run it from the project folder (it reads the shop's database, read only):

    uv run python labs/161-think-first-or-act-first/question_set.py

What this file does:
    1. It takes 20 questions of 'Workflow or agent?' (labs/157-workflow-or-agent/questions.py,
       whose numbers were all checked in the database there), in two groups:
         easy   10  one tool call or none: an order's status or date, one rule of the
                    handbook, a greeting, a percentage
         multi  10  three or four calls that build on each other: a late order (look it up,
                    count the days late, read the reward in the handbook), and five "open"
                    questions with two or three orders or a date to compare
    2. It adds 12 HARD questions: chains of 2, 3 and 4 orders (four of each length), the
       chain questions of 'Knowing when to stop'. "Start with the date 2018-01-01; for each
       order, add the days from its purchase to its delivery; what is the final date?"
       Each order needs about three calls (look it up, count the days, move the date), and
       each call needs the result of the one before: 6, 9 and 12 calls in a row.
    3. Run as a script, it prints the chain questions and their right final dates, computed
       from the database (read only, as the account orbit_reader of 'A safe SQL tool').

Words used below:
    fact     a piece of text that a right answer must contain, in lower case. A fact is a list
             of spellings, and any one of them counts: ["shipped", "on its way"].
    chain    calls that must come one after another, because each needs the result of the one
             before
    hop      one order of a chain question: look it up, count its days, move the date
"""

import sys
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # the project folder
# The questions of 'Workflow or agent?' and the chain question of 'Knowing when to stop'
# live in other folders: put those folders on Python's search path.
sys.path.insert(0, str(ROOT / "labs" / "157-workflow-or-agent"))
sys.path.insert(0, str(ROOT / "scripts"))

from questions import QUESTIONS as QUESTIONS_157  # after the path is set

EASY = ["order-01", "order-02", "order-03", "order-04", "handbook-01", "handbook-02",
        "handbook-03", "handbook-04", "none-01", "none-02"]  # fmt: skip
MULTI = ["late-01", "late-04", "late-05", "late-08", "late-11", "open-01", "open-02",
         "open-03", "open-04", "open-05"]  # fmt: skip
CHAIN_LENGTHS = [2, 3, 4]
CHAINS_PER_LENGTH = 4
START = date(2018, 1, 1)
# Orders 400 to 435 of the delivered ones, sorted by id: a fixed choice, and different from
# the orders 'Knowing when to stop' used (from 200 on).
CHAIN_SQL = (
    "SELECT order_id, order_purchase_timestamp::date, order_delivered_customer_date::date "
    "FROM orders WHERE order_status = 'delivered' AND order_delivered_customer_date IS NOT NULL "
    "ORDER BY order_id LIMIT {limit} OFFSET 400"
)


@dataclass
class Item:
    """One question of this lab.

    id      a short name: the id of 'Workflow or agent?' ("late-04") or "chain3-2" (the second
            chain of three orders)
    group   "easy", "multi" or "hard"
    text    the question
    facts   what a right answer must contain (a list of facts, each a list of spellings)
    wrong   spellings that make an answer wrong even when every fact is there (a promise the
            rules do not give)
    truth   for a chain: the right date after each hop (the last one is the answer)
    """

    id: str
    group: str
    text: str
    facts: list[list[str]] = field(default_factory=list)
    wrong: list[str] = field(default_factory=list)
    truth: list[str] = field(default_factory=list)


def date_spellings(day: str) -> list[str]:
    """The ways an answer may write a date: "2018-03-05", "March 5, 2018", "5 March 2018"."""
    value = date.fromisoformat(day)
    month = value.strftime("%B").lower()
    return [day, f"{month} {value.day}, {value.year}", f"{value.day} {month} {value.year}"]


def chain_question(orders) -> tuple[str, list[str]]:
    """The question for a chain of orders, and the right date after each hop.

    The same wording as in 'Knowing when to stop' (scripts/agent_limits_demo.py)."""
    ids = ", ".join(order[0] for order in orders)
    text = (
        f"Start with the date {START}. Then, for each of these orders, one after the other: "
        "look up the order, count the days from its purchase to its delivery, and move the "
        f"current date forward by that many days. Orders: {ids}. What is the final date?"
    )
    current, truth = START, []
    for _, bought, delivered in orders:
        current += timedelta(days=(delivered - bought).days)  # the days of this order
        truth.append(current.isoformat())
    return text, truth


def chains(rows) -> list[Item]:
    """The 12 chain questions, made from the order rows (id, bought, delivered)."""
    items = []
    for length in CHAIN_LENGTHS:
        for number in range(1, CHAINS_PER_LENGTH + 1):
            orders, rows = rows[:length], rows[length:]
            text, truth = chain_question(orders)
            items.append(Item(f"chain{length}-{number}", "hard", text,
                              [date_spellings(truth[-1])], truth=truth))  # fmt: skip
    return items


def chain_rows() -> list:
    """The orders of the chains, read once from the database (read only)."""
    from orbit.text_to_sql.safe_sql import run_sql  # here: only the chains need the database

    needed = sum(CHAIN_LENGTHS) * CHAINS_PER_LENGTH
    result = run_sql(CHAIN_SQL.format(limit=needed))
    assert result.ok and len(result.rows) == needed, result.error
    return result.rows


def load() -> list[Item]:
    """All 32 questions: 10 easy, 10 multi-step, 12 chains."""
    by_id = {question.id: question for question in QUESTIONS_157}
    items = []
    for group, ids in (("easy", EASY), ("multi", MULTI)):
        for question_id in ids:
            old = by_id[question_id]
            items.append(Item(old.id, group, old.text, old.facts, old.wrong))
    return items + chains(chain_rows())


def plain(answer: str | None) -> str:
    """The answer in lower case, without Markdown marks ("**12 days**" -> "12 days")."""
    return (answer or "").lower().replace("*", "").replace("`", "")


def is_right(answer: str | None, item: Item) -> bool | None:
    """Right = one spelling of every fact is in the answer, and no wrong promise is (the rule
    of 'Workflow or agent?'). None: nothing to check (a greeting)."""
    if not item.facts:
        return None
    text = plain(answer)
    found = all(any(spelling in text for spelling in fact) for fact in item.facts)
    return found and not any(bad in text for bad in item.wrong)


def main() -> None:
    """Print the question set: how many of each group, and every chain with its truth."""
    items = load()
    for group in ("easy", "multi", "hard"):
        print(f"{group}: {sum(item.group == group for item in items)} questions")
    for item in items:
        if item.group == "hard":
            print(f"  {item.id}: dates after each hop {item.truth}")


if __name__ == "__main__":
    main()
