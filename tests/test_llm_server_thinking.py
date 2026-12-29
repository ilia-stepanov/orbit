"""Tests for what 'Think first or act first?' added to the model server: thinking per request.

Run:  uv run pytest tests/test_llm_server_thinking.py

No GPU and no model. A fake model "writes" a fixed answer, which may start with a <think> block
the way Qwen3 writes it, so the tests check the server's own work: the switch
"chat_template_kwargs": {"enable_thinking": true}, the reasoning sent apart from the content,
tool calls read from the content only, the sampling settings for thinking, and how a grammar
(structured output or a forced tool call) starts only after the thinking. One test reads the
real chat template of Qwen3 from ~/models/Qwen3-8B, and is skipped if the folder is missing.

Words used below:
    thinking    Qwen3's reasoning, written between <think> and </think> before the answer
    reasoning   the server's name for that text in its answer (message["reasoning"], as vLLM)
    TestClient  a pretend client from FastAPI: it sends requests to the server inside the same
                program, without a real network
"""

import json
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest
import torch
from fastapi.testclient import TestClient

from orbit.serving.llm_server import (
    AfterThinking,
    ChatRequest,
    LocalModel,
    PromptRejected,
    Result,
    app,
    sampling_values,
    split_reasoning,
    thinking_wanted,
)

THINK_ON = {"enable_thinking": True}
DAYS = {
    "type": "function",
    "function": {
        "name": "days_between",
        "parameters": {
            "type": "object",
            "properties": {"start": {"type": "string"}, "end": {"type": "string"}},
            "required": ["start", "end"],
        },
    },
}
CALL = '<tool_call>\n{"name": "days_between", "arguments": {"start": "2018-03-01", "end": "2018-03-09"}}\n</tool_call>'


class FakeModel:
    """Stands in for LocalModel: it always "writes" self.answer."""

    def __init__(self, answer: str):
        self.answer = answer

    def stream(self, request: ChatRequest, result: Result):
        yield self.answer
        result.prompt_tokens, result.completion_tokens, result.finish_reason = 9, 30, "stop"
        result.reasoning_tokens = 20 if "<think>" in self.answer else 0


@pytest.fixture
def serve():
    """serve(answer) gives a test client whose fake model answers `answer`."""

    def make(answer: str) -> TestClient:
        app.state.model = FakeModel(answer)
        return TestClient(app)

    yield make
    app.state.model = None


def ask(content="What is 12 + 30?", **fields) -> dict:
    return {"messages": [{"role": "user", "content": content}], **fields}


# ------------------------------------------------------------------ the switch


def test_thinking_is_off_unless_asked_for():
    assert thinking_wanted(None) is False
    assert thinking_wanted({}) is False
    assert thinking_wanted({"enable_thinking": False}) is False
    assert thinking_wanted(THINK_ON) is True


@pytest.mark.parametrize("kwargs", [{"enable_thinkin": True}, {"enable_thinking": "yes"}])
def test_a_wrong_switch_is_refused(kwargs):
    with pytest.raises(PromptRejected) as refused:
        thinking_wanted(kwargs)
    assert refused.value.code == "invalid_chat_template_kwargs"


def test_a_wrong_switch_is_refused_with_400(serve):
    reply = serve("Hi").post("/v1/chat/completions", json=ask(chat_template_kwargs={"x": 1}))
    assert reply.status_code == 400
    assert reply.json()["error"]["code"] == "invalid_chat_template_kwargs"


# ------------------------------------------------------------------ reasoning apart from content


def test_the_answer_is_split_at_the_end_of_the_thinking():
    assert split_reasoning("<think>\nLet me add.\n</think>\n\nIt is 42.") == (
        "Let me add.",
        "It is 42.",
    )
    # Cut off at max_tokens inside the thinking: no answer yet, everything is reasoning.
    assert split_reasoning("<think>\nLet me add 12 and") == ("Let me add 12 and", "")
    assert split_reasoning("It is 42.") == (None, "It is 42.")  # no thinking at all


def test_with_thinking_the_reasoning_comes_apart(serve):
    reply = serve("<think>\nLet me add.\n</think>\n\nIt is 42.").post(
        "/v1/chat/completions", json=ask(chat_template_kwargs=THINK_ON)
    )
    body = reply.json()
    message = body["choices"][0]["message"]
    assert message["content"] == "It is 42." and message["reasoning"] == "Let me add."
    assert body["usage"]["completion_tokens_details"] == {"reasoning_tokens": 20}


def test_without_thinking_the_answer_is_exactly_as_before(serve):
    reply = serve("It is 42.").post("/v1/chat/completions", json=ask())
    body = reply.json()
    assert body["choices"][0]["message"] == {"role": "assistant", "content": "It is 42."}
    assert set(body["usage"]) == {"prompt_tokens", "completion_tokens", "total_tokens"}


def test_tool_calls_are_read_from_the_content_only(serve):
    # A call written INSIDE the thinking is a thought, not a call; the one after it counts.
    thought = '<think>\nMaybe <tool_call>\n{"name": "teleport", "arguments": {}}\n</tool_call>?\n</think>\n\n'
    reply = serve(thought + CALL).post(
        "/v1/chat/completions", json=ask(tools=[DAYS], chat_template_kwargs=THINK_ON)
    )
    choice = reply.json()["choices"][0]
    (call,) = choice["message"]["tool_calls"]
    assert call["function"]["name"] == "days_between"
    assert choice["finish_reason"] == "tool_calls"
    assert "teleport" in choice["message"]["reasoning"]


# ------------------------------------------------------------------ sampling for thinking


def test_thinking_takes_the_makers_sampling_unless_the_request_sets_it():
    assert sampling_values(ChatRequest(**ask())) == (0.7, 0.8)  # as before
    assert sampling_values(ChatRequest(**ask(chat_template_kwargs=THINK_ON))) == (0.6, 0.95)
    sent = ChatRequest(**ask(chat_template_kwargs=THINK_ON, temperature=0, top_p=0.5))
    assert sampling_values(sent) == (0, 0.5)  # what the client sends wins


# ------------------------------------------------------------------ the prompt and the grammar


class FakeTokenizer:
    """Enough of a tokenizer: it remembers enable_thinking and writes the empty block the way
    Qwen3's template does when thinking is off. One token per word."""

    all_special_tokens = ("<|im_start|>", "<|im_end|>")

    def __init__(self):
        self.thinking = []

    def apply_chat_template(self, messages, tokenize, add_generation_prompt, enable_thinking, **kw):
        self.thinking.append(enable_thinking)
        text = "".join(f"<|im_start|>{m['role']}\n{m.get('content')}<|im_end|>\n" for m in messages)
        text += "<|im_start|>assistant\n"
        return text if enable_thinking else text + "<think>\n\n</think>\n\n"

    def __call__(self, text, add_special_tokens=True):
        return SimpleNamespace(input_ids=list(range(len(text.split()))))


def fake_local_model() -> LocalModel:
    """A LocalModel with the fake tokenizer and no weights; write() records how it was called."""
    model = LocalModel.__new__(LocalModel)  # make the object without running __init__
    model.tokenizer = FakeTokenizer()
    model.special_tokens = list(FakeTokenizer.all_special_tokens)
    model.context_window = 10_000
    model.tokenizer_lock = threading.Lock()
    model.vocabulary = [b"x"]
    model.answer_end_id = 0
    model.tool_call_start_ids = [151657, 198]
    model.no_call_tokens = [151657, 151667, 151668]
    model.think_end_id = 151668
    model.blank_line_ids = [271]
    model.calls = []

    def write(token_ids, request, result, constraint=None, forbid=None):
        model.calls.append({"token_ids": token_ids, "constraint": constraint, "forbid": forbid})
        yield "<think>\nok\n</think>\n\n{}"

    model.write = write
    return model


def test_old_requests_build_the_prompt_without_thinking():
    model = fake_local_model()
    list(model.stream(ChatRequest(**ask()), Result()))
    list(
        model.stream(ChatRequest(**ask(chat_template_kwargs={"enable_thinking": False})), Result())
    )
    list(model.stream(ChatRequest(**ask(chat_template_kwargs=THINK_ON)), Result()))
    assert model.tokenizer.thinking == [False, False, True]
    assert model.calls[0]["constraint"] is None and model.calls[2]["constraint"] is None


def test_streaming_with_thinking_is_refused():
    model = fake_local_model()
    with pytest.raises(PromptRejected) as refused:
        model.stream(ChatRequest(**ask(stream=True, chat_template_kwargs=THINK_ON)), Result())
    assert refused.value.code == "unsupported_with_thinking"


def test_tool_choice_none_with_thinking_forbids_only_the_call_token():
    model = fake_local_model()
    request = ask(tools=[DAYS], tool_choice="none", chat_template_kwargs=THINK_ON)
    list(model.stream(ChatRequest(**request), Result()))
    assert model.calls[0]["forbid"] == [151657]  # <think> and </think> stay allowed


def test_a_structured_answer_with_thinking_is_constrained_after_the_thinking():
    model = fake_local_model()
    form = {"type": "json_schema", "json_schema": {"name": "x", "schema": {"type": "object"}}}
    request = ask(response_format=form, chat_template_kwargs=THINK_ON)
    list(model.stream(ChatRequest(**request), Result()))
    constraint = model.calls[0]["constraint"]
    assert isinstance(constraint, AfterThinking) and constraint.then_ids == [271]


def test_a_forced_call_with_thinking_is_not_prefilled():
    model = fake_local_model()
    request = ask(tools=[DAYS], tool_choice="required", chat_template_kwargs=THINK_ON)
    pieces = list(model.stream(ChatRequest(**request), Result()))
    assert pieces[0].startswith("<think>")  # the model thinks first; no "<tool_call>\n" piece
    constraint = model.calls[0]["constraint"]
    assert isinstance(constraint, AfterThinking)
    assert constraint.then_ids == [271, 151657, 198]  # blank line, then "<tool_call>\n"


def test_the_tokenize_address_shows_the_thinking_prompt():
    app.state.model = fake_local_model()
    try:
        client = TestClient(app)
        off = client.post("/tokenize", json=ask()).json()["prompt"]
        on = client.post("/tokenize", json=ask(chat_template_kwargs=THINK_ON)).json()["prompt"]
    finally:
        app.state.model = None
    assert off.endswith("<think>\n\n</think>\n\n") and on.endswith("<|im_start|>assistant\n")


class Inner:
    """A stand-in for JsonConstraint: allows only token 5, and remembers its prompt_length."""

    prompt_length = 0

    def __call__(self, input_ids, scores):
        allowed = torch.full_like(scores, float("-inf"))
        allowed[0, 5] = scores[0, 5]
        return allowed


def test_after_thinking_is_free_then_forces_the_blank_line_then_hands_over():
    inner = Inner()
    rule = AfterThinking(inner, prompt_length=3, think_end_id=9, then_ids=[7])
    scores = torch.zeros(1, 10)
    thinking = torch.tensor([[1, 2, 3, 4]])  # prompt of 3, then one thinking token
    assert torch.equal(rule(thinking, scores.clone()), scores)  # free while thinking
    ended = torch.tensor([[1, 2, 3, 4, 9]])  # </think> was the last token written
    forced = rule(ended, scores.clone())
    assert forced[0, 7] == 0 and torch.isinf(forced[0, :7]).all()  # only the blank line
    after = torch.tensor([[1, 2, 3, 4, 9, 7]])
    handed = rule(after, scores.clone())
    assert inner.prompt_length == 6  # the answer is counted from after the blank line
    assert torch.isinf(handed[0, :5]).all() and handed[0, 5] == 0


QWEN = Path.home() / "models" / "Qwen3-8B"


@pytest.mark.skipif(not (QWEN / "tokenizer_config.json").exists(), reason="no Qwen3-8B on disk")
def test_qwen3s_own_template_writes_the_empty_block_only_with_thinking_off():
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(QWEN)
    messages = [{"role": "user", "content": "Hi"}]

    def prompt(thinking: bool) -> str:
        return tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True, enable_thinking=thinking
        )

    assert prompt(False) == prompt(True) + "<think>\n\n</think>\n\n"
    assert json.dumps(tokenizer("\n\n", add_special_tokens=False).input_ids) == "[271]"
