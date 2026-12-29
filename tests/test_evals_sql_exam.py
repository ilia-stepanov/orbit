"""Tests for the SQL exam (src/orbit/evals/sql_exam.py).

No graphics card, no model and (except the last tests) no database: the comparison rules get
small tables written by hand, the split gets a made-up library, and the exam itself runs with
a fake variant and a fake safe tool. The last tests use the real split file and the real
database (as orbit_reader), and are skipped when either is missing.
"""

from datetime import date, datetime
from decimal import Decimal

import pytest

from orbit.data.question_library import LibraryQuery, load_library
from orbit.evals import sql_exam
from orbit.evals.sql_exam import (
    Context,
    ResultCache,
    Split,
    cached_runner,
    check_split,
    compare_results,
    compare_text,
    decode_value,
    encode_value,
    exact_match,
    interval,
    judge_result,
    make_split,
    normalize_sql,
    scores,
    sign_test_p,
    take_exam,
)
from orbit.text_to_sql.generate import Answer, Attempt
from orbit.text_to_sql.safe_sql import SqlResult

# ------------------------------------------------------------------ the comparison rules


def same(ref_cols, ref_rows, gen_cols, gen_rows, ordered=False):
    """(strict, lenient) for two small tables."""
    verdict = compare_results(ref_cols, ref_rows, gen_cols, gen_rows, ordered)
    return verdict.strict, verdict.lenient


def test_row_order_does_not_count_unless_the_question_asks():
    ref = [("SP", 10), ("RJ", 5)]
    gen = [("RJ", 5), ("SP", 10)]
    assert same(["state", "n"], ref, ["state", "n"], gen) == (True, True)
    verdict = compare_results(["state", "n"], ref, ["state", "n"], gen, ordered=True)
    assert not verdict.lenient and "another order" in verdict.reason


def test_column_names_and_column_order_do_not_count():
    ref = [("SP", 10), ("RJ", 5)]
    gen = [(10, "SP"), (5, "RJ")]
    assert same(["state", "orders"], ref, ["total", "customer_state"], gen) == (True, True)


def test_repeated_rows_count_it_is_a_bag_not_a_set():
    ref = [("a",), ("a",), ("b",)]
    assert same(["x"], ref, ["x"], [("a",), ("b",), ("b",)]) == (False, False)


def test_numbers_are_rounded_to_the_decimals_both_answers_show():
    # The verified 48.3 was rounded to one decimal: a generated 48.27 rounds to 48.3.
    assert same(["p"], [(Decimal("48.3"),)], ["p"], [(48.27,)]) == (True, True)
    # Both show 4 decimals: 0.0512 and 0.0480 are different shares.
    assert same(["p"], [(Decimal("0.0512"),)], ["p"], [(Decimal("0.0480"),)]) == (False, False)
    # Never finer than 4 decimals: two floats that agree to 4 decimals are equal.
    assert same(["p"], [(12.558234,)], ["p"], [(12.558241,)]) == (True, True)
    # int, Decimal and float with the same value are equal.
    assert same(["n"], [(13,)], ["n"], [(Decimal(13),)]) == (True, True)


def test_null_equals_null():
    assert same(["d", "x"], [("a", None)], ["d", "x"], [("a", None)]) == (True, True)
    assert same(["d", "x"], [("a", None)], ["d", "x"], [("a", 0)]) == (False, False)


def test_a_share_may_be_a_fraction_or_a_percent():
    ref = [("SP", Decimal("48.3")), ("RJ", Decimal("51.7"))]
    gen = [("SP", Decimal("0.4830")), ("RJ", Decimal("0.5170"))]
    verdict = compare_results(["state", "pct"], ref, ["state", "share"], gen)
    assert verdict.strict
    assert ("pct", "share", "100") in verdict.pairs


def test_dates_midnight_and_months_written_as_text():
    ref = [(date(2017, 11, 1), 5)]
    assert same(["m", "n"], ref, ["m", "n"], [(datetime(2017, 11, 1), 5)]) == (True, True)
    assert same(["m", "n"], ref, ["m", "n"], [("2017-11", 5)]) == (True, True)
    assert same(["m", "n"], ref, ["m", "n"], [("2017-11-01", 5)]) == (True, True)
    assert same(["m", "n"], ref, ["m", "n"], [(datetime(2017, 11, 1, 9, 30), 5)]) == (False, False)


def test_extra_columns_pass_lenient_but_not_strict():
    verdict = compare_results(["n"], [(7,)], ["n", "state"], [(7, "SP")])
    assert (verdict.strict, verdict.lenient) == (False, True)
    assert verdict.reason == "right, with 1 extra column"


def test_cheap_checks_rows_and_columns():
    assert "rows" in compare_results(["n"], [(1,), (2,)], ["n"], [(1,)]).reason
    assert "columns" in compare_results(["a", "b"], [(1, 2)], ["a"], [(1,)]).reason


def test_right_values_in_each_column_but_wrong_together():
    # Each column holds the right values, but the totals sit next to the wrong states.
    ref = [("SP", 10), ("RJ", 5)]
    gen = [("SP", 5), ("RJ", 10)]
    verdict = compare_results(["s", "n"], ref, ["s", "n"], gen)
    assert not verdict.lenient and "not together" in verdict.reason


def test_two_columns_with_the_same_values_are_paired_the_right_way():
    # Two count columns with the same bag of values: only one pairing matches the rows.
    ref = [("a", 1, 2), ("b", 2, 1)]
    gen = [("a", 2, 1), ("b", 1, 2)]  # the generated query wrote the two counts swapped
    assert same(["k", "x", "y"], ref, ["k", "y", "x"], gen) == (True, True)


def test_judge_result_failures_and_accepted_queries():
    ref = SqlResult(True, "q", ["n"], [(5,)], 1)
    assert judge_result(ref, None)[0].reason == "no SQL in the reply"
    error = SqlResult(False, "q", [], [], 0, False, 0.0, "boom", "database error")
    assert judge_result(ref, error)[0].reason.startswith("no result (database error")
    cut = SqlResult(True, "q", ["n"], [(5,)], 1, truncated=True, stopped_by="row limit")
    assert judge_result(ref, cut)[0].reason == "cut at the row limit"
    other = SqlResult(True, "q", ["n"], [(6,)], 1)
    accepted = SqlResult(True, "a", ["n"], [(6,)], 1)
    verdict, matched = judge_result(ref, other, accepted=[accepted])
    assert verdict.strict and matched == "accepted 1"


# ------------------------------------------------------------------ exact match


def test_exact_match_ignores_spaces_case_comments_but_not_meaning():
    verified = "SELECT count(*) AS n\nFROM orders -- all of them\nWHERE order_status = 'delivered'"
    same_query = "select COUNT(*) as n from ORDERS where order_status='delivered'"
    assert normalize_sql(verified) == normalize_sql(same_query)
    assert exact_match(same_query, [verified])
    # The same result written another way is not an exact match: the point of the page.
    other_way = "SELECT count(order_id) AS n FROM orders WHERE order_status = 'delivered'"
    assert not exact_match(other_way, [verified])
    assert not exact_match("", [verified])


# ------------------------------------------------------------------ the split


def made_up_library() -> list[LibraryQuery]:
    """Nine entries in three folders of 4, 3 and 2."""
    sizes = {"038-a": 4, "039-b": 3, "040-c": 2}
    return [
        LibraryQuery(f"q{f}{i}", f"question {f}{i}?", None, f"SELECT {i}", f"sql/{f}/library.sql")
        for f, n in sizes.items()
        for i in range(n)
    ]


def test_the_split_is_balanced_by_folder_and_the_same_for_the_same_seed():
    data = make_split(made_up_library(), seed=7)
    halves = {(r["folder"], r["half"]) for r in data["entries"]}
    assert all(
        (f, "exam") in halves and (f, "examples") in halves for f in ("038-a", "039-b", "040-c")
    )
    per_folder = {}
    for r in data["entries"]:
        per_folder.setdefault(r["folder"], []).append(r["half"])
    assert per_folder["038-a"].count("exam") == 2  # an even folder: exactly half
    assert (
        per_folder["039-b"].count("exam") == 2
    )  # the first odd folder gives its extra to the exam
    assert data["halves"] == {"exam": 5, "examples": 4}
    assert make_split(made_up_library(), seed=7)["entries"] == data["entries"]


def test_a_changed_library_is_detected():
    library = made_up_library()
    data = make_split(library, seed=7)
    split = Split(data, "x")
    assert check_split(split, library) == []
    edited = [LibraryQuery(e.name, e.question, e.rows, "SELECT 99" if i == 0 else e.sql, e.source)
              for i, e in enumerate(library)]  # fmt: skip
    problems = check_split(split, edited)
    assert problems == [f"{library[0].name}: its SQL changed since the split was made"]
    new = [*library, LibraryQuery("brand_new", "?", None, "SELECT 1", "sql/038-a/library.sql")]
    assert check_split(split, new) == ["brand_new: in the library, but in neither half"]
    assert "no longer in the library" in check_split(split, library[1:])[0]


# ------------------------------------------------------------------ the caches


def test_values_survive_the_result_cache_with_their_types():
    values = [None, True, 3, 2.5, Decimal("12.50"), date(2018, 1, 2), datetime(2018, 1, 2, 3, 4),
              [1, 2], {"a": 1}, "text"]  # fmt: skip
    back = [decode_value(encode_value(v)) for v in values]
    assert back == values
    assert str(back[4]) == "12.50"  # the Decimal keeps its two decimals


def test_the_cached_runner_runs_a_query_once():
    calls = []

    def fake_run(sql, timeout_s, limit, conn):
        calls.append(sql)
        return SqlResult(True, sql, ["d", "n"], [(date(2018, 1, 1), Decimal("1.50"))], 1)

    run = cached_runner(ResultCache(None), "orbit_test", run=fake_run)
    first = run("SELECT 1", 30.0, 20000)
    second = run("SELECT 1", 30.0, 20000)
    assert calls == ["SELECT 1"] and first.rows == second.rows
    run("SELECT 1", 30.0, 1000)  # another limit is another key
    assert len(calls) == 2


def test_a_connection_error_is_not_cached():
    calls = []

    def down(sql, timeout_s, limit, conn):
        calls.append(sql)
        return SqlResult(False, sql, [], [], 0, False, 0.0, "refused", "connection")

    run = cached_runner(ResultCache(None), "orbit_test", run=down)
    run("SELECT 1")
    run("SELECT 1")
    assert len(calls) == 2


# ------------------------------------------------------------------ the exam with fakes


def fake_answer(sql: str, result: SqlResult, tries: int = 1) -> Answer:
    """An Answer as generate.ask() would return it."""
    attempts = [Attempt("r", "bad", "x", "database error") for _ in range(tries - 1)]
    attempts.append(Attempt("r", sql, cached=True))
    return Answer("q", sql, result, attempts)


def test_take_exam_judges_every_question_and_scores_add_up():
    entries = [
        LibraryQuery("a", "How many?", 1, "SELECT 5 AS n", "sql/038-x/library.sql"),
        LibraryQuery("b", "Which?", 1, "SELECT 'SP' AS s", "sql/039-y/library.sql"),
    ]
    verified = {"SELECT 5 AS n": SqlResult(True, "", ["n"], [(5,)], 1),
                "SELECT 'SP' AS s": SqlResult(True, "", ["s"], [("SP",)], 1)}  # fmt: skip

    def ref_runner(sql, timeout_s, limit, conn):
        return verified[sql]

    def answer(ctx, question):
        if question == "How many?":  # right, written another way, after one repair
            return fake_answer(
                "SELECT count(*) FROM t", SqlResult(True, "", ["count"], [(5,)], 1), 2
            )
        return fake_answer("SELECT 'RJ'", SqlResult(True, "", ["s"], [("RJ",)], 1))

    v = sql_exam.Variant("fake", "a fake", answer)
    ctx = Context(client=None, conn=None, schema=[], runner=ref_runner, examples=[])
    rows = take_exam(v, entries, {}, ctx, ref_runner, say=lambda *_: None)
    assert [r["strict"] for r in rows] == [True, False]
    assert [r["exact"] for r in rows] == [False, False]
    s = scores(rows)
    assert s["strict"]["k"] == 1 and s["strict"]["n"] == 2
    assert s["repaired"] == 1 and s["repaired_and_right"] == 1
    assert s["right_not_exact"] == 1
    assert s["folders"]["038-x"]["strict"] == 1


def test_interval_and_sign_test():
    low, high = interval(11, 44)  # the docstring's example
    assert round(low, 2) == 0.12 and round(high, 2) == 0.38
    assert interval(0, 0) == (0.0, 0.0)
    assert sign_test_p(6, 1) == pytest.approx(0.125)
    assert sign_test_p(0, 0) == 1.0
    assert sign_test_p(3, 3) == 1.0


def test_compare_refuses_reports_of_different_exams():
    def report(name, split_hash, strict):
        rows = [{"name": "a", "strict": strict, "lenient": strict, "exact": False, "ran": True,
                 "sql": "SELECT 1", "folder": "038", "tries": 1, "repaired": False, "stops": [""],
                 "cached": True, "model_seconds": 1.0, "db_seconds": 0.1, "verified_db_seconds": 0.1,
                 "reason": "right" if strict else "x"}]  # fmt: skip
        version = {"split": {"hash": split_hash}, "variant": {"name": name}, "prompt_hash": name,
                   "model": "m", "notes_hash": "n", "database": "d", "code": {"src_hash": "s"}}  # fmt: skip
        return {"name": name, "version": version, "scores": scores(rows), "rows": rows}

    assert compare_text(report("a", "s1", False), report("b", "s2", True)).startswith("CANNOT")
    text = compare_text(report("a", "s1", False), report("b", "s1", True))
    assert "better in B 1, worse in B 0" in text


def test_every_registered_variant_has_a_name_and_a_function():
    assert {"v1", "v1-json", "v1-names-only"} <= set(sql_exam.VARIANTS)
    assert all(callable(v.answer) and v.about for v in sql_exam.VARIANTS.values())


# ------------------------------------------------------------------ the real split and database


def test_the_real_split_matches_the_library_and_halves_it_by_folder():
    if not sql_exam.SPLIT_FILE.exists():
        pytest.skip("the split file is not made yet")
    exam, examples, _ = sql_exam.halves()
    assert len(exam) + len(examples) == len(load_library()) == 87
    assert abs(len(exam) - len(examples)) <= 1
    assert not {e.name for e in exam} & {e.name for e in examples}
    assert {sql_exam.folder_of(e) for e in exam} == {sql_exam.folder_of(e) for e in load_library()}
    notes, _ = sql_exam.load_notes()
    assert set(notes) <= {e.name for e in exam}  # notes only for exam questions


@pytest.fixture
def reader():
    """A connection as orbit_reader, or skip when there is none or it cannot read."""
    psycopg = pytest.importorskip("psycopg")
    from orbit.text_to_sql.safe_sql import reader_connect

    try:
        conn = reader_connect(connect_timeout=2)
    except (psycopg.OperationalError, SystemExit) as error:  # SystemExit: no password set
        pytest.skip(f"no reader account: {error}")
    can_read = conn.execute("SELECT has_table_privilege('orders', 'SELECT')").fetchone()[0]
    conn.rollback()
    if not can_read:
        conn.close()
        pytest.skip("orbit_reader cannot read this database: run setup-role first")
    yield conn
    conn.close()


def test_a_verified_query_equals_itself_and_an_accepted_query_runs(reader):
    exam, _, _ = sql_exam.halves()
    run = cached_runner(ResultCache(None), "test", run=None)
    entry = next(e for e in exam if e.name == "states_with_fewest_sellers")
    result = run(entry.sql, conn=reader)
    assert result.ok and result.row_count == entry.rows
    assert compare_results(result.columns, result.rows, result.columns, result.rows).strict
    notes, _ = sql_exam.load_notes()
    for name, note in notes.items():
        for accepted in note.get("accepted", []):
            assert run(accepted["sql"], conn=reader).ok, name


# ------------------------------------------------------------------ rules 7 and 10, and the notes


def test_yes_no_words_and_weekday_names():
    assert same(["c"], [(True,)], ["c"], [("Yes",)]) == (True, True)
    assert same(["c"], [(False,)], ["c"], [("no",)]) == (True, True)
    assert same(["d", "n"], [("Mon", 3)], ["d", "n"], [("monday   ", 3)]) == (True, True)
    assert same(["d", "n"], [("Mon", 3)], ["d", "n"], [("Tuesday", 3)]) == (False, False)


def test_one_row_may_come_as_rows_with_labels():
    ref = SqlResult(True, "", ["s10", "s30", "s60"], [(672287, 606021, 599952)], 1)
    long = SqlResult(
        True,
        "",
        ["gap", "sessions"],
        [("10 min", 672287), ("30 min", 606021), ("60 min", 599952)],
        3,
    )
    verdict, _ = judge_result(ref, long)
    assert verdict.strict and "rows instead of one row" in verdict.reason
    wrong = SqlResult(True, "", ["gap", "sessions"], [("a", 1), ("b", 606021), ("c", 599952)], 3)
    assert not judge_result(ref, wrong)[0].lenient


def test_asked_columns_let_helper_columns_be_left_out_or_shown():
    ref = SqlResult(
        True,
        "",
        ["day", "running_total", "grand_total"],
        [(date(2018, 1, 19), 6803274.76, 13591643.70)],
        1,
    )
    only_day = SqlResult(True, "", ["d"], [(date(2018, 1, 19),)], 1)
    assert not judge_result(ref, only_day)[0].lenient  # without the notes: too few columns
    verdict, matched = judge_result(ref, only_day, asked=[["day"]])
    assert verdict.strict and matched == "verified: day"
    # The day and one helper column, and nothing else: still strict.
    with_total = SqlResult(True, "", ["d", "t"], [(date(2018, 1, 19), 13591643.70)], 1)
    assert judge_result(ref, with_total, asked=[["day"]])[0].strict
    # The day and a column the verified answer does not have: lenient only.
    other = SqlResult(True, "", ["d", "x"], [(date(2018, 1, 19), 7)], 1)
    verdict = judge_result(ref, other, asked=[["day"]])[0]
    assert (verdict.strict, verdict.lenient) == (False, True)


def test_free_labels_of_buckets():
    ref = SqlResult(True, "", ["dwell", "page_views"], [("1. under 10 s", 5), ("2. 10-30 s", 7)], 2)
    mine = SqlResult(True, "", ["bucket", "n"], [("0-10 seconds", 5), ("10-30 seconds", 7)], 2)
    assert judge_result(ref, mine, asked=[["page_views"]])[0].lenient
    assert not judge_result(ref, mine, asked=[["page_views"]])[0].strict
    assert judge_result(ref, mine, asked=[["page_views"]], labels=1)[0].strict


def test_the_notes_name_real_columns_of_the_verified_answers(reader):
    notes, _ = sql_exam.load_notes()
    exam, _, _ = sql_exam.halves()
    run = cached_runner(ResultCache(None), "test", run=None)
    missing = []  # questions whose table is not in this database yet
    for entry in exam:
        asked = notes.get(entry.name, {}).get("asked", [])
        if asked:
            # LIMIT 0: only the column names are needed, so the database stops at once.
            result = run(f"SELECT * FROM ({entry.sql}) AS q LIMIT 0", conn=reader)
            if not result.ok and "does not exist" in result.error:
                # The table events is made by `python -m orbit.data.visits` ('Product
                # metrics: active users, retention, churn'); without it, say so, do not fail.
                missing.append(entry.name)
                continue
            assert all(set(cols) <= set(result.columns) for cols in asked), entry.name
    if missing:
        pytest.skip(f"tables missing for {missing}: run `python -m orbit.data.visits` first")
