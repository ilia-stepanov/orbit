"""43 made-up but believable Orbit tools, to give the agent many tools to choose from.

Not run on its own: measure.py --many imports it.

What this file does:
    1. It describes 43 tools that an assistant at Orbit could plausibly have: lookups
       (a parcel's tracking events, a seller's profile, a customer's reviews), actions
       (refund an order, send an e-mail, book a ride) and helpers (convert a currency,
       translate a text). Every description is written well, in the style of the good
       versions in orbit_tools.py, so that the test measures the NUMBER of tools, not bad
       writing.
    2. Some of them are close neighbors of the seven real tools on purpose, because that is
       what happens in a real company: track_parcel next to order_status, read_handbook_page
       and faq_answer next to search_handbook, seller_late_rate next to late_delivery_rate,
       monthly_revenue next to category_sales, order_history next to order_items.
    3. None of them is needed by the questions of questions.py: each question has one right
       tool among the seven real ones. If the model picks a distractor, that is a mistake of
       tool selection. A distractor that is called anyway answers with an error that says it
       is not connected, so a run never acts on anything.
    4. distractor_tools(n) gives the first n of them, always in the same order, and
       many_tools(n) mixes them with the seven real tools in a fixed shuffled order (the
       position of a tool in the list may matter, so it must not change between runs).

Words used below:
    distractor  a tool that is offered but not needed: it tests whether the model is
                distracted by it
    tool selection  the model's choice of which tool (if any) to call for a question
"""

import random

from orbit.agent.tools import Tool


def s(description: str) -> dict:
    """A string argument with its description (a short helper for the table below)."""
    return {"type": "string", "description": description}


def i(description: str) -> dict:
    """A whole-number argument with its description."""
    return {"type": "integer", "description": description}


def d(name: str, description: str, properties: dict, required: list) -> tuple:
    """One distractor as a tuple (a short helper for the table below)."""
    return name, description, properties, required


ORDER = s("the order's id: 32 characters, digits 0-9 and letters a-f")
CUSTOMER = s("the customer's id: 32 characters, digits 0-9 and letters a-f")
SELLER = s("the seller's id: 32 characters, digits 0-9 and letters a-f")
PRODUCT = s("the product's id: 32 characters, digits 0-9 and letters a-f")
MONTH = s("the month as YYYY-MM, such as 2018-03")

# (name, description, properties, required): the order of this list is the order in which
# they are added when the agent gets more tools.
DISTRACTORS = [
    d("track_parcel", "Show the carrier's tracking events of one parcel by its carrier "
     "tracking code (two letters, nine digits, two letters, such as BR123456789BR): each scan "
     "with its place and time. Use it when a customer gives a tracking code. Not for order "
     "ids: use the order tools.", {"tracking_code": s("the carrier's tracking code")},
     ["tracking_code"]),
    d("seller_profile", "Show one seller's profile by seller id: city, state, the date they "
     "joined and their average review score. Use it for questions about a seller.",
     {"seller_id": SELLER}, ["seller_id"]),
    d("customer_profile", "Show one customer's profile by customer id: city, state and the "
     "date of their first order. Use it for questions about a customer, never to look up an "
     "order.", {"customer_id": CUSTOMER}, ["customer_id"]),
    d("refund_order", "Pay back money for one order to the customer. This is an ACTION: it "
     "moves money. Use it only when a member of staff has approved a refund.",
     {"order_id": ORDER, "amount_brl": {"type": "number", "description": "the amount in reais"},
      "reason": s("why the refund is paid")}, ["order_id", "amount_brl", "reason"]),
    d("send_email", "Send an e-mail from the support address. This is an ACTION. Use it only "
     "when the user asks to send a message.",
     {"to": s("the e-mail address"), "subject": s("the subject line"),
      "body": s("the text of the e-mail")}, ["to", "subject", "body"]),
    d("read_handbook_page", "Read one whole page of the handbook by its file name, such as "
     "returns-and-refunds.md. Use it when you already know the exact page name; to find a "
     "rule, search the handbook instead.", {"page": s("the page's file name")}, ["page"]),
    d("seller_late_rate", "The late delivery rate of ONE seller over all their orders, by "
     "seller id. Use it for questions about how reliable a seller is. Not for months or "
     "states.", {"seller_id": SELLER}, ["seller_id"]),
    d("monthly_revenue", "The revenue of the whole shop in one month (the sum of all item "
     "prices, in reais), across every category. Use it for the total sales of a month. Not "
     "for one category.", {"month": MONTH}, ["month"]),
    d("order_history", "List the order ids of ONE customer, newest first, by customer id. Use "
     "it to find a customer's orders. Not for what one order contained.",
     {"customer_id": CUSTOMER}, ["customer_id"]),
    d("faq_answer", "Look up the short answer to one of the 20 questions on Orbit's public "
     "help page, such as 'how do I change my password?'. Use it for account and website "
     "questions; for rules and policies, search the handbook.",
     {"question": s("the customer's question")}, ["question"]),
    d("search_tickets", "Search past support tickets by words: each ticket's id, date, subject "
     "and status. Use it to find earlier complaints about the same problem.",
     {"query": s("words to look for")}, ["query"]),
    d("review_search", "Search customers' written reviews by words, optionally only those with "
     "at most a given number of stars. Use it to find what customers said.",
     {"query": s("words to look for"), "max_stars": i("1 to 5")}, ["query"]),
    d("payment_details", "Show how ONE order was paid: the payment method (credit card, boleto, "
     "voucher, debit card) and the number of instalments. Use it for questions about paying.",
     {"order_id": ORDER}, ["order_id"]),
    d("create_discount_code", "Create a discount code for one customer. This is an ACTION. "
     "Use it only when the handbook's rules give the customer a code.",
     {"customer_id": CUSTOMER, "amount_brl": {"type": "number", "description": "reais"}},
     ["customer_id", "amount_brl"]),
    d("gift_card_balance", "Show the money left on one Orbit gift card by its 16-digit code.",
     {"code": s("the gift card's 16-digit code")}, ["code"]),
    d("stars_balance", "Show how many Orbit Stars one customer has now, by customer id.",
     {"customer_id": CUSTOMER}, ["customer_id"]),
    d("ride_status", "Show the status of one Orbit ride (the taxi service) by its ride id.",
     {"ride_id": s("the ride's id, such as R-123456")}, ["ride_id"]),
    d("book_ride", "Book an Orbit ride. This is an ACTION.",
     {"pickup": s("the pickup address"), "dropoff": s("the destination address"),
      "time": s("the pickup time as YYYY-MM-DD HH:MM")}, ["pickup", "dropoff", "time"]),
    d("shipping_quote", "Quote the delivery fee and the delivery time for a parcel between two "
     "zip code prefixes (5 digits), by weight in grams. Use it before an order is placed.",
     {"from_zip": s("5-digit zip prefix"), "to_zip": s("5-digit zip prefix"),
      "weight_g": i("weight in grams")}, ["from_zip", "to_zip", "weight_g"]),
    d("predict_late_delivery", "Predict the chance (0 to 1) that one order that is not "
     "delivered yet will arrive late, with Orbit's machine learning model, by order id. Use "
     "it for 'will it be late' questions about the future, not 'was it late'.",
     {"order_id": ORDER}, ["order_id"]),
    d("weather_forecast", "The weather forecast for a Brazilian city on one day.",
     {"city": s("the city"), "date": s("YYYY-MM-DD")}, ["city", "date"]),
    d("currency_convert", "Convert an amount of money from one currency to another at today's "
     "rate.", {"amount": {"type": "number", "description": "the amount"},
               "from_currency": s("three letters, such as BRL"),
               "to_currency": s("three letters, such as USD")},
     ["amount", "from_currency", "to_currency"]),
    d("translate_text", "Translate a text into another language with a translation service.",
     {"text": s("the text"), "target_language": s("such as pt or en")},
     ["text", "target_language"]),
    d("top_categories", "The n product categories with the most items sold in one month, best "
     "first. Use it for rankings; for one category's numbers use its own sales tool.",
     {"month": MONTH, "n": i("how many categories")}, ["month", "n"]),
    d("city_of_zip", "The city and state of a Brazilian zip code prefix (5 digits).",
     {"zip_prefix": s("5-digit zip prefix")}, ["zip_prefix"]),
    d("list_handbook_pages", "List the file names and titles of all handbook pages.", {}, []),
    d("escalate_to_human", "Hand the conversation over to a person on the support team. Use it "
     "when the customer asks for a person or is very upset.",
     {"reason": s("why a person is needed")}, ["reason"]),
    d("update_delivery_address", "Change the delivery address of an order that has not been "
     "shipped yet. This is an ACTION.",
     {"order_id": ORDER, "address": s("the new address")}, ["order_id", "address"]),
    d("cancel_order", "Cancel an order that has not been shipped yet. This is an ACTION.",
     {"order_id": ORDER, "reason": s("why")}, ["order_id", "reason"]),
    d("inventory_level", "How many units of one product the seller has in stock now.",
     {"product_id": PRODUCT}, ["product_id"]),
    d("delivery_estimate", "Estimate the delivery time in days to a zip code prefix for one "
     "product category, before an order is placed.",
     {"zip_prefix": s("5-digit zip prefix"), "category": s("the product category")},
     ["zip_prefix", "category"]),
    d("carrier_contact", "The phone number and website of a delivery company.",
     {"carrier": s("the carrier's name")}, ["carrier"]),
    d("marketing_campaigns", "List Orbit's marketing campaigns that ran in one month, with "
     "their discount and channel.", {"month": MONTH}, ["month"]),
    d("employee_directory", "Find a member of Orbit's staff by name: team, e-mail and phone.",
     {"name": s("the person's name")}, ["name"]),
    d("holiday_calendar", "The public holidays of Brazil in one year, with their dates.",
     {"year": i("such as 2018")}, ["year"]),
    d("return_label", "Create a prepaid return shipping label for one order. This is an "
     "ACTION.", {"order_id": ORDER}, ["order_id"]),
    d("warranty_claim", "Open a warranty claim for one order. This is an ACTION.",
     {"order_id": ORDER, "problem": s("what is wrong")}, ["order_id", "problem"]),
    d("seller_payout", "How much Orbit paid one seller in one month, in reais.",
     {"seller_id": SELLER, "month": MONTH}, ["seller_id", "month"]),
    d("review_summary", "The average score and the number of reviews of one product.",
     {"product_id": PRODUCT}, ["product_id"]),
    d("category_list", "List the names of all product categories of the shop.", {}, []),
    d("product_details", "Show one product by product id: category, weight, size and the "
     "number of photos.", {"product_id": PRODUCT}, ["product_id"]),
    d("password_reset", "Send a customer a link to reset their password. This is an ACTION.",
     {"customer_id": CUSTOMER}, ["customer_id"]),
    d("store_hours", "The opening hours of Orbit's pickup points in one city.",
     {"city": s("the city")}, ["city"]),
]  # fmt: skip


def not_connected(**_arguments) -> dict:
    """What every distractor answers: it does nothing and says so."""
    return {"error": "This tool is not connected in the lab."}


def distractor_tools(n: int) -> list[Tool]:
    """The first n distractors as Tool objects."""
    tools = []
    for name, description, properties, required in DISTRACTORS[:n]:
        parameters = {"type": "object", "properties": properties}
        if required:
            parameters["required"] = required
        tools.append(Tool(name, description, parameters, not_connected))
    return tools


def many_tools(real: list[Tool], total: int) -> list[Tool]:
    """The real tools plus (total - len(real)) distractors, shuffled in a fixed order.

    In:  the real tools (the seven of orbit_tools.py) and how many tools in all.
    Out: the list the model will see. random.Random(160) is a random generator with a fixed
         seed, so the order is the same on every run, and the real tools are spread through
         the list instead of always standing first.
    """
    tools = list(real) + distractor_tools(total - len(real))
    random.Random(160).shuffle(tools)
    return tools
