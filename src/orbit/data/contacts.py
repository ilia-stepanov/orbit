"""Made-up contact details of the shop's customers, as untidy as real ones: the table customer_contacts.

The Olist data is clean in places where real data is not: it has no e-mail addresses, no
phone numbers, no lists typed by people and no JSON. 'Messy data in SQL' needs all of
these, so this script makes them up, with a fixed random seed, for 5,000 real customers, and
writes them into the table `customer_contacts`. EVERYTHING IN IT IS MADE UP except the
customer ids and their cities and states.

How to run it, from the project folder (~/orbit), with the database container running:

    uv run python -m orbit.data.contacts              # make up the contacts, write the table
    uv run python -m orbit.data.contacts --dry-run    # make them up, print a summary only
    POSTGRES_DB=orbit_046 uv run python -m orbit.data.contacts   # into another database

What this script does:
    1. It reads the real customers who bought something: the person (customer_unique_id),
       their city and state, and the categories of the products they bought. It also reads
       the 24 categories with the most items sold.
    2. It picks 5,000 of these people at random (always the same 5,000, because the seed is
       fixed) and makes up for each one:
         - an e-mail address, often untidy: capital letters, spaces around it, a "+tag"
           before the @, a mistyped provider such as gmial.com, or no valid address at all;
         - a mobile phone number, written in one of seven ways, sometimes without the area code;
         - a list of interests typed into ONE cell, such as "toys; Health_Beauty , books";
         - a few friends among the other contacts, kept as an array of their contact ids;
         - a profile in JSON: newsletter yes or no, device, channels, address, signup day.
    3. In ONE transaction it creates the table if it does not exist, empties it, and copies
       the 5,000 rows in. Running the script twice gives exactly the same table, and views
       built on the table (such as contacts_clean) stay in place.

What is real and what is made up:
    real      customer_unique_id, the city and state in the profile, the categories the
              person really bought (used to choose some of their interests)
    made up   every e-mail address, phone number, interest list, friendship, newsletter
              choice, device, channel and signup day

Untidiness built in on purpose, for the page 'Messy data in SQL':
    - e-mail: about 4% missing (NULL), 2% empty text, 3% not an address at all, 3% a
      mistyped provider, 6% a "+tag", 12% capital letters, 5% spaces around it;
    - phone: seven ways of writing the same number, 6% missing, 4% without the area code;
    - interests: three different separators, random capitals and spaces, spaces instead of
      underscores, the same interest twice, empty lists written as NULL or as "";
    - profile: "newsletter" is sometimes the text "yes" or "no" instead of true or false,
      and sometimes missing;
    - friends: friendship goes both ways (if A lists B, B lists A), many people have none.

Words used below:
    seed          the starting number of the random generator: the same seed gives the same
                  "random" choices, so everyone gets the same made-up table
    array         a list of values of the same type kept in one cell, such as {12,407,3310}
    JSON          a text format for nested data: {"newsletter": true, "channels": ["sms"]}
    jsonb         PostgreSQL's type for JSON stored in a parsed, binary form, fast to search
    COPY          PostgreSQL's command for loading many rows in one go
    transaction   a group of changes that the database makes all together or not at all
    area code     the two digits in front of a Brazilian phone number that say the region,
                  for example 11 for Sao Paulo (Brazilians call it DDD)
"""

import argparse
import random
from collections import Counter
from dataclasses import dataclass
from datetime import date, timedelta

# ---------------------------------------------------------------------------------------------
# The settings of the made-up contacts. Keep them and everyone gets exactly the same table.
# ---------------------------------------------------------------------------------------------

SEED = 46  # the starting number of the random generator
TABLE = "customer_contacts"  # the table this script writes
CONTACTS = 5_000  # how many customers get contact details

# Mail providers and the share of addresses at each one (made up, roughly like Brazil).
PROVIDERS = {
    "gmail.com": 0.42,
    "hotmail.com": 0.20,
    "yahoo.com.br": 0.08,
    "outlook.com": 0.07,
    "uol.com.br": 0.06,
    "bol.com.br": 0.05,
    "terra.com.br": 0.03,
    "icloud.com": 0.03,
    "ig.com.br": 0.03,
    "live.com": 0.03,
}

# Mistyped providers, and the provider each one should be. The cleaning in SQL and in
# orbit.data.messy uses the same list to repair them.
TYPOS = {
    "gmial.com": "gmail.com",
    "gmail.con": "gmail.com",
    "gamil.com": "gmail.com",
    "hotmial.com": "hotmail.com",
    "hotmail.co": "hotmail.com",
    "yaho.com.br": "yahoo.com.br",
    "outlok.com": "outlook.com",
}

# How often each kind of untidiness happens (a share of all contacts).
EMAIL_MISSING = 0.04  # no e-mail at all: NULL
EMAIL_EMPTY = 0.02  # an empty text '' instead of NULL
EMAIL_BROKEN = 0.03  # something that is not an address: "ana.silva at gmail.com"
EMAIL_TYPO = 0.03  # a mistyped provider: ana.silva@gmial.com
EMAIL_TAG = 0.06  # a "+tag" before the @: ana.silva+promo@gmail.com
EMAIL_CAPITALS = 0.12  # capital letters: Ana.Silva@Gmail.com or ANA.SILVA@GMAIL.COM
EMAIL_SPACES = 0.05  # spaces before or after the address
PHONE_MISSING = 0.06
PHONE_NO_AREA = 0.04  # a number written without its area code: 98765-4321
INTERESTS_NONE = 0.10  # no interests: half of them NULL, half an empty text ''
INTEREST_BOUGHT = 0.60  # chance that the first interest is a category the person bought
NEWSLETTER_MISSING = 0.08  # the key "newsletter" is not in the profile
NEWSLETTER_AS_TEXT = 0.06  # "yes" or "no" instead of true or false
FRIEND_SAME_STATE = 0.70  # chance that a new friend lives in the same state
FRIEND_OF_FRIEND = 0.25  # chance, per contact and round, to befriend a friend of a friend

# Made-up first names and family names for the addresses (common in Brazil, written without
# accents, because most addresses are). A few accented ones make broken addresses.
FIRST_NAMES = (
    "ana", "maria", "joao", "pedro", "lucas", "julia", "gabriel", "mariana", "rafael",
    "beatriz", "carlos", "fernanda", "bruno", "larissa", "felipe", "camila", "thiago",
    "leticia", "gustavo", "amanda", "rodrigo", "patricia", "diego", "vanessa", "marcelo",
    "aline", "paulo", "renata", "andre", "juliana",
)  # fmt: skip
FAMILY_NAMES = (
    "silva", "santos", "oliveira", "souza", "rodrigues", "ferreira", "alves", "pereira", "lima",
    "gomes", "costa", "ribeiro", "martins", "carvalho", "almeida", "lopes", "soares",
    "fernandes", "vieira", "barbosa", "rocha", "dias",
)  # fmt: skip
ACCENTED = ("joão", "josé", "conceição", "andré", "flávia")

# The area code of each state's capital (made up for each person from their state).
AREA_CODES = {
    "AC": 68, "AL": 82, "AM": 92, "AP": 96, "BA": 71, "CE": 85, "DF": 61, "ES": 27,
    "GO": 62, "MA": 98, "MG": 31, "MS": 67, "MT": 65, "PA": 91, "PB": 83, "PE": 81,
    "PI": 86, "PR": 41, "RJ": 21, "RN": 84, "RO": 69, "RR": 95, "RS": 51, "SC": 48,
    "SE": 79, "SP": 11, "TO": 63,
}  # fmt: skip

DEVICES = {"mobile": 0.62, "desktop": 0.31, "tablet": 0.07}
CHANNELS = ("email", "sms", "whatsapp", "push")
SEPARATORS = (", ", ",", "; ", ";", " / ")  # how people separate the interests they type
FIRST_SIGNUP = date(2016, 9, 1)  # signup days are made up between these two days
LAST_SIGNUP = date(2018, 8, 31)


# ---------------------------------------------------------------------------------------------
# What goes in and what comes out.
# ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Person:
    """One real customer who bought something, as the generator needs it.

    person   customer_unique_id, the id of the person behind all their orders
    city     their city, as the shop's data writes it (sao paulo, rio de janeiro, ...)
    state    their state, two letters (SP, RJ, ...)
    bought   the English names of the categories they bought, such as ("toys", "books")
    """

    person: str
    city: str
    state: str
    bought: tuple[str, ...]


@dataclass(frozen=True)
class Contact:
    """One row of customer_contacts.

    contact_id  1, 2, 3, ... (the key of the table)
    person      customer_unique_id of a real customer
    email       the e-mail address as "typed", or None
    phone       the phone number as "typed", or None
    interests   the list of interests as one piece of text, or None
    friends     the contact_ids of their friends, sorted (an empty tuple: no friends)
    profile     a dictionary that is stored as JSON (jsonb)
    """

    contact_id: int
    person: str
    email: str | None
    phone: str | None
    interests: str | None
    friends: tuple[int, ...]
    profile: dict


# ---------------------------------------------------------------------------------------------
# The generator.
# ---------------------------------------------------------------------------------------------


def pick(rng: random.Random, weights: dict[str, float]) -> str:
    """Choose one key of `weights` at random, each with its share as its chance."""
    return rng.choices(list(weights), weights=list(weights.values()))[0]


def make_email(rng: random.Random, first: str, family: str) -> str | None:
    """Make up one e-mail address, untidy now and then. Out: the text, or None (missing).

    The kinds of untidiness are drawn one after another, so an address can have several,
    for example capital letters and a space at the end.
    """
    roll = rng.random()
    if roll < EMAIL_MISSING:
        return None
    if roll < EMAIL_MISSING + EMAIL_EMPTY:
        return ""
    # The part before the @ (the "local part"), in one of four usual shapes.
    local = rng.choice(
        [
            f"{first}.{family}",
            f"{first}{family}{rng.randint(1, 99)}",
            f"{first}_{family}",
            f"{family}.{first}",
        ]
    )
    provider = pick(rng, PROVIDERS)
    if rng.random() < EMAIL_BROKEN:
        # Not an address at all: a word instead of @, two @, nothing after the @, no @, or
        # a letter with an accent, which the usual pattern of an address does not allow.
        return rng.choice(
            [
                f"{local} at {provider}",
                f"{local}@@{provider}",
                f"{local}@",
                f"{local} {provider}",
                f"{rng.choice(ACCENTED)}.{family}@{provider}",
            ]
        )
    if rng.random() < EMAIL_TYPO:
        provider = rng.choice(
            [typo for typo, right in TYPOS.items() if right == provider] or [provider]
        )
    if rng.random() < EMAIL_TAG:
        local += "+" + rng.choice(["promo", "orbit", "news", "compras"])
    email = f"{local}@{provider}"
    if rng.random() < EMAIL_CAPITALS:
        email = email.upper() if rng.random() < 0.3 else email.title()
    if rng.random() < EMAIL_SPACES:
        email = rng.choice([" ", "  ", ""]) + email + rng.choice([" ", "\t", ""])
        if email.strip() == email:  # make sure there is at least one space
            email += " "
    return email


def make_phone(rng: random.Random, state: str) -> str | None:
    """Make up a mobile number in the person's state, written in one of seven ways.

    A Brazilian mobile number is the area code (2 digits) and 9 digits starting with 9:
    11 digits in all, such as 11 98765-4321. Out: the text, or None (missing).
    """
    if rng.random() < PHONE_MISSING:
        return None
    area = AREA_CODES.get(state, 11)
    first, second = f"9{rng.randint(1000, 9999)}", f"{rng.randint(0, 9999):04d}"
    if rng.random() < PHONE_NO_AREA:
        return f"{first}-{second}"
    return rng.choice(
        [
            f"({area}) {first}-{second}",
            f"{area} {first}-{second}",
            f"+55 {area} {first}-{second}",
            f"{area}{first}{second}",
            f"+55{area}{first}{second}",
            f"0{area} {first} {second}",
            f"({area}) {first} {second}",
        ]
    )


def make_interests(rng: random.Random, person: Person, categories: list[str]) -> str | None:
    """Make up the list of interests a person typed into one cell. Out: text, or None.

    Most interests are categories of the shop. With INTEREST_BOUGHT the first one is a
    category the person really bought, so that 'Messy data in SQL' can compare what people
    say they like with what they buy.
    """
    if rng.random() < INTERESTS_NONE:
        return None if rng.random() < 0.5 else ""
    count = rng.randint(1, 5)
    chosen: list[str] = []
    if person.bought and rng.random() < INTEREST_BOUGHT:
        chosen.append(rng.choice(person.bought))
    while len(chosen) < count:
        category = rng.choice(categories)
        if category not in chosen:
            chosen.append(category)
    if len(chosen) > 1 and rng.random() < 0.05:
        chosen.append(chosen[0])  # the same interest typed twice
    typed = []
    for interest in chosen:
        roll = rng.random()
        if roll < 0.15:
            interest = interest.title()  # Health_Beauty
        elif roll < 0.25:
            interest = interest.replace("_", " ")  # health beauty
        if rng.random() < 0.10:
            interest = " " + interest + " "  # extra spaces around it
        typed.append(interest)
    return rng.choice(SEPARATORS).join(typed)


def make_profile(rng: random.Random, person: Person) -> dict:
    """Make up the profile that is stored as JSON. Out: a dictionary."""
    profile: dict = {}
    roll = rng.random()
    if roll >= NEWSLETTER_MISSING:
        yes = rng.random() < 0.45
        if roll < NEWSLETTER_MISSING + NEWSLETTER_AS_TEXT:
            profile["newsletter"] = "yes" if yes else "no"  # a text instead of true or false
        else:
            profile["newsletter"] = yes
    profile["device"] = pick(rng, DEVICES)
    profile["channels"] = sorted(rng.sample(CHANNELS, rng.randint(0, 3)))
    profile["address"] = {"city": person.city, "state": person.state}
    days = (LAST_SIGNUP - FIRST_SIGNUP).days
    profile["signup"] = (FIRST_SIGNUP + timedelta(days=rng.randint(0, days))).isoformat()
    return profile


def make_friends(rng: random.Random, people: list[Person]) -> list[tuple[int, ...]]:
    """Make up friendships between the contacts. Friendship goes both ways.

    In:  the chosen people, in the order of their contact ids (contact i+1 is people[i]).
    Out: for each contact, the sorted contact ids of their friends.
    Each contact "invites" a few others (often nobody, sometimes many), most of them from
    the same state; every invitation becomes a friendship on both sides. Then, as in real
    life, people meet the friends of their friends: some contacts befriend a friend of one
    of their friends, which gives pairs of people with several mutual friends.
    """
    by_state: dict[str, list[int]] = {}
    for number, person in enumerate(people, start=1):
        by_state.setdefault(person.state, []).append(number)
    friends: list[set[int]] = [set() for _ in people]
    for number, person in enumerate(people, start=1):
        # How many invitations: 0 with chance 0.4, then fewer and fewer (a geometric count).
        invites = 0
        while rng.random() < 0.6 and invites < 12:
            invites += 1
        for _ in range(invites):
            same = by_state[person.state]
            pool = same if rng.random() < FRIEND_SAME_STATE and len(same) > 1 else None
            other = rng.choice(pool) if pool else rng.randint(1, len(people))
            if other != number:
                friends[number - 1].add(other)
                friends[other - 1].add(number)
    # Friends of friends: a few rounds, in which a contact with friends may befriend a friend
    # of one of them (FRIEND_OF_FRIEND is the chance per contact and round).
    for _ in range(3):
        for number in range(1, len(people) + 1):
            mine = friends[number - 1]
            if mine and rng.random() < FRIEND_OF_FRIEND:
                middle = rng.choice(sorted(mine))  # sorted: the same choice on every run
                theirs = sorted(friends[middle - 1] - mine - {number})
                if theirs:
                    other = rng.choice(theirs)
                    friends[number - 1].add(other)
                    friends[other - 1].add(number)
    return [tuple(sorted(f)) for f in friends]


def generate(
    people: list[Person], categories: list[str], seed: int = SEED, count: int = CONTACTS
) -> list[Contact]:
    """Make up the contacts.

    In:  all real customers who bought something (in any order: they are sorted first, so the
         result depends only on the seed), the shop's main categories, the seed and the
         number of contacts.
    Out: the contacts, contact_id 1 to count.
    """
    rng = random.Random(seed)  # our own generator, so that nothing else changes its numbers
    everyone = sorted(people, key=lambda p: p.person)
    chosen = rng.sample(everyone, min(count, len(everyone)))
    friends = make_friends(rng, chosen)
    contacts = []
    for number, person in enumerate(chosen, start=1):
        first, family = rng.choice(FIRST_NAMES), rng.choice(FAMILY_NAMES)
        contacts.append(
            Contact(
                contact_id=number,
                person=person.person,
                email=make_email(rng, first, family),
                phone=make_phone(rng, person.state),
                interests=make_interests(rng, person, categories),
                friends=friends[number - 1],
                profile=make_profile(rng, person),
            )
        )
    return contacts


def summary(contacts: list[Contact]) -> str:
    """A few counts about the made-up contacts, to print after making them."""
    emails = Counter(
        "missing" if c.email is None else "empty" if c.email == "" else "given" for c in contacts
    )
    links = sum(len(c.friends) for c in contacts) // 2  # each friendship is listed twice
    lonely = sum(1 for c in contacts if not c.friends)
    newsletter = Counter(repr(c.profile.get("newsletter", "missing")) for c in contacts)
    return "\n".join(
        [
            f"{len(contacts):,} made-up contacts in {TABLE}",
            (
                f"  e-mail: {emails['given']:,} given, {emails['missing']:,} NULL, "
                f"{emails['empty']:,} empty"
            ),
            f"  phone missing: {sum(c.phone is None for c in contacts):,}",
            (
                f"  interests NULL: {sum(c.interests is None for c in contacts):,}, empty: "
                f"{sum(c.interests == '' for c in contacts):,}"
            ),
            f"  friendships: {links:,}; contacts without friends: {lonely:,}",
            "  newsletter in the profile: "
            + ", ".join(f"{k} {v:,}" for k, v in sorted(newsletter.items())),
        ]
    )


# ---------------------------------------------------------------------------------------------
# The database: read the real customers, write the table.
# ---------------------------------------------------------------------------------------------

# Every person who bought something, with one city and state (a few people moved; we take
# the city of their latest order) and the English categories of everything they bought.
PEOPLE_SQL = """
WITH latest AS (
    SELECT DISTINCT ON (c.customer_unique_id)
           c.customer_unique_id, c.customer_city, c.customer_state
    FROM customers AS c
    JOIN orders AS o ON o.customer_id = c.customer_id
    ORDER BY c.customer_unique_id, o.order_purchase_timestamp DESC, o.order_id
)
SELECT l.customer_unique_id, l.customer_city, l.customer_state,
       array_agg(DISTINCT t.product_category_name_english)
           FILTER (WHERE t.product_category_name_english IS NOT NULL) AS bought
FROM latest AS l
JOIN customers AS c ON c.customer_unique_id = l.customer_unique_id
JOIN orders AS o ON o.customer_id = c.customer_id
JOIN order_items AS i ON i.order_id = o.order_id
JOIN products AS p ON p.product_id = i.product_id
LEFT JOIN category_translation AS t ON t.product_category_name = p.product_category_name
GROUP BY l.customer_unique_id, l.customer_city, l.customer_state
"""

# The 24 English categories with the most items sold, most sold first.
CATEGORIES_SQL = """
SELECT t.product_category_name_english
FROM order_items AS i
JOIN products AS p ON p.product_id = i.product_id
JOIN category_translation AS t ON t.product_category_name = p.product_category_name
GROUP BY 1
ORDER BY count(*) DESC, 1
LIMIT 24
"""

CREATE_SQL = f"""
CREATE TABLE IF NOT EXISTS {TABLE} (
    contact_id  integer PRIMARY KEY,   -- 1, 2, 3, ...
    person      text    NOT NULL,      -- customer_unique_id of a real customer
    email       text,                  -- as typed: untidy, sometimes NULL or ''
    phone       text,                  -- as typed: seven ways of writing a number
    interests   text,                  -- a list typed into one cell: 'toys; Books , garden'
    friends     integer[] NOT NULL,    -- contact_ids of their friends, '{{}}' if none
    profile     jsonb   NOT NULL       -- newsletter, device, channels, address, signup
);
COMMENT ON TABLE {TABLE} IS
    'MADE UP by orbit.data.contacts (seed {SEED}) for the page Messy data in SQL';
"""

COLUMNS = "contact_id, person, email, phone, interests, friends, profile"


def read_inputs(conn) -> tuple[list[Person], list[str]]:
    """Read the real customers and the main categories from the shop's database."""
    people = [
        Person(r[0], r[1], r[2], tuple(sorted(r[3] or ())))
        for r in conn.execute(PEOPLE_SQL).fetchall()
    ]
    categories = [r[0] for r in conn.execute(CATEGORIES_SQL).fetchall()]
    return people, categories


def write_contacts(conn, contacts: list[Contact], commit: bool = True) -> None:
    """Put these contacts into the table, replacing what it held, in one transaction.

    The table is created if it does not exist, and emptied with TRUNCATE if it does, so that
    views built on it stay in place. With commit=False the caller decides (the tests throw
    everything away with a rollback).
    """
    from psycopg.types.json import Jsonb  # tells psycopg to send a dictionary as jsonb

    with conn.cursor() as cur:
        cur.execute(CREATE_SQL)
        cur.execute(f"TRUNCATE {TABLE}")  # empty the table, fast
        with cur.copy(f"COPY {TABLE} ({COLUMNS}) FROM STDIN") as copy:
            for c in contacts:
                copy.write_row(
                    (
                        c.contact_id,
                        c.person,
                        c.email,
                        c.phone,
                        c.interests,
                        list(c.friends),  # a Python list becomes a PostgreSQL array
                        Jsonb(c.profile),
                    )
                )
    if commit:
        conn.commit()


def main() -> None:
    """Read the command line, read the customers, make up the contacts, write the table."""
    parser = argparse.ArgumentParser(description="Make up untidy contacts (customer_contacts).")
    parser.add_argument("--seed", type=int, default=SEED, help="the random seed (default 46)")
    parser.add_argument(
        "--dry-run", action="store_true", help="make up the contacts, print, write nothing"
    )
    args = parser.parse_args()

    # Imported here, so that the tests of this file need no settings file and no database.
    from orbit.data.shop_db import connect

    with connect() as conn:
        people, categories = read_inputs(conn)  # step 1
        contacts = generate(people, categories, seed=args.seed)  # step 2
        print(summary(contacts))
        if not args.dry_run:
            write_contacts(conn, contacts)  # step 3
            print(f"wrote table {TABLE}. To remove it: DROP TABLE {TABLE} CASCADE;")


if __name__ == "__main__":
    main()
