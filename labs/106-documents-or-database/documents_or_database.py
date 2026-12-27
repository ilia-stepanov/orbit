"""Documents or database? Give the RAG assistant tables as documents, ask for totals, and
compare with SQL. Then send each question to the right place with a router.

Run it from the project folder (~/orbit). The database container must be running; the
commands that call the model need the model server (see 'Serve the model as an API') and a
graphics card for the embedding model, chosen with CUDA_VISIBLE_DEVICES.

    # 1. turn two tables of the shop into two report pages, and index them together with the
    #    handbook into the lab's own index (the product's index is not touched)
    CUDA_VISIBLE_DEVICES=0 uv run python labs/106-documents-or-database/documents_or_database.py build

    # 2. the right answers: run the SQL of every question (read-only), time it, and check
    #    that the report pages agree with the database
    uv run python labs/106-documents-or-database/documents_or_database.py sql

    # 3. ask every question in three ways, three runs each (about 15 minutes; --runs 1
    #    about 5), then score
    CUDA_VISIBLE_DEVICES=0 uv run python labs/106-documents-or-database/documents_or_database.py ask
    uv run python labs/106-documents-or-database/documents_or_database.py score
    uv run python labs/106-documents-or-database/documents_or_database.py show A4

    # 4. the router: a keyword rule against the model choosing the intent, three runs of
    #    the model (about 5 minutes; --runs 1 about a minute and a half)
    uv run python labs/106-documents-or-database/documents_or_database.py route

Add --server http://127.0.0.1:8101 (before the command name) for a model server at another
port.

What this script does:
    1. build: it reads two tables from the shop's database in a read-only transaction and
       writes them as two Markdown pages, the way someone would export a spreadsheet into the
       knowledge base: "revenue by state and month" (one section per month, one row per
       state) and "orders by product category" (one row per category). It indexes those two
       pages together with the 19 handbook pages, with the product's own code
       (orbit.retrieval.pipeline.build_index: sections, a cap of 256 tokens, the same
       embedding model), into data/labs/106-documents-or-database/.
    2. sql: it runs the SQL of every question in questions.json and keeps the result as the
       right answer (truths.json), with the median time of five runs. It also computes each
       answer a second time from the rows of the report pages, to prove that the pages hold
       the same numbers as the database: any difference later is the assistant's.
    3. ask: it asks every question in three ways, three times each:
         rag    the product's pipeline: the 10 chunks closest in meaning, as many as fit
                into 1,000 tokens, the grounded prompt (answer only from the pieces, cite,
                or say "I do not know.")
         plain  the same search, with the first prompt of 'The whole RAG pipeline', which
                lets the model answer as best it can
         whole  no search: the whole right report page in the prompt, so every row needed
                is there (the best case for a document approach)
       For each answer it keeps which rows of the table were in the prompt.
    4. score: it reads the numbers in each answer and compares them with the right answer
       (right / wrong / no answer, and how far off), and says WHY a wrong answer is wrong:
       rows were missing from the prompt, the model copied a look-alike row, or it had every
       row and still added badly. Where a reader's verdict in readings.json disagrees
       with the automatic check (an answer that lists rows and gives no total, a count
       written in words), the reader wins. It writes results.json and results.md.
    5. route: it sends each labeled question of router_questions.json to "documents",
       "database", "both" or "neither", once with a keyword rule and three times with the
       model choosing the intent in a form (structured output), and prints a confusion matrix
       and the mistakes of each, and a paired comparison of the two (the sign test of 'Is
       the difference real?').

Words used below:
    RAG             retrieval-augmented generation: find the text that holds the answer
                    first, then let the model write the answer from it
    chunk           one piece of a page, cut at its headings and at most 256 tokens long
    token           a small piece of text (a word, part of one, or one digit) that a model
                    reads as a unit
    structured data data in a fixed shape: rows and columns, each value in its place
    tabular data    data in a table: one row per thing, one column per property
    aggregation     combining many rows into one number: a total, a count, a maximum, an
                    average
    lookup          reading one value from one row
    coverage        the share of the rows an answer needs that were in the prompt
    look-alike row  a row that looks like the right one (same state, next month) but is not
    intent          what the person asking wants, here: where the answer lives
    router          the part that reads a question and sends it to the right tool
    confusion matrix  a table that counts, for each true label, which label was chosen
    read-only transaction  a transaction that may read but never change anything
    median          the middle value when the values are sorted
    sign test       counts the questions where only one of two routers was right, and gives
                    the chance that luck alone splits them at least that unevenly (p)
"""

import argparse
import fnmatch
import json
import re
import statistics
import sys
import time
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from orbit.data.question_library import load_library
from orbit.data.shop_db import connect
from orbit.llm.client import ModelClient
from orbit.llm.structured import ask_structured, schema_text
from orbit.retrieval import grounded
from orbit.retrieval.chunking import count_tokens, qwen_token_spans
from orbit.retrieval.embeddings import Embedder
from orbit.retrieval.handbook import Page, load_handbook
from orbit.retrieval.pipeline import (
    DEFAULT_BUDGET,
    DEFAULT_K,
    RagPipeline,
    Retriever,
    build_index,
)
from orbit.retrieval.simple_rag import ask, build_messages, load_questions
from orbit.retrieval.store import FileStore
from scratch.metrics.bootstrap import sign_test_p  # 'Is the difference real?'

# Where things live. The lab folder holds the questions and the results (small, kept in git);
# the pages, the index and the embedding cache go into data/, which git ignores: `build`
# makes them again at any time.
LAB = Path(__file__).resolve().parent
PROJECT = LAB.parents[1]
WORK = PROJECT / "data" / "labs" / "106-documents-or-database"
REPORTS = WORK / "reports"
INDEX = WORK / "index.npz"
EMBED_CACHE = WORK / "embeddings.npz"  # our own cache file: other labs write the shared one
QUESTIONS = LAB / "questions.json"
TRUTHS = LAB / "truths.json"
ANSWERS = LAB / "answers.json"
ROUTER_QUESTIONS = LAB / "router_questions.json"
ROUTER_ANSWERS = LAB / "router_answers.json"
RESULTS = LAB / "results.json"
RESULTS_MD = LAB / "results.md"

MODES = ("rag", "plain", "whole")

# The two report pages: the file name, and the names of the table's columns in the order
# of the Markdown table (the parser below reads the rows back with these names).
PAGES = {
    "revenue": ("revenue-by-state-and-month.md", ["month", "state", "orders", "revenue"]),
    "categories": (
        "orders-by-category.md",
        ["category", "orders", "items", "revenue", "review"],
    ),
}
KEY_COLUMNS = {"revenue": ("month", "state"), "categories": ("category",)}

MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June", "July",
    "August", "September", "October", "November", "December",
]  # fmt: skip

# The 27 states of Brazil (26 states and the Federal District), so that an answer that writes
# "Roraima" instead of "RR" is read correctly.
STATES = {
    "AC": "Acre", "AL": "Alagoas", "AM": "Amazonas", "AP": "Amapá", "BA": "Bahia",
    "CE": "Ceará", "DF": "Distrito Federal", "ES": "Espírito Santo", "GO": "Goiás",
    "MA": "Maranhão", "MG": "Minas Gerais", "MS": "Mato Grosso do Sul", "MT": "Mato Grosso",
    "PA": "Pará", "PB": "Paraíba", "PE": "Pernambuco", "PI": "Piauí", "PR": "Paraná",
    "RJ": "Rio de Janeiro", "RN": "Rio Grande do Norte", "RO": "Rondônia", "RR": "Roraima",
    "RS": "Rio Grande do Sul", "SC": "Santa Catarina", "SE": "Sergipe", "SP": "São Paulo",
    "TO": "Tocantins",
}  # fmt: skip


# ------------------------------------------------------------------ 1. tables into pages

# The rows of the first page: revenue and orders per month and customer state, January 2017
# to August 2018 (the twenty months with sales every day; the few orders of late 2016 and of
# September 2018 are left out). Revenue is the sum of item prices, as in the library.
REVENUE_SQL = """
SELECT to_char(date_trunc('month', o.order_purchase_timestamp), 'YYYY-MM') AS month,
       c.customer_state AS state,
       count(DISTINCT o.order_id) AS orders,
       sum(i.price) AS revenue
FROM orders AS o
JOIN order_items AS i ON i.order_id = o.order_id
JOIN customers AS c ON c.customer_id = o.customer_id
WHERE o.order_purchase_timestamp >= '2017-01-01' AND o.order_purchase_timestamp < '2018-09-01'
GROUP BY 1, 2
ORDER BY 1, 2
"""

# The rows of the second page: per product category (its English name, else its Portuguese
# name, else 'unknown'), the orders that hold one of its items, the items sold, the revenue,
# and the average review score (1 to 5 stars) of those orders, each review counted once.
CATEGORIES_SQL = """
WITH items AS (
    SELECT coalesce(t.product_category_name_english, p.product_category_name, 'unknown') AS category,
           i.order_id, i.price
    FROM order_items AS i
    JOIN products AS p ON p.product_id = i.product_id
    LEFT JOIN category_translation AS t ON t.product_category_name = p.product_category_name
),
reviews AS (
    SELECT c.category, round(avg(r.review_score), 2) AS review
    FROM (SELECT DISTINCT category, order_id FROM items) AS c
    JOIN order_reviews AS r ON r.order_id = c.order_id
    GROUP BY c.category
)
SELECT i.category, count(DISTINCT i.order_id) AS orders, count(*) AS items,
       sum(i.price) AS revenue, r.review
FROM items AS i
LEFT JOIN reviews AS r ON r.category = i.category
GROUP BY i.category, r.review
ORDER BY i.category
"""


def read_rows(sql: str) -> list[tuple]:
    """Run one query in a read-only transaction and return its rows.

    In:  the SQL. Out: the rows, as tuples.
    conn.read_only = True makes every transaction of this connection read-only: PostgreSQL
    refuses any change, so the lab can never damage the shop. The `with` block closes the
    connection at the end.
    """
    with connect() as conn:
        conn.read_only = True
        return conn.execute(sql).fetchall()


def money(value) -> str:
    """A number of reais as the report writes it: 157233.1 -> "157,233.10"."""
    return f"{float(value):,.2f}"


def revenue_page(rows: list[tuple]) -> str:
    """The text of the page "Revenue by state and month".

    In:  rows (month, state, orders, revenue) from REVENUE_SQL, sorted by month and state.
    Out: a Markdown page: a title, the facts line that every handbook page has, a paragraph
    that says what the numbers mean, then one section per month ("## March 2018") with a
    table of one row per state. One section per month is the kindest layout for a search:
    each chunk's heading path names its month.
    """
    lines = [
        "# Revenue by state and month",
        "",
        "*Audience: staff · Owner: Data team · Last updated: 2018-09-03*",
        "",
        (
            "Revenue of Orbit's shop from January 2017 to August 2018, per month and per "
            "customer state (the state of the delivery address). Revenue is the sum of the item "
            "prices in reais (R$), without delivery fees. Orders counts the orders with at least "
            "one item. The month is the month of purchase. A state without orders in a month "
            "has no row in that month."
        ),
    ]
    current = None
    for month, state, orders, revenue in rows:
        if month != current:  # a new month: a new section with its own table header
            year, number = month.split("-")
            lines += ["", f"## {MONTH_NAMES[int(number) - 1]} {year}", ""]
            lines += ["| month | state | orders | revenue (R$) |", "|---|---|---|---|"]
            current = month
        lines.append(f"| {month} | {state} | {orders:,} | {money(revenue)} |")
    return "\n".join(lines) + "\n"


def categories_page(rows: list[tuple]) -> str:
    """The text of the page "Orders by product category".

    In:  rows (category, orders, items, revenue, review) from CATEGORIES_SQL.
    Out: a Markdown page with one table of one row per category, sorted by name.
    """
    lines = [
        "# Orders by product category",
        "",
        "*Audience: staff · Owner: Data team · Last updated: 2018-10-20*",
        "",
        (
            "All orders of Orbit's shop from September 2016 to October 2018, per product "
            "category. Orders counts the orders that hold at least one item of the category (an "
            "order with items of two categories counts in both). Items sold counts the items. "
            "Revenue is the sum of the item prices in reais (R$), without delivery fees. Average "
            "review is the average review score, from 1 to 5 stars, of the orders that hold an "
            "item of the category."
        ),
        "",
        "## The table",
        "",
        "| category | orders | items sold | revenue (R$) | average review |",
        "|---|---|---|---|---|",
    ]
    for category, orders, items, revenue, review in rows:
        score = "-" if review is None else f"{float(review):.2f}"  # "-": no review at all
        lines.append(f"| {category} | {orders:,} | {items:,} | {money(revenue)} | {score} |")
    return "\n".join(lines) + "\n"


def lab_embedder() -> Embedder:
    """The product's embedding model (Qwen3-Embedding-0.6B), with the lab's own cache file."""
    return Embedder(cache_file=EMBED_CACHE)


def cmd_build() -> None:
    """Write the two report pages, then index them with the handbook into the lab's index."""
    REPORTS.mkdir(parents=True, exist_ok=True)
    texts = {
        "revenue": revenue_page(read_rows(REVENUE_SQL)),
        "categories": categories_page(read_rows(CATEGORIES_SQL)),
    }
    spans = qwen_token_spans()  # Qwen3's tokenizer, to count tokens as the model does
    for doc, text in texts.items():
        name = PAGES[doc][0]
        (REPORTS / name).write_text(text, encoding="utf-8")
        rows = sum(1 for line in text.splitlines() if is_data_row(line))
        print(f"{name}: {rows} rows, {count_tokens(text, spans):,} tokens")
    # The knowledge base of the experiment: the handbook AND the two reports, as if someone
    # had dropped the exported tables into the handbook folder. One index for all of them,
    # built by the product's own function, so the search is exactly the product's.
    pages = load_handbook() + load_handbook(REPORTS)
    report = build_index(pages, lab_embedder(), FileStore(INDEX), spans=spans)
    chunks = FileStore(INDEX).load().items
    for doc, (name, _) in PAGES.items():
        mine = [c for c in chunks if c["page"] == name]  # the index keeps chunks as dicts
        tokens = statistics.median(c["tokens"] for c in mine)
        print(f"  {name}: {len(mine)} chunks, median {tokens} tokens")
    print(f"{report.pages} pages -> {report.chunks} chunks in {INDEX}")


# ------------------------------------------------------------------ reading rows back


def is_data_row(line: str) -> bool:
    """Is this line of a page a row of data (not the header, not the |---| line)?"""
    if not line.startswith("|") or line.startswith("|---"):
        return False
    first = line.strip("|").split("|")[0].strip()
    return first not in ("month", "category")


def number(text: str) -> float | None:
    """A cell as a number: "157,233.10" -> 157233.1; "-" -> None."""
    text = text.strip().replace(",", "")
    try:
        return float(text)
    except ValueError:
        return None


def parse_rows(text: str, doc: str) -> list[dict]:
    """The data rows found in a text (a page or a chunk), as dicts with the page's columns.

    In:  the text and which page it comes from ("revenue" or "categories").
    Out: one dict per row, such as {"month": "2018-03", "state": "SP", "orders": 1105.0,
    "revenue": 157233.1}. Key columns stay text, the others become numbers.
    """
    columns, keys = PAGES[doc][1], KEY_COLUMNS[doc]
    rows = []
    for line in text.splitlines():
        if is_data_row(line):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            rows.append({c: (v if c in keys else number(v)) for c, v in zip(columns, cells)})
    return rows


def row_key(row: dict, doc: str) -> tuple:
    """The name of a row: ("2018-03", "SP") or ("watches_gifts",)."""
    return tuple(row[c] for c in KEY_COLUMNS[doc])


def page_rows(doc: str) -> list[dict]:
    """All rows of one report page (written by `build`)."""
    path = REPORTS / PAGES[doc][0]
    if not path.exists():
        sys.exit(f"{path} is missing: run the build command first")
    return parse_rows(path.read_text(encoding="utf-8"), doc)


def needed(rows: list[dict], check: dict) -> list[dict]:
    """The rows a question needs: those whose key columns match the question's filter.

    The filter is like {"month": "2017-*", "state": "SP"}; "*" means "anything", as in file
    names (fnmatch). An empty filter means every row.
    """
    return [
        r
        for r in rows
        if all(fnmatch.fnmatch(r[c], pattern) for c, pattern in check["filter"].items())
    ]


def combine(rows: list[dict], check: dict):
    """Compute a question's answer from rows, with the question's recipe ("agg").

    In:  the rows the question needs (or only those the prompt held), and the check.
    Out: a number, or a key (a month, a state, a category) for "which" questions; None when
         there are no rows. The recipes:
           value        the column of the one row (a lookup)
           sum          the sum of the column
           mean         the average of the column over the rows
           ratio        sum of the column divided by the sum of another ("per")
           count_above  how many rows have the column above the threshold
           count_below  how many rows have the column below the threshold
           argmax       the group (month, state, category) with the largest sum of the column
           argmin       the group with the smallest sum
    """
    if not rows:
        return None
    agg, column = check["agg"], check["column"]
    values = [r[column] for r in rows if r[column] is not None]
    if agg == "value":
        return values[0]
    if agg == "sum":
        return sum(values)
    if agg == "mean":
        return sum(values) / len(values)
    if agg == "ratio":
        return sum(values) / sum(r[check["per"]] for r in rows)
    if agg == "count_above":
        return sum(1 for v in values if v > check["threshold"])
    if agg == "count_below":
        return sum(1 for v in values if v < check["threshold"])
    totals: dict[str, float] = {}
    for r in rows:
        if r[column] is not None:
            totals[r[check["group"]]] = totals.get(r[check["group"]], 0) + r[column]
    pick = max if agg == "argmax" else min
    return pick(totals, key=totals.get)


# ------------------------------------------------------------------ 2. the right answers


def load_questionset() -> list[dict]:
    """The questions of questions.json."""
    return json.loads(QUESTIONS.read_text(encoding="utf-8"))["questions"]


def cmd_sql() -> None:
    """Run every question's SQL five times (read-only), keep the answer and the median time,
    and check that the report pages give the same answer."""
    truths = {}
    with connect() as conn:
        conn.read_only = True
        for q in load_questionset():
            seconds = []
            for _ in range(5):  # five runs: the median is not fooled by one slow run
                started = time.perf_counter()
                value = conn.execute(q["sql"]).fetchone()[0]
                seconds.append(time.perf_counter() - started)
            value = value if isinstance(value, str) else float(value)
            from_page = combine(needed(page_rows(q["doc"]), q["check"]), q["check"])
            agrees = from_page == value if isinstance(value, str) else abs(from_page - value) < 0.01
            truths[q["id"]] = {"value": value, "ms": round(statistics.median(seconds) * 1000, 1)}
            shown = value if isinstance(value, str) else f"{value:,.2f}"
            rows = len(needed(page_rows(q["doc"]), q["check"]))
            print(
                f"{q['id']:4} {q['kind']:8} {shown:>16}  {truths[q['id']]['ms']:7.1f} ms  "
                f"rows needed {rows:3}  page agrees: {agrees}"
            )
    TRUTHS.write_text(json.dumps(truths, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {TRUTHS}")


# ------------------------------------------------------------------ 3. asking


def write_records(path: Path, records: list[dict]) -> None:
    """Write a list of records as a JSON list with one record per line: small, and easy to
    compare with `git diff` (one changed answer is one changed line)."""
    lines = [json.dumps(r, ensure_ascii=False) for r in records]
    path.write_text("[\n" + ",\n".join(lines) + "\n]\n", encoding="utf-8")


def make_client(args) -> ModelClient:
    """The model client of the product, for the server given on the command line."""
    return ModelClient(server=args.server) if args.server else ModelClient()


def cmd_ask(args) -> None:
    """Ask every question in every mode, `--runs` times, and save all answers."""
    questions, client = load_questionset(), make_client(args)
    if not INDEX.exists():
        sys.exit(f"{INDEX} is missing: run the build command first")
    reports = load_handbook(REPORTS)  # the two report pages, read once
    report_page = {doc: next(p for p in reports if p.name == PAGES[doc][0]) for doc in PAGES}
    spans, embedder, store = qwen_token_spans(), lab_embedder(), FileStore(INDEX)
    # One pipeline per prompt: the product's search, budget and prompt (log_file=None: the
    # lab keeps its own record in answers.json, not in the product's log).
    pipelines = {
        mode: RagPipeline(
            Retriever(embedder, store),
            client,
            spans,
            DEFAULT_K,
            DEFAULT_BUDGET,
            log_file=None,
            prompt="grounded" if mode == "rag" else "plain",
        )
        for mode in ("rag", "plain")
    }
    print(f"(start-up, not counted: {pipelines['rag'].warm_up():.1f} s)")
    answers = []
    for run in range(1, args.runs + 1):
        for mode in args.modes.split(","):
            for q in questions:
                doc = q["doc"]
                if mode == "whole":
                    # No search: the right page, whole, with the plain system message.
                    page: Page = report_page[doc]
                    reply = ask(client, build_messages(q["question"], [page]), 200)
                    text, prompt_tokens, seconds = reply.text, reply.prompt_tokens, reply.seconds
                    seen = "all"  # every row of the page was in the prompt
                    chunks = [f"{page.name} (whole page)"]
                else:
                    result = pipelines[mode].answer(q["question"])
                    text, prompt_tokens = result.text, result.prompt_tokens
                    seconds = result.seconds["total"]
                    # The rows of THIS question's table that were in the prompt.
                    seen = [
                        row_key(r, doc)
                        for h in result.used
                        if h.chunk.page == PAGES[doc][0]
                        for r in parse_rows(h.chunk.text, doc)
                    ]
                    chunks = [h.chunk.id for h in result.used]
                answers.append(
                    {
                        "run": run,
                        "mode": mode,
                        "id": q["id"],
                        "answer": text,
                        "prompt_tokens": prompt_tokens,
                        "seconds": round(seconds, 3),
                        "chunks": chunks,
                        "rows_seen": seen,
                    }
                )
                print(f"run {run} {mode:5} {q['id']:4} {text[:90]!r}")
    write_records(ANSWERS, answers)
    print(f"wrote {len(answers)} answers to {ANSWERS}")


# ------------------------------------------------------------------ 4. scoring

# Numbers in an answer. "157,233.10" and "157233.1" are read in the usual English way;
# "157.233,10" (the Brazilian way, dots between thousands, a comma before the cents) too.
BRAZILIAN = re.compile(r"\d{1,3}(?:\.\d{3})+,\d+")
NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
NUMBER_WORDS = [
    "zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
    "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen",
    "eighteen", "nineteen", "twenty",
]  # fmt: skip
WORD_NUMBERS = {word: str(n) for n, word in enumerate(NUMBER_WORDS)}  # "two" -> "2"
SCALE = re.compile(r"\s*(million|thousand|m\b|k\b)", re.IGNORECASE)


def words_to_digits(text: str) -> str:
    """Numbers written as words become digits: "two categories" -> "2 categories"."""
    for word, digit in WORD_NUMBERS.items():
        text = re.sub(rf"\b{word}\b", digit, text, flags=re.IGNORECASE)
    return text


def numbers_in(answer: str, question: str) -> list[float]:
    """Every number in an answer that could be its result.

    In:  the answer and the question. Out: the numbers, as floats.
    Left out: the citations ([labels]), months ("2018-03", "March 2018"), and any number
    that is already in the question (the "1,000" of "more than 1,000 orders" is not an
    answer). "1.2 million" counts as 1,200,000.
    """
    text = grounded.strip_citations(answer)
    text = re.sub(r"\b20\d\d-\d\d\b", " ", text)
    text = re.sub(r"\b(" + "|".join(MONTH_NAMES) + r")\s+(of\s+)?20\d\d\b", " ", text)
    text = BRAZILIAN.sub(lambda m: m.group().replace(".", "").replace(",", "."), text)
    text, question = words_to_digits(text), words_to_digits(question)
    in_question = {float(n.replace(",", "")) for n in NUMBER.findall(question)}
    found = []
    for match in NUMBER.finditer(text):
        raw = match.group().rstrip(",.").replace(",", "")
        try:
            value = float(raw)
        except ValueError:
            continue
        scale = SCALE.match(text, match.end())
        if scale:
            word = scale.group(1).lower()
            value *= 1_000_000 if word in ("million", "m") else 1_000
        if value not in in_question:
            found.append(value)
    return found


def names_for(key: str) -> list[str]:
    """The ways an answer may write a key: "2017-11" -> ["2017-11", "November 2017"];
    "RR" -> ["RR", "Roraima"]; "bed_bath_table" -> ["bed_bath_table", "bed bath table"]."""
    if re.fullmatch(r"20\d\d-\d\d", key):
        year, month = key.split("-")
        return [key, f"{MONTH_NAMES[int(month) - 1]} {year}"]
    if key in STATES:
        return [key, STATES[key]]
    return [key, key.replace("_", " ")]


def mentions(answer: str, key: str) -> bool:
    """Does the answer name this key? State codes must be in capitals and stand alone."""
    for name in names_for(key):
        flags = 0 if name in STATES else re.IGNORECASE
        if re.search(r"(?<![\w])" + re.escape(name) + r"(?![\w])", answer, flags):
            return True
    return False


def tolerance(q: dict) -> float:
    """How far a number may be from the right one and still count as right. Counts must be
    exact (a difference under 0.5); amounts and averages may be 0.5% off (rounding)."""
    return 0.0 if q["kind"] == "count" or q["check"]["column"] in ("orders", "items") else 0.005


def is_close(value: float, truth: float, q: dict) -> bool:
    """Is the value right for this question (see tolerance)?"""
    if tolerance(q) == 0:
        return abs(value - truth) < 0.5
    return abs(value - truth) <= tolerance(q) * abs(truth) + 0.005


def score_one(a: dict, q: dict, truth, all_rows: list[dict]) -> dict:
    """Score one answer and say why it is wrong.

    In:  the answer record, its question, the right answer, and every row of its page.
    Out: a dict with
         outcome    "right", "wrong" or "no answer" (it declined, or gave no number or name)
         error      for a number: how far the closest number in the answer is from the right
                    one, as a share of it (0.25 = 25% off); None for "which" questions
         coverage   the share of the needed rows that were in the prompt
         seen_value the answer computed from only the needed rows that were in the prompt
                    (what perfect arithmetic on what the model saw would give)
         why        for a wrong answer, the first of these that fits:
                      "copied one row"        the number is one needed row's value, given
                                              as if it were the total, count or average
                      "read the wrong column" the number is another column of a needed row
                      "copied a look-alike row"  the number is a value of a row the question
                                              does not need (another month, another state)
                      "rows were missing"     the answer fits the rows it saw, but not all
                                              needed rows were in the prompt
                      "added badly"           every needed row was in the prompt
                      "rows missing and added badly"
    We read the answer generously: ANY number in it may be the result, and the closest one
    is taken. A wrong answer is wrong even under that kindest reading.
    """
    check, doc = q["check"], q["doc"]
    need = needed(all_rows, check)
    if a["rows_seen"] == "all":  # the whole page was in the prompt
        seen_keys = {row_key(r, doc) for r in all_rows}
    else:
        seen_keys = {tuple(k) for k in a["rows_seen"]}
    seen_rows = [r for r in need if row_key(r, doc) in seen_keys]
    coverage = len(seen_rows) / len(need)
    seen_value = combine(seen_rows, check)
    declined = grounded.is_abstention(a["answer"])
    out = {"coverage": round(coverage, 3), "seen_value": seen_value, "error": None, "why": None}

    if isinstance(truth, str):  # a "which" question: is the right month/state/category named?
        if mentions(a["answer"], truth):
            return {**out, "outcome": "right"}
        named = {
            row[check["group"]] for row in all_rows if mentions(a["answer"], row[check["group"]])
        }
        if declined or not named:
            return {**out, "outcome": "no answer"}
        if seen_value is not None and seen_value in named:
            why = "rows were missing"  # it named the best of the rows it saw
        else:
            why = "added badly" if coverage == 1 else "rows missing and added badly"
        return {**out, "outcome": "wrong", "why": why}

    values = numbers_in(a["answer"], q["question"])
    column = check["column"]
    numeric = [c for c in PAGES[doc][1] if c not in KEY_COLUMNS[doc]]

    def is_cell(value: float, rows: list[dict], columns: list[str]) -> bool:
        """Is the value exactly a value of one of these rows, in one of these columns?"""
        return any(r[c] is not None and abs(value - r[c]) < 0.006 for r in rows for c in columns)

    # Which numbers can be the answer? For a lookup, any number. For a count, only a whole
    # number no larger than the rows it counts: the values it lists ("SP (3,024 orders)")
    # are evidence, not the count. For a total, a maximum or an average, a number that is
    # exactly a value of some row of the table is that row, not a result (an answer that
    # lists four months and gives no average has not answered; a listed value that happens
    # to be near the right average must not count as right).
    if q["kind"] == "lookup":
        results = values
    elif q["kind"] == "count":
        results = [v for v in values if v == int(v) and v <= len(need)]
    else:
        results = [v for v in values if not is_cell(v, all_rows, numeric)]
    if declined and not any(is_close(v, truth, q) for v in results):
        return {**out, "outcome": "no answer"}
    if not values or (not results and q["kind"] == "count"):
        return {**out, "outcome": "no answer"}
    pool = results or values  # only row values left: judge the answer by those
    best = min(pool, key=lambda v: abs(v - truth))  # the kindest reading
    out["error"] = round(abs(best - truth) / abs(truth), 4) if truth else None
    if results and is_close(best, truth, q):
        return {**out, "outcome": "right"}

    others = [r for r in all_rows if r not in need]
    if q["kind"] == "count":
        why = None  # small whole numbers match some row by chance: no row check
    elif q["kind"] != "lookup" and is_cell(best, need, [column]):
        why = "copied one row"
    elif is_cell(best, need, [c for c in numeric if c != column]):
        why = "read the wrong column"
    elif is_cell(best, others, [column]):
        why = "copied a look-alike row"
    else:
        why = None
    if why is None:
        if coverage < 1 and seen_value is not None and is_close(best, seen_value, q):
            why = "rows were missing"
        elif coverage == 1:
            why = "added badly"
        else:
            why = "rows missing and added badly"
    return {**out, "outcome": "wrong", "why": why}


def load_readings() -> dict:
    """The verdicts of a reader (readings.json) for answers where the automatic check is
    fooled: an answer that lists rows without a total, a count said in words ("only BA").
    Out: {(mode, id): reading}."""
    path = LAB / "readings.json"
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))["readings"]
    return {(r["mode"], r["id"]): r for r in data}


def cmd_score() -> None:
    """Score every saved answer, print the tables, and write results.json and results.md."""
    questions = {q["id"]: q for q in load_questionset()}
    truths = json.loads(TRUTHS.read_text(encoding="utf-8"))
    answers = json.loads(ANSWERS.read_text(encoding="utf-8"))
    rows = {doc: page_rows(doc) for doc in PAGES}
    readings = load_readings()
    scored, disagree = [], set()
    for a in answers:
        q = questions[a["id"]]
        s = score_one(a, q, truths[a["id"]]["value"], rows[q["doc"]])
        s["automatic"] = s["outcome"]
        # A person's reading wins over the automatic check where they disagree (only for
        # the exact answer text that was read).
        read = readings.get((a["mode"], a["id"]))
        if read and a["answer"].startswith(read["answer_starts"]):
            if read["outcome"] != s["outcome"]:
                disagree.add((a["mode"], a["id"], a["answer"]))
            s["outcome"], s["why"] = read["outcome"], read.get("why")
            if s["outcome"] != "wrong":
                s["error"] = None
        scored.append({**a, **s, "kind": q["kind"], "doc": q["doc"]})
    distinct = {(a["mode"], a["id"], a["answer"]) for a in scored}
    print(
        f"automatic check and reading agree on {len(distinct) - len(disagree)} of "
        f"{len(distinct)} different answers; reading wins on: "
        + ", ".join(f"{m} {i}" for m, i, _ in sorted(disagree))
    )

    runs = sorted({a["run"] for a in scored})
    modes = [m for m in MODES if any(a["mode"] == m for a in scored)]
    kinds = ["lookup", "sum", "count", "max", "average"]
    summary = {}
    print(f"{len(questions)} questions x {len(modes)} modes x {len(runs)} runs\n")
    print(f"{'mode':6} {'right':>12} {'wrong':>7} {'no answer':>9}   right by kind (all runs)")
    for mode in modes:
        mine = [a for a in scored if a["mode"] == mode]
        per_run = [sum(a["outcome"] == "right" for a in mine if a["run"] == r) for r in runs]
        count = {o: sum(a["outcome"] == o for a in mine) for o in ("right", "wrong", "no answer")}
        by_kind = {
            k: f"{sum(a['outcome'] == 'right' for a in mine if a['kind'] == k)}/{sum(a['kind'] == k for a in mine)}"
            for k in kinds
        }
        errors = sorted(
            a["error"] for a in mine if a["outcome"] == "wrong" and a["error"] is not None
        )
        why = {}
        for a in mine:
            if a["outcome"] == "wrong":
                why[a["why"]] = why.get(a["why"], 0) + 1
        # Are the runs the same, word for word? Compare each question's answers across runs.
        same = sum(len({a["answer"] for a in mine if a["id"] == qid}) == 1 for qid in questions)
        coverage_agg = [a["coverage"] for a in mine if a["kind"] != "lookup"]
        summary[mode] = {
            "right_per_run": per_run,
            "outcomes_all_runs": count,
            "right_by_kind_all_runs": by_kind,
            "wrong_error_median": statistics.median(errors) if errors else None,
            "wrong_error_over_10pct": sum(e > 0.10 for e in errors),
            "wrong_with_error": len(errors),
            "why_wrong": why,
            "questions_identical_across_runs": same,
            "median_coverage_of_aggregations": statistics.median(coverage_agg),
            "median_prompt_tokens": statistics.median(a["prompt_tokens"] for a in mine),
            "median_seconds": statistics.median(a["seconds"] for a in mine),
        }
        print(
            f"{mode:6} {'/'.join(map(str, per_run)):>8} of {len(questions)} "
            f"{count['wrong']:>4} {count['no answer']:>8}   "
            + "  ".join(f"{k} {v}" for k, v in by_kind.items())
        )
    print()
    for mode in modes:
        s = summary[mode]
        med = s["wrong_error_median"]
        print(
            f"{mode:6} wrong answers with a number: {s['wrong_with_error']}, median "
            f"{'-' if med is None else f'{med:.1%}'} off, {s['wrong_error_over_10pct']} more than 10% off; "
            f"why: {s['why_wrong']}"
        )
        print(
            f"       median coverage of the aggregations {s['median_coverage_of_aggregations']:.0%}; "
            f"{s['questions_identical_across_runs']}/{len(questions)} questions answered the same in every run; "
            f"median prompt {s['median_prompt_tokens']:.0f} tokens, {s['median_seconds']:.2f} s"
        )
    sql_ms = statistics.median(t["ms"] for t in truths.values())
    print(
        f"\nSQL: {len(truths)}/{len(truths)} right by construction, median {sql_ms} ms per question"
    )

    # One line per question and mode (first run), for the results file and the page.
    table = []
    for qid, q in questions.items():
        line = {
            "id": qid,
            "kind": q["kind"],
            "question": q["question"],
            "truth": truths[qid]["value"],
        }
        for mode in modes:
            first = next(
                a for a in scored if a["id"] == qid and a["mode"] == mode and a["run"] == runs[0]
            )
            line[mode] = {
                "outcome": first["outcome"],
                "error": first["error"],
                "coverage": first["coverage"],
                "why": first["why"],
                "answer": first["answer"],
                "right_runs": sum(
                    a["outcome"] == "right" for a in scored if a["id"] == qid and a["mode"] == mode
                ),
            }
        table.append(line)
    results = json.loads(RESULTS.read_text(encoding="utf-8")) if RESULTS.exists() else {}
    results["numbers"] = {
        "automatic_agrees_with_reading": f"{len(distinct) - len(disagree)}/{len(distinct)}",
        "reading_wins_on": [f"{m} {i}" for m, i, _ in sorted(disagree)],
        "runs": len(runs),
        "questions": len(questions),
        "summary": summary,
        "sql_median_ms": sql_ms,
        "per_question_first_run": table,
    }
    RESULTS.write_text(json.dumps(results, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    write_markdown(results)


def cmd_show(qid: str) -> None:
    """One question: the right answer, and each mode's answer in the first run, with why."""
    q = next(q for q in load_questionset() if q["id"] == qid)
    truth = json.loads(TRUTHS.read_text(encoding="utf-8"))[qid]
    answers = json.loads(ANSWERS.read_text(encoding="utf-8"))
    rows = page_rows(q["doc"])
    need = needed(rows, q["check"])
    readings = load_readings()
    print(f"=== {qid} ({q['kind']}) {q['question']}")
    print(f"RIGHT (SQL, {truth['ms']} ms): {truth['value']}")
    print(f"rows needed: {len(need)} of the page's {len(rows)}")
    for a in answers:
        if a["id"] != qid or a["run"] != 1:
            continue
        s = score_one(a, q, truth["value"], rows)
        read = readings.get((a["mode"], qid))
        if read and a["answer"].startswith(read["answer_starts"]):
            print(f"\n(the automatic check says {s['outcome']}; the reading in readings.json wins)")
            s["outcome"], s["why"] = read["outcome"], read.get("why")
            s["error"] = s["error"] if s["outcome"] == "wrong" else None
        seen = s["seen_value"]
        seen = f"{seen:,.2f}" if isinstance(seen, float) else seen
        print(f"\n[{a['mode']}] {a['answer']}")
        print(
            f"  -> {s['outcome']}"
            + (f", {s['error']:.1%} off" if s["error"] is not None else "")
            + (f", why: {s['why']}" if s["why"] else "")
        )
        print(f"  rows needed in the prompt: {s['coverage']:.0%}; from those rows alone: {seen}")
        print(f"  prompt {a['prompt_tokens']} tokens; chunks: {', '.join(a['chunks'][:10])}")


# ------------------------------------------------------------------ 5. the router

Intent = Literal["documents", "database", "both", "neither"]


class Route(BaseModel):
    """The router's form: first a short reason, then the choice (reason first, so that the
    model has written down what the question needs before it chooses)."""

    reason: str = Field(description="One short sentence: what the answer needs.")
    intent: Intent = Field(description="Where the answer lives.")


ROUTER_SYSTEM = (
    "You are the router of Orbit's assistant. You do not answer questions: you decide where "
    "the answer lives. The assistant has two sources.\n"
    "documents: Orbit's handbook. Rules, prices, fees, deadlines, delivery promises, how-to "
    "steps, and the definitions that reports use. It holds no numbers about what happened.\n"
    "database: the shop's tables of what happened from September 2016 to October 2018: "
    "orders, items, payments, reviews, customers, sellers, products, and website visits. "
    "Totals, counts, averages, rankings and trends come from here.\n"
    "Choose one intent:\n"
    "documents = the answer is a rule or fact written in the handbook;\n"
    "database = the answer is computed from the tables;\n"
    "both = the answer needs a rule from the handbook AND numbers from the tables;\n"
    "neither = the question is not about Orbit's rules or data (general knowledge, small "
    "talk, writing tasks).\n"
    "Answer with one JSON object that follows this JSON schema, and nothing else: "
    f"{schema_text(Route)}"
)

# The keyword rule, written BEFORE any router ran and not tuned afterwards. Phrases that
# sound like a question about numbers, and phrases that sound like a question about rules.
DATA_WORDS = [
    "how many", "how much revenue", "revenue", "total", "average", "median", "percent",
    "share", "number of", "count", "most", "fewest", "least", "highest", "lowest", "top",
    "per state", "per month", "each month", "each day", "each state", "trend", "growth",
    "in 2016", "in 2017", "in 2018", "last week", "last month", "yesterday", "show me",
    "sellers", "customers", "orders",
]  # fmt: skip
DOC_WORDS = [
    "rule", "policy", "allowed", "may i", "can i", "how do i", "how long do i",
    "do i have to", "should i", "fee", "cost", "warranty", "refund", "return", "handbook",
    "definition", "counts as", "promise", "deadline", "expire", "valid", "open", "lock",
    "worth",
]  # fmt: skip


def has_phrase(text: str, phrase: str) -> bool:
    """Is the phrase in the text as whole words ("rule" in "the rule", not in "ruler")?"""
    return re.search(r"(?<![a-z])" + re.escape(phrase) + r"(?![a-z])", text.lower()) is not None


def keyword_route(question: str) -> str:
    """The keyword router: data words and rule words -> both; only data words -> database;
    only rule words -> documents; none -> neither."""
    data = any(has_phrase(question, p) for p in DATA_WORDS)
    docs = any(has_phrase(question, p) for p in DOC_WORDS)
    if data and docs:
        return "both"
    return "database" if data else "documents" if docs else "neither"


def model_route(question: str, client: ModelClient) -> tuple[str | None, str, float]:
    """The model router: Qwen3-8B fills in the Route form (constrained to the schema by the
    server, temperature 0). Out: (intent or None if every try failed, reason, seconds)."""
    messages = [{"role": "system", "content": ROUTER_SYSTEM}, {"role": "user", "content": question}]
    started = time.perf_counter()
    reply = ask_structured(Route, messages, mode="schema", max_tokens=150, post=client.post)
    seconds = time.perf_counter() - started
    if not reply.ok:
        return None, reply.attempts[-1].problem or "", seconds
    return reply.value.intent, reply.value.reason, seconds


def router_questions() -> list[dict]:
    """The labeled questions, with their text filled in from where they come from."""
    entries = json.loads(ROUTER_QUESTIONS.read_text(encoding="utf-8"))["questions"]
    handbook = {q["id"]: q["question"] for q in load_questions(kind=None)}
    library = {e.name: e.question for e in load_library()}
    for e in entries:
        if e["source"] == "handbook":
            e["text"] = handbook[e["ref"]]
        elif e["source"] == "library":
            e["text"] = library[e["ref"]]
    return entries


LABELS = ["documents", "database", "both", "neither"]


def confusion(pairs: list[tuple[str, str]]) -> dict:
    """The confusion matrix: for each true label, how often each label was chosen.
    In: (true, chosen) pairs. Out: {true: {chosen: count}}. A failed choice is "none"."""
    matrix = {t: {c: 0 for c in [*LABELS, "none"]} for t in LABELS}
    for true, chosen in pairs:
        matrix[true][chosen or "none"] += 1
    return matrix


def print_matrix(name: str, matrix: dict) -> None:
    """Print a confusion matrix: rows = the true label, columns = the router's choice."""
    cols = [c for c in [*LABELS, "none"] if c != "none" or any(matrix[t]["none"] for t in LABELS)]
    print(f"\n{name}: rows = true label, columns = chosen")
    print(f"{'':>10}" + "".join(f"{c:>10}" for c in cols))
    for t in LABELS:
        print(f"{t:>10}" + "".join(f"{matrix[t][c]:>10}" for c in cols))


def cmd_route(args) -> None:
    """Route every labeled question with both routers; print matrices and mistakes."""
    questions, client = router_questions(), make_client(args)
    records = []
    for q in questions:  # the keyword rule: no model, the same answer every time
        started = time.perf_counter()
        chosen = keyword_route(q["text"])
        records.append(
            {"router": "keyword", "run": 1, "id": q["id"], "label": q["label"],
             "chosen": chosen, "reason": "", "seconds": time.perf_counter() - started}
        )  # fmt: skip
    for run in range(1, args.runs + 1):
        for q in questions:
            chosen, reason, seconds = model_route(q["text"], client)
            records.append(
                {"router": "model", "run": run, "id": q["id"], "label": q["label"],
                 "chosen": chosen, "reason": reason, "seconds": round(seconds, 3)}
            )  # fmt: skip
            print(f"run {run} {q['id']} {q['label']:>9} -> {chosen}: {reason[:70]}")
    write_records(ROUTER_ANSWERS, records)
    report_router(questions, records)


def report_router(questions: list[dict], records: list[dict]) -> None:
    """Print and save the router results: accuracy, matrices, mistakes, stability, time."""
    text = {q["id"]: q["text"] for q in questions}
    out = {}
    for router in ("keyword", "model"):
        mine = [r for r in records if r["router"] == router]  # this router's choices
        runs = sorted({r["run"] for r in mine})
        first = [r for r in mine if r["run"] == runs[0]]
        right_per_run = [
            sum(r["chosen"] == r["label"] for r in mine if r["run"] == n) for n in runs
        ]
        matrix = confusion([(r["label"], r["chosen"]) for r in first])
        print_matrix(f"{router} router, run 1 ({right_per_run[0]}/{len(first)} right)", matrix)
        mistakes = [
            {
                "id": r["id"],
                "label": r["label"],
                "chosen": r["chosen"],
                "question": text[r["id"]],
                "reason": r["reason"],
            }
            for r in first
            if r["chosen"] != r["label"]
        ]
        for m in mistakes:
            print(f"  {m['id']} {m['label']:>9} -> {m['chosen']}: {m['question']}")
        # Stability: did every run choose the same for a question?
        stable = sum(len({r["chosen"] for r in mine if r["id"] == q["id"]}) == 1 for q in questions)
        per_label = {t: f"{matrix[t][t]}/{sum(matrix[t].values())}" for t in LABELS}
        seconds = statistics.median(r["seconds"] for r in mine)
        out[router] = {
            "right_per_run": right_per_run,
            "questions": len(first),
            "right_by_label_run1": per_label,
            "matrix_run1": matrix,
            "mistakes_run1": mistakes,
            "same_choice_every_run": stable,
            "median_seconds": seconds,
        }
        print(
            f"  right per run {right_per_run}; by label {per_label}; same choice in every run "
            f"{stable}/{len(questions)}; median {seconds * 1000:.1f} ms per question"
        )
    results = json.loads(RESULTS.read_text(encoding="utf-8")) if RESULTS.exists() else {}
    # Paired comparison ('Is the difference real?'): both routers saw the same questions, so
    # count only the questions where one was right and the other wrong, and ask how likely
    # such a split is if the two were equally good (the sign test).
    first = {
        router: {
            r["id"]: r["chosen"] == r["label"]
            for r in records
            if r["router"] == router and r["run"] == 1
        }
        for router in ("keyword", "model")
    }
    model_only = sum(first["model"][i] and not first["keyword"][i] for i in first["model"])
    keyword_only = sum(first["keyword"][i] and not first["model"][i] for i in first["model"])
    p = sign_test_p(keyword_only, model_only)
    out["paired"] = {
        "model_right_keyword_wrong": model_only,
        "keyword_right_model_wrong": keyword_only,
        "sign_test_p": p,
    }
    print(
        f"\npaired: model right and keyword wrong {model_only}, the other way {keyword_only}; sign test p = {p:.3f}"
    )
    results["router"] = out
    RESULTS.write_text(json.dumps(results, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    write_markdown(results)


def cmd_route_report() -> None:
    """Print the router results again from router_answers.json (no model)."""
    report_router(router_questions(), json.loads(ROUTER_ANSWERS.read_text(encoding="utf-8")))


# ------------------------------------------------------------------ the results file


def write_markdown(results: dict) -> None:
    """Write results.md: the numbers of the page in a form a person can read."""
    lines = ["# Results: documents or database?", ""]
    lines.append("Made by `documents_or_database.py score` and `route`; do not edit by hand.")
    numbers = results.get("numbers")
    if numbers:
        lines += [
            "",
            f"## Numbers from documents ({numbers['questions']} questions, {numbers['runs']} runs per mode)",
            "",
            "| mode | right per run | wrong (all runs) | no answer (all runs) | median error of wrong | why wrong | coverage of aggregations | prompt tokens | seconds |",
            "|---|---|---|---|---|---|---|---|---|",
        ]
        for mode, s in numbers["summary"].items():
            med = s["wrong_error_median"]
            lines.append(
                f"| {mode} | {' / '.join(map(str, s['right_per_run']))} | {s['outcomes_all_runs']['wrong']} "
                f"| {s['outcomes_all_runs']['no answer']} | {'-' if med is None else f'{med:.1%}'} "
                f"| {', '.join(f'{k} {v}' for k, v in s['why_wrong'].items())} "
                f"| {s['median_coverage_of_aggregations']:.0%} | {s['median_prompt_tokens']:.0f} | {s['median_seconds']:.2f} |"
            )
        lines += [
            "",
            f"SQL: every question right by construction, median {numbers['sql_median_ms']} ms.",
            "",
        ]
        lines += ["| id | kind | right answer (SQL) | " + " | ".join(numbers["summary"]) + " |"]
        lines += ["|---|---|---|" + "---|" * len(numbers["summary"])]
        for line in numbers["per_question_first_run"]:
            truth = line["truth"] if isinstance(line["truth"], str) else f"{line['truth']:,.2f}"
            cells = []
            for mode in numbers["summary"]:
                m = line[mode]
                err = (
                    f" {m['error']:.0%} off"
                    if m["outcome"] == "wrong" and m["error"] is not None
                    else ""
                )
                cells.append(
                    f"{m['outcome']}{err} (rows {m['coverage']:.0%}; right {m['right_runs']}/{numbers['runs']})"
                )
            lines.append(f"| {line['id']} | {line['kind']} | {truth} | " + " | ".join(cells) + " |")
    router = results.get("router")
    if router:
        lines += ["", "## The router", ""]
        for name, r in router.items():
            if name == "paired":
                paired = (
                    f"Paired: model right and keyword wrong {r['model_right_keyword_wrong']}, the other way "
                    f"{r['keyword_right_model_wrong']}; sign test p = {r['sign_test_p']:.3f}."
                )
                lines += [paired, ""]
                continue
            lines += [
                f"### {name} router: right per run {r['right_per_run']} of {r['questions']}",
                "",
                (
                    f"By label (run 1): {r['right_by_label_run1']}; same choice in every run: "
                    f"{r['same_choice_every_run']}/{r['questions']}; median {r['median_seconds'] * 1000:.1f} ms."
                ),
                "",
                "| true \\ chosen | " + " | ".join(LABELS) + " | none |",
                "|---|" + "---|" * (len(LABELS) + 1),
            ]
            for t in LABELS:
                lines.append(
                    f"| {t} | "
                    + " | ".join(str(r["matrix_run1"][t][c]) for c in [*LABELS, "none"])
                    + " |"
                )
            lines += ["", "Mistakes (run 1):", ""]
            lines += [
                f"- {m['id']} {m['label']} -> {m['chosen']}: {m['question']}"
                for m in r["mistakes_run1"]
            ]
            lines.append("")
    RESULTS_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {RESULTS} and {RESULTS_MD}")


def main() -> None:
    """Read the command line and run the chosen command."""
    parser = argparse.ArgumentParser(description="Documents or database? The lab.")
    parser.add_argument("--server", default=None, help="the model server (default: port 8000)")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("build", help="write the report pages and index them")
    commands.add_parser("sql", help="the right answers, from SQL")
    one = commands.add_parser("ask", help="ask every question in every mode")
    one.add_argument("--runs", type=int, default=3, help="how many times (default 3)")
    one.add_argument("--modes", default=",".join(MODES), help="e.g. rag,plain,whole")
    commands.add_parser("score", help="score the saved answers")
    show = commands.add_parser("show", help="one question in full")
    show.add_argument("id")
    route = commands.add_parser("route", help="the router experiment")
    route.add_argument("--runs", type=int, default=3, help="runs of the model router")
    commands.add_parser("route-report", help="the router results again, no model")
    args = parser.parse_args()

    if args.command == "build":
        return cmd_build()
    if args.command == "sql":
        return cmd_sql()
    if args.command == "ask":
        return cmd_ask(args)
    if args.command == "score":
        return cmd_score()
    if args.command == "show":
        return cmd_show(args.id)
    if args.command == "route":
        return cmd_route(args)
    return cmd_route_report()


if __name__ == "__main__":
    main()
