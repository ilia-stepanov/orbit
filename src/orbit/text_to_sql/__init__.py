"""text_to_sql: the assistant answers questions about the shop's numbers by writing SQL.

SQL is the language in which you ask a database for data. "Text-to-SQL" means turning a
question in plain English ("How many orders arrived late in May 2018?") into a query, running
it safely and explaining the result. The phase 'Ask the data' builds it piece by piece:

    safe_sql.py    the fence around every query: a sqlglot check, the read-only account
                   orbit_reader, a READ ONLY transaction, a timeout and a row limit
                   ('A safe SQL tool')
    generate.py    text-to-SQL, version one: the schema (table and column names with types)
                   in the prompt, the model writes one PostgreSQL query, the safe tool runs
                   it, and errors go back to the model for up to two repairs
                   ('Text-to-SQL, version one')
    schema_context.py  the schema as context: the data dictionary (data_dictionary.toml)
                   turned into the prompt's schema in layers (names, descriptions, sample
                   rows, value lists, business definitions), with a token budget and a check
                   against the data ('The schema as context')
    answer.py      numbers you can trust: the table, the query, its provenance, facts
                   computed by code, sanity checks, a checked explanation, a chart
                   specification and clarifying questions ('Numbers you can trust: tables
                   and charts'); optional repair hints for the console ('The Orbit console')
    examples.py    solved examples from the examples half, chosen per question (fixed,
                   random, shared words, or by meaning with question embeddings), shown as
                   chat turns before the question ('Examples that fit the question')
    repair.py      repair hints: when PostgreSQL refuses a query, code reads the query and
                   the error and adds the broken rule and its usual fix to the repair message
                   ('Where the SQL goes wrong')
"""
