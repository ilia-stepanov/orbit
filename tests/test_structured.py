"""Tests for structured output on the client side, in src/orbit/llm/structured.py.

Run:  uv run pytest tests/test_structured.py

No server, no GPU, no model. A fake `post` function answers instead of the server, with
answers written in advance, and writes down every request it gets, so the tests can check
what was sent: the response_format, and the feedback after a wrong answer.
"""

import json

import pytest

from orbit.llm.structured import (
    NotValid,
    SupportTicket,
    ask_structured,
    find_json,
    parse,
    read_ticket,
    ticket_rules,
)

MESSAGE = "My order OR-48213 came without the drinks. I want a person!"
GOOD = {
    "category": "missing_item",
    "order_id": "OR-48213",
    "urgency": "high",
    "language": "en",
    "summary": "The drinks were missing from the order.",
    "wants_human": True,
}


class FakeServer:
    """Gives back the prepared answers in order, and keeps every request body."""

    def __init__(self, *answers: str, finish_reason: str = "stop"):
        self.answers = list(answers)
        self.finish_reason = finish_reason
        self.bodies = []

    def __call__(self, path: str, body: dict) -> dict:
        assert path == "/v1/chat/completions"
        self.bodies.append(body)
        text = self.answers.pop(0)
        return {
            "choices": [
                {
                    "message": {"role": "assistant", "content": text},
                    "finish_reason": self.finish_reason,
                }
            ],
            "usage": {"completion_tokens": len(text.split())},
        }


def test_a_good_answer_is_read_on_the_first_try():
    server = FakeServer(json.dumps(GOOD))
    reply = read_ticket(MESSAGE, post=server)
    assert reply.ok and len(reply.attempts) == 1
    assert reply.value == SupportTicket(**GOOD)
    # The default asks the server to enforce the schema (constrained decoding).
    response_format = server.bodies[0]["response_format"]
    assert response_format["type"] == "json_schema"
    assert response_format["json_schema"]["schema"] == SupportTicket.model_json_schema()


def test_the_modes_send_the_right_response_format():
    for mode, expected in [("prompt", None), ("json", {"type": "json_object"})]:
        server = FakeServer(json.dumps(GOOD))
        read_ticket(MESSAGE, mode=mode, post=server)
        assert server.bodies[0].get("response_format") == expected


def test_a_wrong_answer_is_repaired_with_feedback():
    wrong = dict(GOOD, urgency="urgent")  # not one of low, normal, high
    server = FakeServer(json.dumps(wrong), json.dumps(GOOD))
    reply = read_ticket(MESSAGE, post=server)
    assert reply.ok and len(reply.attempts) == 2
    assert "urgency" in reply.attempts[0].problem
    # The second request carries the whole conversation, the wrong answer, and the feedback.
    second = server.bodies[1]["messages"]
    assert [m["role"] for m in second] == ["system", "user", "assistant", "user"]
    assert second[2]["content"] == json.dumps(wrong)
    assert "urgency" in second[3]["content"] and "'low', 'normal' or 'high'" in second[3]["content"]


def test_an_invented_order_number_breaks_a_rule():
    invented = dict(GOOD, order_id="OR-99999")  # fits the pattern, but is not in the message
    with pytest.raises(NotValid, match="does not appear"):
        parse(json.dumps(invented), SupportTicket, tidy=False, rules=ticket_rules(MESSAGE))


def test_it_gives_up_after_max_attempts():
    server = FakeServer("no", "still no", "never")
    reply = read_ticket(MESSAGE, post=server, max_attempts=3)
    assert not reply.ok and reply.value is None
    assert len(reply.attempts) == 3
    assert all("no JSON object" in attempt.problem for attempt in reply.attempts)


def test_an_answer_cut_off_at_max_tokens_is_not_trusted():
    server = FakeServer(json.dumps(GOOD), finish_reason="length")
    reply = ask_structured(
        SupportTicket, [{"role": "user", "content": MESSAGE}], post=server, max_attempts=1
    )
    assert not reply.ok and "cut off" in reply.attempts[0].problem


def test_find_json_cuts_away_fences_and_words():
    assert find_json('Sure! ```json\n{"a": 1}\n``` Hope it helps.') == '{"a": 1}'
    assert find_json('The ticket: {"a": {"b": 2}} done') == '{"a": {"b": 2}}'
    with pytest.raises(NotValid):
        find_json("no JSON here")


def test_reading_as_written_refuses_fences():
    fenced = "```json\n" + json.dumps(GOOD) + "\n```"
    with pytest.raises(NotValid, match="not valid JSON"):
        parse(fenced, SupportTicket, tidy=False)
    assert parse(fenced, SupportTicket, tidy=True) == SupportTicket(**GOOD)
