"""Tests for the Orbit console: src/orbit/console/app.py and the page in ui/console/.

From 'The Orbit console'. No graphics card, no model server, no tracking server and (except
the last test, skipped without it) no database: every part gets a stand-in.

    the handbook   the real pipeline of 'The whole RAG pipeline' over two made-up pages, with
                   a fake embedder (one random direction per word) and a fake model client
    the data       the real trusted answer of 'Numbers you can trust: tables and charts',
                   with a fake model (prepared replies) and a fake safe tool (a ready table)
    late deliveries  the real prediction service with a small model trained on made-up
                   orders and a zip map of five cities
    the numbers    the real scorecard of the semantic layer ('Define a number once: the
                   semantic layer') with a fake database that answers every query with 2
    the front end  the page, its script and its style are served; every address the script
                   calls exists in the back end; every element it looks up exists in the page;
                   it never writes the server's text into the page as HTML

FastAPI's TestClient (a pretend browser inside the same program) runs the console's lifespan
and its endpoints.
"""

import json
import os
import re
import zlib
from contextlib import asynccontextmanager
from datetime import date

import numpy as np
import pandas as pd
import psycopg
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from orbit.console import app as console
from orbit.console.app import DataAssistant, Settings, StaffOnly, create_app, failure
from orbit.llm.client import ModelUnavailable
from orbit.models.delivery.data import LABEL
from orbit.models.delivery.features import FEATURES
from orbit.models.delivery.registry import InUse
from orbit.models.delivery.synthetic import synthetic_orders
from orbit.models.delivery.train import build_pipeline
from orbit.pipelines import semantic
from orbit.retrieval.chunking import simple_token_spans
from orbit.retrieval.handbook import parse_page
from orbit.retrieval.pipeline import RagPipeline, Retriever, build_index
from orbit.retrieval.store import FileStore
from orbit.retrieval.vector_search import normalize
from orbit.serving import delivery_service
from orbit.text_to_sql.safe_sql import SqlResult

# A model server that cannot answer: port 9 ("discard") on this computer refuses at once.
NOWHERE = "http://127.0.0.1:9"
SETTINGS = Settings(llm_server=NOWHERE)

# --- the handbook: two made-up pages, one for managers only ---------------------------------

RETURNS = """# Returns

*Audience: everyone · Owner: Support · Last updated: 2026-03-01*

## What a return costs

Since 1 March 2026 a change of mind return costs R$ 19.90.
"""
LEADS = """# Team leads

*Audience: managers only · Owner: Support · Last updated: 2026-03-01*

## Refund checks

A team lead checks every return refund above R$ 1,500.
"""
CITED = "returns § What a return costs"


class FakeEmbedder:
    """A text's vector is the sum of one fixed random vector per word (as in the pipeline's
    tests): texts that share words get similar vectors, and every run agrees."""

    name = "fake"

    def embed_documents(self, texts):
        rows = []
        for text in texts:
            total = np.zeros(32)
            for word in text.lower().replace("?", " ").replace(".", " ").split():
                total += np.random.default_rng(zlib.crc32(word.encode())).standard_normal(32)
            rows.append(total)
        return normalize(np.array(rows))

    embed_queries = embed_documents


class FakeModel:
    """Plays the model server: the prepared replies in order; keeps every request body."""

    def __init__(self, *replies: str):
        self.replies = list(replies)
        self.bodies: list[dict] = []

    def post(self, path: str, body: dict) -> dict:
        assert path == "/v1/chat/completions"
        self.bodies.append(body)
        return {
            "choices": [{"message": {"content": self.replies.pop(0)}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 100, "completion_tokens": 20},
        }


@pytest.fixture
def handbook(tmp_path):
    """The real RAG pipeline over the two pages, searched as staff (StaffOnly)."""
    pages = [parse_page("returns.md", RETURNS), parse_page("leads.md", LEADS)]
    embedder, store = FakeEmbedder(), FileStore(tmp_path / "index.npz")
    build_index(pages, embedder, store, spans=simple_token_spans, size=64)
    client = FakeModel(f"A change of mind return costs R$ 19.90. [{CITED}]")
    return RagPipeline(
        Retriever(embedder, StaffOnly(store)), client, simple_token_spans, k=5, budget=None
    )


# --- the data: a fake model and a fake safe tool ----------------------------------------------

MONTHLY_SQL = (
    "SELECT date_trunc('month', o.order_purchase_timestamp)::date AS month, "
    "count(*) AS orders FROM orders o WHERE o.order_purchase_timestamp >= '2018-01-01' "
    "AND o.order_purchase_timestamp < '2018-04-01' GROUP BY 1 ORDER BY 1"
)
MONTHLY_ROWS = [(date(2018, 1, 1), 7269), (date(2018, 2, 1), 6728), (date(2018, 3, 1), 7211)]
CLEAR = json.dumps({"unknown_words": [], "kind": "clear", "question_back": ""})


def fake_runner(columns: list[str], rows: list[tuple]):
    """A fake safe tool: returns the ready table for any query (with the query as sent)."""

    def run(sql, timeout_s=30, limit=1000, conn=None):
        return SqlResult(True, sql, columns, rows, len(rows), False, 0.01, "", "")

    return run


def data_assistant(*replies: str, rows=MONTHLY_ROWS) -> DataAssistant:
    """The real DataAssistant with everything handed in: nothing is built, nothing reached."""
    return DataAssistant(
        server=NOWHERE,
        client=FakeModel(*replies),
        context="tables...",
        choose=lambda question: [("How many orders in 2017?", "SELECT count(*) FROM orders")],
        runner=fake_runner(["month", "orders"], rows),
    )


# --- late deliveries: a small model and five zip code areas ---------------------------------

ZIPS = pd.DataFrame(
    {
        "lat": [-23.55, -8.05, -22.91, -22.91, -30.03],
        "lng": [-46.63, -34.88, -47.06, -43.17, -51.23],
    },
    index=pd.Index(["01310", "50030", "13010", "20040", "90010"], name="zip"),
)
TO_RECIFE = {
    "order_id": "test-1",
    "customer_zip": "50030",
    "purchase_time": "2018-06-02T10:15:00",
    "promised_date": "2018-06-17",
    "items": [{"seller_zip": "01310", "weight_g": 2500}],
}


@pytest.fixture(scope="module")
def delivery():
    """The prediction service with a small model trained on 2,000 made-up orders."""
    orders = synthetic_orders(2_000, seed=1)
    model = build_pipeline().fit(orders[FEATURES], orders[LABEL])
    in_use = InUse(model, "late-delivery", "7", "champion", "run-test", "0" * 64, "test", "now")
    return in_use


def fake_orders(order_ids):
    """Stands in for the database: one real-looking order (or the one asked for)."""
    return [
        {
            "order_id": (order_ids or ["abc"])[0],
            "request": {**TO_RECIFE, "order_id": (order_ids or ["abc"])[0]},
            "really": {"late": True, "delivered": "2018-06-20", "promised": "2018-06-17"},
            "seen_in_training": False,
        }
    ]


def fake_numbers() -> dict:
    """The scorecard of the semantic layer, with a database that answers 2 to every query."""
    return semantic.scorecard(lambda sql: [(2,)])


@pytest.fixture
def make_client(handbook, delivery):
    """Build a console with the stand-ins (any of them can be replaced) and open a client."""
    opened = []

    def make(**parts):
        defaults = {
            "handbook": handbook,
            "data": data_assistant(CLEAR, f"```sql\n{MONTHLY_SQL}\n```", "Orders rose in March."),
            "delivery": delivery_service.create_app(delivery, ZIPS),
            "orders": fake_orders,
            "numbers": fake_numbers,
        }
        client = TestClient(create_app(SETTINGS, **{**defaults, **parts}))
        client.__enter__()  # runs the lifespan, as uvicorn does at start
        opened.append(client)
        return client

    yield make
    for client in opened:
        client.__exit__(None, None, None)


# --- the front end ------------------------------------------------------------------------

SCRIPT = (console.UI_DIR / "console.js").read_text(encoding="utf-8")
PAGE = (console.UI_DIR / "index.html").read_text(encoding="utf-8")


def test_the_page_and_its_two_files_are_served(make_client):
    client = make_client()
    page = client.get("/")
    assert page.status_code == 200 and page.headers["content-type"].startswith("text/html")
    assert 'role="tablist"' in page.text and "/static/console.js" in page.text
    script = client.get("/static/console.js")
    assert script.status_code == 200 and "fetch(" in script.text
    assert client.get("/static/console.css").status_code == 200
    assert client.get("/static/no-such-file.js").status_code == 404


def test_every_address_the_script_calls_exists_in_the_back_end(make_client):
    client = make_client()
    called = set(re.findall(r'"(/api/[a-z/-]+)"', SCRIPT)) | {"/api/handbook", "/api/data"}
    assert called >= {"/api/status", "/api/real-orders", "/api/delivery/predict"}
    for path in called:
        # A wrong method or an empty body is fine (405, 422); an address that does not exist
        # (404) means the front end and the back end disagree.
        assert client.get(path).status_code != 404, path


def test_every_element_the_script_looks_up_is_in_the_page():
    ids = set(re.findall(r'getElementById\("([^"]+)"\)', SCRIPT))
    ids |= {
        f"{kind}-{tab}" for kind in ("tab", "panel") for tab in ("handbook", "data", "delivery")
    }
    for name in ("form-handbook", "out-handbook", "form-data", "out-data"):
        ids.add(name)  # passed to askForm() as text
    for name in sorted(ids):
        assert f'id="{name}"' in PAGE, name
    for target in re.findall(r'data-for="([^"]+)"', PAGE):  # the "Try:" buttons' inputs
        assert f'id="{target}"' in PAGE


def test_the_script_never_puts_server_text_into_the_page_as_html():
    # Everything from the server goes in as text (textContent, append of strings): a model
    # answer holding "<script>" must be shown, never run.
    code = "\n".join(line.split("//")[0] for line in SCRIPT.splitlines())  # no comments
    for way_in_as_html in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write"):
        assert way_in_as_html not in code


# --- the status line ----------------------------------------------------------------------


def test_status_names_every_part_and_the_services(make_client):
    status = make_client().get("/api/status").json()
    assert set(status["parts"]) == {"handbook", "data", "delivery"}
    assert all(record["state"] == "ready" for record in status["parts"].values())
    assert status["parts"]["delivery"]["stamp"]["version"] == "7"
    assert status["llm_server"] == {
        "address": NOWHERE,
        "answers": False,
        "detail": status["llm_server"]["detail"],
    }
    assert "ConnectError" in status["llm_server"]["detail"]
    assert set(status["database"]) == {"answers", "detail"}
    assert status["start_seconds"] >= 0


# --- tab 1: the handbook ------------------------------------------------------------------


def test_the_handbook_answers_with_its_sources(make_client):
    reply = make_client().post("/api/handbook", json={"question": "How much does a return cost?"})
    assert reply.status_code == 200
    body = reply.json()
    assert body["answer"].startswith("A change of mind return costs R$ 19.90.")
    assert not body["abstained"] and body["invented"] == [] and body["uncited"] == []
    cited = [s for s in body["sources"] if s["cited"]]
    assert [s["label"] for s in cited] == [CITED]
    assert "R$ 19.90" in cited[0]["text"]  # the chunk itself, to check the citation
    assert set(body["seconds"]) >= {"embed question", "search", "generate", "total"}


def test_staff_never_get_the_managers_page(make_client, tmp_path):
    body = make_client().post("/api/handbook", json={"question": "Who checks refunds?"}).json()
    assert body["sources"] and all(s["page"] == "returns.md" for s in body["sources"])
    # and the wrapper keeps the ranks 1, 2, 3 ... among what staff may read
    store = FileStore(tmp_path / "index.npz")
    pages = [parse_page("returns.md", RETURNS), parse_page("leads.md", LEADS)]
    build_index(pages, FakeEmbedder(), store, spans=simple_token_spans, size=64)
    vector = FakeEmbedder().embed_queries(["team lead refund checks"])[0]
    assert store.search(vector, 5)[0].chunk.page == "leads.md"  # the file alone: first
    hits = StaffOnly(store).search(vector, 5)
    assert [h.chunk.page for h in hits] == ["returns.md"] * len(hits)
    assert [h.rank for h in hits] == list(range(1, len(hits) + 1))


@pytest.mark.parametrize(
    "body, where",
    [({"question": ""}, "question"), ({"question": "x" * 501}, "question"), ({}, "question")],
)
def test_a_bad_question_is_refused_with_422(make_client, body, where):
    reply = make_client().post("/api/handbook", json=body)
    assert reply.status_code == 422
    assert reply.json()["detail"][0]["loc"] == ["body", where]


def test_an_unknown_field_is_refused(make_client):
    reply = make_client().post("/api/data", json={"question": "Orders?", "limit": 5})
    assert reply.status_code == 422 and reply.json()["detail"][0]["type"] == "extra_forbidden"


def test_a_model_server_that_fails_gives_503_with_the_reason(make_client):
    class Down:
        def answer(self, question):
            raise ModelUnavailable("Gave up", 4, "ConnectError: refused")

    reply = make_client(handbook=Down()).post("/api/handbook", json={"question": "Hi?"})
    assert reply.status_code == 503
    assert reply.json() == {
        "error": "the language model's server failed: Gave up after 4 attempt(s); "
        "last error: ConnectError: refused",
        "part": "handbook",
    }


def test_a_bug_gives_500_with_its_name(make_client):
    class Broken:
        def answer(self, question):
            raise KeyError("labelled")

    reply = make_client(handbook=Broken()).post("/api/handbook", json={"question": "Hi?"})
    assert reply.status_code == 500 and reply.json()["error"] == "KeyError: 'labelled'"


# --- tab 2: the data ----------------------------------------------------------------------


def test_the_data_tab_gives_the_whole_trusted_answer(make_client):
    reply = make_client().post(
        "/api/data", json={"question": "How many orders were placed each month in Q1 2018?"}
    )
    assert reply.status_code == 200
    body = reply.json()
    assert body["status"] == "answered" and body["explanation"] == "Orders rose in March."
    assert body["columns"] == ["month", "orders"] and body["row_count"] == 3
    assert body["rows"][0] == ["2018-01-01", "7,269"]
    assert body["sql"].startswith("SELECT") and body["provenance"]["tables"] == ["orders"]
    assert body["chart"]["type"] == "line"
    assert body["chart_points"] == [
        {"x": "2018-01-01", "series": None, "y": 7269.0},
        {"x": "2018-02-01", "series": None, "y": 6728.0},
        {"x": "2018-03-01", "series": None, "y": 7211.0},
    ]
    assert body["facts"] and body["examples"] == ["How many orders in 2017?"]
    assert body["tries"] == 1 and body["cached"] is False
    assert "Where the numbers come from" in body["text"]


def test_the_examples_and_the_hints_reach_the_model(make_client):
    assistant = data_assistant(CLEAR, f"```sql\n{MONTHLY_SQL}\n```", "Orders rose in March.")
    make_client(data=assistant).post("/api/data", json={"question": "Orders per month in 2018?"})
    sql_request = assistant.client.bodies[1]["messages"]  # [0] was the clarifier
    assert {"role": "assistant", "content": "```sql\nSELECT count(*) FROM orders\n```"} in (
        sql_request
    )


def test_an_unclear_question_is_asked_back_and_runs_nothing(make_client):
    assistant = data_assistant()  # no reply prepared: any model call would fail
    body = (
        make_client(data=assistant)
        .post("/api/data", json={"question": "Who are our top customers?"})
        .json()
    )
    assert body["status"] == "asked back" and body["sql"] == "" and body["rows"] == []
    assert body["clarification"]["question"] and assistant.client.bodies == []


def test_a_long_table_is_cut_for_the_page_but_counted(make_client):
    rows = [(date(2017, 1, 1), n) for n in range(250)]
    assistant = data_assistant(CLEAR, f"```sql\n{MONTHLY_SQL}\n```", "Many rows.", rows=rows)
    body = make_client(data=assistant).post("/api/data", json={"question": "Orders?"}).json()
    assert len(body["rows"]) == console.MAX_ROWS and body["row_count"] == 250


def test_the_data_tab_without_a_model_server_says_so(make_client):
    reply = make_client(data=DataAssistant(server=NOWHERE)).post(
        "/api/data", json={"question": "How many orders were placed in 2017?"}
    )
    assert reply.status_code == 503
    assert reply.json()["error"].startswith(f"the language model's server at {NOWHERE}")


# --- tab 3: late deliveries ---------------------------------------------------------------


def test_the_prediction_service_answers_under_api_delivery(make_client):
    client = make_client()
    reply = client.post("/api/delivery/predict", json=TO_RECIFE)
    assert reply.status_code == 200
    body = reply.json()
    assert 0 < body["late_probability"] < 1 and body["order_id"] == "test-1"
    assert body["model"] == {"model": "late-delivery", "version": "7", "run_id": "run-test"}
    assert "model;dur=" in reply.headers["server-timing"]  # the service's own timing
    assert client.get("/api/delivery/model").json()["zip_areas"] == 5


def test_a_wrong_order_gets_the_services_422(make_client):
    reply = make_client().post("/api/delivery/predict", json={**TO_RECIFE, "customer_zip": "1310"})
    assert reply.status_code == 422
    assert reply.json()["detail"][0]["loc"] == ["body", "customer_zip"]


def test_a_service_that_did_not_start_gives_503_and_the_rest_works(make_client):
    @asynccontextmanager
    async def no_champion(app):
        raise RuntimeError("no registry answers and there is no local copy")
        yield

    client = make_client(delivery=FastAPI(lifespan=no_champion))
    reply = client.post("/api/delivery/predict", json=TO_RECIFE)
    assert reply.status_code == 503
    assert reply.json() == {
        "error": "RuntimeError: no registry answers and there is no local copy",
        "part": "delivery",
    }
    assert client.get("/api/status").json()["parts"]["delivery"]["state"] == "unavailable"
    assert client.post("/api/handbook", json={"question": "Return cost?"}).status_code == 200


def test_real_orders_are_offered_and_one_can_be_asked_for(make_client):
    client = make_client()
    orders = client.get("/api/real-orders").json()["orders"]
    assert orders[0]["request"]["customer_zip"] == "50030" and orders[0]["really"]["late"]
    one = client.get("/api/real-orders", params={"order_id": "xyz"}).json()["orders"]
    assert one[0]["order_id"] == "xyz"


def test_a_database_that_fails_gives_503(make_client):
    def down(order_ids):
        raise psycopg.OperationalError('connection to server at "127.0.0.1" failed\nmore')

    reply = make_client(orders=down).get("/api/real-orders")
    assert reply.status_code == 503
    assert reply.json()["error"] == (
        'the database failed: connection to server at "127.0.0.1" failed'
    )


# --- tab 4: the key numbers ---------------------------------------------------------------


def test_the_numbers_tab_shows_each_key_number_with_its_definition(make_client):
    card = make_client().get("/api/numbers").json()
    assert card["month"] == ["2018-08-01", "2018-09-01"]
    assert card["previous"] == ["2018-07-01", "2018-08-01"]
    assert card["source"] == "warehouse/models/marts/_semantic_layer.yml"
    assert [n["metric"] for n in card["numbers"]] == list(semantic.KEY_NUMBERS)
    rate = next(n for n in card["numbers"] if n["metric"] == "late_delivery_rate")
    assert rate["shown"] == "200.00%" and rate["change"] == "+0.00 points"
    assert "month of the delivery" in rate["description"]
    assert "FROM analytics.fact_orders" in rate["sql"]
    assert "delivered_date >= DATE '2018-08-01'" in rate["sql"]


def test_the_numbers_tab_without_the_dbt_tables_says_how_to_build_them(make_client):
    def not_built():
        raise console.ServiceDown("the table analytics.fact_orders is not built: run dbt build")

    reply = make_client(numbers=not_built).get("/api/numbers")
    assert reply.status_code == 503 and "not built" in reply.json()["error"]


# --- the failures, one by one ------------------------------------------------------------


def test_failure_turns_each_kind_of_error_into_a_status_and_words():
    assert failure(SystemExit("No ORBIT_READER_PASSWORD: add it to .env")) == (
        503,
        "No ORBIT_READER_PASSWORD: add it to .env",
    )
    assert failure(console.ServiceDown("the database is down"))[0] == 503
    assert failure(ValueError("x")) == (500, "ValueError: x")


# --- with the shop's database (skipped without it) -----------------------------------------


@pytest.fixture(scope="module")
def shop():
    try:
        conn = console.connect(connect_timeout=2)
    except (psycopg.Error, SystemExit) as error:
        if os.environ.get("ORBIT_REQUIRE_DB") == "1":
            pytest.fail(f"ORBIT_REQUIRE_DB=1 but PostgreSQL is not reachable: {error}")
        pytest.skip(f"PostgreSQL is not reachable: {error}")
    with conn:
        conn.read_only = True
        yield conn


def test_real_orders_from_the_shop_are_valid_requests(shop, make_client):
    orders = console.real_orders(shop)
    assert len(orders) == 2 * console.EXAMPLES_EACH
    assert [o["really"]["late"] for o in orders] == [True] * 3 + [False] * 3
    for found in orders:
        delivery_service.Order.model_validate(found["request"])  # the service accepts it
        assert not found["seen_in_training"]
        late = found["really"]["days_after_promise"] > 0
        assert late == found["really"]["late"]
    again = console.real_orders(shop, [orders[0]["order_id"]])
    assert again == orders[:1]
    # The test service knows five zip code areas only: the others are unknown, not invalid.
    reply = make_client().post("/api/delivery/predict", json=orders[0]["request"])
    assert reply.status_code == 200
    assert console.real_orders(shop, ["no-such-order"]) == []
