"""Is the shop growing? Orbit's growth report, read from the views of growth_views.sql.

How to run it, from the project folder (~/orbit), with the database running and the views
created ('Window functions: comparing rows in time', practice step 4):

    uv run python -m orbit.data.growth             # the months, and the second orders
    uv run python -m orbit.data.growth --all       # also the months whose growth is not fair

What this script does:
    1. It connects to the shop's database with connect() from shop_db.py.
    2. It reads the view monthly_growth and prints, for each month, the revenue, the growth
       against the month before and against the same month a year before. A growth number is
       printed only when the comparison is fair: both months complete.
    3. It reads the view second_orders and prints how many people ordered a second time and
       how long they waited.

The small functions at the top (growth_pct, lag, months_before, by_calendar) do the same
calculations in plain Python. The tests in tests/test_growth.py use them to check the SQL
against an answer computed another way.

Words used below:
    growth rate     how much a number changed, as a share of the old number: (new - old) / old.
                    Times 100 it is a percent: from 200 to 250 is 100 * 50 / 200 = 25%.
    LAG             the SQL window function that gives the value of the row before. It counts
                    ROWS: if a month has no row, "the row before" is not "the month before".
    by the calendar finding the month before (or the year before) by its date, not by its place
                    in a list. That is what the views do.
    complete month  a month in which every day had a sale
    Decimal         Python's exact decimal number; PostgreSQL's numeric values (money) arrive as
                    Decimal, so no cent is lost
    view            a saved query; reading it runs the query on the current data
"""

import argparse
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

# ---------------------------------------------------------------------------------------------
# The calculations, in plain Python.
# ---------------------------------------------------------------------------------------------


def growth_pct(new: Decimal | None, old: Decimal | None) -> Decimal | None:
    """Return the growth from `old` to `new` in percent, rounded to one decimal.

    In:  two amounts (or None when one is unknown).
    Out: 100 * (new - old) / old, for example 25.0 for 200 -> 250, or None when the growth is
         unknown: one of the two is missing, or old is 0 (a division by zero). This is what
         round(100 * (new - old) / NULLIF(old, 0), 1) gives in SQL.
    """
    if new is None or old is None or old == 0:
        return None
    pct = Decimal(100) * (Decimal(new) - Decimal(old)) / Decimal(old)
    # ROUND_HALF_UP rounds 0.05 up to 0.1, as PostgreSQL's round() does for numeric values.
    return pct.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def lag(values: list, offset: int = 1, default=None) -> list:
    """Do what SQL's LAG(x, offset, default) OVER (ORDER BY ...) does, on a sorted list.

    In:  the values in their order, how many places back to look, and what to give when there
         is no such place (SQL gives NULL, here None).
    Out: a list of the same length: place i holds values[i - offset], or `default`.
         lag([10, 20, 30]) is [None, 10, 20]. It counts places, not days or months.
    """
    return [values[i - offset] if i - offset >= 0 else default for i in range(len(values))]


def months_before(month: date, months: int) -> date:
    """Return the first day of the month `months` months before `month` (also a first day).

    months_before(date(2018, 1, 1), 1) is date(2017, 12, 1); with 12 it is date(2017, 1, 1).
    """
    index = month.year * 12 + (month.month - 1) - months  # months counted from year 0
    return date(index // 12, index % 12 + 1, 1)


def by_calendar(series: dict[date, Decimal], months: int) -> dict[date, Decimal | None]:
    """For each month of `series`, find the value of the month `months` months earlier.

    In:  {first day of a month: value}, for example the revenue of each month with sales.
    Out: {month: the value `months` months before, or None if that month has no value}.
         Unlike lag(), a missing month gives None instead of the wrong month's value.
    """
    return {month: series.get(months_before(month, months)) for month in series}


# ---------------------------------------------------------------------------------------------
# The report.
# ---------------------------------------------------------------------------------------------

MONTHS_SQL = """
SELECT month, revenue, is_complete, mom_growth_pct, mom_is_fair, yoy_growth_pct, yoy_is_fair
FROM monthly_growth
ORDER BY month
"""

SECOND_ORDERS_SQL = """
SELECT count(*)                                                     AS people,
       count(*) FILTER (WHERE first_order_at::date = second_order_at::date) AS same_day,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY waited_days)     AS median_days
FROM second_orders
"""


def show(pct: Decimal | None, fair: bool, show_all: bool) -> str:
    """Write a growth percent for the table: '+15.2%', or '' when unknown or not fair.

    With show_all, a percent that is not fair is printed too, in brackets: '(-4.6%)'.
    """
    if pct is None or (not fair and not show_all):
        return ""
    text = f"{pct:+.1f}%"  # the + sign shows growth and a - sign shows a fall
    return text if fair else f"({text})"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--all", action="store_true", help="also print growth that is not fair, in brackets"
    )
    args = parser.parse_args()

    from orbit.data.shop_db import connect  # here, so that the tests need no database

    with connect() as conn:
        # Step 2: the months.
        rows = conn.execute(MONTHS_SQL).fetchall()
        print("Revenue per month (item prices, by the day of the order), with growth:")
        print(
            f"  {'month':<8} {'revenue':>13}  {'complete':<8} {'vs month before':>15}"
            f" {'vs year before':>15}"
        )
        for month, revenue, complete, mom, mom_fair, yoy, yoy_fair in rows:
            print(
                f"  {month:%Y-%m}  {revenue:>13,.2f}  {'yes' if complete else 'no':<8}"
                f" {show(mom, mom_fair, args.all):>15} {show(yoy, yoy_fair, args.all):>15}"
            )
        print("  A growth number is printed only when both months are complete (--all: all).")

        # Step 3: the second orders.
        people, same_day, median_days = conn.execute(SECOND_ORDERS_SQL).fetchone()
        print()
        print(f"People with a second order: {people:,}; {same_day:,} of them on the same day")
        print(f"Median wait before the second order: {median_days:.1f} days")


if __name__ == "__main__":
    main()
