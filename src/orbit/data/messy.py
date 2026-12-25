"""Tidy the untidy: Python twins of the SQL of 'Messy data in SQL', and a short report.

How to run it, from the project folder (~/orbit), after the made-up contacts exist
(uv run python -m orbit.data.contacts) and clean_views.sql has run:

    uv run python -m orbit.data.messy

What this script does:
    1. It reads the view contacts_clean (the tidy version of the MADE-UP table
       customer_contacts) and prints how many contacts have a good e-mail address, a full
       phone number, interests and a newsletter choice, and the addresses per mail provider.
    2. It reads the view unusual_days and prints the days whose revenue was more than 3
       standard deviations away from the 28 days before.

The functions below do in Python what the SQL of the page does in the database. The tests
(tests/test_messy.py) run both on the same data and check that they agree, so a mistake in
one of them shows up.

Words used below:
    regular expression   a pattern for text: ^ the start, $ the end, [a-z] one letter from a
                         to z, + "one or more of the thing before", \\s a space or a tab,
                         \\D anything but a digit
    median               the middle value when the values are sorted
    percentile           the value below which a given share of the values lie
    percentile_cont      the percentile computed "continuously": between two values when it
                         falls between them (PostgreSQL's percentile_cont, numpy's "linear")
    percentile_disc      the percentile that is always one of the values (PostgreSQL's
                         percentile_disc, numpy's "inverted_cdf")
    standard deviation   a typical distance of the values from their average
    z-score              (value - average) / standard deviation
    Tukey's fences       Q1 - 1.5 * IQR and Q3 + 1.5 * IQR, where Q1 and Q3 are the 25th and
                         75th percentiles and IQR = Q3 - Q1; values outside are outliers
    hash                 a function that turns a text into a number that looks random, but is
                         always the same for the same text
"""

import hashlib
import math
import re
import statistics
from datetime import date, timedelta

from orbit.data.contacts import TYPOS

# The pattern of an e-mail address used on the page, after cleaning (small letters, no spaces
# around): letters, digits and ._%+- before the @; letters, digits, dots and - after it; a dot
# and at least two letters at the end. It is the same pattern as in clean_views.sql.
EMAIL_PATTERN = re.compile(r"^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$")
# How the typed interests are separated: a comma, a semicolon or a slash.
SEPARATORS = re.compile(r"[,;/]")


# ---------------------------------------------------------------------------------------------
# Text.
# ---------------------------------------------------------------------------------------------


def clean_email(raw: str | None) -> str | None:
    """Remove spaces and tabs around an address and write it in small letters.

    In SQL: lower(regexp_replace(email, '^\\s+|\\s+$', '', 'g')). Python's strip() removes
    spaces, tabs and line breaks, as \\s does in PostgreSQL. None stays None.
    """
    return None if raw is None else raw.strip().lower()


def email_provider(raw: str | None) -> str | None:
    """The mail provider of an address: the part after the @, with typos repaired.

    In:  the address as typed, for example "  Ana.Silva@GMIAL.com\\t".
    Out: the provider ("gmail.com"), or None when the address is missing or broken.
    """
    email = clean_email(raw)
    if not email or not EMAIL_PATTERN.match(email):
        return None
    domain = email.split("@")[1]
    return TYPOS.get(domain, domain)


def phone_number(raw: str | None) -> str | None:
    """A Brazilian mobile number as 11 digits (area code + 9 digits), or None.

    Everything that is not a digit is removed (in SQL: regexp_replace(phone, '\\D', '', 'g')).
    The last 11 digits are the number; a leading 55 (Brazil) or 0 is dropped that way.
    Fewer than 11 digits: the area code is missing, and the number cannot be completed.
    """
    if raw is None:
        return None
    digits = re.sub(r"\D", "", raw)
    return digits[-11:] if len(digits) >= 11 else None


def split_interests(raw: str | None) -> list[str]:
    """Cut a typed list of interests into a tidy, sorted list without repeats.

    "toys; Health Beauty , toys" -> ["health_beauty", "toys"]: cut at , ; and /, remove the
    spaces around each piece, small letters, spaces inside become underscores, empty pieces
    are dropped. None and "" give an empty list.
    """
    if not raw:
        return []
    tidy = {re.sub(r"\s+", "_", piece.strip().lower()) for piece in SEPARATORS.split(raw)}
    return sorted(tidy - {""})


def newsletter(profile: dict) -> bool | None:
    """Read the newsletter choice of a profile: true/false, or the text "yes"/"no".

    Out: True, False, or None when the profile does not say.
    """
    value = profile.get("newsletter")
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.lower() in ("yes", "true")
    return None


# ---------------------------------------------------------------------------------------------
# Numbers.
# ---------------------------------------------------------------------------------------------


def percentile_cont(values: list[float], fraction: float) -> float:
    """The percentile `fraction` (0.5 = median), between two values when needed.

    The values are sorted; the place of the percentile is fraction * (n - 1), counting from 0.
    If that place falls between two values, the answer lies between them in proportion.
    Example: [10, 20, 30, 40], fraction 0.5: place 1.5, halfway between 20 and 30 -> 25.
    """
    ordered = sorted(values)
    place = fraction * (len(ordered) - 1)
    below = math.floor(place)
    above = min(below + 1, len(ordered) - 1)
    share = place - below  # how far the place is from the value below it, from 0 to 1
    return ordered[below] + share * (ordered[above] - ordered[below])


def percentile_disc(values: list, fraction: float):
    """The percentile `fraction` that is always one of the values.

    The first value (in sorted order) whose share of values at or below it reaches the
    fraction. Example: [10, 20, 30, 40], fraction 0.5: 20, because 2 of 4 values are at or
    below 20.
    """
    ordered = sorted(values)
    place = max(math.ceil(fraction * len(ordered)), 1)  # how many values must be at or below
    return ordered[place - 1]


def tukey_fences(values: list[float], k: float = 1.5) -> tuple[float, float]:
    """Tukey's fences: (Q1 - k * IQR, Q3 + k * IQR), with the quartiles of percentile_cont."""
    q1, q3 = percentile_cont(values, 0.25), percentile_cont(values, 0.75)
    return q1 - k * (q3 - q1), q3 + k * (q3 - q1)


def unusual_days(
    revenue: dict[date, float], days: int = 28, threshold: float = 3.0, min_days: int = 20
) -> dict[date, bool]:
    """Flag the days whose value is more than `threshold` standard deviations away from the
    average of the `days` calendar days before them.

    In:  the value of each day that has one (days without a value are simply not there).
    Out: for each day, True if it is unusual. A day with fewer than `min_days` days of
         history, or whose history does not vary, is never unusual.
    The same rule as the view unusual_days: RANGE over 28 calendar days, sample standard
    deviation.
    """
    flags = {}
    for day, value in revenue.items():
        before = [v for d, v in revenue.items() if day - timedelta(days=days) <= d < day]
        if len(before) < max(min_days, 2):
            flags[day] = False
            continue
        mean, sd = statistics.mean(before), statistics.stdev(before)
        flags[day] = sd > 0 and abs(value - mean) > threshold * sd
    return flags


def hash_bucket(key: str, buckets: int = 100) -> int:
    """The bucket (0 to buckets - 1) of a key, from the first 8 hexadecimal characters of its
    md5 hash. In SQL: ('x' || left(md5(key), 8))::bit(32)::bigint % 100.

    The same key always falls into the same bucket, on any computer, in any language.
    """
    return int(hashlib.md5(key.encode()).hexdigest()[:8], 16) % buckets


# ---------------------------------------------------------------------------------------------
# The report.
# ---------------------------------------------------------------------------------------------

REPORT_SQL = """
SELECT count(*), count(*) FILTER (WHERE email_ok), count(phone),
       count(*) FILTER (WHERE cardinality(interests) > 0),
       count(*) FILTER (WHERE newsletter), count(*) FILTER (WHERE newsletter IS NULL)
FROM contacts_clean
"""
PROVIDERS_SQL = """
SELECT provider, count(*) FROM contacts_clean WHERE provider IS NOT NULL
GROUP BY 1 ORDER BY 2 DESC, 1
"""
UNUSUAL_SQL = "SELECT day, revenue, mean_before, z FROM unusual_days WHERE is_unusual ORDER BY day"


def main() -> None:
    """Print the report from the two views. See the top of the file."""
    from orbit.data.shop_db import connect  # imported here: the tests need no database

    with connect() as conn:
        total, email, phone, interests, yes, unknown = conn.execute(REPORT_SQL).fetchone()
        print(f"Contacts (MADE UP): {total:,}")
        print(f"  good e-mail address  {email:6,}")
        print(f"  full phone number    {phone:6,}")
        print(f"  some interests       {interests:6,}")
        print(f"  want the newsletter  {yes:6,}   (unknown: {unknown:,})")
        print("Addresses per provider (typos repaired):")
        for provider, count in conn.execute(PROVIDERS_SQL):
            print(f"  {provider:<14} {count:6,}")
        print("Unusual days (more than 3 standard deviations from the 28 days before):")
        for day, revenue, mean, z in conn.execute(UNUSUAL_SQL):
            print(f"  {day}  {revenue:12,.2f}  usual {mean:10,.2f}  z {z:+6.2f}")


if __name__ == "__main__":
    main()
