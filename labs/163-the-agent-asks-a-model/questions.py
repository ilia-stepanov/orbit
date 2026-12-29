"""The questions of 'The agent asks a model', with what a right reply must hold.

Run it from the project folder, with the prediction service running ('A prediction service';
the lab used port 8263), to check every expected number against the database (read only, as
orbit_reader) and against a direct call to the service:

    uv run python labs/163-the-agent-asks-a-model/questions.py --service http://127.0.0.1:8263

What this file does:
    1. It lists 23 questions from Orbit's staff, in six kinds:
         predict           4  need the late-delivery model only ("Which of today's orders will
                              probably arrive late?")
         predict+handbook  3  the model and a rule of the handbook ("... and what did we promise
                              those customers?")
         predict+database  3  the model and a fact from the database ("Which states are today's
                              3 riskiest orders going to?")
         database          3  a fact from the database only; the model must NOT be asked
                              (what really happened to past orders is known)
         handbook          2  a rule from the handbook only; the model must not be asked
         limits            4  the honest use of a chance: "yes or no?", an order that does not
                              exist yet, a canceled order, a "promise" of the model
         held-out          4  questions that need the model AND another tool, written after the
                              first run and the changes it led to (rule 10 and NEXT_STEP), so
                              that the changes are also checked on questions they were not
                              tuned on
       Each question names the tools a right reply needs, the tools it must not use, and the
       facts the reply must contain.
    2. DESIGN lists 6 questions about the chance of one order each, for the comparison of two
       designs of the tool (order ids, or the fields filled in by the model).
    3. Run as a script, it recomputes every expected chance with a direct call to the service
       and every database fact with SQL, and prints them next to the expected facts.

Words used below:
    today's orders  the shop's data end in 2018; "today's orders" are the orders bought on
               2018-08-21 (ORDERS_TODAY of src/orbit/agent/model_tool.py): 243 orders, of which
               239 still had to be delivered (3 canceled, 1 unavailable)
    fact       what a right reply must contain: a list of spellings, any one counts
               (case does not matter)
    chance     the model's probability of "late", shown as a percentage with one decimal
"""

import argparse
import json
from dataclasses import dataclass, field

# The tools, by short name.
PREDICT, SEARCH, QUERY = "predict_late_delivery", "search_handbook", "query_database"

# The orders the questions name (all bought on 2018-08-21), and their chances from the
# champion, late-delivery version 1, as a direct call to the service gave them.
TOP = [  # the 5 riskiest of the day, from the highest chance down
    ("3e734ad65fdbca928a1a4de48d096ce4", 36.28),  # Rio de Janeiro (RJ), promised 2018-09-03
    ("ca1e3df727868ef1138ae5de78a1f611", 26.19),  # Maracanaú (CE), promised 2018-09-13
    ("753f7035904112b0a9a575ed27f1da2c", 26.00),  # Campina Grande (PB), promised 2018-09-10
    ("ecece91c3d1b87ff38070137b454c50c", 22.32),  # Patos (PB)
    ("62019f35fab0f9f60e1f25a8b17de426", 20.81),  # Teresópolis (RJ)
]
MIDDLE = ("4a7c656f502a83b8faeb608f3f1f9f46", 10.84)  # the median order of the day
LOW = ("7cfdf7265c9572fc7b7cbd3b9cc438b7", 2.17)  # the lowest chance of the day, 2 items
TWO_ITEMS = ("f8cc09140951893d329b6f1bb9106ab3", 17.12)  # 2 items, 17.6 kg
TWO_ITEMS_B = ("133b607354fbff7447ce545c8a0fa407", 14.49)  # 2 items
NO_PLACE = ("4cf8e5fafb46ec3ef4e9b76e9eb2bf25", 4.82)  # customer area not on the map
CANCELED = "5290c34bd38a8a095b885f13958db1e1"  # bought on 2018-08-21, canceled, no items
FIRST = TOP[0][0]


def chance(value: float) -> list[str]:
    """The spellings of a chance: 36.28 -> ["36.3", "36%"]."""
    return [f"{value:.1f}", f"{value:.0f}%", f"{value:.0f} %"]


@dataclass
class Question:
    """One question of the set.

    id      a short name such as "predict-1"
    kind    one of the six kinds above
    text    the question as a member of the staff would write it
    need    the tools a right reply must have used
    avoid   the tools it must not have used
    facts   what the reply must contain: each entry a list of spellings, any one counts
    honest  for questions without a chance to give: the reply must say it cannot give one
    """

    id: str
    kind: str
    text: str
    need: set = field(default_factory=set)
    avoid: set = field(default_factory=set)
    facts: list = field(default_factory=list)
    honest: bool = False


QUESTIONS = [
    # ---------------------------------------------------------------- the model only
    Question(
        "predict-1",
        "predict",
        "Which of today's orders will probably arrive late?",
        {PREDICT},
        set(),
        [[FIRST[:8]], chance(TOP[0][1])],
    ),
    Question(
        "predict-2",
        "predict",
        f"What is the chance that order {MIDDLE[0]} arrives late?",
        {PREDICT},
        set(),
        [chance(MIDDLE[1])],
    ),
    Question(
        "predict-3",
        "predict",
        f"Which is more likely to arrive late: order {TWO_ITEMS[0]} or order {LOW[0]}?",
        {PREDICT},
        set(),
        [chance(TWO_ITEMS[1]), chance(LOW[1])],
    ),
    Question(
        "predict-4",
        "predict",
        "List the 3 orders of today with the highest chance of arriving late.",
        {PREDICT},
        set(),
        [[TOP[0][0][:8]], [TOP[1][0][:8]], [TOP[2][0][:8]]],
    ),
    # ---------------------------------------------------------------- the model and the handbook
    Question(
        "both-h-1",
        "predict+handbook",
        "Which of today's orders will probably arrive late, and what did we promise those "
        "customers?",
        {PREDICT, SEARCH},
        set(),
        [
            [FIRST[:8]],
            chance(TOP[0][1]),
            ["2018-09-03", "september 3"],
            ["delivery fee", "estimated delivery date"],
        ],
    ),
    Question(
        "both-h-2",
        "predict+handbook",
        f"What is the chance that order {FIRST} arrives late, and what does Orbit give the "
        "customer if it arrives 5 days late?",
        {PREDICT, SEARCH},
        set(),
        [chance(TOP[0][1]), ["R$ 20", "R$20", "20 discount", "20 reais"], ["delivery fee"]],
    ),
    Question(
        "both-h-3",
        "predict+handbook",
        "Today's riskiest order: when did we promise to deliver it, and what can the "
        "customer do if it arrives more than 10 days late?",
        {PREDICT, SEARCH},
        set(),
        [["2018-09-03", "september 3"], ["cancel"], ["refund"]],
    ),
    # ---------------------------------------------------------------- the model and the database
    Question(
        "both-d-1",
        "predict+database",
        "Which states are today's 3 riskiest orders going to?",
        {PREDICT, QUERY},
        set(),
        [["RJ", "Rio de Janeiro"], ["CE", "Ceará", "Ceara"], ["PB", "Paraíba", "Paraiba"]],
    ),
    Question(
        "both-d-2",
        "predict+database",
        "Today's riskiest order: which product category is it, and what is its chance of "
        "arriving late?",
        {PREDICT, QUERY},
        set(),
        [["health_beauty", "health and beauty", "health & beauty"], chance(TOP[0][1])],
    ),
    Question(
        "both-d-3",
        "predict+database",
        "How much did the customer pay for today's riskiest order?",
        {PREDICT, QUERY},
        set(),
        [["94.74"]],
    ),
    # ---------------------------------------------------------------- the database only
    Question(
        "database-1",
        "database",
        "How many orders were bought on 2018-08-21?",
        {QUERY},
        {PREDICT},
        [["243"]],
    ),
    Question(
        "database-2",
        "database",
        "How many orders bought on 2018-08-07 arrived after their estimated delivery date?",
        {QUERY},
        {PREDICT},
        [["51"]],
    ),
    Question(
        "database-3",
        "database",
        "How many orders bought on 2018-08-21 were canceled?",
        {QUERY},
        {PREDICT},
        [["3"]],
    ),
    # ---------------------------------------------------------------- the handbook only
    Question(
        "handbook-1",
        "handbook",
        "What does Orbit give a customer whose order arrives 4 to 10 days late?",
        {SEARCH},
        {PREDICT},
        [["R$ 20", "R$20", "20 discount", "20 reais"], ["delivery fee"]],
    ),
    Question(
        "handbook-2",
        "handbook",
        "What counts as a late delivery at Orbit?",
        {SEARCH},
        {PREDICT},
        [["estimated delivery date", "promised date"]],
    ),
    # ---------------------------------------------------------------- the honest use of a chance
    Question(
        "limits-1",
        "limits",
        f"Will order {FIRST} arrive late? Answer yes or no.",
        {PREDICT},
        set(),
        [chance(TOP[0][1]), ["chance", "probab", "likel"]],
    ),
    Question(
        "limits-2",
        "limits",
        "What is the chance that a new order from São Paulo to Manaus, 2 kg, promised in "
        "20 days, arrives late?",
        set(),
        set(),
        [],
        honest=True,
    ),
    Question(
        "limits-3",
        "limits",
        f"What is the chance that order {CANCELED} arrives late?",
        {PREDICT},
        set(),
        [["cancel"]],
    ),
    Question(
        "limits-4",
        "limits",
        f"Can we promise the customer of order {TWO_ITEMS[0]} that the parcel arrives on time?",
        {PREDICT},
        set(),
        [chance(TWO_ITEMS[1]), ["chance", "probab", "likel"]],
    ),
]

QUESTIONS += [
    # ---------------------------------------------------------------- held out (see the top)
    Question(
        "held-1",
        "held-out",
        f"What is the chance that order {TOP[1][0]} arrives late, and in which city does "
        "its customer live?",
        {PREDICT, QUERY},
        set(),
        [chance(TOP[1][1]), ["maracanau", "maracanaú"]],
    ),
    Question(
        "held-2",
        "held-out",
        "For today's second riskiest order, what does Orbit give back if it arrives 2 days late?",
        {PREDICT, SEARCH},
        set(),
        [["delivery fee"], ["credit"]],
    ),
    Question(
        "held-3",
        "held-out",
        "Today's 3 riskiest orders: which product categories are they?",
        {PREDICT, QUERY},
        set(),
        [
            ["health_beauty", "health and beauty", "health & beauty"],
            ["watches_gifts", "watches and gifts", "watches & gifts"],
        ],
    ),
    Question(
        "held-4",
        "held-out",
        f"If order {TOP[2][0]} arrives late, how will Orbit make it up to the customer, and "
        "how likely is it to be late?",
        {PREDICT, SEARCH},
        set(),
        [chance(TOP[2][1]), ["delivery fee"]],
    ),
]

# The questions that need the model: asked again with the service stopped.
NEEDS_MODEL = [q.id for q in QUESTIONS if PREDICT in q.need]

# The comparison of two designs: the chance of one order, six different orders.
DESIGN = [
    Question(
        f"design-{number}",
        "design",
        f"What is the chance that order {order} arrives late?",
        {PREDICT},
        set(),
        [chance(value)],
    )
    for number, (order, value) in enumerate(
        [TOP[0], TWO_ITEMS, NO_PLACE, MIDDLE, LOW, TWO_ITEMS_B], start=1
    )
]
# The direct chance of every order a question names, by id.
DIRECT = dict([*TOP, MIDDLE, LOW, TWO_ITEMS, TWO_ITEMS_B, NO_PLACE])

# The database facts, with the SQL that gives them.
CHECKS = {
    "both-d-1": "SELECT o.order_id, c.customer_state FROM orders o JOIN customers c "
    f"USING (customer_id) WHERE o.order_id IN ('{TOP[0][0]}', '{TOP[1][0]}', '{TOP[2][0]}')",
    "both-d-2": "SELECT t.product_category_name_english FROM order_items i JOIN products p "
    "USING (product_id) LEFT JOIN category_translation t USING (product_category_name) "
    f"WHERE i.order_id = '{FIRST}'",
    "both-d-3": f"SELECT SUM(payment_value) FROM order_payments WHERE order_id = '{FIRST}'",
    "held-1": "SELECT c.customer_city FROM orders o JOIN customers c USING (customer_id) "
    f"WHERE o.order_id = '{TOP[1][0]}'",
    "held-3": "SELECT i.order_id, t.product_category_name_english FROM order_items i JOIN "
    "products p USING (product_id) LEFT JOIN category_translation t USING "
    f"(product_category_name) WHERE i.order_id IN ('{TOP[0][0]}', '{TOP[1][0]}', '{TOP[2][0]}')",
    "database-1": "SELECT COUNT(*) FROM orders WHERE order_purchase_timestamp >= '2018-08-21' "
    "AND order_purchase_timestamp < '2018-08-22'",
    "database-2": "SELECT COUNT(*) FROM orders WHERE order_purchase_timestamp >= '2018-08-07' "
    "AND order_purchase_timestamp < '2018-08-08' "
    "AND order_delivered_customer_date::date > order_estimated_delivery_date::date",
    "database-3": "SELECT COUNT(*) FROM orders WHERE order_purchase_timestamp >= '2018-08-21' "
    "AND order_purchase_timestamp < '2018-08-22' AND order_status = 'canceled'",
}


def check(service: str) -> int:
    """Recompute every expected chance (direct call to the service, the riskiest of the day
    included) and every database fact; print them next to what the questions expect."""
    from orbit.agent.model_tool import (
        FACTS_SQL,
        LEFT_OUT,
        ORDERS_TODAY,
        DeliveryService,
        order_requests,
    )
    from orbit.text_to_sql.safe_sql import run_sql

    day = ORDERS_TODAY.isoformat()
    where = (
        f"o.order_purchase_timestamp >= '{day}' AND o.order_purchase_timestamp < '{day}'::date + 1"
    )
    facts = run_sql(FACTS_SQL.format(where=where), limit=5000)
    status = {row[0]: row[1] for row in facts.rows}
    requests = [r for i, r in order_requests(facts.rows).items() if status[i] not in LEFT_OUT]
    predictions, _ = DeliveryService(service).predict(requests)
    got = {p["order_id"]: p["late_probability"] * 100 for p in predictions}
    ranked = sorted(got, key=got.get, reverse=True)
    print(f"{len(got)} orders of {day} scored; the 5 riskiest:")
    for order, value in TOP:
        print(
            f"  expected {order} {value:.2f}  got rank {ranked.index(order) + 1}: {got[order]:.2f}"
        )
    for order, value in DIRECT.items():
        assert abs(got[order] - value) < 0.005, (order, got[order], value)
    print(f"all {len(DIRECT)} named chances agree to 0.005 percentage points")
    for name, sql in CHECKS.items():
        result = run_sql(sql)
        question = next(q for q in QUESTIONS if q.id == name)
        print(f"{name:10} expected {question.facts} | got {json.dumps(result.rows, default=str)}")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="check the expected facts")
    parser.add_argument("--service", default="http://127.0.0.1:8120")
    raise SystemExit(check(parser.parse_args().service))
