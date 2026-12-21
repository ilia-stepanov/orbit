"""Tests for the chat that remembers, in src/orbit/llm/chat.py.

Run:  uv run pytest tests/test_chat.py

The tests need no server, no GPU and no model. The chat sends its requests through a function
called `post`; here a fake one answers instead of the server. It counts one token per word,
plus 4 for each message (for its markers), and it writes down every conversation it receives,
so the tests can check exactly what the chat sent.
"""

import pytest

from orbit.llm.chat import ASSISTANT_PROMPT, Chat, ChatError, SystemPrompt


class FakeServer:
    """Stands in for the model server: answers /tokenize and /v1/chat/completions."""

    def __init__(self, context_window: int = 1000):
        self.context_window = context_window
        self.received = []  # the messages of every chat request, in order

    @staticmethod
    def count(messages: list[dict]) -> int:
        """Pretend token count: one per word, plus 4 per message."""
        return sum(len(message["content"].split()) + 4 for message in messages)

    def __call__(self, path: str, body: dict) -> dict:
        messages = body["messages"]
        if path == "/tokenize":
            return {
                "count": self.count(messages),
                "max_model_len": self.context_window,
                "tokens": [],
                "prompt": "",
            }
        assert path == "/v1/chat/completions"
        self.received.append(messages)
        answer = f"answer {len(self.received)}"
        return {
            "choices": [
                {"message": {"role": "assistant", "content": answer}, "finish_reason": "stop"}
            ],
            "usage": {"prompt_tokens": self.count(messages), "completion_tokens": 2},
        }


def test_every_request_carries_the_whole_conversation():
    server = FakeServer()
    chat = Chat(post=server)
    chat.ask("my name is Dana")
    reply = chat.ask("what is my name")

    first, second = server.received
    assert [m["role"] for m in first] == ["system", "user"]
    assert [m["role"] for m in second] == ["system", "user", "assistant", "user"]
    assert second[1]["content"] == "my name is Dana"  # the first question is sent again
    assert second[2]["content"] == "answer 1"  # and the first answer
    assert reply.text == "answer 2"
    assert len(chat.history) == 4


def test_the_system_prompt_comes_first_and_has_a_version():
    server = FakeServer()
    Chat(post=server).ask("hi")
    assert server.received[0][0] == {"role": "system", "content": ASSISTANT_PROMPT.text}
    assert ASSISTANT_PROMPT.prompt_id == "orbit-assistant-v1"


def test_no_system_prompt():
    server = FakeServer()
    Chat(post=server, system_prompt=None).ask("hi")
    assert server.received[0] == [{"role": "user", "content": "hi"}]


def test_a_new_system_prompt_is_a_new_version():
    prompt = SystemPrompt(name="orbit-assistant", version=2, text="Be brief.")
    assert prompt.prompt_id == "orbit-assistant-v2"
    with pytest.raises(AttributeError):  # frozen: the text of a version cannot change
        prompt.text = "Be long."


def test_old_turns_are_dropped_whole_when_over_budget():
    server = FakeServer()
    # The budget leaves 30 "tokens" after the system prompt. A question costs 3 + 4 = 7 and an
    # answer 2 + 4 = 6, so two whole turns and a new question fit (13 + 13 + 7 = 33 does not).
    budget = FakeServer.count(Chat().messages()) + 30
    chat = Chat(post=server, max_prompt_tokens=budget)
    replies = [chat.ask(f"question number {n}") for n in range(1, 6)]

    # From the third question on, one whole turn (a question and its answer) must go.
    assert [reply.dropped for reply in replies] == [0, 0, 2, 2, 2]
    for messages in server.received:
        assert messages[0]["role"] == "system"  # the system prompt is never dropped
        assert messages[1]["role"] == "user"  # the history never starts with an answer
        assert FakeServer.count(messages) <= budget
    assert server.received[-1][-1]["content"] == "question number 5"
    assert "question number 1" not in [m["content"] for m in server.received[-1]]


def test_default_budget_leaves_room_for_the_answer():
    server = FakeServer(context_window=200)
    chat = Chat(post=server, system_prompt=None, max_tokens=150)
    chat.ask("one two three " * 10)  # 34 "tokens": fits into 200 - 150 = 50
    reply = chat.ask("again")  # 34 + 6 + 5 = 45: still fits
    assert reply.dropped == 0
    reply = chat.ask("and once more")  # over 50: the first turn must go
    assert reply.dropped == 2


def test_a_message_too_long_on_its_own_is_refused_and_nothing_is_lost():
    server = FakeServer(context_window=100)
    chat = Chat(post=server, system_prompt=None, max_tokens=50)
    chat.ask("short")
    with pytest.raises(ChatError):
        chat.ask("word " * 60)
    # The conversation is as it was before the failed question: no turn was lost.
    assert [m["content"] for m in chat.history] == ["short", "answer 1"]
    assert len(server.received) == 1


def test_last_prompt_leaves_out_the_last_answer():
    sent = []

    def post(path, body):
        sent.append(body["messages"])
        return FakeServer()(path, body)

    chat = Chat(post=post, system_prompt=None)
    chat.history = [{"role": "user", "content": "hi"}, {"role": "assistant", "content": "hello"}]
    chat.last_prompt()
    assert sent[-1] == [{"role": "user", "content": "hi"}]


def test_reset_forgets_the_conversation():
    server = FakeServer()
    chat = Chat(post=server)
    chat.ask("my name is Dana")
    chat.reset()
    chat.ask("what is my name")
    assert [m["role"] for m in server.received[-1]] == ["system", "user"]
