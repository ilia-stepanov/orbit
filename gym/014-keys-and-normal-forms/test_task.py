"""Tests for your task of 'Keys and normal forms'. Run: uv run pytest gym/014-keys-and-normal-forms

The sheet below is five real order items of the shop, one wide row each, as the practice
builds it from the database (the ids are cut to their first 8 characters, to fit the page).
Read a failing test's message: it says what your function returned and what was expected.
"""

from task import (
    Dependency,
    candidate_keys,
    closure,
    holds,
    is_lossless,
    split_by_left_side,
    third_nf_violations,
)

COLUMNS = [
    "order_id",
    "order_item_id",
    "order_status",
    "customer_city",
    "product_id",
    "product_category_name",
    "product_category_name_english",
    "seller_id",
    "seller_city",
    "seller_state",
    "price",
]

# Five real rows: two items of one order (040a4487), two items of the shop's busiest seller
# (6560211a, in Sao Paulo), and one item of a seller in "rio de janeiro" who is in SP.
VALUES = [
    ("001021ef", 1, "delivered", "ivaipora", "5d7c2306", "fashion_bolsas_e_acessorios",
     "fashion_bags_accessories", "6560211a", "sao paulo", "SP", 49.00),
    ("00418a49", 1, "delivered", "osasco", "5e21d5ca", "relogios_presentes",
     "watches_gifts", "6560211a", "sao paulo", "SP", 49.00),
    ("040a4487", 1, "delivered", "criciuma", "a62e25e0", "relogios_presentes",
     "watches_gifts", "634964b1", "rio de janeiro", "RJ", 105.00),
    ("040a4487", 2, "delivered", "criciuma", "481aad97", "relogios_presentes",
     "watches_gifts", "95e03ca3", "rio de janeiro", "RJ", 35.00),
    ("6e984cc4", 1, "delivered", "sao paulo", "eafd9a04", "livros_interesse_geral",
     "books_general_interest", "c716e0b8", "rio de janeiro", "SP", 35.00),
]  # fmt: skip
SHEET = [dict(zip(COLUMNS, values)) for values in VALUES]

KEY = ("order_id", "order_item_id")

# The rules of the business: what decides what in the shop.
RULES = [
    Dependency(("order_id",), "order_status"),
    Dependency(("order_id",), "customer_city"),
    Dependency(KEY, "product_id"),
    Dependency(KEY, "seller_id"),
    Dependency(KEY, "price"),
    Dependency(("product_id",), "product_category_name"),
    Dependency(("product_category_name",), "product_category_name_english"),
    Dependency(("seller_id",), "seller_city"),
    Dependency(("seller_id",), "seller_state"),
]


def test_gap_1_rules_that_hold():
    # One seller, one city; one category, one English name; one item, one price.
    assert holds(SHEET, ["seller_id"], "seller_city") is True
    assert holds(SHEET, ["product_category_name"], "product_category_name_english") is True
    assert holds(SHEET, list(KEY), "price") is True


def test_gap_1_rules_that_break():
    # "rio de janeiro" is in RJ for two sellers and in SP for the third: a city name does not
    # decide the state. And one order holds items of different prices.
    assert holds(SHEET, ["seller_city"], "seller_state") is False, (
        "seller_city -> seller_state must be False: 'rio de janeiro' appears with RJ and SP"
    )
    assert holds(SHEET, ["order_id"], "price") is False, (
        "order_id -> price must be False: order 040a4487 has items of 105.00 and 35.00"
    )


def test_gap_2_closure():
    got = closure({"product_id"}, RULES)
    want = {"product_id", "product_category_name", "product_category_name_english"}
    assert got == want, f"closure of product_id: got {sorted(got)}, want {sorted(want)}"
    assert closure({"seller_city"}, RULES) == {"seller_city"}, "seller_city decides nothing"
    assert closure(set(KEY), RULES) == set(COLUMNS), "the key must decide every column"


def test_gap_2_the_key_of_the_sheet():
    assert candidate_keys(COLUMNS, RULES) == [KEY]


def test_gap_3_rules_that_break_3nf():
    got = {str(dep) for dep in third_nf_violations(COLUMNS, RULES)}
    want = {
        "order_id -> order_status",  # decided by a part of the key: breaks 2NF, so 3NF too
        "order_id -> customer_city",
        "product_id -> product_category_name",  # decided through product_id, not a key
        "product_category_name -> product_category_name_english",
        "seller_id -> seller_city",
        "seller_id -> seller_state",
    }
    assert got == want, f"missing: {sorted(want - got)}; should not be there: {sorted(got - want)}"


def test_all_together_the_split_is_lossless():
    tables = split_by_left_side(COLUMNS, RULES)
    assert len(tables) == 5
    key = candidate_keys(COLUMNS, RULES)[0]  # needs your closure()
    assert any(set(key) <= set(table) for table in tables), "one table must hold the key"
    assert ("seller_id", "seller_city", "seller_state") in tables
    assert is_lossless(SHEET, tables)
    # A wrong split: cut at seller_city instead of seller_id. The two sellers in
    # "rio de janeiro" (RJ) and the one in SP get mixed up, and rows that never existed appear.
    wrong = [
        tuple(c for c in COLUMNS if c not in ("seller_id", "seller_state")),
        ("seller_id", "seller_city", "seller_state"),
    ]
    assert not is_lossless(SHEET, wrong)
