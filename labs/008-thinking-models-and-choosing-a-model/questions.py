"""The 16 questions of the lab in iteration 008, with their right answers.

This file is read by think_or_not.py, in the same folder. You do not run it yourself.

There are two groups of eight:
    easy   one step of thinking: a fact or one sum. A person answers them at once.
    hard   several steps, or a trap: counting letters, dates, rounding at every step,
           a clock that goes past midnight. A person needs paper for them.

Every answer is a number, so that a program can check it without a person: the script reads
the number on the model's last line "Answer: ..." and compares it with the number here.

Each right answer was checked with a few lines of Python, shown in the comment next to it.
"""

# Each question is a dict (a set of named values):
#   id        a short name, used in the printed table and in results.json
#   group     "easy" or "hard"
#   question  the text the model gets
#   answer    the right answer, as a number
QUESTIONS = [
    # ------------------------------------------------------------------ easy: one step
    {"id": "e1-sum", "group": "easy", "question": "What is 12 + 30?", "answer": 42},
    {
        "id": "e2-order",
        "group": "easy",
        "question": "An order has 3 items that cost 5 dollars each. What is the total in dollars?",
        "answer": 15,  # 3 * 5
    },
    {
        "id": "e3-ride",
        "group": "easy",
        "question": "A rider waits 4 minutes for a car, then the ride takes 11 minutes. "
        "How many minutes is that in total?",
        "answer": 15,  # 4 + 11
    },
    {
        "id": "e4-cards",
        "group": "easy",
        "question": "A server has 8 graphics cards. One of them is in use. How many are free?",
        "answer": 7,  # 8 - 1
    },
    {"id": "e5-percent", "group": "easy", "question": "What is 25% of 80?", "answer": 20},
    {
        "id": "e6-orders",
        "group": "easy",
        "question": "A shop gets 120 orders on Monday and 80 on Tuesday. "
        "How many orders is that over the two days?",
        "answer": 200,  # 120 + 80
    },
    {"id": "e7-hours", "group": "easy", "question": "How many hours are in 3 days?", "answer": 72},
    {
        "id": "e8-week",
        "group": "easy",
        "question": "A driver works 5 days a week. How many days a week does the driver rest?",
        "answer": 2,  # 7 - 5
    },
    # ------------------------------------------------------------------ hard: several steps
    {
        "id": "h1-letters",
        "group": "hard",
        "question": "How many times does the letter 'e' appear in the sentence "
        "'The delivery reached Greenwich'? Count both small and capital letters.",
        "answer": 7,  # "The delivery reached Greenwich".lower().count("e")
    },
    {
        "id": "h2-pay",
        "group": "hard",
        "question": "A driver earns 18 dollars per hour plus 2 dollars for every delivery. "
        "On Monday she works 7.5 hours and makes 23 deliveries. Orbit keeps 15% of her total "
        "as a fee. How many dollars does she take home?",
        "answer": 153.85,  # (18 * 7.5 + 2 * 23) * 0.85
    },
    {
        "id": "h3-date",
        "group": "hard",
        "question": "An order is placed on Friday, 27 February 2026. Delivery takes 4 working "
        "days. Working days are Monday to Friday, and the day of the order does not count. "
        "On which day of March 2026 does the order arrive? Give the day of the month.",
        "answer": 5,  # Monday 2, Tuesday 3, Wednesday 4, Thursday 5 March
    },
    {
        "id": "h4-warehouse",
        "group": "hard",
        "question": "A warehouse holds 1000 parcels. Every hour, robots ship 12% of the parcels "
        "that are still there, rounded down to a whole number of parcels. How many parcels are "
        "left after 3 hours?",
        "answer": 682,  # 1000 -> 880 -> 775 -> 682, with p -= p * 12 // 100
    },
    {
        "id": "h5-discount",
        "group": "hard",
        "question": "A product costs 80 dollars. Its price goes down by 25%, and later the new "
        "price goes up by 25%. What is the final price in dollars?",
        "answer": 75,  # 80 * 0.75 * 1.25
    },
    {
        "id": "h6-midnight",
        "group": "hard",
        "question": "A ride starts at 23:47 and lasts 38 minutes. The driver then waits 19 "
        "minutes and starts a second ride that lasts 1 hour 12 minutes. How many minutes after "
        "midnight does the second ride end?",
        "answer": 116,  # 23:47 + 38 + 19 + 72 minutes = 01:56 = 116 minutes after midnight
    },
    {
        "id": "h7-digit",
        "group": "hard",
        "question": "You write down all whole numbers from 1 to 100. "
        "How many times do you write the digit 7?",
        "answer": 20,  # sum(str(i).count("7") for i in range(1, 101))
    },
    {
        "id": "h8-divisible",
        "group": "hard",
        "question": "How many whole numbers from 1 to 100 can be divided by 3 or by 5 "
        "(or by both) without a remainder?",
        "answer": 47,  # 33 + 20 - 6
    },
]
