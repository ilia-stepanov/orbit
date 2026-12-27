"""data: the code that brings data into Orbit and loads it where it belongs.

Each file names the iteration that wrote it in its own docstring. In course order:

    olist.py              downloads the shop's orders (the Olist dataset) and unpacks them safely
    shop_db.py            the shop's tables in PostgreSQL, and the loader that fills them
    shop_report.py        Orbit's first report: five questions answered in SQL
    join_check.py         checks a join key before you join (one row per key, or many?)
    nulls.py              the NULL report: missing values in every column of the shop
    question_library.py   questions in plain English, each with its verified SQL (sql/*/library.sql)
    growth.py             the growth report: fair month-over-month and year-over-year comparisons
    table_sync.py         row hashes, upserts and table diffs
    visits.py             made-up visits to the shop: the table `events` (generator)
    funnel.py             the shop's funnel, step by step
    sessions.py           sessions, streaks and overlaps, checked against plain Python
    shop_time.py          shop days, date spines, time windows and attribution
    contacts.py           made-up, untidy customer contacts: the table `customer_contacts` (generator)
    messy.py              Python twins of the cleaning SQL, and a short report
    discounts.py          made-up discount codes and their uses on real orders: the tables
                          discount_codes and order_discount_codes (generator)

Checks after every load and the simulator that replays events come here later.
"""
