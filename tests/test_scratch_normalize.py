"""Tests for scratch.db.normalize, the normalization of 'Keys and normal forms'.

There is no well-known library that normalizes tables, so the reference is a database:
    - SQLite (the small database inside Python) on a sheet of a few rows: it makes the parts
      with SELECT DISTINCT and joins them back with NATURAL JOIN, and must agree with our
      Python split and join, also on a wrong split that invents rows.
    - PostgreSQL on the real sheet of 112,650 order items: the database loads the parts our
      code designed, checks their keys, joins them back, and must find no row missing and no
      row invented. This test is skipped when the shop's database is not reachable; it uses
      only temporary tables, so it changes nothing in the database.
The other tests check our functions against brute force: trying every rule and every column
set by hand on small inputs.
"""

import importlib.util
import re
import sqlite3
from collections import Counter
from itertools import combinations
from pathlib import Path

import pytest

from scratch.db.normalize import (
    Dependency,
    Table,
    candidate_keys,
    closure,
    conflicts,
    find_dependencies,
    find_keys,
    first_normal_form,
    holds,
    is_lossless,
    is_superkey,
    join_all,
    minimal_cover,
    natural_join,
    project,
    second_nf_violations,
    split,
    synthesize_3nf,
    third_nf_violations,
)

PROJECT = Path(__file__).resolve().parents[1]
FOLDER = PROJECT / "sql" / "014-keys-and-normal-forms"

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
# Six real order items of the shop (ids cut to 8 characters), plus a product with no category
# (None), as 1,603 items of the real sheet have.
SHEET = [
    dict(zip(COLUMNS, values))
    for values in [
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
        ("6e984cc4", 2, "delivered", "sao paulo", "0aa1b2c3", None, None, "6560211a",
         "sao paulo", "SP", 12.50),
    ]
]  # fmt: skip
KEY = ("order_id", "order_item_id")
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
DESIGN = [
    Table(("order_id", "order_item_id", "product_id", "seller_id", "price"), KEY),
    Table(("order_id", "order_status", "customer_city"), ("order_id",)),
    Table(("product_id", "product_category_name"), ("product_id",)),
    Table(("product_category_name", "product_category_name_english"), ("product_category_name",)),
    Table(("seller_id", "seller_city", "seller_state"), ("seller_id",)),
]


def brute_force_holds(rows, lhs, rhs) -> bool:
    """The definition, word for word: no two rows agree on lhs and differ on rhs."""
    return not any(
        all(a[c] == b[c] for c in lhs) and a[rhs] != b[rhs] for a, b in combinations(rows, 2)
    )


def test_holds_and_conflicts():
    assert holds(SHEET, ["seller_id"], "seller_city")
    assert not holds(SHEET, ["seller_city"], "seller_state")
    assert conflicts(SHEET, ["seller_city"], "seller_state") == {("rio de janeiro",): {"RJ", "SP"}}
    assert conflicts(SHEET, ["seller_id"], "seller_city") == {}
    # None is an ordinary value, as NULL is in GROUP BY: one None category, one None name.
    assert holds(SHEET, ["product_category_name"], "product_category_name_english")


def test_find_dependencies_matches_brute_force():
    found = set(find_dependencies(SHEET, COLUMNS, max_lhs=1))
    expected = {
        Dependency((lhs,), rhs)
        for lhs in COLUMNS
        for rhs in COLUMNS
        if lhs != rhs and brute_force_holds(SHEET, [lhs], rhs)
    }
    assert found == expected
    # Every rule of the business with one column on the left holds in these rows.
    assert {d for d in RULES if len(d.lhs) == 1} <= found


def test_find_dependencies_keeps_only_minimal_left_sides():
    found = find_dependencies(SHEET, COLUMNS, max_lhs=2)
    for dep in found:
        assert brute_force_holds(SHEET, dep.lhs, dep.rhs)
        if len(dep.lhs) == 2:  # no single column of the pair decides the right side alone
            assert not any(brute_force_holds(SHEET, [c], dep.rhs) for c in dep.lhs)


def test_find_keys():
    keys = find_keys(SHEET, COLUMNS, max_size=2)
    assert KEY in keys
    for key in keys:
        assert len({tuple(r[c] for c in key) for r in SHEET}) == len(SHEET)


def test_closure_and_candidate_keys_match_brute_force():
    assert closure({"product_id"}, RULES) == {
        "product_id",
        "product_category_name",
        "product_category_name_english",
    }
    assert candidate_keys(COLUMNS, RULES) == [KEY]
    # A table with two keys: in a table of countries, the code and the name both decide all.
    cols = ["code", "name", "capital", "population"]
    rules = [
        Dependency(("code",), "name"),
        Dependency(("name",), "code"),
        Dependency(("code",), "capital"),
        Dependency(("capital",), "population"),
    ]
    brute = [
        s
        for n in range(1, len(cols) + 1)
        for s in combinations(cols, n)
        if is_superkey(s, cols, rules)
        and not any(is_superkey(t, cols, rules) for t in combinations(s, len(s) - 1) if t)
    ]
    assert sorted(candidate_keys(cols, rules)) == sorted(brute) == [("code",), ("name",)]


def test_normal_form_violations():
    partial = {str(d) for d in second_nf_violations(COLUMNS, RULES)}
    assert partial == {"order_id -> order_status", "order_id -> customer_city"}
    third = {str(d) for d in third_nf_violations(COLUMNS, RULES)}
    assert third == partial | {
        "product_id -> product_category_name",
        "product_category_name -> product_category_name_english",
        "seller_id -> seller_city",
        "seller_id -> seller_state",
    }
    # Every designed table is in third normal form: no rule inside it breaks 3NF.
    for table in synthesize_3nf(COLUMNS, RULES):
        inside = [d for d in RULES if set(d.lhs) | {d.rhs} <= set(table.columns)]
        assert third_nf_violations(table.columns, inside) == []


def test_minimal_cover_is_equivalent_and_smaller():
    rules = [
        Dependency(("a",), "b"),
        Dependency(("b",), "c"),
        Dependency(("a",), "c"),  # follows from the two above
        Dependency(("a", "b"), "d"),  # b is not needed: a decides b
        Dependency(("d",), "d"),  # trivial
    ]
    cover = minimal_cover(rules)
    assert set(cover) == {
        Dependency(("a",), "b"),
        Dependency(("b",), "c"),
        Dependency(("a",), "d"),
    }
    for n in range(1, 5):
        for start in combinations("abcd", n):
            assert closure(start, cover) == closure(start, rules)


def test_synthesize_3nf_gives_the_five_tables():
    assert synthesize_3nf(COLUMNS, RULES) == DESIGN
    # Without the rules of the key, no table holds (order_id, order_item_id), so the method
    # adds a table that is only the key, to join the others together.
    no_key_rules = [d for d in RULES if d.lhs != KEY]
    tables = synthesize_3nf(COLUMNS, no_key_rules)
    assert tables[0].key == tables[0].columns
    assert set(KEY) <= set(tables[0].columns)


def test_split_and_join_back():
    parts = split(SHEET, DESIGN)
    assert [len(p) for p in parts] == [6, 4, 6, 4, 4]
    assert is_lossless(SHEET, DESIGN)
    assert len(join_all(parts)) == len(SHEET)
    assert project(SHEET, ["seller_id"]) == [
        {"seller_id": s} for s in ["6560211a", "634964b1", "95e03ca3", "c716e0b8"]
    ]


WRONG = [
    Table(tuple(c for c in COLUMNS if c not in ("seller_id", "seller_state")), KEY),
    Table(("seller_id", "seller_city", "seller_state"), ("seller_id",)),
]


def test_wrong_split_invents_rows():
    # Cut at seller_city: the three sellers of "rio de janeiro" get mixed up.
    assert not is_lossless(SHEET, WRONG)
    assert len(join_all(split(SHEET, WRONG))) == 12  # 3 + 3 + 3 for the Rio items, 3 others


def test_first_normal_form():
    rows = [{"order_id": "a", "products": ["p1", "p2"]}, {"order_id": "b", "products": ["p3"]}]
    assert first_normal_form(rows, "products") == [
        {"order_id": "a", "products": "p1"},
        {"order_id": "a", "products": "p2"},
        {"order_id": "b", "products": "p3"},
    ]


def sqlite_split_and_join(tables: list[Table]) -> list[tuple]:
    """SQLite as the reference: load the sheet, make the parts, NATURAL JOIN them back."""
    conn = sqlite3.connect(":memory:")
    conn.execute(f"CREATE TABLE sheet ({', '.join(COLUMNS)})")
    conn.executemany(
        f"INSERT INTO sheet VALUES ({', '.join('?' * len(COLUMNS))})",
        [tuple(r[c] for c in COLUMNS) for r in SHEET],
    )
    names = []
    for i, table in enumerate(tables):
        conn.execute(f"CREATE TABLE p{i} AS SELECT DISTINCT {', '.join(table.columns)} FROM sheet")
        names.append(f"p{i}")
    # NATURAL JOIN compares with "=", so a NULL category never matches: give it a value that
    # cannot occur, for the comparison only.
    for name in names:
        part_columns = [row[1] for row in conn.execute(f"PRAGMA table_info({name})")]
        if "product_category_name" in part_columns:
            conn.execute(
                f"UPDATE {name} SET product_category_name = '<none>' "
                "WHERE product_category_name IS NULL"
            )
    query = f"SELECT {', '.join(COLUMNS)} FROM {' NATURAL JOIN '.join(names)}"
    rows = conn.execute(query).fetchall()
    return [tuple(None if v == "<none>" else v for v in row) for row in rows]


def test_sqlite_agrees_on_the_right_and_the_wrong_split():
    for tables in (DESIGN, WRONG):
        ours = sorted(
            (tuple(r[c] for c in COLUMNS) for r in join_all(split(SHEET, tables))), key=repr
        )
        assert ours == sorted(sqlite_split_and_join(tables), key=repr)
    assert natural_join([{"a": 1}], [{"b": 2}]) == [{"a": 1, "b": 2}]  # nothing shared: cross


def test_sql_file_only_makes_temporary_tables():
    text = (FOLDER / "split_by_hand.sql").read_text()
    code = "\n".join(line.split("--")[0] for line in text.splitlines())
    for match in re.finditer(r"\bCREATE\s+(\w+)", code, re.IGNORECASE):
        assert match.group(1).upper() == "TEMPORARY", match.group(0)
    assert code.count("BEGIN;") == code.count("ROLLBACK;") == 3


def load_script():
    """Import sql/014-keys-and-normal-forms/split_sheet.py as a module."""
    spec = importlib.util.spec_from_file_location("split_sheet", FOLDER / "split_sheet.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_postgres_agrees_on_the_real_sheet():
    """Needs the running database with the shop loaded; skipped otherwise. About 10 seconds."""
    psycopg = pytest.importorskip("psycopg")
    from orbit.data.shop_db import connect

    try:
        conn = connect(connect_timeout=2, options="-c statement_timeout=120s")
    except (psycopg.OperationalError, SystemExit):
        pytest.skip("the shop's database is not reachable")
    script = load_script()
    with conn:
        columns, rows = script.read_sheet(conn)
        assert len(rows) == 112650
        found = find_dependencies(rows, columns, max_lhs=1)
        keys = find_keys(rows, columns, max_size=2)
        assert keys == [KEY]
        rules = script.accepted_rules(found, keys[0], columns)
        tables = synthesize_3nf(columns, rules)
        assert [t.key for t in tables] == [
            KEY,
            ("order_id",),
            ("product_id",),
            ("product_category_name",),
            ("seller_id",),
        ]
        assert is_lossless(rows, tables)
        # The reference: PostgreSQL builds the parts, checks the keys, joins them back.
        script.load_into_database(conn, columns, tables)
        assert script.compare_in_database(conn, columns, tables) == (112650, 0, 0)
        # The part sizes agree with our Python split.
        for table, part in zip(tables, split(rows, tables)):
            name = script.table_name(table)
            assert conn.execute(f"SELECT count(*) FROM {name}").fetchone()[0] == len(part)
        # The update anomaly: one seller's move touches many rows of the sheet, one row of
        # the sellers part. Rolled back.
        seller = Counter(r["seller_id"] for r in rows).most_common(1)[0][0]
        with conn.transaction(force_rollback=True):
            sheet_rows = conn.execute(
                "UPDATE sheet SET seller_city = 'x' WHERE seller_id = %s", (seller,)
            ).rowcount
            part_rows = conn.execute(
                "UPDATE part_sellers SET seller_city = 'x' WHERE seller_id = %s", (seller,)
            ).rowcount
        assert (sheet_rows, part_rows) == (2033, 1)
