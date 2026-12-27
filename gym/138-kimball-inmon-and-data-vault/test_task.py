"""Tests for the Data Vault gaps of task.py. Run: uv run pytest gym/138-kimball-inmon-and-data-vault

The expected hash keys were computed by DuckDB with the lab's SQL,
md5(upper(trim(...)) || '||' || ...), so these tests also check that Python and SQL agree.
"""

import hashlib

from task import ORDERS, as_of, current_view, hash_diff, hash_key, load, load_satellite, split_row

PERSON = "2c45ab66a3dae52960147e76a35740ff"
FIRST_ORDER = "73c21d26eefa3d24be02a149b9e69017"


def test_hash_key_matches_the_sql_of_the_lab():
    # md5(upper(trim('2c45ab66...'))) in DuckDB
    assert hash_key(PERSON) == "6835ea1778e31d21f9b37b1c9933e628"
    # md5(upper(trim(order_id)) || '||' || upper(trim(customer_unique_id))) in DuckDB
    assert hash_key(FIRST_ORDER, PERSON) == "c13860e85eccc81bab3ed62d46014314"


def test_hash_key_cleans_the_parts():
    assert hash_key("  " + PERSON.upper() + " ") == hash_key(PERSON)
    assert hash_key(7) == hashlib.md5(b"7").hexdigest()  # a number is turned into text
    assert hash_key("A", "B") != hash_key("AB")  # the delimiter keeps the parts apart


def test_split_row_builds_the_link_and_the_satellite():
    parts = split_row(ORDERS[0], "shop.orders")
    link = parts["link_order_customer"]
    assert link == {
        "hk_order_customer": "c13860e85eccc81bab3ed62d46014314",
        "hk_order": hash_key(FIRST_ORDER),
        "hk_customer": "6835ea1778e31d21f9b37b1c9933e628",
        "load_dts": "2017-12-18 12:06:57",
        "record_source": "shop.orders",
    }
    sat = parts["sat_customer_address"]
    assert sat["hk_customer"] == "6835ea1778e31d21f9b37b1c9933e628"
    assert sat["hash_diff"] == "ac89357577277531ace06c228805125e"  # md5('79990||amambai||MS')
    assert (sat["zip_code_prefix"], sat["city"], sat["state"]) == ("79990", "amambai", "MS")
    assert sat["load_dts"] == "2017-12-18 12:06:57"
    assert sat["record_source"] == "shop.orders"


def test_load_satellite_inserts_only_changes():
    sat = []
    row = {"hk": "x", "load_dts": "2018-01-01", "hash_diff": hash_diff("a")}
    assert load_satellite(sat, row, "hk") is True
    same = {"hk": "x", "load_dts": "2018-02-01", "hash_diff": hash_diff("a")}
    assert load_satellite(sat, same, "hk") is False  # nothing changed: no row
    other_key = {"hk": "y", "load_dts": "2018-02-01", "hash_diff": hash_diff("a")}
    assert load_satellite(sat, other_key, "hk") is True  # another key starts its own history
    changed = {"hk": "x", "load_dts": "2018-03-01", "hash_diff": hash_diff("b")}
    assert load_satellite(sat, changed, "hk") is True
    back = {"hk": "x", "load_dts": "2018-04-01", "hash_diff": hash_diff("a")}
    assert load_satellite(sat, back, "hk") is True  # compared with the NEWEST row, not any row
    assert len(sat) == 4


def test_three_orders_of_one_person():
    vault = load(ORDERS)
    assert len(vault["hub_customer"]) == 1  # one person, however many orders
    assert len(vault["hub_order"]) == 3
    assert len(vault["link_order_customer"]) == 3
    assert len(vault["sat_customer_address"]) == 2  # the third order did not move
    assert vault["hub_customer"][0]["load_dts"] == "2017-12-18 12:06:57"  # first seen wins


def test_current_view_and_as_of():
    vault = load(ORDERS)
    sat = vault["sat_customer_address"]
    hk = hash_key(PERSON)
    now = current_view(sat, "hk_customer")
    assert list(now) == [hk]
    assert (now[hk]["city"], now[hk]["state"]) == ("santa maria", "RS")
    then = as_of(sat, "hk_customer", hk, "2018-01-01 00:00:00")
    assert (then["city"], then["state"]) == ("amambai", "MS")


def test_current_view_does_not_depend_on_the_order_of_rows():
    rows = [
        {"hk": "x", "load_dts": "2018-03-01", "v": "new"},
        {"hk": "x", "load_dts": "2018-01-01", "v": "old"},
        {"hk": "y", "load_dts": "2018-02-01", "v": "only"},
    ]
    view = current_view(rows, "hk")
    assert view["x"]["v"] == "new"
    assert view["y"]["v"] == "only"
