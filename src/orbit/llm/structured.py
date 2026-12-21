"""Structured output: get answers from the model in an exact shape, checked by code.

Use it from Python, with the model server running (src/orbit/serving/llm_server.py):

    from orbit.llm.structured import SupportTicket, read_ticket

    reply = read_ticket("My order OR-48213 came without the drinks. I want a person, now!")
    print(reply.value)      # SupportTicket(category='missing_item', order_id='OR-48213', ...)
    print(reply.attempts)   # 1 if the first answer was right, more if it had to be repaired

What this file does:
    1. It describes a form as a Python class (SupportTicket, a Pydantic model). From the class
       Pydantic writes a JSON schema: the same form, in the format that the model server
       and the prompt understand.
    2. ask_structured() asks the model to fill in the form. It puts the schema into the
       system prompt and, by default, also asks the server to enforce it while the model
       writes (constrained decoding, "response_format"). Other modes, for comparison: JSON
       mode (only "valid JSON" is enforced) and the prompt alone (nothing is enforced).
    3. It reads the answer: finds the JSON in it (models like to wrap it in ```json fences),
       and checks it in three layers: is it JSON at all (syntax), does it have the right
       fields and types (the schema, checked by Pydantic), and does it make sense (our own
       rules, for example "the order number must appear in the customer's message").
    4. When a check fails, it repairs: it sends the conversation again, with the bad answer
       and a message that says exactly what was wrong, and asks for a corrected answer
       ("retry with feedback"). After max_attempts tries it gives up and says why.

Words used below:
    JSON           a text format for data: {"name": value}, lists [1, 2], "text", 12.5,
                   true, false, null
    schema         a description of the shape that data must have: which fields, which types,
                   which values are allowed. A JSON schema is such a description, in JSON.
    Pydantic       a Python library: you describe a form as a class with type hints, and it
                   checks data against it, turns it into Python objects, and writes the
                   JSON schema for you
    type hint      a note in Python code that says what type a value should have, such as
                   `order_id: str | None` ("a string, or nothing")
    validation     checking that data follows the rules, before using it
    JSON mode      the server makes sure the answer is valid JSON, but not which fields it has
    constrained decoding   the server lets the model write only tokens that keep the answer
                   valid for the schema, so a wrong shape cannot even be written
    retry with feedback    asking again, and telling the model what was wrong with its answer

Two kinds of "trying again" exist in Orbit. The client from 'A client that survives errors'
retries when the request FAILED (no answer: the server was busy or the network broke). This
file retries when the request WORKED but the answer is wrong. The `post` function that sends
requests can be that client's, so both work together.
"""

import json
import re
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Annotated, Literal

# Pydantic: BaseModel is the base of every form; Field adds rules and descriptions to a
# field; ValidationError is what Pydantic raises when data does not fit the form.
from pydantic import BaseModel, Field, ValidationError

from orbit.llm.chat import Post, http_post

# The three ways to ask, from the weakest to the strongest guarantee:
#   "prompt"   the schema is only in the prompt; the server enforces nothing
#   "json"     JSON mode: the server enforces valid JSON (any fields)
#   "schema"   constrained decoding: the server enforces the schema itself
Mode = Literal["prompt", "json", "schema"]


# ------------------------------------------------------------------ Orbit's first form

# The kinds of problem that support handles. Literal means: exactly one of these texts.
Category = Literal[
    "late_delivery",  # the food or the parcel came late
    "missing_item",  # something was not in the bag or the box
    "wrong_item",  # something else came than was ordered
    "damaged_item",  # it came broken or spilled
    "refund",  # the customer asks for money back, or about a refund
    "driver",  # about a driver or a ride: behavior, route, a lost item in the car
    "payment",  # charged twice, a card that did not work, a price that looks wrong
    "account",  # login, password, address, deleting the account
    "other",  # anything else: praise, a question, a message we cannot place
]


class SupportTicket(BaseModel):
    """One customer message, read into a form with fixed fields.

    Each field has a type hint (what kind of value) and, through Field(), a description that
    goes into the JSON schema, so the model reads it too. Some rules go further than a type:
    `pattern` (the text must have this form, written as a regular expression: a small
    language for text patterns) and `max_length`.
    """

    category: Category = Field(description="The kind of problem")
    order_id: Annotated[str, Field(pattern=r"^OR-\d{5}$")] | None = Field(
        description="The order number exactly as the customer wrote it, like OR-12345; "
        "null if the message has none"
    )
    urgency: Literal["low", "normal", "high"] = Field(
        description="high: the customer is angry, stuck or losing money right now"
    )
    language: str = Field(
        pattern=r"^[a-z]{2}$", description="The language of the message: en, pt, es, ar, ..."
    )
    summary: str = Field(max_length=120, description="One short sentence in English")
    wants_human: bool = Field(description="true if the customer asks for a person")


# ------------------------------------------------------------------ prompts


def schema_text(form: type[BaseModel]) -> str:
    """The form's JSON schema as compact text, to put into a prompt.

    In:  a Pydantic class, such as SupportTicket.
    Out: its JSON schema, written by Pydantic (model_json_schema), as one line of JSON.
    """
    return json.dumps(form.model_json_schema(), ensure_ascii=False)


def form_instructions(form: type[BaseModel]) -> str:
    """The system prompt that asks for the form: what to do, and the exact schema."""
    return (
        "You read messages that customers send to Orbit's support, and fill in a form.\n"
        "Answer with one JSON object that follows this JSON schema, and nothing else: "
        "no explanation and no code fences.\n"
        f"JSON schema: {schema_text(form)}\n"
        "Use null for an unknown value. Never invent an order number."
    )


# ------------------------------------------------------------------ reading the answer


class NotValid(ValueError):
    """An answer that failed a check. The message says what was wrong, in a form that can
    be sent back to the model."""


def find_json(text: str) -> str:
    """Cut the JSON object out of an answer that may have more around it.

    In:  the model's answer, for example 'Sure! ```json\\n{"a": 1}\\n```'.
    Out: the part from the first "{" to the last "}", here '{"a": 1}'.
    Raises NotValid if there is no "{...}" at all.
    """
    # A code fence (```json ... ```) is how chat models were trained to show code. Take
    # what is inside it, if there is one.
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, flags=re.DOTALL)
    if fenced:
        text = fenced.group(1)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end < start:
        raise NotValid("The answer contains no JSON object.")
    return text[start : end + 1]


def explain(error: ValidationError) -> str:
    """Pydantic's list of problems, as short lines that a model (and a person) can act on.

    Example: 'urgency: Input should be 'low', 'normal' or 'high' (you wrote "urgent")'.
    """
    lines = []
    for problem in error.errors():
        where = ".".join(str(part) for part in problem["loc"]) or "the answer"
        wrote = (
            f" (you wrote {json.dumps(problem['input'])})" if problem["type"] != "missing" else ""
        )
        lines.append(f"{where}: {problem['msg']}{wrote}")
    return "; ".join(lines)


def parse(text: str, form: type[BaseModel], tidy: bool, rules=None) -> BaseModel:
    """Check an answer in three layers and turn it into a form object.

    In:  the answer's text; the form class; tidy: True to cut the JSON out of fences and
         words around it first (find_json), False to read the text exactly as it is;
         rules: an optional function that checks the meaning and raises NotValid.
    Out: the filled-in form, for example a SupportTicket. Raises NotValid with the reason.
    """
    if tidy:
        text = find_json(text)
    # Layer 1, syntax: is it JSON at all?
    try:
        data = json.loads(text)
    except json.JSONDecodeError as error:
        raise NotValid(f"The answer is not valid JSON: {error}.") from None
    # Layer 2, the schema: the right fields, with the right types and allowed values?
    # model_validate() also turns the data into a SupportTicket object.
    try:
        value = form.model_validate(data)
    except ValidationError as error:
        raise NotValid(f"The JSON does not fit the form: {explain(error)}.") from None
    # Layer 3, the meaning: rules that no schema can express.
    if rules is not None:
        rules(value)
    return value


# ------------------------------------------------------------------ asking


@dataclass
class Attempt:
    """One try: what the model wrote, what was wrong (None if nothing), and its cost."""

    text: str
    problem: str | None
    seconds: float
    tokens: int


@dataclass
class StructuredReply:
    """The result of ask_structured(): the form, or None, and every attempt on the way."""

    value: BaseModel | None
    attempts: list[Attempt] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.value is not None


def response_format(form: type[BaseModel], mode: Mode) -> dict | None:
    """The "response_format" field of the request, in the shape of OpenAI's API."""
    if mode == "json":
        return {"type": "json_object"}
    if mode == "schema":
        schema = form.model_json_schema()
        return {"type": "json_schema", "json_schema": {"name": form.__name__, "schema": schema}}
    return None


def ask_structured(
    form: type[BaseModel],
    messages: list[dict],
    mode: Mode = "schema",
    max_attempts: int = 3,
    rules: Callable | None = None,
    tidy: bool = True,
    temperature: float = 0,
    max_tokens: int = 300,
    post: Post | None = None,
) -> StructuredReply:
    """Ask the model to answer with a filled-in `form`, check it, and repair it if needed.

    In:  form: the Pydantic class of the answer; messages: the conversation (the system
         prompt with the instructions comes first, see form_instructions); mode: how much
         the server enforces (see Mode); max_attempts: how many tries in all; rules: an extra
         check of the meaning; tidy: cut the JSON out of fences first; temperature and
         max_tokens: as in every chat request; post: the function that sends a request.
    Out: a StructuredReply. Its value is the checked form, or None after max_attempts
         failed tries; its attempts list says what happened on each try.
    """
    post = post or http_post()
    conversation = list(messages)  # a copy: the repairs are added to it, not to `messages`
    reply = StructuredReply(value=None)
    for _ in range(max_attempts):
        body = {"messages": conversation, "temperature": temperature, "max_tokens": max_tokens}
        if response_format(form, mode):
            body["response_format"] = response_format(form, mode)
        start = time.perf_counter()
        answer = post("/v1/chat/completions", body)
        seconds = time.perf_counter() - start
        text = answer["choices"][0]["message"]["content"]
        tokens = answer["usage"]["completion_tokens"]
        try:
            if answer["choices"][0]["finish_reason"] == "length":
                # Cut off at max_tokens: even under constraints the JSON is then unfinished.
                raise NotValid(f"The answer was cut off after {tokens} tokens.")
            reply.value = parse(text, form, tidy, rules)
            reply.attempts.append(Attempt(text, None, seconds, tokens))
            return reply
        except NotValid as problem:
            reply.attempts.append(Attempt(text, str(problem), seconds, tokens))
            # The repair: the model remembers nothing (the server is stateless), so the next
            # request carries the whole conversation, the wrong answer, and what was wrong.
            conversation = conversation + [
                {"role": "assistant", "content": text},
                {
                    "role": "user",
                    "content": f"{problem} Write the whole answer again, corrected: only "
                    "the JSON object.",
                },
            ]
    return reply


# ------------------------------------------------------------------ for support tickets


def ticket_rules(message: str) -> Callable:
    """The rules of meaning for a ticket read from `message`, as a function for `rules`.

    A schema can say "an order number looks like OR-12345". It cannot say "and the customer
    really wrote it". Models sometimes invent a plausible number, which is worse than none.
    """

    def check(ticket: SupportTicket) -> None:
        if ticket.order_id is not None and ticket.order_id not in message:
            raise NotValid(
                f"order_id: {ticket.order_id!r} does not appear in the customer's message. "
                "Use the number exactly as written there, or null."
            )

    return check


def read_ticket(message: str, mode: Mode = "schema", **settings) -> StructuredReply:
    """Read one customer message into a SupportTicket.

    In:  the customer's message; mode and any other settings of ask_structured().
    Out: a StructuredReply whose value is a SupportTicket (or None if every try failed).
    """
    messages = [
        {"role": "system", "content": form_instructions(SupportTicket)},
        {"role": "user", "content": message},
    ]
    return ask_structured(
        SupportTicket, messages, mode=mode, rules=ticket_rules(message), **settings
    )
