"""Normalization by hand: find where a table repeats itself, and split it until each fact is stored once.

This is the finished version of what you write in gym/014-keys-and-normal-forms/task.py, for
the iteration 'Keys and normal forms'. It works on rows in Python (a list of dictionaries, one
per row, such as {"order_id": "e481f51c...", "seller_city": "campinas", ...}); no database is
needed. The test in tests/test_scratch_normalize.py compares it with SQLite and with
PostgreSQL: the tables it designs are loaded into the database, joined back there, and must
give exactly the sheet we started from.

How to use it:

    from scratch.db.normalize import Dependency, find_dependencies, synthesize_3nf
    rules = find_dependencies(rows, columns)        # what holds in this data
    tables = synthesize_3nf(columns, rules)          # the split into third normal form
    is_lossless(rows, tables)                        # do the parts give back the sheet?

What this file does:
    1. holds() checks one rule "lhs -> rhs" on the rows: does every value of lhs come with
       exactly one value of rhs? find_dependencies() tries every rule with one column (or a
       few) on the left, and keeps those that hold. find_keys() finds the column sets whose
       values are different in every row.
    2. closure() follows the rules from a set of columns to everything they decide.
       candidate_keys() uses it to find the smallest column sets that decide every column.
    3. second_nf_violations() and third_nf_violations() list the rules that break the second
       and the third normal form.
    4. minimal_cover() removes the rules that follow from others, and synthesize_3nf() makes
       one table per left side: the split into third normal form.
    5. project(), natural_join() and is_lossless() split the rows into those tables and join
       them back, to check that nothing was lost and nothing was invented.

Words used below:
    column set      a few columns taken together, such as (order_id, order_item_id)
    functional dependency, or rule, written lhs -> rhs ("lhs decides rhs"): every value of the
                    left side (lhs) comes with exactly one value of the right side (rhs) in
                    every row. seller_id -> seller_city: one seller, one city.
    superkey        a column set that decides every column of the table
    candidate key   a superkey with nothing to spare: remove any column and it stops being one
    prime column    a column that is part of some candidate key
    closure         every column that a column set decides, directly or through other rules
    normal form     a level of tidiness of a table: first (1NF: one value per cell), second (2NF:
                    no column decided by only part of a key), third (3NF: no column decided by
                    something that is not a key)
    lossless        a split whose parts, joined back, give exactly the original rows
    natural join    a join on all the columns that two tables have in common
    None            Python's empty value. Here it counts as an ordinary value, as NULL does in
                    GROUP BY: two rows with None in a column have the same value there.
"""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from itertools import combinations

# One row of a table: column name -> value.
Row = Mapping[str, object]


@dataclass(frozen=True)
class Dependency:
    """One rule "lhs -> rhs": the columns in lhs decide the value of the column rhs."""

    lhs: tuple[str, ...]
    rhs: str

    def __str__(self) -> str:
        left = self.lhs[0] if len(self.lhs) == 1 else "(" + ", ".join(self.lhs) + ")"
        return f"{left} -> {self.rhs}"


@dataclass(frozen=True)
class Table:
    """One table of a design: its columns, and the columns of its primary key."""

    columns: tuple[str, ...]
    key: tuple[str, ...]


# ---------------------------------------------------------------------------------------------
# 1. Rules that hold in the data.
# ---------------------------------------------------------------------------------------------


def holds(rows: Iterable[Row], lhs: Sequence[str], rhs: str) -> bool:
    """Check the rule lhs -> rhs on the rows.

    In:  the rows, the columns of the left side, and the column of the right side.
    Out: True if every value of the left side comes with one single value of the right side.
    Example: seller_id -> seller_city holds (each seller has one city); seller_city ->
    seller_state does not (there is a "belo horizonte" in two states).
    """
    seen: dict[tuple, object] = {}  # value of the left side -> the right-side value seen with it
    for row in rows:
        key = tuple(row[column] for column in lhs)
        value = row[rhs]
        if key in seen and seen[key] != value:
            return False  # the same left side with two different right sides: the rule breaks
        seen[key] = value
    return True


def conflicts(rows: Iterable[Row], lhs: Sequence[str], rhs: str) -> dict[tuple, set]:
    """List the values of the left side that come with more than one right-side value.

    In:  the rows, the left side and the right side of a rule.
    Out: {left-side value: the set of right-side values seen with it}, only for the values
         that break the rule. Empty when the rule holds.
    Example: for customer_city -> customer_state on the shop, ("planalto",) maps to
    {"BA", "PR", "RS", "SP"}: four towns called Planalto.
    """
    seen: dict[tuple, set] = {}
    for row in rows:
        seen.setdefault(tuple(row[column] for column in lhs), set()).add(row[rhs])
    return {key: values for key, values in seen.items() if len(values) > 1}


class _DistinctCounter:
    """Counts the different value combinations of column sets, and remembers every count.

    The values of each column are copied once into a list. Counting a column set then zips
    those lists together (zip makes the tuples in fast C code) and puts them into a set.
    """

    def __init__(self, rows: Sequence[Row], columns: Sequence[str]):
        self.values = {column: [row[column] for row in rows] for column in columns}
        self.counts: dict[frozenset, int] = {}

    def __call__(self, column_set: Iterable[str]) -> int:
        key = frozenset(column_set)
        if key not in self.counts:
            self.counts[key] = len(set(zip(*(self.values[column] for column in sorted(key)))))
        return self.counts[key]


def find_dependencies(
    rows: Sequence[Row], columns: Sequence[str], max_lhs: int = 1
) -> list[Dependency]:
    """Find every rule "lhs -> rhs" that holds in the rows, with at most max_lhs columns on the left.

    In:  the rows, the columns to look at (in the order to report them), and the largest left
         side to try. 1 tries every single column; 2 also every pair, which takes much longer.
    Out: the rules that hold, without the ones that say nothing new: a rule whose left side
         holds a smaller left side that already decides the same column is left out, and so is
         a rule whose right side is part of its left side.

    How: lhs -> rhs holds exactly when lhs has as many different values as lhs and rhs
    together. If 3,095 sellers give 3,095 different (seller, city) pairs, no seller has two
    cities. Counting is faster than checking row by row, and each count is kept for reuse.

    A rule found in the data is a fact about these rows, not a law of the business: a rule
    that holds today by chance can break with tomorrow's rows. A person decides which ones
    are real.
    """
    count = _DistinctCounter(rows, columns)
    found: list[Dependency] = []
    for size in range(1, max_lhs + 1):
        for lhs in combinations(columns, size):
            for rhs in columns:
                if rhs in lhs:
                    continue  # "order_id decides order_id" is always true, and says nothing
                # Skip it if a smaller part of this left side already decides rhs.
                if any(set(dep.lhs) < set(lhs) and dep.rhs == rhs for dep in found):
                    continue
                if count(lhs) == count((*lhs, rhs)):
                    found.append(Dependency(tuple(lhs), rhs))
    return found


def find_keys(rows: Sequence[Row], columns: Sequence[str], max_size: int = 2) -> list[tuple]:
    """Find the smallest column sets whose values are different in every row of the data.

    In:  the rows, the columns, and the most columns a key may have.
    Out: the column sets (as tuples, in the order of `columns`) that are unique in the rows and
         contain no smaller unique set. These are the keys the data allows; again, the data
         can only show that a key is possible, not that the business promises it.
    """
    total = len(rows)
    count = _DistinctCounter(rows, columns)
    keys: list[tuple] = []
    for size in range(1, max_size + 1):
        for column_set in combinations(columns, size):
            if any(set(key) <= set(column_set) for key in keys):
                continue  # it contains a smaller key, so it is not the smallest
            if count(column_set) == total:
                keys.append(column_set)
    return keys


# ---------------------------------------------------------------------------------------------
# 2. Closure and candidate keys: reasoning with the rules, without the rows.
# ---------------------------------------------------------------------------------------------


def closure(attributes: Iterable[str], dependencies: Iterable[Dependency]) -> frozenset:
    """Every column that a set of columns decides, directly or through a chain of rules.

    In:  a set of columns, and the rules.
    Out: the set itself plus every column reached by applying the rules again and again.
    Example: with product_id -> product_category_name and product_category_name ->
    product_category_name_english, the closure of {product_id} holds all three columns.
    """
    dependencies = list(dependencies)
    result = set(attributes)
    changed = True
    while changed:  # repeat until a whole pass over the rules adds nothing
        changed = False
        for dep in dependencies:
            if set(dep.lhs) <= result and dep.rhs not in result:
                result.add(dep.rhs)  # we know the left side, so we know the right side too
                changed = True
    return frozenset(result)


def is_superkey(
    attributes: Iterable[str], columns: Sequence[str], dependencies: Iterable[Dependency]
) -> bool:
    """True if the columns decide every column of the table (their closure is the whole table)."""
    return closure(attributes, dependencies) >= set(columns)


def candidate_keys(columns: Sequence[str], dependencies: Sequence[Dependency]) -> list[tuple]:
    """Find every candidate key: the smallest column sets that decide every column.

    In:  the columns of the table and its rules.
    Out: the candidate keys as tuples, in the order of `columns`, smallest first.

    How: a column that no rule decides (it is never on a right side) must be in every key,
    because nothing else can give its value. A column that is decided but decides nothing
    (only on right sides) is never needed in a key. The columns in between are tried in
    every combination, smallest first, on top of the ones that must be there.
    """
    on_right = {dep.rhs for dep in dependencies}
    on_left = {column for dep in dependencies for column in dep.lhs}
    must = [column for column in columns if column not in on_right]
    maybe = [column for column in columns if column in on_right and column in on_left]
    keys: list[tuple] = []
    for size in range(len(maybe) + 1):
        for extra in combinations(maybe, size):
            candidate = set(must) | set(extra)
            if any(set(key) <= candidate for key in keys):
                continue  # holds a key already found, so it has columns to spare
            if is_superkey(candidate, columns, dependencies):
                keys.append(tuple(column for column in columns if column in candidate))
    return keys


def prime_columns(columns: Sequence[str], dependencies: Sequence[Dependency]) -> set[str]:
    """The columns that belong to at least one candidate key."""
    return {column for key in candidate_keys(columns, dependencies) for column in key}


# ---------------------------------------------------------------------------------------------
# 3. Which rules break the second and the third normal form.
# ---------------------------------------------------------------------------------------------


def second_nf_violations(
    columns: Sequence[str], dependencies: Sequence[Dependency]
) -> list[Dependency]:
    """The rules that break the second normal form: a partial dependency.

    A column that is not part of any key (not prime) is decided by only a part of a candidate
    key. Example: in a sheet with one row per order item, the key is (order_id,
    order_item_id), and order_id alone decides order_status. So the status is written again
    on every item of the order.
    """
    keys = candidate_keys(columns, dependencies)
    prime = {column for key in keys for column in key}
    return [
        dep
        for dep in dependencies
        if dep.rhs not in prime and any(set(dep.lhs) < set(key) for key in keys)
    ]


def third_nf_violations(
    columns: Sequence[str], dependencies: Sequence[Dependency]
) -> list[Dependency]:
    """The rules that break the third normal form.

    A rule X -> A breaks it when X is not a superkey (it does not decide the whole row) and A
    is not part of any key. That covers the partial dependencies of the second normal form
    and the transitive ones: the key decides seller_id, and seller_id decides seller_city, so
    the city is decided "through" something that is not a key.
    """
    prime = prime_columns(columns, dependencies)
    return [
        dep
        for dep in dependencies
        if dep.rhs not in dep.lhs
        and not is_superkey(dep.lhs, columns, dependencies)
        and dep.rhs not in prime
    ]


# ---------------------------------------------------------------------------------------------
# 4. The split: a minimal set of rules, then one table per left side.
# ---------------------------------------------------------------------------------------------


def minimal_cover(dependencies: Sequence[Dependency]) -> list[Dependency]:
    """Remove what is extra from a list of rules, without changing what they decide.

    In:  rules with one column on the right side each.
    Out: an equivalent list where
         - no rule has a column on the left that it does not need: if (order_id,
           order_item_id) -> order_status, but order_id -> order_status already follows from
           the rules, the left side shrinks to order_id;
         - no rule follows from the others: with a -> b, b -> c and a -> c, the last one is
           removed, because a reaches c through b.
    """
    rules = [dep for dep in dependencies if dep.rhs not in dep.lhs]
    # Step 1: shrink every left side as far as the rules allow.
    shrunk: list[Dependency] = []
    for dep in rules:
        lhs = list(dep.lhs)
        for column in list(lhs):
            rest = [c for c in lhs if c != column]
            if rest and dep.rhs in closure(rest, rules):
                lhs = rest  # this column is not needed to decide the right side
        new = Dependency(tuple(lhs), dep.rhs)
        if new not in shrunk:
            shrunk.append(new)
    # Step 2: drop every rule that the remaining ones already imply.
    cover = list(shrunk)
    for dep in shrunk:
        others = [other for other in cover if other != dep]
        if dep.rhs in closure(dep.lhs, others):
            cover = others
    return cover


def synthesize_3nf(columns: Sequence[str], dependencies: Sequence[Dependency]) -> list[Table]:
    """Design tables in third normal form from the rules (the "synthesis" method, Bernstein 1976).

    In:  the columns of the sheet and its rules.
    Out: a list of tables. Every table has a key, every rule of the minimal cover lives inside
         one table, and the tables can be joined back into the sheet without losing or
         inventing rows.

    How:
        1. Take the minimal cover of the rules.
        2. Make one table for each left side: the left side is its key, and the columns it
           decides are the other columns. seller_id -> seller_city and seller_id ->
           seller_state give the table (seller_id, seller_city, seller_state).
        3. If no table holds a whole candidate key of the sheet, add a table that is only that
           key: it is what joins the others together.
        4. Remove a table whose columns are all inside another table.
    The textbook method also merges two tables whose keys decide each other (a one-to-one
    link). The sheet of our iteration has none, so this version leaves that step out.
    """
    position = {column: i for i, column in enumerate(columns)}

    def ordered(column_set: Iterable[str]) -> tuple[str, ...]:
        return tuple(sorted(set(column_set), key=position.__getitem__))

    # Steps 1 and 2: group the rules of the minimal cover by their left side.
    groups: dict[frozenset, set[str]] = {}
    for dep in minimal_cover(dependencies):
        groups.setdefault(frozenset(dep.lhs), set()).add(dep.rhs)
    tables = [Table(ordered(lhs | rhs), ordered(lhs)) for lhs, rhs in groups.items()]
    # Step 3: make sure one table holds a candidate key.
    keys = candidate_keys(columns, dependencies)
    if not any(set(key) <= set(table.columns) for key in keys for table in tables):
        tables.insert(0, Table(keys[0], keys[0]))
    # Step 4: drop tables that are contained in another one.
    kept = [
        table
        for i, table in enumerate(tables)
        if not any(
            set(table.columns) < set(other.columns)
            or (set(table.columns) == set(other.columns) and j < i)
            for j, other in enumerate(tables)
            if j != i
        )
    ]
    # The table with the sheet's key first, the others in the order of their keys' columns.
    return sorted(
        kept,
        key=lambda t: (
            not is_superkey(t.key, columns, dependencies),
            [position[c] for c in t.key],
        ),
    )


# ---------------------------------------------------------------------------------------------
# 5. Split the rows, join them back, and compare.
# ---------------------------------------------------------------------------------------------


def first_normal_form(rows: Iterable[Row], column: str) -> list[dict]:
    """Turn a cell that holds a list into one row per element (first normal form).

    In:  rows where `column` holds a list or tuple, such as {"order_id": "a", "products":
         ["p1", "p2"]}.
    Out: one row per element, the other columns copied: {"order_id": "a", "products": "p1"}
         and {"order_id": "a", "products": "p2"}. PostgreSQL does the same with unnest().
    """
    return [{**row, column: value} for row in rows for value in row[column]]


def project(rows: Iterable[Row], columns: Sequence[str]) -> list[dict]:
    """Keep only some columns, and each different row once (SELECT DISTINCT columns).

    In:  the rows and the columns to keep.
    Out: a list of rows with only those columns, without repeats, in the order first seen.
    """
    seen: dict[tuple, dict] = {}
    for row in rows:
        values = tuple(row[column] for column in columns)
        if values not in seen:
            seen[values] = dict(zip(columns, values))
    return list(seen.values())


def natural_join(left: Sequence[Row], right: Sequence[Row]) -> list[dict]:
    """Join two lists of rows on every column they share (a natural join, by hashing).

    In:  two lists of rows.
    Out: one merged row for every pair of rows that agree on all the shared columns. With no
         shared column, every row meets every row (a cross join), as in SQL.
    How: the right rows go into a dictionary by their shared values (a hash table), and every
    left row looks up its partners there in one step. None matches None here, like
    IS NOT DISTINCT FROM in SQL, not like "=".
    """
    if not left or not right:
        return []
    shared = [column for column in left[0] if column in right[0]]
    index: dict[tuple, list[Row]] = {}
    for row in right:
        index.setdefault(tuple(row[column] for column in shared), []).append(row)
    return [
        {**lrow, **rrow}
        for lrow in left
        for rrow in index.get(tuple(lrow[column] for column in shared), [])
    ]


def split(rows: Sequence[Row], tables: Sequence[Table]) -> list[list[dict]]:
    """Split the rows into the tables of a design: one projection per table."""
    return [project(rows, table.columns) for table in tables]


def join_all(parts: Sequence[Sequence[Row]]) -> list[dict]:
    """Join a list of tables back into one, always next to a table that shares a column.

    In:  the parts, the one with the sheet's key first.
    Out: the joined rows. The order matters for speed, not for the result: joining two parts
    with nothing in common first (orders and sellers) would make every order meet every
    seller, hundreds of millions of rows, before the next join removed them again.
    """
    result = list(parts[0])
    waiting = list(parts[1:])
    while waiting:
        columns = set(result[0]) if result else set()
        # The next part to join: the first one that shares a column, else the first one.
        pick = next((p for p in waiting if p and columns & set(p[0])), waiting[0])
        waiting.remove(pick)
        result = natural_join(result, pick)
    return result


def is_lossless(rows: Sequence[Row], tables: Sequence[Table]) -> bool:
    """Split the rows into the tables, join them back, and compare with the original rows.

    Out: True if the join gives exactly the same set of rows: none lost, none invented.
    A bad split, for example cutting the sheet at seller_city instead of seller_id, gives
    rows that never existed (every seller of a city meets every order sold from that city).
    """
    if not rows:
        return True
    columns = list(rows[0])
    back = join_all(split(rows, tables))
    original = {tuple(row[c] for c in columns) for row in rows}
    joined = {tuple(row[c] for c in columns) for row in back}
    return len(back) == len(original) and joined == original
