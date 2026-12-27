"""Tests for src/orbit/star/facts.py and fact_sources.py: three more kinds of fact table.

The page is 'Kinds of fact table'.

Most tests need no database. They check the made-up sources on small examples (the same seed
gives the same rows; a refund is never more than its payment; the stock never falls below
zero), and the SQL text: refunds are new negative rows and nothing is ever UPDATEd except the
accumulating snapshot; every key column is NOT NULL and has a foreign key; this module never
deletes the build's tables or the key map.

The last test needs the shop's database and is skipped when PostgreSQL cannot be reached. It
builds the star, its keys and the facts, checks them against the shop, builds the facts again
and compares fingerprints, replays the accumulating snapshot month by month and compares it
with the one-go load; then it throws everything away (ROLLBACK).
"""

import re
from datetime import date, datetime
from decimal import Decimal

import pytest

from orbit.star import build, fact_sources, facts, keys
from orbit.star.fact_sources import Payment


def payment(order="o1", seq=1, kind="credit_card", value="100.00", bought=date(2018, 3, 1),
            status="delivered", delivered=date(2018, 3, 9)):  # fmt: skip
    """A made-up payment for the tests, with sensible defaults."""
    return Payment(order, seq, kind, Decimal(value), bought, status, delivered)


def test_rates_are_the_same_every_run_and_cover_every_day():
    rates = fact_sources.exchange_rates(date(2016, 1, 1), date(2016, 12, 31))
    assert len(rates) == 366  # 2016 is a leap year
    assert rates[date(2016, 1, 1)] == Decimal("3.6000")
    assert rates == fact_sources.exchange_rates(date(2016, 1, 1), date(2016, 12, 31))
    assert all(r > 0 and r == r.quantize(Decimal("0.0001")) for r in rates.values())


def test_only_card_payments_since_2018_can_be_in_euros_and_the_reais_stay():
    rates = fact_sources.exchange_rates(date(2017, 1, 1), date(2018, 12, 31))
    payments = [payment(order=f"o{i}") for i in range(2000)]
    payments += [payment(order="old", bought=date(2017, 6, 1)), payment(order="b", kind="boleto")]
    euros = fact_sources.euro_payments(payments, rates)
    assert ("old", 1) not in euros and ("b", 1) not in euros
    assert 60 < len(euros) < 140  # about 5% of 2,000
    for eur in euros.values():  # 100 reais at the day's rate, rounded to the cent
        assert eur == (Decimal("100.00") / rates[date(2018, 3, 1)]).quantize(Decimal("0.01"))
    assert euros == fact_sources.euro_payments(payments, rates)  # the same seed, the same rows


def test_refunds_never_exceed_the_payment_and_canceled_orders_get_everything_back():
    last = date(2018, 12, 31)
    canceled = payment(order="c", status="canceled", delivered=None)
    zero = payment(order="z", value="0.00", status="canceled", delivered=None)
    delivered = [payment(order=f"d{i}") for i in range(3000)]
    euros = {("d7", 1): Decimal("26.00")}
    made = fact_sources.refunds([canceled, zero, *delivered], euros, last)
    by_order = {r.order_id: r for r in made}
    assert by_order["c"].amount == Decimal("100.00") and by_order["c"].reason == "order canceled"
    assert 2 <= (by_order["c"].refund_date - canceled.purchased).days <= 10
    assert "z" not in by_order  # nothing paid, nothing to give back
    returns = [r for r in made if r.reason == "item returned"]
    assert 10 < len(returns) < 60  # about 1% of 3,000
    for r in returns:
        paid = euros.get((r.order_id, 1), Decimal("100.00"))  # a euro payment in euros
        assert 0 < r.amount <= paid and r.refund_date <= last


def test_the_stock_never_falls_below_zero_and_every_sale_happens():
    sales = [0, 5, 9, 0, 30, 2, 2, 2, 0, 7] * 20
    receipts = fact_sources.simulate_stock("p1", sales)
    assert receipts == fact_sources.simulate_stock("p1", sales)  # the same seed, the same rows
    assert receipts[0][0] == 0  # the first batch arrives on the first day
    received = dict(receipts)
    on_hand = 0
    for day, sold in enumerate(sales):
        on_hand += received.get(day, 0) - sold
        assert on_hand >= 0


def test_three_different_products_on_the_home_page_each_day():
    products = [f"p{i}" for i in range(100)]
    days = [date(2018, 3, d) for d in range(1, 32)]
    picked = fact_sources.features(products, days)
    assert len(picked) == 31 * fact_sources.FEATURED_PER_DAY
    assert len(set(picked)) == len(picked)
    assert picked == fact_sources.features(products, days)


def sql_steps() -> list[str]:
    """The SQL text of every step written as SQL, plus the upsert of the snapshot."""
    return [sql for _, sql in facts.STEPS if isinstance(sql, str)] + [
        facts.fulfillment_upsert_sql()
    ]


def test_refunds_are_new_negative_rows_never_an_update():
    for sql in sql_steps():
        assert "UPDATE star.fact_payments" not in sql
        assert not re.search(r"^\s*UPDATE\b", sql, flags=re.MULTILINE)
    assert "-r.amount" in facts.STEP_REFUNDS  # the refund's amount, negative
    assert "r.refund_number" in facts.STEP_REFUNDS  # the next adjustment number, not 0
    assert "PRIMARY KEY (order_id, payment_sequential, adjustment_number)" in facts.STEP_PAYMENTS


def test_only_the_accumulating_snapshot_is_updated_and_every_column_but_the_order():
    sql = facts.fulfillment_upsert_sql("t", returning=True)
    assert "ON CONFLICT (order_id) DO UPDATE SET" in sql
    assert sql.endswith("RETURNING (old.order_id IS NULL) AS inserted")
    created = re.findall(r"^ {4}(\w+) \w+", facts.STEP_FULFILLMENT_TABLE, flags=re.MULTILINE)
    assert created[0] == "order_id" and tuple(created[1:]) == facts.FULFILLMENT_UPDATED
    for column in facts.FULFILLMENT_UPDATED:
        assert f"{column} = EXCLUDED.{column}" in sql


def test_every_key_column_is_not_null_and_has_a_foreign_key():
    tables = {
        "fact_payments": facts.STEP_PAYMENTS,
        "fact_order_fulfillment": facts.STEP_FULFILLMENT_TABLE,
        "fact_stock_daily": facts.STEP_STOCK,
        "fact_home_page_features": facts.STEP_FEATURES,
        "fact_exchange_rates": facts.STEP_RATES,
    }
    for table, sql in tables.items():
        create = sql.split("CREATE TABLE")[1].split(");")[0]
        key_columns = re.findall(r"^\s+(\w+_key) \w+(.*)$", create, flags=re.MULTILINE)
        assert key_columns, table
        assert all("NOT NULL" in rest for _, rest in key_columns), table
        assert {c for c, _ in key_columns} == {c for c, _ in facts.FOREIGN_KEYS[table]}, table
        for column, dimension in facts.FOREIGN_KEYS[table]:
            assert f"ADD FOREIGN KEY ({column}) REFERENCES star.{dimension}" in (
                facts.STEP_FOREIGN_KEYS
            )


def test_this_module_never_touches_the_builds_tables_or_the_key_map():
    assert not set(facts.TABLES) & set(build.TABLES)
    assert "key_map" not in facts.STEP_START
    for table in build.TABLES:
        assert f"star.{table}," not in facts.STEP_START and f"star.{table} " not in facts.STEP_START
    # the two small dimensions have fixed keys and an unknown row, like every dimension
    assert [k for k, _, _ in facts.PAYMENT_TYPES] == [1, 2, 3, 4, 5]
    assert f"({keys.UNKNOWN}, NULL, 'unknown')" in facts.STEP_DIMENSIONS


def test_milestones_not_reached_are_not_yet_and_lags_stay_empty():
    select = facts.FULFILLMENT_SELECT
    for milestone in ("approved", "carrier", "delivered"):
        assert f"to_char(o.{milestone}, 'YYYYMMDD')::int, {keys.NOT_YET})" in select
    assert "COALESCE(round(" not in select  # a lag is NULL until both ends have happened


def test_monthly_loads_cover_everything():
    assert facts.month_starts(date(2016, 9, 4), date(2016, 11, 2)) == [
        date(2016, 10, 1),
        date(2016, 11, 1),
        date(2016, 12, 1),
    ]
    assert facts.month_starts(date(2017, 12, 5), date(2017, 12, 31)) == [date(2018, 1, 1)]


def shop_connection():
    """Connect to the shop's database, or skip the test if it cannot be reached."""
    psycopg = pytest.importorskip("psycopg")
    from orbit.data.shop_db import connect

    try:
        return connect(connect_timeout=2)
    except (psycopg.OperationalError, SystemExit) as error:  # SystemExit: no password in .env
        pytest.skip(f"no shop database: {error}")


FINGERPRINT = "SELECT md5(string_agg(t::text, '|' ORDER BY t::text)) FROM star.{} AS t"


def test_the_facts_agree_with_the_shop_and_the_replay_ends_where_the_one_go_load_does():
    conn = shop_connection()
    try:
        # psycopg starts a transaction at the first command; nothing is committed.
        build.build(conn)
        keys.apply(conn)
        checks = {what: star for what, star, _ in facts.apply(conn)}
        prints_1 = {t: conn.execute(FINGERPRINT.format(t)).fetchone()[0] for t in facts.TABLES}
        facts.apply(conn)  # a second run: the same tables
        prints_2 = {t: conn.execute(FINGERPRINT.format(t)).fetchone()[0] for t in facts.TABLES}
        first, last = conn.execute(
            "SELECT min(order_purchase_timestamp)::date,"
            " max(order_delivered_customer_date)::date FROM orders"
        ).fetchone()
        loads = facts.replay(conn, facts.month_starts(first, last))
        replay_diff = facts.differences(conn, "replay_fulfillment", "star.fact_order_fulfillment")
        order = "e481f51cbdc54678b7cc49136f2d6af7"
        before = facts.order_as_of(conn, order, datetime(2017, 10, 2, 10, 56, 33))
        with_carrier = facts.order_as_of(conn, order, datetime(2017, 10, 5))
        today = facts.order_as_of(conn, order, "infinity")
    finally:
        conn.rollback()
        conn.close()
    assert checks["payments: rows"] == 103886
    assert checks["payments: reais, to the cent"] == Decimal("16008872.12")
    assert checks["fulfillment: rows"] == 99441
    assert checks["fulfillment: price + freight, to the cent"] == Decimal("15843553.24")
    assert prints_1 == prints_2  # the made-up rows and the facts are the same every run
    assert sum(inserted for _, inserted, _ in loads) == 99441
    assert sum(updated for _, _, updated in loads) > 0  # rows were revisited, not only added
    assert replay_diff == 0
    assert before is None  # a cutoff is exclusive: at the moment of the click, no row yet
    assert with_carrier["stage"] == "with carrier" and with_carrier["delivered_date_key"] == -2
    assert today["stage"] == "delivered" and today["days_late"] == -8
