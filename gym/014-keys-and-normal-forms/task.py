"""Your task for 'Keys and normal forms': find the rules a sheet repeats, and the ones that break 3NF.

Fill in the three places marked "# YOUR CODE". Each needs one to three lines. Then run, from
the project folder (~/orbit):

    uv run pytest gym/014-keys-and-normal-forms

The tests say which function is still wrong. When all of them pass, your code finds the same
split of the sheet as the finished version in src/scratch/db/normalize.py. The solution is at
the end of the iteration page, under "Answers: practice".

What this file does:
    1. holds() checks one rule "lhs -> rhs" on the rows of a sheet.          (gap 1)
    2. closure() follows the rules from some columns to everything they decide. (gap 2)
    3. candidate_keys() uses closure() to find the keys of the sheet (given).
    4. breaks_3nf() says whether one rule breaks the third normal form, and
       third_nf_violations() lists all such rules.                       (gap 3)
    5. split_by_left_side() makes one table per left side, and is_lossless() joins the
       tables back and compares them with the sheet (given).

Words used below:
    row             one line of the sheet, here a dictionary: {"seller_id": "6560211a", ...}
    rule            a functional dependency "lhs -> rhs": every value of the left side (lhs,
                    one or more columns) comes with exactly one value of the right side (rhs,
                    one column). seller_id -> seller_city: one seller, one city.
    set             a Python collection without repeats; a <= b means "every element of a is
                    in b"
    superkey        columns that decide every column of the sheet
    candidate key   a superkey with nothing to spare
    prime column    a column that is part of a candidate key
    third normal form (3NF): every rule "X -> A" either has a superkey X, or a prime A
"""

from dataclasses import dataclass
from itertools import combinations


@dataclass(frozen=True)
class Dependency:
    """One rule "lhs -> rhs": the columns in lhs decide the column rhs."""

    lhs: tuple[str, ...]
    rhs: str

    def __str__(self) -> str:
        left = self.lhs[0] if len(self.lhs) == 1 else "(" + ", ".join(self.lhs) + ")"
        return f"{left} -> {self.rhs}"


def holds(rows: list[dict], lhs: list[str], rhs: str) -> bool:
    """Check the rule lhs -> rhs on the rows.

    In:  the rows, the columns of the left side, the column of the right side.
    Out: True if every value of the left side comes with one single value of the right side.
    Example: seller_id -> seller_city is True (one seller, one city); seller_city ->
    seller_state is False in the shop (a seller in "rio de janeiro", RJ, and one in
    "rio de janeiro", SP).
    """
    seen = {}  # value of the left side -> the right-side value we saw with it
    for row in rows:
        key = tuple(row[column] for column in lhs)  # e.g. ("6560211a",)
        value = row[rhs]  # e.g. "sao paulo"
        # YOUR CODE (gap 1, 2 lines): if this key is already in `seen` with a different
        # value, the rule is broken: return False.

        seen[key] = value  # remember the right side we saw with this left side
    return True


def closure(attributes: set[str], dependencies: list[Dependency]) -> set[str]:
    """Every column that a set of columns decides, directly or through a chain of rules.

    In:  a set of columns, and the rules.
    Out: the set itself plus every column the rules reach from it.
    Example: from {"product_id"}, the rule product_id -> product_category_name reaches the
    category, and product_category_name -> product_category_name_english reaches the English
    name: the closure has all three.
    """
    result = set(attributes)
    changed = True
    while changed:  # go over the rules again until a whole pass adds nothing
        changed = False
        for dep in dependencies:
            pass
            # YOUR CODE (gap 2, 3 lines): if every column of dep.lhs is in `result`, and
            # dep.rhs is not, add dep.rhs to `result` and set `changed = True`.
    return result


def is_superkey(attributes, columns: list[str], dependencies: list[Dependency]) -> bool:
    """True if the columns decide every column of the sheet."""
    return closure(set(attributes), dependencies) >= set(columns)


def candidate_keys(columns: list[str], dependencies: list[Dependency]) -> list[tuple]:
    """The smallest column sets that decide every column, smallest first (given).

    Tries every combination of columns, one column, then two, ... and keeps those that are
    superkeys and do not contain a key found before.
    """
    keys: list[tuple] = []
    for size in range(1, len(columns) + 1):
        for candidate in combinations(columns, size):
            if any(set(key) <= set(candidate) for key in keys):
                continue
            if is_superkey(candidate, columns, dependencies):
                keys.append(candidate)
        if keys:
            return keys  # every key of this size is found; bigger ones would hold a key
    return keys


def breaks_3nf(dep: Dependency, columns: list[str], dependencies: list[Dependency], prime: set):
    """Does one rule break the third normal form?

    In:  the rule, the columns of the sheet, all the rules, and the prime columns (the columns
         that are part of some candidate key).
    Out: True when the left side of the rule is not a superkey (it does not decide the whole
         row) AND its right side is not a prime column.
    Example: seller_id -> seller_city breaks it: seller_id does not decide the price or the
    order, and seller_city is in no key. (order_id, order_item_id) -> price does not: that
    left side is the key itself.
    """
    # YOUR CODE (gap 3, 1 line): return the condition above. is_superkey() is defined above.
    return False


def third_nf_violations(columns: list[str], dependencies: list[Dependency]) -> list[Dependency]:
    """The rules that break the third normal form (given): breaks_3nf() for every rule."""
    prime = {column for key in candidate_keys(columns, dependencies) for column in key}
    return [dep for dep in dependencies if breaks_3nf(dep, columns, dependencies, prime)]


def split_by_left_side(columns: list[str], dependencies: list[Dependency]) -> list[tuple]:
    """One table per left side: its key and the columns it decides (given).

    Out: a list of tables, each a tuple of column names, key first, in the order of `columns`.
    With seller_id -> seller_city and seller_id -> seller_state this gives the table
    (seller_id, seller_city, seller_state).
    """
    groups: dict[tuple, set] = {}
    for dep in dependencies:
        groups.setdefault(dep.lhs, set(dep.lhs)).add(dep.rhs)
    return [tuple(c for c in columns if c in group) for group in groups.values()]


def is_lossless(rows: list[dict], tables: list[tuple]) -> bool:
    """Split the rows into the tables, join them back, and compare with the rows (given).

    Each table keeps its columns, each different row once. The join adds one table at a time,
    always one that shares a column with what is joined so far, and matches the rows that
    agree on every shared column.
    """
    parts = [
        [dict(t) for t in {tuple((c, row[c]) for c in table) for row in rows}] for table in tables
    ]
    joined, waiting = parts[0], parts[1:]
    while waiting:
        part = next(p for p in waiting if set(p[0]) & set(joined[0]))
        waiting.remove(part)
        shared = set(part[0]) & set(joined[0])
        joined = [{**a, **b} for a in joined for b in part if all(a[c] == b[c] for c in shared)]
    as_set = {tuple(sorted(row.items())) for row in joined}
    return len(joined) == len(rows) and as_set == {tuple(sorted(r.items())) for r in rows}
