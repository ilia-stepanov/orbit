"""Tests for 'Messy data in SQL': orbit.data.contacts (the made-up contacts), orbit.data.messy
(the Python twins of the cleaning and the statistics) and clean_views.sql.

Most tests need no database: they check the twins on small examples and against numpy, and
the generator on a few made-up people.

The last test needs the shop's database and is skipped when PostgreSQL cannot be reached. It
writes the made-up contacts and runs clean_views.sql inside a transaction that it throws away
at the end (ROLLBACK), so nothing stays, and checks every row of the views against the Python
twins: the same provider, phone, interests and newsletter choice for every contact, the same
unusual days, the same hash buckets and the same medians.
"""

from collections import Counter
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pytest

from orbit.data.contacts import PROVIDERS, TYPOS, Person, generate
from orbit.data.messy import (
    clean_email,
    email_provider,
    hash_bucket,
    newsletter,
    percentile_cont,
    percentile_disc,
    phone_number,
    split_interests,
    tukey_fences,
    unusual_days,
)

PROJECT = Path(__file__).resolve().parents[1]
FOLDER = PROJECT / "sql" / "046-messy-data-in-sql"


# --- text ------------------------------------------------------------------------------------


def test_email_provider_cleans_and_repairs():
    assert clean_email("  Ana.Silva@GMAIL.com\t") == "ana.silva@gmail.com"
    assert email_provider("  Ana.Silva@GMAIL.com\t") == "gmail.com"  # a tab, not only spaces
    assert email_provider("ana.silva+promo@hotmial.com") == "hotmail.com"  # tag kept, typo fixed
    assert email_provider("ana@mail.uol.com.br") == "mail.uol.com.br"


@pytest.mark.parametrize(
    "broken",
    [None, "", "ana.silva at gmail.com", "ana.silva@@gmail.com", "ana.silva@", "joão@gmail.com"],
)
def test_broken_addresses_have_no_provider(broken):
    assert email_provider(broken) is None


def test_phone_number_keeps_the_last_11_digits():
    for typed in ("(11) 98765-4321", "+55 11 98765-4321", "011 98765 4321", "+5511987654321"):
        assert phone_number(typed) == "11987654321"
    assert phone_number("98765-4321") is None  # no area code
    assert phone_number(None) is None


def test_split_interests():
    assert split_interests("toys; Health Beauty , toys") == ["health_beauty", "toys"]
    assert split_interests(" cool stuff /Bed_Bath_Table,") == ["bed_bath_table", "cool_stuff"]
    assert split_interests("") == split_interests(None) == []


def test_newsletter_reads_both_types():
    assert newsletter({"newsletter": True}) is True
    assert newsletter({"newsletter": "yes"}) is True
    assert newsletter({"newsletter": "no"}) is False
    assert newsletter({"device": "mobile"}) is None


# --- numbers ---------------------------------------------------------------------------------


def test_percentiles_on_the_page_examples():
    assert percentile_cont([10, 20, 30, 40, 1000], 0.5) == 30
    assert percentile_cont([10, 20, 30, 40], 0.5) == 25
    assert percentile_disc([10, 20, 30, 40], 0.5) == 20
    assert percentile_cont([10, 20, 30, 40], 0.9) == pytest.approx(37)


def test_percentiles_agree_with_numpy():
    rng = np.random.default_rng(46)
    values = list(rng.lognormal(4, 1, size=501))  # skewed, like prices
    for fraction in (0.0, 0.1, 0.25, 0.5, 0.75, 0.9, 0.99, 1.0):
        assert percentile_cont(values, fraction) == pytest.approx(
            np.percentile(values, fraction * 100, method="linear")
        )
        assert percentile_disc(values, fraction) == np.percentile(
            values, fraction * 100, method="inverted_cdf"
        )


def test_tukey_fences():
    low, high = tukey_fences([1, 2, 3, 4, 5, 6, 7, 8, 9])  # Q1 = 3, Q3 = 7, IQR = 4
    assert (low, high) == (-3, 13)


def test_unusual_days_flags_a_spike_and_needs_history():
    start = date(2018, 1, 1)
    revenue = {start + timedelta(days=n): 100.0 + (n % 7) for n in range(40)}
    revenue[start + timedelta(days=35)] = 500.0  # a Black Friday
    flags = unusual_days(revenue)
    assert [d for d, f in flags.items() if f] == [start + timedelta(days=35)]
    # The first days have fewer than 20 days of history: never flagged, whatever the value.
    revenue[start + timedelta(days=5)] = 10_000.0
    assert unusual_days(revenue)[start + timedelta(days=5)] is False


def test_hash_bucket_is_stable_and_even():
    assert hash_bucket("00010242fe8c5a6d1ba2dd792cb16214") == 70  # as shown on the page
    buckets = Counter(hash_bucket(f"order{n}") for n in range(20_000))
    assert set(buckets) == set(range(100))
    assert 150 < min(buckets.values()) and max(buckets.values()) < 250  # about 200 each


# --- the generator -----------------------------------------------------------------------------


def people() -> list[Person]:
    states = ["SP", "RJ", "MG", "AM"]
    return [
        Person(f"person{n:04d}", f"city{n % 9}", states[n % 4], ("toys",) if n % 3 else ())
        for n in range(800)
    ]


CATEGORIES = ["toys", "health_beauty", "bed_bath_table", "cool_stuff", "auto"]


def test_same_seed_same_contacts():
    assert generate(people(), CATEGORIES, seed=1, count=300) == generate(
        list(reversed(people())), CATEGORIES, seed=1, count=300
    )
    assert generate(people(), CATEGORIES, seed=1, count=300) != generate(
        people(), CATEGORIES, seed=2, count=300
    )


def test_friendship_goes_both_ways():
    contacts = generate(people(), CATEGORIES, count=500)
    friends = {c.contact_id: set(c.friends) for c in contacts}
    for me, mine in friends.items():
        assert me not in mine
        assert all(me in friends[other] for other in mine)


def test_the_untidiness_is_there():
    contacts = generate(people(), CATEGORIES, count=800)
    emails = [c.email for c in contacts]
    providers = [email_provider(e) for e in emails]
    assert None in emails and "" in emails
    assert any(e and e != e.strip() for e in emails)  # spaces around
    assert any(e and "+" in e for e in emails)  # +tags
    assert any(e and e.split("@")[-1].strip().lower() in TYPOS for e in emails)
    assert {p for p in providers if p} <= set(PROVIDERS)  # every typo is repaired
    assert any(c.profile.get("newsletter") in ("yes", "no") for c in contacts)
    assert any(c.interests and ";" in c.interests for c in contacts)


# --- the views, against the twins (needs the database) ------------------------------------------


def shop_connection():
    """Connect to the shop's database, or skip the test if it cannot be reached."""
    psycopg = pytest.importorskip("psycopg")
    from orbit.data.shop_db import connect

    try:
        return connect(connect_timeout=2)
    except (psycopg.OperationalError, SystemExit) as error:  # SystemExit: no password in .env
        pytest.skip(f"no shop database: {error}")


DAILY = """
SELECT o.order_purchase_timestamp::date, sum(i.price)
FROM orders AS o JOIN order_items AS i ON i.order_id = o.order_id GROUP BY 1
"""


def test_the_views_agree_with_python():
    from orbit.data.contacts import read_inputs, write_contacts

    conn = shop_connection()
    try:
        # psycopg starts a transaction at the first command; nothing is committed.
        made_up = generate(*read_inputs(conn))
        write_contacts(conn, made_up, commit=False)
        conn.execute((FOLDER / "clean_views.sql").read_text())
        view = {
            row[0]: row[1:]
            for row in conn.execute(
                "SELECT contact_id, provider, phone, interests, newsletter FROM contacts_clean"
            )
        }
        flags = dict(conn.execute("SELECT day, is_unusual FROM unusual_days"))
        daily = {day: float(revenue) for day, revenue in conn.execute(DAILY)}
        buckets = conn.execute(
            "SELECT order_id, ('x' || left(md5(order_id), 8))::bit(32)::bigint % 100"
            " FROM orders ORDER BY order_id LIMIT 500"
        ).fetchall()
        prices = [float(p) for (p,) in conn.execute("SELECT price FROM order_items")]
        sql_percentiles = conn.execute(
            "SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY price),"
            " percentile_disc(0.9) WITHIN GROUP (ORDER BY price) FROM order_items"
        ).fetchone()
    finally:
        conn.rollback()
        conn.close()

    # Every contact: the same tidy values in SQL and in Python.
    assert len(view) == len(made_up)
    for c in made_up:
        assert view[c.contact_id] == (
            email_provider(c.email),
            phone_number(c.phone),
            split_interests(c.interests),
            newsletter(c.profile),
        ), c
    # The same unusual days (10 on the shop, Black Friday 2017 among them).
    assert flags == unusual_days(daily)
    assert flags[date(2017, 11, 24)] and sum(flags.values()) == 10
    # The same hash buckets, and the same median and 90th percentile.
    assert all(hash_bucket(order_id) == bucket for order_id, bucket in buckets)
    assert sql_percentiles[0] == pytest.approx(percentile_cont(prices, 0.5))
    assert float(sql_percentiles[1]) == percentile_disc(prices, 0.9)
