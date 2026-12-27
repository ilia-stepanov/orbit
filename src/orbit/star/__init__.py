"""star: the shop's analytical model, a star schema in the PostgreSQL schema `star`.

The shop's own tables (in the schema `public`) are shaped for taking orders. The tables built
here are shaped for answering questions: one table of facts in the middle (one row per order
item), with tables that describe the facts around it (customers, products, sellers, dates).
The phase 'Tables built for questions' builds it with SQL inside Python scripts; a later phase
moves the same work into dbt. The modules, in the order the iterations add them:

    build.py   staging, five dimensions and fact_order_items, in one transaction, checked
               against the shop to the cent ('A star schema for the shop');
               uv run python -m orbit.star.build

    keys.py    surrogate keys from a key map that survives every build, an unknown row (-1)
               in every dimension, -1 unknown / -2 not yet in the calendar, foreign keys and
               orphan checks ('Keys'); uv run python -m orbit.star.keys   (after build.py)

    scd.py     the customer history (type 2): one row per version of a person's address,
               valid_from/valid_to half-open, open end 9999-12-31, a key per version from
               the key map, loaded day by day with MERGE + INSERT ('History: slowly
               changing dimensions'); uv run python -m orbit.star.scd   (after keys.py)

    as_of.py   each order item gets the key of its customer's version valid at the moment
               of the order (point-in-time join, half-open), placeholders for late
               customers ('The right version at the right time');
               uv run python -m orbit.star.as_of   (after scd.py)

    facts.py   three more kinds of fact table: payments with refunds as negative adjustment
               rows and a second currency (transaction), stock per product per day
               (periodic snapshot), orders updated at each milestone (accumulating
               snapshot), home-page features (factless); made-up sources in
               fact_sources.py ('Kinds of fact table'); uv run python -m orbit.star.facts
               (after keys.py)

    bridges.py bridge tables with weighting factors (made-up discount codes, real payment
               types), the category tree as flattened levels and as a closure table
               ('Many-to-many and hierarchies'); uv run python -m orbit.star.bridges
               (after keys.py)

    review.py  checks a schema for common design faults and prints its data dictionary
               from the catalog ('From a business question to a schema');
               uv run python -m orbit.star.review <schema>
"""
