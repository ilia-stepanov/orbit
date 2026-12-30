{#
    date_key(column): the SQL that turns a date or a timestamp into its date key, the whole
    number YYYYMMDD (24 November 2017 -> 20171124), the key of the calendar dim_date.

    A macro is a small function written in Jinja (the template language dbt runs before it
    sends the SQL to the database). It does not compute anything itself: it WRITES a piece of
    SQL. In a model,

        {{ date_key('order_purchase_timestamp') }}

    becomes, in the SQL that PostgreSQL receives,

        to_char(order_purchase_timestamp, 'YYYYMMDD')::int

    In: the name (or SQL expression) of a date or timestamp column, as text.
    Out: SQL text. A NULL date gives a NULL key, as in src/orbit/star/build.py.
    Used by dim_date and fact_order_items, so the rule is written once.
#}
{% macro date_key(column) -%}
    to_char({{ column }}, 'YYYYMMDD')::int
{%- endmacro %}
