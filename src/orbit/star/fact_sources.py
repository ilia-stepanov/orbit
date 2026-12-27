"""MADE UP: the sources that the shop's data lack, for the page 'Kinds of fact table'.

Olist's files have no stock levels, no refunds, no second currency and no home page. To build
the kinds of fact table that need them, this file makes them up, with a fixed seed, so that
every run makes exactly the same rows. Nothing here is real, and the page says so every time
it shows a number that comes from here. The REAL parts stay real: the sales that empty the
stock are the shop's real items, and the payments that are refunded or paid in euros are the
shop's real payments.

You do not run this file yourself: `uv run python -m orbit.star.facts` calls load() inside its
own transaction. The made-up rows go into five TEMPORARY tables (only that connection sees
them, and they disappear at the commit), and the facts are built from them:

    stg_fx_rates          one row per day and currency: how many reais one unit costs
    stg_euro_payments     which real payments were made with a euro card, and how many euros
    stg_refunds           money given back: every canceled order in full, a few others in part
    stg_stock_receipts    deliveries into Orbit's own warehouse, for its 100 best sellers
    stg_features          which 3 of those products the home page showed each day

What this file does:
    1. Reads what it needs from the shop: the calendar's first and last day, every payment
       with its order's dates and status, and the daily sales of the 100 best sellers.
    2. Makes the rows up with the five pure-Python functions below (the tests call them on
       small examples, without a database).
    3. Writes them into the temporary tables with COPY (PostgreSQL's fast way to load rows).

Words used below:
    seed          the number (here a text) that starts a random number generator. The same seed
                  always gives the same "random" numbers, so the made-up data never change.
    exchange rate how many reais (BRL, Brazil's money) one euro (EUR) costs on a given day
    refund        money the shop gives back to a buyer, after a cancellation or a return
    lead time     the days between ordering new stock from a supplier and receiving it
    reorder point the stock level at which the warehouse orders more
    Decimal       Python's exact decimal number: 0.1 + 0.2 is exactly 0.3, as money needs
"""

import math
import random
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

SEED = "134"  # the seed of every made-up number below; change it and all of them change
CENT = Decimal("0.01")
RATE_STEP = Decimal("0.0001")  # exchange rates are kept to 4 decimals

# The made-up story, in numbers (the page tells it in words).
EURO_FROM = date(2018, 1, 1)  # the shop takes euro cards from this day on
EURO_SHARE = 0.05  # 5% of the card payments since then are made with a euro card
RETURN_SHARE = 0.01  # 1% of the payments of delivered orders get a refund after a return
RETURN_PARTS = (Decimal("0.25"), Decimal("0.5"), Decimal(1))  # the share given back
STOCK_FIRST, STOCK_LAST = date(2017, 1, 1), date(2018, 8, 31)  # the warehouse's period
STOCK_PRODUCTS = 100  # the warehouse keeps the 100 best sellers of that period
FEATURED_PER_DAY = 3  # the home page shows 3 of them each day


def row_rng(*parts: object) -> random.Random:
    """A random number generator of its own for one row, seeded by the row's id.

    In:  the parts of the row's id, such as ("refund", order_id, 1).
    Out: random.Random seeded with the text "134:refund:<order_id>:1". A text seed is turned
         into a number by a hash (SHA-512) that is the same on every computer and in every run.
         One generator per row means that a new row in the source changes no other row's
         made-up values: they do not depend on how many rows came before.
    """
    return random.Random(":".join([SEED, *map(str, parts)]))


def to_cents(value: Decimal) -> Decimal:
    """Round money to whole cents, halves up (2.345 -> 2.35), the way a receipt does."""
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


# ---------------------------------------------------------------------------------------------
# 1. Exchange rates: a made-up random walk, one rate per day.
# ---------------------------------------------------------------------------------------------


def exchange_rates(first: date, last: date) -> dict[date, Decimal]:
    """Make up the price of one euro in reais for every day from first to last.

    In:  the first and the last day, such as date(2016, 1, 1) and date(2018, 12, 31).
    Out: {day: reais per euro}, such as {date(2016, 1, 1): Decimal('3.6000'), ...}.
    A random walk: it starts at 3.60 and each day multiplies yesterday's rate by e^x, where x
    is a small random number around 0 (a normal distribution with spread 0.005, so a day's
    change is about half a percent). Real rates move like that; these numbers are NOT the real
    euro rates of those years.
    """
    rng = row_rng("fx")
    rates, rate, day = {}, 3.6, first
    while day <= last:
        rates[day] = Decimal(str(rate)).quantize(RATE_STEP, rounding=ROUND_HALF_UP)
        rate *= math.exp(rng.gauss(0.0, 0.005))
        day += timedelta(days=1)
    return rates


# ---------------------------------------------------------------------------------------------
# 2. Euro payments and refunds: choices made about the shop's REAL payments.
# ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Payment:
    """One real payment of the shop, with what the made-up rules need to know about it."""

    order_id: str
    payment_sequential: int  # 1, 2, ... within the order
    payment_type: str  # credit_card, boleto, voucher, debit_card, not_defined
    value: Decimal  # in reais, as the shop booked it
    purchased: date  # the day of the order (Olist has no time of payment)
    status: str  # the order's status: delivered, canceled, ...
    delivered: date | None  # the day the order reached the buyer, if it did


def euro_payments(payments: list[Payment], rates: dict[date, Decimal]) -> dict:
    """Choose the payments made with a euro card, and how many euros each one cost the buyer.

    In:  the shop's payments and the made-up rates.
    Out: {(order_id, payment_sequential): euros}. Rule: a card payment (credit_card) of an
         order bought on or after EURO_FROM, worth more than 0, is a euro payment with
         probability EURO_SHARE. The shop received `value` reais; the buyer's card was charged
         value / rate euros, rounded to the cent. The reais stay the shop's own number, so the
         fact table still adds up to the shop to the cent.
    """
    chosen = {}
    for p in payments:
        if p.payment_type != "credit_card" or p.purchased < EURO_FROM or p.value <= 0:
            continue
        if row_rng("euro", p.order_id, p.payment_sequential).random() < EURO_SHARE:
            chosen[(p.order_id, p.payment_sequential)] = to_cents(p.value / rates[p.purchased])
    return chosen


@dataclass(frozen=True)
class Refund:
    """One made-up refund: money given back for one payment, in that payment's currency."""

    order_id: str
    payment_sequential: int
    refund_number: int  # 1 for the first refund of that payment
    refund_date: date
    amount: Decimal  # positive here; the fact table stores it as a negative row
    reason: str


def refunds(payments: list[Payment], euros: dict, last_day: date) -> list[Refund]:
    """Make up the refunds: every canceled order in full, 1% of delivered orders in part.

    In:  the payments, the euro payments (a euro payment is refunded in euros), and the last
         day of the calendar (no refund may fall after it).
    Out: a list of Refund. Rules:
         - canceled order, payment worth more than 0: refunded in full, 2 to 10 days after
           the purchase ("order canceled");
         - delivered order: with probability RETURN_SHARE, a quarter, half or all of the
           payment comes back 1 to 30 days after the delivery ("item returned").
    """
    made = []
    for p in payments:
        rng = row_rng("refund", p.order_id, p.payment_sequential)
        paid = euros.get((p.order_id, p.payment_sequential), p.value)  # in its own currency
        if p.value <= 0:
            continue
        if p.status == "canceled":
            day = p.purchased + timedelta(days=rng.randint(2, 10))
            share, reason = Decimal(1), "order canceled"
        elif p.status == "delivered" and p.delivered and rng.random() < RETURN_SHARE:
            share = rng.choice(RETURN_PARTS)
            day = p.delivered + timedelta(days=rng.randint(1, 30))
            reason = "item returned"
        else:
            continue
        amount = to_cents(paid * share)
        made.append(Refund(p.order_id, p.payment_sequential, 1, min(day, last_day), amount, reason))
    return made


# ---------------------------------------------------------------------------------------------
# 3. Stock: deliveries into a made-up warehouse, emptied by the shop's REAL sales.
# ---------------------------------------------------------------------------------------------


def simulate_stock(product_id: str, sales: list[int]) -> list[tuple[int, int]]:
    """Make up the deliveries that keep one product in stock while its real sales go on.

    In:  the product's id (it seeds the product's own made-up numbers) and its units sold on
         each day of the period, in order: sales[0] is the first day.
    Out: [(day number, units received)], day number 0 for the first day.
    The warehouse's rules, for each day in order:
      1. In the morning, the deliveries due that day arrive.
      2. The day's real sales leave. If they would take the stock below 0, an emergency
         delivery the same morning brings one more batch (as often as needed).
      3. In the evening, if the stock is at or below the reorder point and no delivery is on
         its way, one batch is ordered; it arrives after the lead time.
    Made up per product: the lead time (2 to 6 days) and the batch size (2 to 4 weeks of
    average sales, at least 10 units). The first day starts with one batch.
    """
    rng = row_rng("stock", product_id)
    days = len(sales)
    per_day = sum(sales) / days  # average units sold per day over the period
    lead_time = rng.randint(2, 6)
    batch = max(10, round(per_day * rng.randint(14, 28)))
    reorder_point = math.ceil(per_day * lead_time * 1.5) + 2  # a margin for busy days
    received = [0] * days
    received[0] = batch  # the first batch arrives on the first day
    on_hand, due = 0, None  # due: the day on which the ordered batch arrives, if any
    for day, sold in enumerate(sales):
        if due == day:
            received[day] += batch
            due = None
        on_hand += received[day]
        while on_hand < sold:  # emergency delivery: the real sale must be possible
            received[day] += batch
            on_hand += batch
        on_hand -= sold
        if on_hand <= reorder_point and due is None and day + lead_time < days:
            due = day + lead_time
    return [(day, units) for day, units in enumerate(received) if units]


def features(products: list[str], days: list[date]) -> list[tuple[date, str]]:
    """Make up which products the home page showed each day.

    In:  the products (in a fixed order) and the days.
    Out: [(day, product_id)], FEATURED_PER_DAY different products per day, picked at random
         with the day as seed. The picks are random, so they cannot have caused any sale:
         the page uses that when it compares featured and other days.
    """
    picked = []
    for day in days:
        for product_id in sorted(row_rng("feature", day).sample(products, FEATURED_PER_DAY)):
            picked.append((day, product_id))
    return picked


# ---------------------------------------------------------------------------------------------
# 4. Load: read the shop, make the rows up, write them into temporary tables.
# ---------------------------------------------------------------------------------------------

PAYMENTS_SQL = """
SELECT p.order_id, p.payment_sequential, p.payment_type, p.payment_value,
       o.order_purchase_timestamp::date, o.order_status, o.order_delivered_customer_date::date
FROM order_payments AS p
JOIN orders AS o ON o.order_id = p.order_id
ORDER BY p.order_id, p.payment_sequential
"""

# The 100 best sellers of the period (by items sold; ties by id), and their sales per day.
# The calendar (generate_series over the period) gives a row for every day, also the days
# without a sale, so that each product has one number per day.
DAILY_SALES_SQL = """
WITH best AS (
    SELECT i.product_id
    FROM order_items AS i
    JOIN orders AS o ON o.order_id = i.order_id
    WHERE o.order_purchase_timestamp >= %(first)s
      AND o.order_purchase_timestamp < %(last)s::date + 1
    GROUP BY i.product_id
    ORDER BY count(*) DESC, i.product_id
    LIMIT %(n)s
),
sold AS (
    SELECT i.product_id, o.order_purchase_timestamp::date AS day, count(*) AS units
    FROM order_items AS i
    JOIN orders AS o ON o.order_id = i.order_id
    WHERE i.product_id IN (SELECT product_id FROM best)
    GROUP BY 1, 2
)
SELECT b.product_id, d.day::date, COALESCE(s.units, 0)
FROM best AS b
CROSS JOIN generate_series(%(first)s::date, %(last)s::date, interval '1 day') AS d(day)
LEFT JOIN sold AS s ON s.product_id = b.product_id AND s.day = d.day::date
ORDER BY b.product_id, d.day
"""

STAGING = """
DROP TABLE IF EXISTS stg_fx_rates, stg_euro_payments, stg_refunds, stg_stock_receipts,
                     stg_features;
CREATE TEMPORARY TABLE stg_fx_rates (
    day date NOT NULL, currency_code text NOT NULL, brl_per_unit numeric(10, 4) NOT NULL
) ON COMMIT DROP;
CREATE TEMPORARY TABLE stg_euro_payments (
    order_id text NOT NULL, payment_sequential integer NOT NULL, amount_eur numeric(10, 2) NOT NULL
) ON COMMIT DROP;
CREATE TEMPORARY TABLE stg_refunds (
    order_id text NOT NULL, payment_sequential integer NOT NULL, refund_number integer NOT NULL,
    refund_date date NOT NULL, amount numeric(10, 2) NOT NULL, reason text NOT NULL
) ON COMMIT DROP;
CREATE TEMPORARY TABLE stg_stock_receipts (
    product_id text NOT NULL, day date NOT NULL, units integer NOT NULL
) ON COMMIT DROP;
CREATE TEMPORARY TABLE stg_features (
    day date NOT NULL, product_id text NOT NULL
) ON COMMIT DROP;
"""


def copy_rows(conn, table: str, rows: list[tuple]) -> None:
    """Write rows into a table with COPY (one fast stream instead of one INSERT per row)."""
    with conn.cursor() as cursor, cursor.copy(f"COPY {table} FROM STDIN") as copy:
        for row in rows:
            copy.write_row(row)


def load(conn) -> dict[str, int]:
    """Make up all five sources and write them into temporary tables, without a commit.

    In:  an open connection on which the star exists (the calendar gives the days).
    Out: {table: rows written}, such as {'stg_refunds': 1696, ...}.
    """
    first, last = conn.execute(
        "SELECT min(full_date), max(full_date) FROM star.dim_date WHERE date_key > 0"
    ).fetchone()
    payments = [Payment(*row) for row in conn.execute(PAYMENTS_SQL).fetchall()]
    rates = exchange_rates(first, last)
    euros = euro_payments(payments, rates)
    made_refunds = refunds(payments, euros, last)

    # the daily sales of the best sellers, gathered into one list per product
    rows = conn.execute(
        DAILY_SALES_SQL, {"first": STOCK_FIRST, "last": STOCK_LAST, "n": STOCK_PRODUCTS}
    ).fetchall()
    sales: dict[str, list[int]] = {}
    for product_id, _, units in rows:  # sorted by product, then day
        sales.setdefault(product_id, []).append(units)
    days = [STOCK_FIRST + timedelta(days=i) for i in range((STOCK_LAST - STOCK_FIRST).days + 1)]
    receipts = [
        (product_id, days[day], units)
        for product_id, daily in sales.items()
        for day, units in simulate_stock(product_id, daily)
    ]

    conn.execute(STAGING)
    tables = {
        "stg_fx_rates": [(day, "BRL", Decimal("1.0000")) for day in rates]
        + [(day, "EUR", rate) for day, rate in rates.items()],
        "stg_euro_payments": [(o, s, eur) for (o, s), eur in euros.items()],
        "stg_refunds": [
            (r.order_id, r.payment_sequential, r.refund_number, r.refund_date, r.amount, r.reason)
            for r in made_refunds
        ],
        "stg_stock_receipts": receipts,
        "stg_features": features(sorted(sales), days),
    }
    for table, table_rows in tables.items():
        copy_rows(conn, table, table_rows)
        conn.execute(f"ANALYZE {table}")
    return {table: len(table_rows) for table, table_rows in tables.items()}
