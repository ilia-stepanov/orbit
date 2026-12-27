"""Kimball, Inmon and Data Vault: the Data Vault side, by hand. Fill the four gaps marked
"# YOUR CODE".

Check your lines (from the project folder, ~/orbit):

    uv run pytest gym/138-kimball-inmon-and-data-vault

Then run the whole file, to see your functions load three real orders of one person who moved
from Amambai (state MS) to Santa Maria (state RS):

    uv run python gym/138-kimball-inmon-and-data-vault/task.py

No database is needed: the tables here are Python lists of dictionaries.

What the file does:
    1. hash_key(): the key of a hub or link row, computed from the business key(s) (gap 1).
    2. split_row(): one row of the source (an order with its customer's address) becomes four
       rows of the vault: a hub row for the customer, a hub row for the order, a link row
       between them, and a satellite row with the address (gap 2: the link and the satellite).
    3. load_satellite(): adds a satellite row only when something changed (gap 3).
    4. current_view(): the newest row of every key, rebuilt from the satellite (gap 4).
    5. as_of(): the row that was valid at a given moment (written for you).
    6. main() loads three orders and prints what each table holds.

Words used below:
    business key    the id that the business itself uses: order_id, customer_unique_id
    hub             a table with one row per business key, ever: the hash key, the key itself,
                    when it was first loaded and from which system
    link            a table with one row per relationship between hubs: "this order was placed
                    by this customer"; its own hash key comes from both business keys
    satellite       a table of descriptions with history, hanging off a hub or a link: one row
                    per version, never updated, only inserted
    hash key        md5 of the cleaned business key(s): the same key always gives the same 32
                    characters, so any loader can compute it without looking anything up
    md5             a function that turns any text into 32 hexadecimal characters (digits and
                    the letters a to f); hashlib.md5(b"AB").hexdigest() gives
                    'b86fc6b051f63d73de262d4c34e3a0a9'
    hash diff       md5 of all descriptive columns of a satellite row; equal hash diffs mean
                    nothing changed
    load_dts        "load date and time stamp": when the row reached the warehouse; here, the
                    moment of the order
    record_source   the system the row came from, such as "shop.orders"
    dictionary      Python's {name: value}; one row of a table here is one dictionary
"""

import hashlib

DELIMITER = "||"  # between the parts of a key: "A||B" is not the same as "AB||" or "A||B||"


# --- 1. Hash keys -----------------------------------------------------------------------------


def hash_key(*parts) -> str:
    """The hash key of one or more business keys.

    In:  one or more values, for example ("2c45ab66a3dae52960147e76a35740ff",) for a customer,
         or (order_id, customer_unique_id) for the link between an order and its customer.
    Out: 32 hexadecimal characters. Each part is cleaned first: turned into text, the spaces
         at both ends removed (strip), upper case (upper), so that " 2c45ab " and "2C45AB"
         give the same key. The cleaned parts are joined with DELIMITER, and md5 is taken of
         the result: hashlib.md5(text.encode()).hexdigest().
         This is the same as the lab's SQL: md5(upper(trim(a)) || '||' || upper(trim(b))).
    """
    # YOUR CODE (gap 1, 2 lines): clean each part, join them with DELIMITER, return the md5.
    return ""


def hash_diff(*values) -> str:
    """md5 of the descriptive values of a satellite row; None counts as an empty text.

    Not cleaned like a key: "Campinas" and "campinas" are different descriptions.
    """
    text = DELIMITER.join("" if v is None else str(v) for v in values)
    return hashlib.md5(text.encode()).hexdigest()


# --- 2. One source row becomes four vault rows ------------------------------------------------


def split_row(row: dict, record_source: str) -> dict:
    """Split one source row into the rows of two hubs, one link and one satellite.

    In:  row, a dictionary with order_id, customer_unique_id, zip_code_prefix, city, state
         and purchased_at (the moment of the order, used as load_dts); record_source, such as
         "shop.orders".
    Out: {"hub_customer": {...}, "hub_order": {...}, "link_order_customer": {...},
          "sat_customer_address": {...}}, each a row (a dictionary).
    """
    load_dts = row["purchased_at"]
    hk_customer = hash_key(row["customer_unique_id"])
    hk_order = hash_key(row["order_id"])
    hub_customer = {
        "hk_customer": hk_customer,
        "customer_unique_id": row["customer_unique_id"],
        "load_dts": load_dts,
        "record_source": record_source,
    }
    hub_order = {
        "hk_order": hk_order,
        "order_id": row["order_id"],
        "load_dts": load_dts,
        "record_source": record_source,
    }
    # YOUR CODE (gap 2, about 12 lines): build the two missing rows.
    #   link_order_customer: "hk_order_customer" = hash_key(order_id, customer_unique_id), in
    #     that order; then "hk_order", "hk_customer", "load_dts", "record_source".
    #   sat_customer_address: "hk_customer", "load_dts", "record_source",
    #     "hash_diff" = hash_diff(zip_code_prefix, city, state), in that order, and the three
    #     values themselves under the keys "zip_code_prefix", "city", "state".
    link_order_customer = {}
    sat_customer_address = {}
    return {
        "hub_customer": hub_customer,
        "hub_order": hub_order,
        "link_order_customer": link_order_customer,
        "sat_customer_address": sat_customer_address,
    }


def load_hub(hub: list, new_row: dict, key: str) -> bool:
    """Add a hub (or link) row unless its hash key is already there. Returns True if added.

    `key` is the name of the hash key column, such as "hk_customer". Written for you.
    """
    if any(r[key] == new_row[key] for r in hub):
        return False  # the business key is known: its first load date stays
    hub.append(new_row)
    return True


# --- 3. A satellite only grows when something changed -----------------------------------------


def load_satellite(sat: list, new_row: dict, key: str) -> bool:
    """Append new_row to the satellite only if it differs from the newest row of its key.

    In:  sat, the list of rows so far; new_row, a candidate row with a "hash_diff" and a
         "load_dts"; key, the name of the parent's hash key column ("hk_customer").
    Out: True if the row was added, False if nothing had changed. Rows are never changed or
         removed: that is why a satellite keeps the whole history.
    """
    # YOUR CODE (gap 3, about 4 lines): among the rows of sat with the same key as new_row,
    #   find the one with the largest load_dts (if any). If there is one and its hash_diff
    #   equals new_row["hash_diff"], return False. Otherwise append new_row and return True.
    return False


# --- 4. The current view, rebuilt from a satellite --------------------------------------------


def current_view(sat: list, key: str) -> dict:
    """The newest row of every key: what the satellite says is true now.

    In:  the satellite's rows, the name of the hash key column.
    Out: a dictionary {hash key: its row with the largest load_dts}.
    """
    # YOUR CODE (gap 4, about 4 lines): go through the rows; keep a row for its key when the
    #   key is new or when its load_dts is larger than that of the row kept so far.
    return {}


# --- 5. The row valid at a moment (written for you) -------------------------------------------


def as_of(sat: list, key: str, hk: str, moment: str):
    """The row of hash key `hk` that was valid at `moment`: the newest one loaded at or before
    it. None if the key had no row yet. Moments are texts like "2018-01-01 00:00:00", which
    sort in time order because every part has a fixed number of digits.
    """
    rows = [r for r in sat if r[key] == hk and r["load_dts"] <= moment]
    return max(rows, key=lambda r: r["load_dts"]) if rows else None


# --- 6. Three real orders of one person -------------------------------------------------------

# One person of the shop: two real orders (Amambai, MS, then Santa Maria, RS), and a third,
# made-up order from the same address in Santa Maria, to show that an unchanged address adds no
# satellite row.
ORDERS = [
    {
        "order_id": "73c21d26eefa3d24be02a149b9e69017",
        "customer_unique_id": "2c45ab66a3dae52960147e76a35740ff",
        "zip_code_prefix": "79990",
        "city": "amambai",
        "state": "MS",
        "purchased_at": "2017-12-18 12:06:57",
    },
    {
        "order_id": "b7d132ccaa4a7e53c9fb25ff9979fc35",
        "customer_unique_id": "2c45ab66a3dae52960147e76a35740ff",
        "zip_code_prefix": "97020",
        "city": "santa maria",
        "state": "RS",
        "purchased_at": "2018-08-02 12:05:57",
    },
    {
        "order_id": "made-up-third-order",
        "customer_unique_id": "2c45ab66a3dae52960147e76a35740ff",
        "zip_code_prefix": "97020",
        "city": "santa maria",
        "state": "RS",
        "purchased_at": "2018-09-10 10:00:00",
    },
]


def load(orders: list) -> dict:
    """Load source rows into an empty vault; return its four tables (lists of rows)."""
    vault = {
        "hub_customer": [],
        "hub_order": [],
        "link_order_customer": [],
        "sat_customer_address": [],
    }
    for row in orders:
        parts = split_row(row, "shop.orders")
        load_hub(vault["hub_customer"], parts["hub_customer"], "hk_customer")
        load_hub(vault["hub_order"], parts["hub_order"], "hk_order")
        load_hub(vault["link_order_customer"], parts["link_order_customer"], "hk_order_customer")
        load_satellite(vault["sat_customer_address"], parts["sat_customer_address"], "hk_customer")
    return vault


def main() -> None:
    vault = load(ORDERS)
    for name, rows in vault.items():
        print(f"{name}: {len(rows)} rows")
    hk = hash_key(ORDERS[0]["customer_unique_id"])
    print("hash key of the person:", hk)
    now = current_view(vault["sat_customer_address"], "hk_customer").get(hk)
    print("where the person lives now:", now and (now["city"], now["state"]))
    then = as_of(vault["sat_customer_address"], "hk_customer", hk, "2018-01-01 00:00:00")
    print("where the person lived on 2018-01-01:", then and (then["city"], then["state"]))


if __name__ == "__main__":
    main()
