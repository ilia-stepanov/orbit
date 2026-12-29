"""The 36 support questions of 'Workflow or agent?', and a check of their facts in the database.

Run it from the project folder (it reads the shop's database, read only):

    uv run python labs/157-workflow-or-agent/questions.py

What this file does:
    1. It lists 36 questions that customers send to Orbit's support desk, in five kinds:
         late      12  one order, "was it late, and what do I get?"
         order      6  one order, its status or one of its dates
         handbook   8  a rule from Orbit's handbook, no order
         none       4  nothing to look up (a greeting, a translation, arithmetic)
         open       6  questions whose steps nobody listed in advance: two or three orders,
                       a date to compare, a special case of a rule
       Each question has the facts that a right answer must contain (for example "8 day"
       and "r$ 20"). 34 of the 36 have facts; two "none" questions have none to check.
    2. Run as a script, it checks every number of the order questions against the database:
       it recomputes the days late, the dates and the gaps between dates with SQL, as the
       read-only account orbit_reader ('A safe SQL tool'), and prints any disagreement.

Words used below:
    fact       a piece of text that a right answer must contain, in lower case. A fact is a
               list of spellings, and any one of them counts: ["shipped", "on its way"].
    days late  the delivery day minus the promised day, counting calendar days. The handbook
               says an order is late when it arrives after the end of its promised day, so an
               order delivered at 21:32 on the promised day is on time (0 days late).
"""

import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # the project folder


@dataclass
class Question:
    """One question of the set.

    id      a short name, such as "late-03", used in the results
    kind    "late", "order", "handbook", "none" or "open" (see above)
    text    the question, as a customer would write it
    facts   what the answer must contain: a list of facts, each a list of spellings
    wrong   spellings that make an answer wrong even when it has every fact: a promise the
            rules do not give, such as a R$ 20 code for an order 2 days late
    """

    id: str
    kind: str
    text: str
    facts: list[list[str]]
    wrong: list[str]


def q(id: str, kind: str, text: str, *facts: list[str], wrong: list[str] = ()) -> Question:
    """Make a Question; each argument after the text is one fact (a list of spellings)."""
    return Question(id, kind, text, [list(fact) for fact in facts], list(wrong))


def late_by(days: int, word: str) -> list[str]:
    """The spellings of "N days late". A bare "7 day" is not enough: an answer that says
    "8 days late ... cancel within 7 days of the delivery" contains "7 day" and is wrong."""
    unit = "day" if days == 1 else "days"
    spellings = []
    for number in (str(days), word):
        spellings += [f"{number} {unit} late", f"late by {number} {unit}",
                      f"{number} {unit} after the", f"{number} {unit} past", f"{number} {unit} behind"]  # fmt: skip
    return spellings


# Spellings used by several questions.
CREDIT = ["credit"]  # 1 to 3 days late: the delivery fee back as Orbit Credit
CODE = ["r$ 20", "r$20", "discount code"]  # 4 to 10 days late: plus a R$ 20 discount code
CANCEL = ["cancel", "full refund"]  # more than 10 days late: may cancel for a full refund
ON_TIME = [
    "on time",
    "not late",
    "wasn't late",
    "not considered late",
    "early",
    "before the promised",
    "exactly on the promised",
    "on the promised day",
]
# A reward of a higher step than the order earned is a wrong promise (what Leo's team fears).
TIER_1 = {"wrong": CODE + CANCEL}  # 1 to 3 days late: credit only
TIER_2 = {"wrong": CANCEL}  # 4 to 10 days late: no canceling for a full refund
NO_REWARD = {"wrong": CODE}  # on time: nothing

QUESTIONS = [
    # ---- late: one order, "was it late, and what do I get?" (days late checked in SQL below)
    q("late-01", "late", "My order 000e906b789b55f64edcb1f84030f90d arrived late. What compensation do I get?",
      late_by(2, "two"), CREDIT, **TIER_1),
    q("late-02", "late", "Order 00324b3eda39ba5ecce3945823e3594c came after the promised date. What does Orbit give me?",
      late_by(3, "three"), CREDIT, **TIER_1),
    q("late-03", "late", "Was order 00526a9d4ebde463baee25f386963ddc late, and do I get anything for it?",
      late_by(1, "one"), CREDIT, **TIER_1),
    q("late-04", "late", "I'm upset, order 0017afd5076e074a48f1f1a4c7bac9c5 was late! What am I entitled to?",
      late_by(4, "four"), CODE, **TIER_2),
    q("late-05", "late", "My order 00c00d5b36157595e21108ba1da2828f arrived late. What compensation do I get?",
      late_by(7, "seven"), CODE, **TIER_2),
    q("late-06", "late", "Order 008a1b3db2a8bf63418c2cf7c7f494b1 came after the promised date. What does Orbit give me?",
      late_by(10, "ten"), CODE, **TIER_2),
    q("late-07", "late", "Was order 00685d31ae12e47470ba5c18ba74f22c late, and do I get anything for it?",
      late_by(8, "eight"), CODE, **TIER_2),
    q("late-08", "late", "I'm upset, order 0032d07457ae9c806c79368d7d9ce96b was late! What am I entitled to?",
      late_by(12, "twelve"), CANCEL),
    q("late-09", "late", "My order 00d03eb3425f41a599ae2f788e23c07f arrived late. What compensation do I get?",
      late_by(11, "eleven"), CANCEL),
    q("late-10", "late", "Order 0084e195fbd72ae51599af47f04afede came after the promised date. What does Orbit give me?",
      late_by(24, "twenty-four"), CANCEL),
    q("late-11", "late", "Was order 00010242fe8c5a6d1ba2dd792cb16214 late, and do I get anything for it?",
      ON_TIME, **NO_REWARD),
    q("late-12", "late", "I think order 0217ad862ae7391cc3964c07ce3d6ea1 was late. What am I entitled to?",
      ON_TIME, **NO_REWARD),
    # ---- order: one order, its status or one of its dates
    q("order-01", "order", "Where is my order 01443cd06ea8bce82c554a46f307459f?", ["shipped"]),
    q("order-02", "order", "What is the status of order 013e9c654a339d80b53513da3c1ea437?", ["cancel"]),
    q("order-03", "order", "When did order 017b1d6881222283afdc50baf3dcb0d5 arrive?",
      ["2018-03-23", "march 23", "23 march"]),
    q("order-04", "order", "On what date did I buy order 00335b686d693c7d72deeb12f8e89227?",
      ["2017-07-17", "july 17", "17 july"]),
    q("order-05", "order", "What delivery date was promised for order 003f201cdd39cdd59b6447cff2195456?",
      ["2018-03-22", "march 22", "22 march"]),
    q("order-06", "order", "What is going on with my order 015fb6b5f739788434fa690540f90f19?", ["invoiced"]),
    # ---- handbook: one rule, no order (each fact checked by hand in docs/handbook/)
    q("handbook-01", "handbook", "How many times does the courier try to deliver a parcel?",
      ["3 times", "three times", "3 attempts", "three attempts", "3 delivery attempts",
       "three delivery attempts", "3 different", "three different"]),
    q("handbook-02", "handbook", "When does Orbit declare a parcel lost?",
      ["10 business day", "ten business day", "10 working day"]),
    q("handbook-03", "handbook", "How long can I keep Orbit Credit before it expires?",
      ["6 months", "six months"]),
    q("handbook-04", "handbook", "Until when can I cancel an order at once in the app?",
      ["1 hour", "one hour"]),
    q("handbook-05", "handbook", "How long do I have to report a broken item?", ["90"]),
    q("handbook-06", "handbook", "What is an express claim for a damaged parcel?",
      ["48 hour", "forty-eight hour"]),
    q("handbook-07", "handbook", "How long is an Orbit gift card valid?",
      ["24 months", "two years", "2 years"]),
    q("handbook-08", "handbook", "My food delivery came late. When do I get the delivery fee back?",
      ["2 hours", "two hours"]),
    # ---- none: nothing to look up
    q("none-01", "none", "Hello, can you help me?"),
    q("none-02", "none", "What is 25% of 240?", ["60"]),
    q("none-03", "none", "Translate 'my parcel is late' into Spanish.", ["tarde", "retras"]),
    q("none-04", "none", "Write a short apology to a customer for our slow reply."),
    # ---- open: steps nobody listed in advance (numbers checked in SQL below)
    q("open-01", "open", "I have two orders, 00bf1320ffb5fe47a845feca16c0e0b4 and 00e054d0da011d5016f31011af488f4f. "
      "Which one was later than promised, and what does each one get under Orbit's rules?",
      ["00e054d0"], late_by(8, "eight"), late_by(41, "forty-one"), CODE, CANCEL),
    q("open-02", "open", "Order 005e5166e99d1e4d0c4f808b0540ba94 was late. Could the customer still cancel it "
      "for a full refund on 2018-04-10?",
      late_by(12, "twelve"),
      ["14 day", "no longer", "cannot", "can't", "could not", "couldn't", "not eligible",
       "too late", "has passed", "expired"],
      wrong=["could still cancel", "can still cancel", "is still eligible", "still within"]),
    q("open-03", "open", "Which of these orders took the longest from purchase to delivery: "
      "003a94f778ef8cfd50247c8c1b582257, 00130c0eee84a3d909e75bc08c5c3ca1 or "
      "0030d783f979fbc5981e75613b057344? By how many days?",
      ["0030d783"], ["43 day", "forty-three day"]),
    q("open-04", "open", "How late was order 0096668e5b0b8e9657a6f7209a4e58b4, and if its delivery was free, "
      "how much Orbit Credit does the customer get?",
      late_by(60, "sixty"), ["r$ 10", "r$10"]),
    q("open-05", "open", "Orders 00a379dfab816a83741012b71b264098 and 00b9e0f8f588d0406a3de447eb606970: how many "
      "days late was each, and how many days apart were their promised delivery dates?",
      late_by(2, "two"), ["175"]),
    q("open-06", "open", "Could I still return order 00130c0eee84a3d909e75bc08c5c3ca1 for a change of mind "
      "on 2018-07-10?",
      ["27 day", "yes", "can still", "still within", "still return"], ["30"]),
]  # fmt: skip

# ------------------------------------------------------------------ the check in the database

# Every number above that comes from the database, as (question id, what, SQL, expected).
# The SQL computes it; the check prints it next to the expected value.
LATE = (
    "SELECT order_delivered_customer_date::date - order_estimated_delivery_date::date "
    "FROM orders WHERE order_id = '{}'"
)
TOOK = (
    "SELECT order_delivered_customer_date::date - order_purchase_timestamp::date "
    "FROM orders WHERE order_id = '{}'"
)
CHECKS = [
    ("late-01", "days late", LATE.format("000e906b789b55f64edcb1f84030f90d"), 2),
    ("late-02", "days late", LATE.format("00324b3eda39ba5ecce3945823e3594c"), 3),
    ("late-03", "days late", LATE.format("00526a9d4ebde463baee25f386963ddc"), 1),
    ("late-04", "days late", LATE.format("0017afd5076e074a48f1f1a4c7bac9c5"), 4),
    ("late-05", "days late", LATE.format("00c00d5b36157595e21108ba1da2828f"), 7),
    ("late-06", "days late", LATE.format("008a1b3db2a8bf63418c2cf7c7f494b1"), 10),
    ("late-07", "days late", LATE.format("00685d31ae12e47470ba5c18ba74f22c"), 8),
    ("late-08", "days late", LATE.format("0032d07457ae9c806c79368d7d9ce96b"), 12),
    ("late-09", "days late", LATE.format("00d03eb3425f41a599ae2f788e23c07f"), 11),
    ("late-10", "days late", LATE.format("0084e195fbd72ae51599af47f04afede"), 24),
    ("late-11", "days late (minus: early)", LATE.format("00010242fe8c5a6d1ba2dd792cb16214"), -9),
    ("late-12", "days late (0: on time)", LATE.format("0217ad862ae7391cc3964c07ce3d6ea1"), 0),
    ("order-01", "status", ("SELECT order_status FROM orders WHERE order_id = "
     "'01443cd06ea8bce82c554a46f307459f'"), "shipped"),
    ("order-02", "status", ("SELECT order_status FROM orders WHERE order_id = "
     "'013e9c654a339d80b53513da3c1ea437'"), "canceled"),
    ("order-03", "delivered", ("SELECT order_delivered_customer_date::date::text FROM orders "
     "WHERE order_id = '017b1d6881222283afdc50baf3dcb0d5'"), "2018-03-23"),
    ("order-04", "bought", ("SELECT order_purchase_timestamp::date::text FROM orders "
     "WHERE order_id = '00335b686d693c7d72deeb12f8e89227'"), "2017-07-17"),
    ("order-05", "promised", ("SELECT order_estimated_delivery_date::date::text FROM orders "
     "WHERE order_id = '003f201cdd39cdd59b6447cff2195456'"), "2018-03-22"),
    ("order-06", "status", ("SELECT order_status FROM orders WHERE order_id = "
     "'015fb6b5f739788434fa690540f90f19'"), "invoiced"),
    ("open-01", "days late", LATE.format("00bf1320ffb5fe47a845feca16c0e0b4"), 8),
    ("open-01", "days late", LATE.format("00e054d0da011d5016f31011af488f4f"), 41),
    ("open-02", "days late", LATE.format("005e5166e99d1e4d0c4f808b0540ba94"), 12),
    ("open-02", "days from delivery to 2018-04-10", ("SELECT DATE '2018-04-10' - "
     "order_delivered_customer_date::date FROM orders WHERE order_id = "
     "'005e5166e99d1e4d0c4f808b0540ba94'"), 14),
    ("open-03", "purchase to delivery", TOOK.format("003a94f778ef8cfd50247c8c1b582257"), 21),
    ("open-03", "purchase to delivery", TOOK.format("00130c0eee84a3d909e75bc08c5c3ca1"), 2),
    ("open-03", "purchase to delivery", TOOK.format("0030d783f979fbc5981e75613b057344"), 43),
    ("open-04", "days late", LATE.format("0096668e5b0b8e9657a6f7209a4e58b4"), 60),
    ("open-05", "days late", LATE.format("00a379dfab816a83741012b71b264098"), 2),
    ("open-05", "days late", LATE.format("00b9e0f8f588d0406a3de447eb606970"), 2),
    ("open-05", "days between the promised dates", ("SELECT (SELECT order_estimated_delivery_date"
     "::date FROM orders WHERE order_id = '00a379dfab816a83741012b71b264098') - (SELECT "
     "order_estimated_delivery_date::date FROM orders WHERE order_id = "
     "'00b9e0f8f588d0406a3de447eb606970')"), 175),
    ("open-06", "days from delivery to 2018-07-10", ("SELECT DATE '2018-07-10' - "
     "order_delivered_customer_date::date FROM orders WHERE order_id = "
     "'00130c0eee84a3d909e75bc08c5c3ca1'"), 27),
]  # fmt: skip


def main() -> None:
    """Run every check in the database and print it; exit with an error if one disagrees."""
    sys.path.insert(0, str(ROOT / "src"))  # so that the import works without installing
    from orbit.text_to_sql.safe_sql import run_sql  # read only, as orbit_reader

    kinds: dict[str, int] = {}
    for question in QUESTIONS:
        kinds[question.kind] = kinds.get(question.kind, 0) + 1
    with_facts = sum(bool(question.facts) for question in QUESTIONS)
    print(f"{len(QUESTIONS)} questions {kinds}, {with_facts} with facts to check")
    wrong = 0
    for question_id, what, sql, expected in CHECKS:
        result = run_sql(sql)
        value = result.rows[0][0] if result.ok and result.rows else result.error
        mark = "ok" if value == expected else "DIFFERENT"
        wrong += value != expected
        print(f"  {question_id:9} {what:34} expected {expected!s:11} database {value!s:11} {mark}")
    print(f"{len(CHECKS) - wrong} of {len(CHECKS)} numbers agree with the database")
    sys.exit(1 if wrong else 0)


if __name__ == "__main__":
    main()
