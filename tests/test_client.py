"""Tests for the client that survives errors, in src/orbit/llm/client.py.

Run:  uv run pytest tests/test_client.py

The tests need no server, no GPU and no model. httpx.MockTransport is a fake network: every
request that the client sends goes to a small function of ours, which plays the server and
answers whatever the test needs (a 503, a broken connection, a good answer). The client's
waits are written down instead of slept, so the tests run in a moment.

Words used below:
    transport   the part of httpx that really sends the bytes; MockTransport replaces it
    handler     the function that plays the server: it gets a request, returns an answer
    attempt     one try of a request: the first send, or one retry
"""

import asyncio
import json
import random

import httpx
import pytest

from orbit.llm.chat import Chat, ChatError
from orbit.llm.client import ModelClient, ModelUnavailable, RequestRefused, RetryPolicy

ANSWER = {
    "choices": [{"message": {"role": "assistant", "content": "hi"}, "finish_reason": "stop"}],
    "usage": {"prompt_tokens": 5, "completion_tokens": 1},
}
BODY = {"messages": [{"role": "user", "content": "hello"}]}


def scripted(*steps):
    """A fake server that plays `steps` in order, one per request, then answers 200.

    A step is a status code (answered with an error body), or an httpx error class (raised,
    as if the connection failed). Returns the handler and the list of requests it received.
    """
    received = []

    def handler(request: httpx.Request) -> httpx.Response:
        received.append(request)
        step = steps[len(received) - 1] if len(received) <= len(steps) else 200
        if isinstance(step, type) and issubclass(step, Exception):
            raise step("fault", request=request)
        if step == 200:
            return httpx.Response(200, json=ANSWER)
        headers = {"Retry-After": "1"} if step == 429 else {}
        return httpx.Response(step, json={"error": {"message": f"error {step}"}}, headers=headers)

    return handler, received


def make_client(handler, **settings) -> tuple[ModelClient, list[float]]:
    """A ModelClient on the fake network, whose waits are recorded instead of slept."""
    waits = []
    client = ModelClient(
        server="http://model",
        transport=httpx.MockTransport(handler),
        sleep=waits.append,
        rng=random.Random(0),
        **settings,
    )
    return client, waits


def test_success_needs_one_attempt_and_no_wait():
    handler, received = scripted()
    client, waits = make_client(handler)
    assert client.post("/v1/chat/completions", BODY) == ANSWER
    assert len(received) == 1 and waits == []


@pytest.mark.parametrize("status", [500, 502, 503, 504, 408])
def test_server_errors_that_may_pass_are_retried(status):
    handler, received = scripted(status, status)
    client, waits = make_client(handler)
    assert client.post("/v1/chat/completions", BODY) == ANSWER
    assert len(received) == 3 and len(waits) == 2


@pytest.mark.parametrize(
    "error", [httpx.ConnectError, httpx.ReadTimeout, httpx.RemoteProtocolError]
)
def test_broken_connections_and_timeouts_are_retried(error):
    handler, received = scripted(error)
    client, _ = make_client(handler)
    assert client.post("/v1/chat/completions", BODY) == ANSWER
    assert len(received) == 2


@pytest.mark.parametrize("status", [400, 404, 422])
def test_a_wrong_request_is_not_retried(status):
    handler, received = scripted(status)
    client, waits = make_client(handler)
    with pytest.raises(RequestRefused) as caught:
        client.post("/v1/chat/completions", BODY)
    assert caught.value.status == status
    assert f"error {status}" in str(caught.value)  # the server's own explanation
    assert isinstance(caught.value, ChatError)  # old code that catches ChatError still works
    assert len(received) == 1 and waits == []


def test_retry_after_is_respected():
    handler, _ = scripted(429)  # "too many requests", with "Retry-After: 1"
    client, waits = make_client(handler)
    client.post("/v1/chat/completions", BODY)
    assert waits[0] >= 1.0  # never sooner than the server asked


def test_gives_up_after_max_attempts():
    handler, received = scripted(*[503] * 10)
    client, waits = make_client(handler, retry=RetryPolicy(max_attempts=3))
    with pytest.raises(ModelUnavailable) as caught:
        client.post("/v1/chat/completions", BODY)
    assert caught.value.attempts == 3
    assert len(received) == 3 and len(waits) == 2  # no wait after the last attempt


def test_gives_up_when_the_next_wait_would_pass_the_deadline():
    # The server asks for 1 s (Retry-After on 429); the whole call may take only 0.5 s.
    handler, received = scripted(429, 429)
    client, waits = make_client(handler, retry=RetryPolicy(deadline=0.5))
    with pytest.raises(ModelUnavailable):
        client.post("/v1/chat/completions", BODY)
    assert len(received) == 1 and waits == []


def test_every_attempt_carries_the_same_idempotency_key():
    handler, received = scripted(503, 503)
    client, _ = make_client(handler)
    client.post("/v1/chat/completions", BODY)
    keys = {request.headers["Idempotency-Key"] for request in received}
    assert len(keys) == 1
    client.post("/v1/chat/completions", BODY)  # a new call gets a new key
    assert received[-1].headers["Idempotency-Key"] not in keys


def test_the_fallback_answers_when_the_first_server_gives_up():
    down, _ = scripted(*[503] * 10)
    up, received_by_backup = scripted()
    backup, _ = make_client(up)
    client, _ = make_client(down, retry=RetryPolicy(max_attempts=2), fallback=backup)
    assert client.post("/v1/chat/completions", BODY) == ANSWER
    assert len(received_by_backup) == 1


def test_backoff_grows_exponentially_with_full_jitter_and_a_cap():
    policy = RetryPolicy(base_delay=0.5, max_delay=8.0)
    rng = random.Random(1)
    for retry in range(1, 10):
        ceiling = min(8.0, 0.5 * 2 ** (retry - 1))  # 0.5, 1, 2, 4, 8, 8, ...
        waits = [policy.backoff(retry, rng) for _ in range(200)]
        assert all(0 <= w <= ceiling for w in waits)
        assert max(waits) > 0.8 * ceiling  # the whole range is used, not only its start


def test_post_many_keeps_the_order_and_the_limit():
    running, most = 0, 0

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal running, most
        running += 1
        most = max(most, running)
        await asyncio.sleep(0.01)  # the "server" works for a moment
        running -= 1
        n = json.loads(request.content)["n"]
        if n == 3:
            return httpx.Response(400, json={"error": {"message": "bad"}})
        return httpx.Response(200, json={"n": n})

    client = ModelClient(
        server="http://model", transport=httpx.MockTransport(handler), max_concurrent=3
    )
    results = client.post_many("/v1/chat/completions", [{"n": n} for n in range(10)])
    assert most == 3  # never more than 3 requests at the same time
    assert isinstance(results[3], RequestRefused)  # one failure does not stop the others
    assert [r["n"] for i, r in enumerate(results) if i != 3] == [0, 1, 2, 4, 5, 6, 7, 8, 9]


def test_async_requests_are_retried_too():
    handler, received = scripted(503, httpx.ReadTimeout)
    client = ModelClient(
        server="http://model",
        transport=httpx.MockTransport(handler),
        retry=RetryPolicy(base_delay=0.001),
    )
    results = client.post_many("/v1/chat/completions", [BODY])
    assert results == [ANSWER]
    assert len(received) == 3


def test_the_chat_can_use_the_client():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/tokenize":
            return httpx.Response(200, json={"count": 10, "max_model_len": 1000})
        return httpx.Response(200, json=ANSWER)

    client, _ = make_client(handler)
    chat = Chat(post=client.post)
    assert chat.ask("hello").text == "hi"
