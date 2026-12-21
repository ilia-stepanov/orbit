"""Tests for constrained decoding in src/orbit/serving/json_constraint.py, and for the field
"response_format" that 'Structured output' added to the model server.

Run:  uv run pytest tests/test_json_constraint.py

No GPU and no model. The grammar is tested on texts. The logits processor (JsonConstraint) is
tested with a tiny made-up vocabulary of 8 tokens and made-up scores, on the processor of the
computer (CPU), so we can see exactly which tokens it allows.
"""

import json
from typing import Literal

import pytest
import torch
from fastapi.testclient import TestClient
from pydantic import BaseModel

from orbit.serving.json_constraint import (
    COMPLETE,
    INVALID,
    PARTIAL,
    JsonConstraint,
    JsonGrammar,
    UnsupportedSchema,
)
from orbit.serving.llm_server import ChatRequest, ResponseFormat, Result, app, grammar_for


class Form(BaseModel):
    """A small form with the kinds of field a ticket has."""

    kind: Literal["late", "lost"]
    order_id: str | None
    count: int
    ok: bool


GRAMMAR = JsonGrammar(Form.model_json_schema())
GOOD = '{"kind": "late", "order_id": null, "count": 12, "ok": true}'


def test_every_start_of_a_valid_answer_is_partial_and_the_whole_is_complete():
    text = GOOD.encode()
    for end in range(len(text)):
        assert GRAMMAR.status(text[:end]) == PARTIAL, text[:end]
    assert GRAMMAR.status(text) == COMPLETE


@pytest.mark.parametrize(
    "text",
    [
        '{"kind": "soon"',  # not one of the allowed values
        '{"order_id": null',  # the fields must come in the schema's order
        '{"kind": "late", "order_id": 5',  # a number where a string or null belongs
        '{"kind": "late", "order_id": null, "count": 07',  # a leading zero is not JSON
        '{"kind": "late", "order_id": null, "count": 1, "ok": yes',  # not true or false
        '{"kind": "late", "order_id": null, "count": 1, "ok": true, "x": 1}',  # an extra field
        "Sure! Here is the JSON",  # words before the JSON
        GOOD + " ",  # anything after the whole answer
    ],
)
def test_broken_answers_are_invalid(text):
    assert GRAMMAR.status(text.encode()) == INVALID


def test_strings_take_escapes_and_any_language():
    grammar = JsonGrammar({"type": "object", "properties": {"s": {"type": "string"}}})
    text = json.dumps({"s": 'a "quote" and é 🚚 طلب'}, ensure_ascii=False).encode()
    assert grammar.status(text) == COMPLETE
    # A real line break inside a string is not JSON: it must be written as \n.
    assert grammar.status(b'{"s": "two\nlines"}') == INVALID
    # One token can end in the middle of a character (here, the first byte of "é").
    assert grammar.status('{"s": "é'.encode()[:-1]) == PARTIAL


def test_json_mode_takes_any_object():
    grammar = JsonGrammar({"type": "object"})
    assert grammar.status(b'{"a": [1, 2.5, {"b": null}], "c": "d"}') == COMPLETE
    assert grammar.status(b"{}") == COMPLETE
    assert grammar.status(b'{"a": [1,]}') == INVALID
    assert grammar.status(b"[1]") == INVALID  # JSON, but not an object


def test_only_a_little_whitespace_is_allowed():
    grammar = JsonGrammar({"type": "object"})
    assert grammar.status(b'{\n  "a": 1,\n  "b": [1, 2]\n}') == COMPLETE  # pretty-printed
    assert grammar.status(b"{" + b"\n" + b" " * 16) == PARTIAL
    assert grammar.status(b"{" + b"\n" + b" " * 17) == INVALID  # too deep an indentation
    assert grammar.status(b"{\n\n") == INVALID  # two line breaks in a row
    assert grammar.status(b"{  ") == INVALID  # two spaces in a row
    assert grammar.status(b" {}") == INVALID  # the answer starts with the value itself


@pytest.mark.parametrize(
    "schema",
    [
        {"oneOf": [{"type": "string"}, {"type": "null"}]},
        {"anyOf": [{"type": "integer"}, {"type": "number"}]},
        {"$ref": "#/$defs/Missing"},
    ],
)
def test_unsupported_schemas_are_refused(schema):
    with pytest.raises(UnsupportedSchema):
        JsonGrammar(schema)


# --- the logits processor, with a tiny vocabulary

# Token i is the bytes VOCAB[i]. Token 7 stands for <|im_end|>: not text (None).
VOCAB = [b"{", b'"ok"', b": ", b"true", b"}", b"Sure", b" ", None]
END = 7
SMALL = JsonGrammar({"type": "object", "properties": {"ok": {"type": "boolean"}}})


def allowed_after(answer_ids: list, scores: list, keep: int = 1) -> list:
    """Run the processor once. Out: the token numbers whose score is not minus infinity."""
    processor = JsonConstraint(SMALL, VOCAB, prompt_length=2, end_token_id=END, keep=keep)
    input_ids = torch.tensor([[100, 101] + answer_ids])  # two prompt tokens, then the answer
    new = processor(input_ids, torch.tensor([scores], dtype=torch.float))
    return torch.isfinite(new[0]).nonzero().flatten().tolist()


def test_the_best_allowed_token_survives_and_the_model_cannot_chat():
    # The model likes "Sure" (5) most, but an answer must start with "{" (0).
    assert allowed_after([], [1, 0, 0, 0, 0, 9, 0, 0]) == [0]


def test_with_sampling_several_allowed_tokens_survive():
    # After '{"ok"' only ": " (2) and a space (6) keep the answer valid.
    assert sorted(allowed_after([0, 1], [0, 5, 3, 0, 0, 9, 1, 0], keep=20)) == [2, 6]


def test_a_complete_answer_can_only_end():
    assert allowed_after([0, 1, 2, 3, 4], [9, 9, 9, 9, 9, 9, 9, 0]) == [END]


def test_the_scores_of_allowed_tokens_are_not_changed():
    processor = JsonConstraint(SMALL, VOCAB, prompt_length=0, end_token_id=END)
    scores = torch.tensor([[2.5, 0, 0, 0, 0, 9, 0, 0]])
    new = processor(torch.zeros((1, 0), dtype=torch.long), scores)
    assert new[0, 0] == 2.5 and new[0, 5] == float("-inf")


# --- the field response_format in the server


def test_response_format_chooses_the_grammar():
    assert grammar_for(None) is None
    assert grammar_for(ResponseFormat(type="text")) is None
    json_mode = grammar_for(ResponseFormat(type="json_object"))
    assert json_mode.status(b'{"anything": 1}') == COMPLETE
    schema = {"name": "form", "schema": Form.model_json_schema()}
    with_schema = grammar_for(ResponseFormat(type="json_schema", json_schema=schema))
    assert with_schema.status(GOOD.encode()) == COMPLETE


class FakeModel:
    """Stands in for LocalModel. Like the real one, it checks response_format before writing."""

    def stream(self, request: ChatRequest, result: Result):
        grammar_for(request.response_format)  # raises PromptRejected for a bad schema
        return iter(['{"ok": true}'])


@pytest.fixture
def client():
    app.state.model = FakeModel()
    with TestClient(app) as test_client:
        yield test_client
    app.state.model = None


def test_a_schema_we_cannot_enforce_is_refused_with_400(client):
    body = {
        "messages": [{"role": "user", "content": "Hi"}],
        "response_format": {"type": "json_schema", "json_schema": {"schema": {"oneOf": []}}},
    }
    response = client.post("/v1/chat/completions", json=body)
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_response_format"
    assert response.json()["error"]["param"] == "response_format"


def test_an_unknown_response_format_type_is_refused_with_422(client):
    body = {"messages": [{"role": "user", "content": "Hi"}], "response_format": {"type": "xml"}}
    assert client.post("/v1/chat/completions", json=body).status_code == 422


def test_requests_without_response_format_work_as_before(client):
    body = {"messages": [{"role": "user", "content": "Hi"}]}
    assert client.post("/v1/chat/completions", json=body).status_code == 200
