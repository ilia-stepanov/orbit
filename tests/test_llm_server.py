"""Tests for the model server in src/orbit/serving/llm_server.py.

Run:  uv run pytest tests/test_llm_server.py

The tests need no GPU and no model. They put a fake model into the server: it "writes" three
fixed pieces of text at once. So the tests check the server's own work: that it reads the
request, refuses a broken one, and answers in the shape of OpenAI's API, with and without
streaming.

Words used below:
    TestClient  a pretend client from FastAPI: it sends requests to the server inside the same
                program, without a real network
    SSE         server-sent events: the stream format, one line "data: <JSON>" per piece
"""

import json

import pytest
from fastapi.testclient import TestClient

from orbit.serving.llm_server import ChatRequest, Result, app, sampling_settings

PIECES = ["Hello", ", ", "Orbit"]  # what the fake model always answers


class FakeModel:
    """Stands in for LocalModel: the same stream() method, but no GPU and no real model."""

    def stream(self, request: ChatRequest, result: Result):
        """Give back the fixed pieces, then fill in the numbers, as LocalModel does."""
        yield from PIECES
        result.prompt_tokens = 7
        result.completion_tokens = len(PIECES)
        result.finish_reason = "stop"


@pytest.fixture
def client():
    """A test client for a server that runs the fake model instead of loading Qwen3-8B."""
    app.state.model = FakeModel()  # the server sees a model and loads nothing
    with TestClient(app) as test_client:
        yield test_client
    app.state.model = None


def ask(**fields) -> dict:
    """The JSON body of a chat request with one user message, plus any extra fields."""
    return {"messages": [{"role": "user", "content": "Hi"}], **fields}


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_models_lists_our_model(client):
    models = client.get("/v1/models").json()
    assert [model["id"] for model in models["data"]] == ["qwen3-8b"]


def test_answer_without_streaming(client):
    response = client.post("/v1/chat/completions", json=ask())
    assert response.status_code == 200
    answer = response.json()
    assert answer["object"] == "chat.completion"
    assert answer["choices"][0]["message"] == {"role": "assistant", "content": "Hello, Orbit"}
    assert answer["choices"][0]["finish_reason"] == "stop"
    assert answer["usage"] == {"prompt_tokens": 7, "completion_tokens": 3, "total_tokens": 10}


def test_answer_with_streaming(client):
    body = ask(stream=True, stream_options={"include_usage": True})
    with client.stream("POST", "/v1/chat/completions", json=body) as response:
        assert response.headers["content-type"].startswith("text/event-stream")
        lines = [line for line in response.iter_lines() if line]  # drop the empty lines

    # Every event is a "data: " line, and the stream ends with "data: [DONE]".
    assert all(line.startswith("data: ") for line in lines)
    assert lines[-1] == "data: [DONE]"
    chunks = [json.loads(line[len("data: ") :]) for line in lines[:-1]]

    # First the role, then one chunk per piece, then the reason, then the token counts.
    assert chunks[0]["choices"][0]["delta"] == {"role": "assistant"}
    texts = [chunk["choices"][0]["delta"].get("content") for chunk in chunks[1:-2]]
    assert texts == PIECES
    assert chunks[-2]["choices"][0]["finish_reason"] == "stop"
    assert chunks[-1]["choices"] == []
    assert chunks[-1]["usage"]["completion_tokens"] == 3


def test_streaming_without_usage_has_no_usage_chunk(client):
    with client.stream("POST", "/v1/chat/completions", json=ask(stream=True)) as response:
        lines = [line for line in response.iter_lines() if line]
    chunks = [json.loads(line[len("data: ") :]) for line in lines[:-1]]
    assert all("usage" not in chunk for chunk in chunks)


@pytest.mark.parametrize(
    "body",
    [
        {"messages": []},  # no message at all
        {"messages": [{"role": "robot", "content": "Hi"}]},  # a role that does not exist
        ask(max_tokens="many"),  # not a number
        ask(temperature=5),  # above the limit of 2
    ],
)
def test_broken_requests_are_refused(client, body):
    # 422: the request was understood, but it is not valid. The model is never called.
    assert client.post("/v1/chat/completions", json=body).status_code == 422


def test_temperature_zero_means_greedy():
    assert sampling_settings(ChatRequest(**ask(temperature=0)))["do_sample"] is False
    settings = sampling_settings(ChatRequest(**ask(temperature=0.7, top_p=0.9)))
    assert settings["do_sample"] is True
    assert (settings["temperature"], settings["top_p"]) == (0.7, 0.9)
