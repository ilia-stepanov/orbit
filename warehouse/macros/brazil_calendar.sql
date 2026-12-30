{#
    Two macros for the shop's calendar: the date of Easter Sunday and of Black Friday in a
    given year. Both WRITE an SQL expression (they compute nothing in Jinja), so the years can
    come from the data: the model int_special_days calls them on a column of years.

    They are the SQL twins of easter_sunday() and black_friday() in src/orbit/star/build.py,
    which the phase 'Tables built for questions' wrote in Python; the test
    tests/test_warehouse_dbt.py checks that both give the same dates.

    Words used below:
        {% set x = ... %}   Jinja: give a name to a value (here, to a piece of SQL text)
        ~                   Jinja: glue two texts together
        /                   in PostgreSQL, whole number / whole number drops the remainder
                            (7 / 2 = 3), like Python's //. All values here are >= 0, where
                            the two agree.
        %                   the remainder of a division (7 % 2 = 1)
#}

{#
    easter_sunday(year): the date of Easter Sunday, by the "anonymous Gregorian algorithm"
    (Meeus, Jones, Butcher): only whole-number arithmetic. Each `set` names one step of the
    Python version, so the two can be read side by side.
    In: SQL text for a whole-number year, such as 'year'.  Out: SQL text of type date.
    Example: for 2017 the SQL gives 2017-04-16.
#}
{% macro easter_sunday(year) -%}
    {%- set y = "(" ~ year ~ ")" -%}
    {%- set a = "(" ~ y ~ " % 19)" -%}                     {# place in the moon's 19-year cycle #}
    {%- set b = "(" ~ y ~ " / 100)" -%}                    {# the century #}
    {%- set c = "(" ~ y ~ " % 100)" -%}                    {# the year inside the century #}
    {%- set d = "(" ~ b ~ " / 4)" -%}
    {%- set e = "(" ~ b ~ " % 4)" -%}
    {%- set f = "((" ~ b ~ " + 8) / 25)" -%}
    {%- set g = "((" ~ b ~ " - " ~ f ~ " + 1) / 3)" -%}    {# correction of the moon's cycle #}
    {%- set h = "((19 * " ~ a ~ " + " ~ b ~ " - " ~ d ~ " - " ~ g ~ " + 15) % 30)" -%}
    {%- set i = "(" ~ c ~ " / 4)" -%}
    {%- set k = "(" ~ c ~ " % 4)" -%}
    {%- set shift = "((32 + 2 * " ~ e ~ " + 2 * " ~ i ~ " - " ~ h ~ " - " ~ k ~ ") % 7)" -%}
    {%- set m = "((" ~ a ~ " + 11 * " ~ h ~ " + 22 * " ~ shift ~ ") / 451)" -%}
    {%- set n = "(" ~ h ~ " + " ~ shift ~ " - 7 * " ~ m ~ " + 114)" -%}
    make_date({{ y }}, {{ n }} / 31, {{ n }} % 31 + 1)
{%- endmacro %}

{#
    black_friday(year): the day after the fourth Thursday of November.
    The weekday of 1 November, isodow (Monday 1 ... Sunday 7), gives the first Thursday:
    1 + (4 - isodow + 7) % 7; three weeks and one day later is Black Friday.
    In: SQL text for a whole-number year.  Out: SQL text of type date (2017 -> 2017-11-24).
#}
{% macro black_friday(year) -%}
    make_date(({{ year }}), 11,
              1 + (4 - extract(isodow from make_date(({{ year }}), 11, 1))::int + 7) % 7 + 22)
{%- endmacro %}
