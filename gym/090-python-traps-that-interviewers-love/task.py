"""Python traps that interviewers love. Fill the five gaps marked "# YOUR CODE".

Check your lines (from the project folder, ~/orbit):

    uv run pytest gym/090-python-traps-that-interviewers-love

Then run the whole file, to see your functions on a tiny made-up night of the pipeline:

    uv run python gym/090-python-traps-that-interviewers-love/task.py

What the file does:
    1. reject(): adds a rejected order to a list. Its default must not be shared between calls,
       and a list that the caller gives must be filled, not replaced (gap 1).
    2. empty_buckets(): one empty list of rejected orders per rule, each list its own (gap 2).
    3. flag_bad_prices(): returns a flagged copy of a batch of orders and leaves the batch that
       came in exactly as it was, down to the lists inside each order (gap 3).
    4. sort_rides(): rides by city A to Z, and inside a city the highest fare first (gap 4).
    5. sort_sellers(): sellers by state Z to A, and inside a state the smallest revenue first:
       a text field descending, a number ascending (gap 5).
    6. main() runs everything on a few made-up rows.

Words used below:
    object, name      an object is a value living in memory; a name (variable) is a label stuck
                      on an object. `a = b` sticks a second label on the same object
    mutable           can be changed after it is made: list, dict, set. Immutable: cannot be
                      changed (int, float, str, tuple, None)
    default value     the value an argument gets when the caller leaves it out. Python computes
                      it ONCE, when the `def` line runs, and reuses that object at every call
    is                `a is b` is True when a and b are labels on the same object; `==` asks
                      whether two values are equal
    shallow copy      a new outer container that holds the same inner objects (list(x), x.copy(),
                      copy.copy(x)); deep copy: new copies all the way down (copy.deepcopy(x))
    dict comprehension  {key: value for key in keys}: builds a dict, running `value` anew per key
    sort key          what a sort compares: sorted(rows, key=lambda r: r["fare"]). A lambda is
                      a small function written in one line
    tuple key         a key of several values, (city, -fare): compared item by item, so the
                      second item decides only when the first ones are equal
    stable sort       a sort that keeps items with equal keys in the order they came in.
                      Python's sorted() and list.sort() are always stable, also with reverse=True
"""

import copy  # Python's module for copies: copy.copy (shallow) and copy.deepcopy (deep)

# --- 1. A list of rejected orders -------------------------------------------------------------


def reject(order_id, reason, rejected=None):
    """Add the pair (order_id, reason) to a list of rejected orders and return that list.

    In:  an order id, the reason, and optionally the list to add to.
    Out: the list with the new pair at its end. If the caller gave a list, it is THAT list
         (the same object), even if it was empty. If not, a new list made for this call only.
    Examples: reject("o2", "negative price") -> [("o2", "negative price")], and a second call
         reject("o5", "missing date") -> [("o5", "missing date")]: nothing left from the first.
    """
    # YOUR CODE (gap 1, 3 lines): if no list was given (rejected is None), make a new empty
    #   list now. Test with `is None`, not with `not rejected` and not with `rejected or []`:
    #   an empty list that the caller gave is "falsy" too, and must be kept, not replaced.
    #   Then append (order_id, reason) and return the list.
    return []


# --- 2. One bucket per rule -------------------------------------------------------------------


def empty_buckets(rules):
    """Return a dict with one empty list per rule, every list a separate object.

    In:  a list of rule names, for example ["negative price", "missing date"].
    Out: {"negative price": [], "missing date": []}, keys in the same order. Appending to one
         list must leave the others empty.
    """
    # YOUR CODE (gap 2, 1 line): dict.fromkeys(rules, []) is the trap: it puts ONE list behind
    #   every key. Build a new [] for each rule with a dict comprehension.
    return dict.fromkeys(rules)


# --- 3. A flagged copy of a batch -------------------------------------------------------------


def flag_bad_prices(batch):
    """Return a copy of the batch in which every order with a negative price gets a flag.

    In:  a list of orders; each order is a dict with "order_id", "price" and "flags" (a list
         of texts, often empty).
    Out: a new list of new dicts; an order with a price below 0 has "negative price" added at
         the end of its flags. The batch that came in must stay exactly as it was: the same
         prices and the same flags, because the pipeline saves it as the raw input for audits.
    """
    # YOUR CODE (gap 3, 1 line): replace the line below. `result = batch` is a second label on
    #   the same list; list(batch) or [dict(o) for o in batch] are shallow and still share the
    #   flags lists. Make a copy that shares no list or dict with `batch`.
    result = batch
    for order in result:  # (ready) flag the orders of the copy
        if order["price"] < 0:
            order["flags"].append("negative price")
    return result


# --- 4. Rides: city A to Z, the highest fare first -------------------------------------------


def sort_rides(rides):
    """Return a new list of the rides sorted by city A to Z, and inside a city by fare, highest
    first. Rides with the same city and the same fare keep the order they came in.

    In:  a list of dicts with "ride", "city" (text) and "fare" (a number). It is not changed.
    Out: a new sorted list of the same dicts.
    """
    # YOUR CODE (gap 4, 1 line): one sorted() call with a tuple key. Sorting by city and then,
    #   in a second sort, by fare would leave the rides sorted by fare only.
    return list(rides)


# --- 5. Sellers: state Z to A, the smallest revenue first ------------------------------------


def sort_sellers(sellers):
    """Return a new list of the sellers sorted by state Z to A, and inside a state by revenue,
    smallest first. Sellers with the same state and the same revenue keep their order.

    In:  a list of dicts with "seller", "state" (text, such as "SP") and "revenue" (a number).
         It is not changed.
    Out: a new sorted list of the same dicts.
    """
    # YOUR CODE (gap 5, 2 lines): a text cannot take a minus sign, so (-state, revenue) fails.
    #   Use two stable sorts: first by the LESS important field (revenue, smallest first) into
    #   a new list, then sort that list by the MORE important field (state, with reverse=True).
    return list(sellers)


# --- 6. A tiny made-up night of the pipeline -------------------------------------------------


def main():
    """Run the five functions on a few made-up rows and print what they return."""
    print("first night: ", reject("o2", "negative price"))
    print("second night:", reject("o5", "missing date"), "(must not hold o2)")
    mine = []
    reject("o7", "late", mine)
    print("a list I gave:", mine)

    buckets = empty_buckets(["negative price", "missing date"])
    if isinstance(buckets.get("negative price"), list):
        buckets["negative price"].append("o2")
    print("buckets:", buckets, "(missing date must stay empty)")

    batch = [
        {"order_id": "o1", "price": 120.0, "flags": []},
        {"order_id": "o2", "price": -5.0, "flags": ["late"]},
    ]
    before = copy.deepcopy(batch)  # a true snapshot, to check that the batch did not change
    flagged = flag_bad_prices(batch)
    print("flagged:", [o["flags"] for o in flagged])
    print("raw batch after:", [o["flags"] for o in batch], "unchanged:", batch == before)

    rides = [
        {"ride": "r1", "city": "Santos", "fare": 18.0},
        {"ride": "r2", "city": "Campinas", "fare": 30.0},
        {"ride": "r3", "city": "Santos", "fare": 42.5},
        {"ride": "r4", "city": "Campinas", "fare": 55.0},
    ]
    print("rides:", [r["ride"] for r in sort_rides(rides)], "(must be r4 r2 r3 r1)")

    sellers = [
        {"seller": "s1", "state": "MG", "revenue": 900.0},
        {"seller": "s2", "state": "SP", "revenue": 300.0},
        {"seller": "s3", "state": "MG", "revenue": 100.0},
        {"seller": "s4", "state": "SP", "revenue": 50.0},
    ]
    print("sellers:", [s["seller"] for s in sort_sellers(sellers)], "(must be s4 s2 s3 s1)")


if __name__ == "__main__":
    main()
