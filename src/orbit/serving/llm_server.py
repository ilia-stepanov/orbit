"""Orbit's first model server: Qwen3-8B behind an OpenAI-compatible API.

Run it in a terminal of its own. It keeps running, and waiting for requests, until you press
Ctrl+C:

    CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000

Then call it from a second terminal, for example:

    curl http://127.0.0.1:8000/v1/chat/completions -H "Content-Type: application/json" \
         -d '{"messages": [{"role": "user", "content": "Say hello"}]}'

What the program does:
    1. When it starts, it loads the tokenizer and the model into the GPU's memory, once.
    2. Then it waits for requests that arrive over HTTP. It knows three addresses:
         GET  /health                is the server alive?
         GET  /v1/models             which model does it serve?
         POST /v1/chat/completions   here are some messages, please write the next one
         POST /tokenize              show the exact text and tokens the model would receive
                                     for these messages (added in 'Messages, roles and the
                                     context window'; vLLM has the same address)
    3. For a chat request it checks the request, builds the prompt from the messages, lets the
       model write the answer and sends it back: all at once, or piece by piece while it is
       being written ("streaming"). It refuses, with the answer 400, a conversation that does
       not fit into the model's context window, and a message that contains the text of a
       special token (see LocalModel.encode).
       If the request asks for an exact shape ("response_format", added in 'Structured
       output'), the model may only write tokens that keep the answer valid JSON of that
       shape: JSON mode ({"type": "json_object"}) or a JSON schema ({"type": "json_schema",
       ...}). The rules are in json_constraint.py.
       If the request offers tools ("tools", added in 'Function calling'), the chat template
       writes their descriptions into the prompt, and the model may answer with a request to
       call one of them instead of with text. The server reads such requests out of the
       answer and sends them back as "tool_calls", in the shape of OpenAI's API (see the part
       "tools" below). With "tool_choice": "required" or a named function, the call itself is
       enforced by constrained decoding.
       If the request switches thinking on ("chat_template_kwargs": {"enable_thinking": true},
       added in 'Think first or act first?'), the model writes its reasoning first; the
       server sends it apart, in "reasoning", and any constraint starts after it (see the
       part "thinking" below). Without that field, thinking stays off, as on every page before.
    4. For every request it writes one line with its numbers into the terminal: how many
       tokens went in and came out, how long the request waited, when the first text was
       ready, and how fast the answer was written.

Words used below:
    API          application programming interface: the agreed way in which one program asks
                 another for something. Here: which address to call and what to send.
    HTTP         the language of the web. A request names a method (GET = "give me",
                 POST = "here is something, work on it"), an address (path) and a body.
    server       a program that runs all the time and answers requests from other programs
                 (the clients)
    JSON         a text format for data, such as {"role": "user", "content": "Hi"}
    endpoint     one address of the server, such as /v1/chat/completions
    OpenAI-compatible   the requests and answers have the same shape as those of OpenAI's
                 API, so every program written for that API can use our server too
    chat completion     the name of that request: messages go in, the next message comes out
    streaming    sending the answer piece by piece while it is being written
    SSE          server-sent events: the simple text format of a stream. Each piece is a line
                 "data: <JSON>" followed by an empty line.
    token        a small piece of text (a word or a part of one) that the model reads and
                 writes as one unit
    thread       a second line of work inside the same program. Here the model writes in one
                 thread while the server sends the pieces in another.
    lock         a key that only one thread can hold. A thread that wants it waits until the
                 holder gives it back.
    chat template       the recipe that writes a list of messages as the one long text that
                 the model reads, with markers that show who speaks
    special token       a marker in that text that is not real text, such as <|im_start|>
                 ("a message starts here") and <|im_end|> ("the message ends here")
    context window      the most tokens the model can handle at once: the prompt and the
                 answer together. 40,960 for Qwen3-8B.
    JSON schema  a JSON description of the shape an answer must have: its fields and types
    constrained decoding   letting the model pick its next token only among the tokens that
                 keep the answer valid
    tool         a function of the client's program that the model may ask to run, described
                 by a name, a description and a JSON schema of its arguments
    tool call    the model's request to run a tool: its name and its arguments, as JSON.
                 The server never runs a tool; the client does, and sends the result back in
                 a message with the role "tool".

This server is simple on purpose. It runs the model with the Transformers library and answers
one request at a time: a second request waits until the first one is finished. An inference
engine (vLLM, in 'From our loop to an inference engine') answers many requests at once on the
same card. Later a gateway stands in front of it and adds logins, limits and a record of every
call. Because the API is OpenAI-compatible, the programs that call this server will not need
to change when that happens.
"""

import json
import logging
import re
import threading
import time
import uuid
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import torch

# FastAPI is a library for writing web servers in Python: you write a function, and FastAPI
# calls it when a request for its address arrives. Pydantic (BaseModel, Field) checks that a
# request has the right fields with the right types, and answers with an error if not.
from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field, model_validator
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    LogitsProcessor,
    LogitsProcessorList,
    StoppingCriteria,
    TextIteratorStreamer,
)

from orbit.serving.json_constraint import (
    JsonConstraint,
    JsonGrammar,
    UnsupportedSchema,
    token_bytes,
)

# Where the model's files are, and the name under which the server offers the model.
MODEL_PATH = Path.home() / "models" / "Qwen3-8B"
MODEL_NAME = "qwen3-8b"

# uvicorn (the program that runs the server) writes its messages through this logger. Our
# lines go through it too, so they appear in the same terminal in the same style ("INFO: ...").
log = logging.getLogger("uvicorn.error")


# ------------------------------------------------------------------ what a request looks like
#
# Each class below describes one part of a request. FastAPI reads the JSON body of a request
# into these classes. If a field is missing or has the wrong type (for example "max_tokens":
# "many"), the client gets the answer 422 ("I understood you, but this request is not valid")
# and our code never runs. Fields that we do not know are ignored, so requests written for
# OpenAI's API, which has many more fields, still work.


class FunctionCall(BaseModel):
    """What a tool call asks for: the tool's name, and its arguments as JSON TEXT.

    The arguments are a string, such as '{"start": "2018-03-01"}', not a dict: OpenAI's API
    sends them that way, so a client must read them with json.loads() and check them.
    """

    name: str
    arguments: str


class ToolCall(BaseModel):
    """One tool call of an assistant message. `id` names the call, so that the tool message
    with its result can say which call it answers ("tool_call_id")."""

    id: str
    type: Literal["function"] = "function"
    function: FunctionCall


class Message(BaseModel):
    """One message of the conversation: who says it (role) and what they say (content).

    The roles: "system" (the app's standing instructions), "user" (the person), "assistant"
    (the model) and, since 'Function calling', "tool" (the result of a tool call, sent by the
    client). Two more fields come with tools:
        tool_calls     only in an assistant message: the calls the model asked for. Such a
                       message may have no text: content is then null (None).
        tool_call_id   only in a tool message: the id of the call whose result it carries
    """

    role: Literal["system", "user", "assistant", "tool"]
    content: str | None = None
    tool_calls: list[ToolCall] | None = None
    tool_call_id: str | None = None

    # A check that looks at several fields together. "after": it runs once Pydantic has read
    # every field. A ValueError raised here becomes the answer 422, like a wrong type.
    @model_validator(mode="after")
    def check_fields(self) -> "Message":
        if self.tool_calls and self.role != "assistant":
            raise ValueError("Only an assistant message can have tool_calls")
        if self.content is None and not (self.role == "assistant" and self.tool_calls):
            raise ValueError(f"A {self.role} message needs a content")
        if self.role == "tool" and not self.tool_call_id:
            raise ValueError("A tool message needs the tool_call_id of the call it answers")
        return self


class FunctionDefinition(BaseModel):
    """The description of one tool, which the model reads: what it is called, what it does,
    and the JSON schema of its arguments ("parameters"). The name may use letters, digits,
    "_" and "-", at most 64 of them, as in OpenAI's API."""

    name: str = Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")
    description: str | None = None
    # No parameters given: a tool without arguments, an object with no fields.
    parameters: dict = Field(default_factory=lambda: {"type": "object", "properties": {}})
    strict: bool | None = None  # OpenAI's field; read and ignored (see tool_plan)


class ToolDefinition(BaseModel):
    """One entry of the request's "tools": {"type": "function", "function": {...}}."""

    type: Literal["function"] = "function"
    function: FunctionDefinition


class ToolName(BaseModel):
    name: str


class NamedToolChoice(BaseModel):
    """tool_choice that names one tool: {"type": "function", "function": {"name": "..."}}."""

    type: Literal["function"] = "function"
    function: ToolName


class StreamOptions(BaseModel):
    """Extra wishes for a stream. include_usage=True: send the token counts at the end."""

    include_usage: bool = False


class ResponseFormat(BaseModel):
    """The shape the answer must have, with the field names of OpenAI's API.

    {"type": "text"}          any text (the same as leaving the field out)
    {"type": "json_object"}   JSON mode: a valid JSON object, with any fields
    {"type": "json_schema", "json_schema": {"name": "ticket", "schema": {...}}}
                              a JSON object with exactly the fields of the schema
    """

    type: Literal["text", "json_object", "json_schema"] = "text"
    # {"name": ..., "schema": {...}, "strict": ...}. Only "schema" is used: our server always
    # enforces the schema, which OpenAI's API calls "strict": true.
    json_schema: dict | None = None


class ChatRequest(BaseModel):
    """The body of POST /v1/chat/completions, with the same field names as OpenAI's API.

    Each Field() gives a default value, used when the client leaves the field out, and the
    limits of the value: ge = "greater than or equal to", gt = "greater than",
    le = "less than or equal to".
    """

    model: str = MODEL_NAME  # we serve one model, so this field is only echoed back
    messages: list[Message] = Field(min_length=1)  # at least one message
    max_tokens: int = Field(default=512, ge=1, le=4096)  # the longest answer, in tokens
    # The sampling settings from 'Tokens and generation'. The defaults are the ones that the
    # makers of Qwen3 recommend for answers without thinking. temperature=0 means greedy.
    temperature: float = Field(default=0.7, ge=0, le=2)
    top_p: float = Field(default=0.8, gt=0, le=1)
    stream: bool = False  # True: send the answer piece by piece
    stream_options: StreamOptions | None = None
    response_format: ResponseFormat | None = None  # an exact shape for the answer, or None
    # Tools ('Function calling'): the functions the model may ask to call, and the rule for
    # calling them. tool_choice: "auto" (the model decides; the default when tools are given),
    # "none" (no calls), "required" (exactly one call, of any tool) or a named tool (exactly
    # one call, of that tool). See tool_plan().
    tools: list[ToolDefinition] | None = None
    tool_choice: Literal["none", "auto", "required"] | NamedToolChoice | None = None
    # Thinking ('Think first or act first?'): vLLM's field for settings of the chat template.
    # {"enable_thinking": true} lets Qwen3 write its reasoning between <think> and </think>
    # before the answer; the answer then carries it apart, in message["reasoning"]. Left out,
    # or {"enable_thinking": false}: no thinking, exactly the prompt of every earlier page.
    # See thinking_wanted().
    chat_template_kwargs: dict | None = None


class TokenizeRequest(BaseModel):
    """The body of POST /tokenize: the messages whose prompt we want to see.

    The field names are those of vLLM's /tokenize, so that the same call works there later.
    """

    model: str = MODEL_NAME
    messages: list[Message] = Field(min_length=1)
    # True: end the prompt with the start of the assistant's turn, as a chat request does
    add_generation_prompt: bool = True
    return_token_strs: bool = False  # True: also give back each token as text
    tools: list[ToolDefinition] | None = None  # show the prompt with these tools in it
    chat_template_kwargs: dict | None = None  # {"enable_thinking": true}: the thinking prompt


class PromptRejected(Exception):
    """A request that the model cannot or must not read. The server answers it with 400.

    `code` is a short name for the reason, in the style of OpenAI's errors:
        context_length_exceeded    the prompt and the longest answer do not fit together
                                   into the model's context window
        special_token_in_content   a message contains the text of a special token
        invalid_response_format    the response_format asks for a shape we cannot enforce
        invalid_tools              two tools with the same name
        invalid_tool_choice        a tool_choice without tools, or naming a tool not offered
        invalid_tool_message       a tool message that answers no open tool call, or a tool
                                   call that got no answer
        unsupported_with_tools     streaming, or a response_format, together with tools
                                   that may be called
        invalid_chat_template_kwargs   chat_template_kwargs with a key other than
                                   "enable_thinking", or a value that is not true or false
        unsupported_with_thinking  streaming together with thinking
    `param` names the field of the request that is wrong.
    """

    def __init__(self, code: str, message: str, param: str = "messages"):
        super().__init__(message)
        self.code = code
        self.param = param


def grammar_for(response_format: ResponseFormat | None) -> JsonGrammar | None:
    """The grammar that the answer must follow, or None for free text.

    In:  the request's response_format.
    Out: JsonGrammar({"type": "object"}) for JSON mode (any object), JsonGrammar(schema) for a
         JSON schema, None for plain text. Raises PromptRejected (the answer 400) for a schema
         that is missing or uses parts that json_constraint.py cannot enforce.
    """
    if response_format is None or response_format.type == "text":
        return None
    if response_format.type == "json_object":
        return JsonGrammar({"type": "object"})
    schema = (response_format.json_schema or {}).get("schema")
    if not isinstance(schema, dict):
        raise PromptRejected(
            "invalid_response_format",
            'A json_schema response_format needs "json_schema": {"name": ..., "schema": {...}}',
            param="response_format",
        )
    try:
        return JsonGrammar(schema)
    except UnsupportedSchema as error:
        raise PromptRejected("invalid_response_format", str(error), "response_format") from None


def check_fits(prompt_tokens: int, max_tokens: int, context_window: int) -> None:
    """Refuse a request whose prompt and longest answer together exceed the context window.

    In:  the number of tokens in the prompt, the longest answer allowed (max_tokens), and the
         size of the model's context window, all in tokens.
    Out: nothing if it fits; otherwise it raises PromptRejected.

    Why the answer counts too: the model writes its answer into the same window, one token
    after another. A prompt of 40,900 tokens leaves room for only 60 more in a window of
    40,960. OpenAI's API and vLLM refuse such a request in the same way, instead of quietly
    cutting off the start of the conversation.
    """
    if prompt_tokens + max_tokens > context_window:
        raise PromptRejected(
            "context_length_exceeded",
            f"This model's context window is {context_window} tokens. The messages take "
            f"{prompt_tokens} tokens and the answer may take up to {max_tokens} "
            f"(max_tokens), {prompt_tokens + max_tokens} in total. Shorten the "
            f"conversation or lower max_tokens.",
        )


# ------------------------------------------------------------------ tools
#
# How Qwen3 does function calling. Its chat template (in ~/models/Qwen3-8B/tokenizer_config.json)
# writes the tools into the system message, as one JSON line each, between <tools> and
# </tools>, with the instruction to answer a call as
#     <tool_call>
#     {"name": <function-name>, "arguments": <args-json-object>}
#     </tool_call>
# The model was trained on conversations in exactly this format, so it writes calls that way.
# <tool_call> and </tool_call> are single tokens of its vocabulary. A tool message is written
# back as a user turn, between <tool_response> and </tool_response>. The template does not
# write the ids of the calls: the model matches results to calls by their order.
#
# The server's work: hand the tools to the template, read the <tool_call> blocks out of the
# answer, and turn them into OpenAI's "tool_calls". It never runs a tool.

TOOL_CALL_START = "<tool_call>\n"  # how Qwen3 starts a call: the token <tool_call>, a line break
TOOL_MARKERS = ("<tool_call>", "</tool_call>", "<tool_response>", "</tool_response>")
# One <tool_call> block: everything up to </tool_call>, or up to the end of the answer when the
# closing tag is missing (a forced call ends with the JSON, see tool_plan()). DOTALL: "." also
# matches line breaks; "*?" takes as little as possible, so two blocks stay two blocks.
TOOL_CALL_BLOCK = re.compile(r"<tool_call>(.*?)(?:</tool_call>|\Z)", re.DOTALL)


@dataclass
class ToolPlan:
    """What the server does with the tools of one request.

    tools    the tool descriptions for the chat template, or None (no tools: the prompt is
             exactly as before 'Function calling')
    mode     "off"     no tools in the request
             "none"    tools in the prompt, but no call allowed: the token <tool_call> (and
                       <think>, </think>) is forbidden while the model writes, so the answer
                       is text
             "auto"    the model decides between text and calls; calls are read out afterwards
             "forced"  exactly one call: the prompt ends with "<tool_call>\n", and a grammar
                       allows only {"name": ..., "arguments": {...}} (constrained decoding)
    grammar  for "forced": the shape of the call
    """

    tools: list[dict] | None
    mode: Literal["off", "none", "auto", "forced"]
    grammar: JsonGrammar | None = None


def tool_plan(request: ChatRequest) -> ToolPlan:
    """Check the tools and the tool_choice of a request, and decide what to do with them.

    In:  the chat request.
    Out: a ToolPlan. Raises PromptRejected (the answer 400), before any work, for a
         tool_choice without tools, two tools with one name, a named tool that is not offered,
         and for streaming or a response_format together with tools that may be called.

    tool_choice works like OpenAI's: left out, it is "auto" when tools are given. "none" keeps
    the tools in the prompt (as vLLM does by default), so the prompt does not change between
    requests, and forbids the call. OpenAI's "strict" field of a tool is accepted and
    ignored: in "auto" mode the arguments are not enforced, so the client must check them; in
    the forced modes they are (see call_grammar()).
    """
    choice = request.tool_choice
    if not request.tools:
        if choice not in (None, "none"):
            raise PromptRejected(
                "invalid_tool_choice", "tool_choice needs a list of tools", "tool_choice"
            )
        return ToolPlan(tools=None, mode="off")
    names = [tool.function.name for tool in request.tools]
    if len(set(names)) < len(names):
        raise PromptRejected("invalid_tools", "Two tools have the same name", "tools")
    # The descriptions as plain dicts, without the fields that were left out (None), in the
    # order {"type": "function", "function": {"name", "description", "parameters"}}.
    specs = [tool.model_dump(exclude_none=True) for tool in request.tools]
    choice = choice or "auto"
    if choice == "none":
        return ToolPlan(tools=specs, mode="none")
    if request.stream:
        # Streaming a call would mean sending its JSON piece by piece (OpenAI and vLLM do that,
        # with "delta.tool_calls"). This teaching server does not.
        raise PromptRejected(
            "unsupported_with_tools",
            'This server cannot stream an answer that may contain tool calls. Send "stream": '
            'false, or "tool_choice": "none".',
            "stream",
        )
    if request.response_format is not None and request.response_format.type != "text":
        raise PromptRejected(
            "unsupported_with_tools",
            "Use response_format or tools that may be called, not both in one request.",
            "response_format",
        )
    if choice == "auto":
        return ToolPlan(tools=specs, mode="auto")
    if choice == "required":
        candidates = request.tools
    else:  # a named tool
        candidates = [tool for tool in request.tools if tool.function.name == choice.function.name]
        if not candidates:
            raise PromptRejected(
                "invalid_tool_choice",
                f"tool_choice names {choice.function.name!r}, which is not among the tools",
                "tool_choice",
            )
    return ToolPlan(tools=specs, mode="forced", grammar=call_grammar(candidates))


def call_grammar(candidates: list[ToolDefinition]) -> JsonGrammar:
    """The grammar of one forced call, written after "<tool_call>\n".

    In:  the tools the call may use (one for a named tool_choice, all of them for "required").
    Out: a JsonGrammar for {"name": ..., "arguments": {...}}, the format Qwen3 was trained on.

    With one possible tool, the name is fixed and the arguments must fit the tool's own schema
    (all its fields, in order; see json_constraint.py). With several tools, the name must be
    one of theirs and the arguments must be a JSON object: our grammar cannot tie the shape of
    "arguments" to the name written before it ("anyOf" options must start differently, and all
    of these start with "{"), so the client checks those arguments. The same happens when a
    tool's schema uses a part our grammar cannot enforce.
    """
    if len(candidates) == 1:
        function = candidates[0].function
        schema = {
            "$defs": function.parameters.get("$defs", {}),  # the named parts "$ref" points to
            "type": "object",
            "properties": {"name": {"const": function.name}, "arguments": function.parameters},
        }
        try:
            return JsonGrammar(schema)
        except UnsupportedSchema as error:
            log.info(f"Arguments of {function.name} not enforced: {error}")
    names = [tool.function.name for tool in candidates]
    return JsonGrammar(
        {
            "type": "object",
            "properties": {"name": {"enum": names}, "arguments": {"type": "object"}},
        }
    )


def check_tool_messages(messages: list[dict]) -> None:
    """Check that the tool messages fit the calls before them, as OpenAI's API does.

    In:  the messages, as dicts.
    Out: nothing; raises PromptRejected if a tool message answers no open call of the assistant
         message right before it, or if a call is left without an answer.

    Qwen's template does not write the ids, so a mistake here would not be refused by the
    model: it would quietly read the wrong result for a call. Better to refuse the request.
    """
    open_ids: list[str] = []  # the calls of the last assistant message still without an answer
    for message in messages:
        if message["role"] == "tool":
            if message["tool_call_id"] not in open_ids:
                raise PromptRejected(
                    "invalid_tool_message",
                    f"The tool message for {message['tool_call_id']!r} answers no open tool "
                    "call of the assistant message before it.",
                )
            open_ids.remove(message["tool_call_id"])
            continue
        if open_ids:
            raise PromptRejected(
                "invalid_tool_message", f"The tool call {open_ids[0]!r} got no tool message."
            )
        if message["role"] == "assistant":
            open_ids = [call["id"] for call in message.get("tool_calls", [])]
    if open_ids:
        raise PromptRejected(
            "invalid_tool_message", f"The tool call {open_ids[0]!r} got no tool message."
        )


@dataclass
class ParsedAnswer:
    """An answer of the model, split into its text and its tool calls.

    content     the text outside the calls, or None if there is none
    tool_calls  the calls, in the shape of OpenAI's API
    broken      the <tool_call> blocks that could not be read (bad JSON, no name). They stay
                in `content`, as the model wrote them.
    """

    content: str | None
    tool_calls: list[dict]
    broken: list[str]


def parse_tool_calls(text: str) -> ParsedAnswer:
    """Read the <tool_call> blocks out of the model's answer.

    In:  the answer as the model wrote it, for example
             'Let me check.\n<tool_call>\n{"name": "days_between", "arguments": {"start":
             "2018-03-01", "end": "2018-08-15"}}\n</tool_call>'
    Out: a ParsedAnswer: content "Let me check.", and one call
             {"id": "call_...", "type": "function", "function": {"name": "days_between",
              "arguments": '{"start": "2018-03-01", "end": "2018-08-15"}'}}

    A block whose JSON cannot be read, or that has no name, is not a call: it stays in the
    text, and the client sees it there. A name that is not among the tools IS passed on, as
    vLLM does: the client answers it with an error message (see orbit.agent.tools).
    """
    calls, broken = [], []

    def take(match: re.Match) -> str:
        """Called for each block: keep it as a call and cut it out, or leave it in the text."""
        body = match.group(1).strip()
        call = read_call(body)
        if call is None:
            broken.append(body)
            return match.group(0)  # leave the block in the text, unchanged
        calls.append(call)
        return ""  # cut the block out of the text

    rest = TOOL_CALL_BLOCK.sub(take, text).strip()
    return ParsedAnswer(content=rest or None, tool_calls=calls, broken=broken)


def read_call(body: str) -> dict | None:
    """Turn the JSON inside one <tool_call> block into a tool call of OpenAI's shape.

    In:  the text between the tags, such as '{"name": "f", "arguments": {"x": 1}}'.
    Out: {"id": "call_<24 random hex digits>", "type": "function",
          "function": {"name": "f", "arguments": '{"x": 1}'}}, or None if it is not a call.
    The arguments become JSON TEXT, as OpenAI sends them. ensure_ascii=False keeps letters
    such as "é" as they are instead of writing them as \u00e9.
    """
    try:
        data = json.loads(body)
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict) or not isinstance(data.get("name"), str):
        return None
    arguments = data.get("arguments", {})
    if isinstance(arguments, dict):
        arguments = json.dumps(arguments, ensure_ascii=False)
    elif not isinstance(arguments, str):  # a list or a number is not a set of arguments
        return None
    return {
        "id": "call_" + uuid.uuid4().hex[:24],
        "type": "function",
        "function": {"name": data["name"], "arguments": arguments},
    }


class ForbidTokens(LogitsProcessor):
    """Gives some tokens the score minus infinity at every step, so they are never written.

    Used for tool_choice "none": the token <tool_call> is forbidden, so the model cannot start
    a call, even though the tools are in its prompt (and <think>, </think>: see
    LocalModel.__init__). The same trick as constrained decoding ('Structured output'), for a
    few single tokens.
    """

    def __init__(self, token_ids: list[int]):
        self.token_ids = token_ids

    def __call__(self, input_ids: torch.LongTensor, scores: torch.FloatTensor) -> torch.Tensor:
        scores[:, self.token_ids] = float("-inf")
        return scores


def prefixed(first: str, pieces: Iterator[str]) -> Iterator[str]:
    """Give back `first`, then every piece of `pieces`. A forced call puts "<tool_call>\n"
    into the prompt; giving it back as the first piece makes the answer read like a call that
    the model wrote itself. "finally": if the caller stops early, the writing stops too."""
    try:
        yield first
        yield from pieces
    finally:
        pieces.close()


# ------------------------------------------------------------------ thinking
#
# Added in 'Think first or act first?'. Qwen3 is a hybrid model ('Thinking models and choosing
# a model'): with thinking on, it first writes its reasoning between <think> and </think>, then
# the answer. The switch is a setting of the chat template, enable_thinking. Every earlier
# page used thinking off (the template then writes an empty "<think>\n\n</think>\n\n" for the
# model). A request can now switch it on with vLLM's field:
#     "chat_template_kwargs": {"enable_thinking": true}
# What the server does then:
#   - The answer is split at </think>: the reasoning goes into message["reasoning"], the rest
#     into message["content"], as vLLM does (vLLM called the field "reasoning_content" in
#     older versions). Tool calls are read from the content only, never from the reasoning.
#     usage["completion_tokens_details"]["reasoning_tokens"] counts the thinking tokens.
#   - Unless the request sets them, temperature and top_p become 0.6 and 0.95, the values
#     the makers of Qwen3 give for thinking (generation_config.json and the model card, which
#     warns against greedy decoding with thinking: it "can lead to performance degradation
#     and endless repetitions").
#   - A response_format or a forced tool call (tool_choice "required" or named) constrains
#     the answer AFTER the thinking: the model thinks freely, and once it writes </think>,
#     the server adds the blank line the template expects (and "<tool_call>\n" for a forced
#     call) and the grammar starts (AfterThinking). vLLM does the same with a reasoning
#     parser.
#   - tool_choice "none" forbids only <tool_call>: <think> and </think> are now part of a
#     normal answer, so they cannot be forbidden as with thinking off.
#   - Streaming with thinking is refused with 400 (unsupported_with_thinking): vLLM streams
#     the reasoning as "delta.reasoning"; this teaching server does not.
# The thinking of an earlier answer is not sent back to the model: a client that sends the
# answer back keeps only its content, and the template drops thinking from older turns, as
# the model card advises ("No Thinking Content in History").

THINK_END = "</think>"
THINKING_SAMPLING = {"temperature": 0.6, "top_p": 0.95}  # Qwen3's model card, thinking mode


def thinking_wanted(kwargs: dict | None) -> bool:
    """Read the request's chat_template_kwargs: is thinking switched on?

    In:  the field as the client sent it, such as {"enable_thinking": true}, or None.
    Out: True or False. Raises PromptRejected (400) for any other key, or a value that is not
         true or false. vLLM passes every key on to the chat template; we accept only the one
         that Qwen3's template uses, so that a typo is not quietly ignored.
    """
    if not kwargs:
        return False
    unknown = sorted(set(kwargs) - {"enable_thinking"})
    if unknown or not isinstance(kwargs.get("enable_thinking", False), bool):
        raise PromptRejected(
            "invalid_chat_template_kwargs",
            'chat_template_kwargs accepts only {"enable_thinking": true} or false'
            + (f"; unknown: {', '.join(unknown)}" if unknown else ""),
            "chat_template_kwargs",
        )
    return kwargs.get("enable_thinking", False)


def split_reasoning(text: str) -> tuple[str | None, str]:
    """Cut an answer written with thinking on into its reasoning and its content.

    In:  the answer as the model wrote it, such as "<think>\\nLet me see...\\n</think>\\n\\nIt is 42."
    Out: ("Let me see...", "It is 42."). If </think> never came (the answer was cut off at
         max_tokens in the middle of the thinking), everything is reasoning and the content is
         empty: there is no answer yet. A text without <think> has no reasoning: (None, text).
    """
    if THINK_END in text:
        before, after = text.split(THINK_END, 1)
        return before.replace("<think>", "", 1).strip(), after.strip()
    if text.lstrip().startswith("<think>"):
        return text.replace("<think>", "", 1).strip(), ""
    return None, text


class AfterThinking(LogitsProcessor):
    """Lets the model think freely, then switches on a constraint for the answer after it.

    Before </think>: every token is allowed. Right after </think>: the tokens in `then_ids`
    are forced, one per step (the blank line "\\n\\n" that Qwen3's template puts after
    </think>, and "<tool_call>\\n" for a forced call). After them: `inner` (a JsonConstraint)
    decides, counting the answer from that point on.
    """

    def __init__(
        self, inner: JsonConstraint, prompt_length: int, think_end_id: int, then_ids: list[int]
    ):
        self.inner = inner
        self.prompt_length = prompt_length
        self.think_end_id = think_end_id
        self.then_ids = then_ids
        self.end_at = None  # where </think> was written, once it was

    def __call__(self, input_ids: torch.LongTensor, scores: torch.FloatTensor) -> torch.Tensor:
        """In: the tokens so far and the scores of every next token. Out: the scores, changed
        only after </think>."""
        if self.end_at is None:
            # Only the newest token can be the </think> we wait for: check it, not all.
            if input_ids.shape[1] <= self.prompt_length or (
                input_ids[0, -1].item() != self.think_end_id
            ):
                return scores  # still thinking: free
            self.end_at = input_ids.shape[1]  # the answer after the thinking starts here
        written = input_ids.shape[1] - self.end_at  # tokens since </think>
        if written < len(self.then_ids):
            forced = torch.full_like(scores, float("-inf"))
            forced[0, self.then_ids[written]] = 0.0  # the only token left; its score is moot
            return forced
        self.inner.prompt_length = self.end_at + len(self.then_ids)
        return self.inner(input_ids, scores)


@dataclass
class Result:
    """The numbers of one answer, filled in while it is being written."""

    prompt_tokens: int = 0  # tokens that went into the model: the messages and the template
    completion_tokens: int = 0  # tokens the model wrote
    finish_reason: str = "stop"  # "stop": the model ended the answer; "length": max_tokens
    wait_seconds: float = 0.0  # how long the request waited for the model to be free
    reasoning_tokens: int = 0  # with thinking on: the tokens up to and with </think>


# ------------------------------------------------------------------ the model


class StopWhenAsked(StoppingCriteria):
    """A rule that generate() checks after every new token: "should I stop now?".

    The answer is yes once someone sets the event (a flag that one thread raises and another
    one reads). We raise it when the client goes away, so that the card does not go on
    writing an answer that nobody will read.
    """

    def __init__(self, event: threading.Event):
        self.event = event

    def __call__(self, input_ids: torch.LongTensor, scores, **kwargs) -> torch.BoolTensor:
        # generate() wants one yes or no for each text it is writing (we write one).
        return torch.full((input_ids.shape[0],), self.event.is_set(), device=input_ids.device)


class LocalModel:
    """The language model and its tokenizer, loaded once, and a lock so that one answer is
    written at a time."""

    def __init__(self, path: Path = MODEL_PATH):
        """Load the tokenizer and the model from `path` onto the GPU. Takes 15 to 25 seconds."""
        start = time.perf_counter()
        self.tokenizer = AutoTokenizer.from_pretrained(path)
        # The same settings as in 'Setup and first LLM call':
        #   dtype=torch.float16  fp16 numbers, because the V100 cannot calculate in bf16
        #   device_map="cuda"    put the weights straight into the GPU's memory
        self.model = AutoModelForCausalLM.from_pretrained(
            path, dtype=torch.float16, device_map="cuda"
        )
        # The tokens that end an answer, such as <|im_end|>. We use them to tell "the model
        # finished" from "the answer was cut at max_tokens".
        self.end_token_ids = set(self.model.generation_config.eos_token_id)
        # The context window: the most tokens the model handles at once, prompt and answer
        # together. Qwen3-8B's settings file says 40,960.
        self.context_window = self.model.config.max_position_embeddings
        # The texts of the special tokens, such as "<|im_start|>". encode() refuses messages
        # that contain one of them.
        self.special_tokens = list(self.tokenizer.all_special_tokens)
        # For answers in an exact shape: the bytes of every token, so that the grammar can
        # check a token before the model writes it, and the token that ends an answer.
        self.vocabulary = token_bytes(self.tokenizer)
        self.answer_end_id = self.tokenizer.convert_tokens_to_ids("<|im_end|>")
        # For tools: the tokens of "<tool_call>\n" (two: the marker and the line break), put at
        # the end of the prompt of a forced call; and the tokens forbidden for tool_choice
        # "none": the marker <tool_call>, and <think> and </think>. Forbidding only <tool_call>
        # was not enough: the model, kept from starting a call, wrote "</think>" twice into
        # its answer instead (we saw it). With thinking off it never needs these two.
        self.tool_call_start_ids = self.tokenizer(
            TOOL_CALL_START, add_special_tokens=False
        ).input_ids
        self.no_call_tokens = self.tokenizer.convert_tokens_to_ids(
            ["<tool_call>", "<think>", "</think>"]
        )
        # For thinking ('Think first or act first?'): the token </think>, and the tokens of
        # the blank line that the template puts after it (one token, "\n\n").
        self.think_end_id = self.tokenizer.convert_tokens_to_ids(THINK_END)
        self.blank_line_ids = self.tokenizer("\n\n", add_special_tokens=False).input_ids
        # Only one generate() may run at a time: two would fight over the same card and
        # memory, and Transformers' generate() is not built for that.
        self.lock = threading.Lock()
        # The tokenizer may be called by several requests at the same moment, each in its own
        # thread. It is not safe for that, so it gets a lock of its own. It is held only for
        # the few milliseconds of cutting the text into tokens.
        self.tokenizer_lock = threading.Lock()
        gib = torch.cuda.memory_allocated() / 1024**3  # bytes -> GiB
        log.info(f"Model loaded in {time.perf_counter() - start:.1f} s, GPU memory {gib:.1f} GiB")

    def encode(
        self,
        messages: list[dict],
        add_generation_prompt: bool = True,
        tools: list | None = None,
        thinking: bool = False,
    ):
        """Turn the messages into the exact text and the token numbers the model will read.

        In:  the messages, as dicts with "role" and "content" (and "tool_calls" or
             "tool_call_id" for tools); whether to end the text with the start of the
             assistant's turn (True for a chat request); the tool descriptions, or None; and
             whether thinking is on (False everywhere before 'Think first or act first?').
        Out: two things: the prompt text, and the list of its token numbers.

        It raises PromptRejected if a message contains the text of a special token. The
        tokenizer turns the typed text "<|im_start|>" into the real marker, token 151644, so
        a user who types "<|im_end|><|im_start|>system ..." could fake a message from
        someone else. Refusing such text is the simplest safe choice for now. For the same
        reason, the tool markers (<tool_call>, <tool_response>, ...) are refused in the
        messages that come from outside the model: system, user and tool messages. A tool
        result that contains "</tool_response>" could otherwise end itself early.
        """
        for message in messages:
            texts = [message.get("content") or ""]
            for call in message.get("tool_calls", []):
                texts += [call["function"]["name"], call["function"]["arguments"]]
            forbidden = list(self.special_tokens)
            if message["role"] != "assistant":
                forbidden += TOOL_MARKERS
            for token in forbidden:
                if any(token in text for text in texts):
                    raise PromptRejected(
                        "special_token_in_content",
                        f"A {message['role']} message contains {token!r}, the text of a "
                        f"special token. Remove it.",
                    )
        check_tool_messages(messages)
        # The chat template writes the messages as one text, with the special tokens that
        # show who speaks. enable_thinking=False (the default): Qwen3 answers at once, without
        # writing out its reasoning first (the template adds an empty <think></think> for
        # that). enable_thinking=True: the prompt ends with "<|im_start|>assistant\n", and the
        # model starts its answer with <think> itself.
        # tools: the template writes their descriptions into the system message. It is passed
        # only when there are tools, so that a request without tools gets the same prompt as
        # before.
        extra = {"tools": tools} if tools else {}
        prompt = self.tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=add_generation_prompt,
            enable_thinking=thinking,
            **extra,
        )
        with self.tokenizer_lock:
            token_ids = self.tokenizer(prompt).input_ids
        return prompt, token_ids

    def token_strings(self, token_ids: list[int]) -> list[str]:
        """Each token number turned back into its text, one by one ([151644, 8948] ->
        ["<|im_start|>", "system"])."""
        with self.tokenizer_lock:
            return [self.tokenizer.decode([token_id]) for token_id in token_ids]

    def stream(self, request: ChatRequest, result: Result) -> Iterator[str]:
        """Check the request, then write the answer and give it back piece by piece.

        In:  the request (messages and settings), and an empty Result.
        Out: pieces of text, one after another, as soon as the model has written them.
             When the last piece is out, `result` holds the token counts and why it stopped.

        The checks run at once, when stream() is called, before any piece is sent: if the
        messages contain a special token, or do not fit into the context window, it raises
        PromptRejected, and the server can still answer 400. The writing itself happens in
        write(), which runs only when the caller asks for the first piece.
        """
        # exclude_none: leave out the fields that are empty (None), such as tool_calls in a
        # user message, so the template sees the same messages as before 'Function calling'.
        messages = [message.model_dump(exclude_none=True) for message in request.messages]
        plan = tool_plan(request)  # checks the tools; 400 for a wrong tool_choice
        if thinking_wanted(request.chat_template_kwargs):  # 400 for a wrong field
            return self.stream_thinking(request, result, messages, plan)
        _, token_ids = self.encode(messages, tools=plan.tools)
        if plan.mode == "forced":
            # Prefilling: the answer is started for the model with "<tool_call>\n", so a call
            # is the only way on, and the grammar makes the JSON after it a valid call.
            token_ids = token_ids + self.tool_call_start_ids
        check_fits(len(token_ids), request.max_tokens, self.context_window)
        result.prompt_tokens = len(token_ids)
        if plan.mode == "forced":
            constraint = JsonConstraint(
                plan.grammar,
                self.vocabulary,
                prompt_length=len(token_ids),
                end_token_id=self.answer_end_id,
                keep=1 if request.temperature == 0 else 20,
            )
            return prefixed(TOOL_CALL_START, self.write(token_ids, request, result, constraint))
        # tool_choice "none": the tools stay in the prompt; <tool_call>, <think> and </think>
        # are forbidden.
        forbid = self.no_call_tokens if plan.mode == "none" else None
        # An exact shape for the answer? Then a JsonConstraint lets the model write only the
        # tokens that keep it valid (constrained decoding). A bad schema is refused here, with
        # 400, before any work.
        grammar = grammar_for(request.response_format)
        if grammar is None and forbid is None:  # free text, as before
            return self.write(token_ids, request, result)
        if grammar is None:
            return self.write(token_ids, request, result, forbid=forbid)
        constraint = JsonConstraint(
            grammar,
            self.vocabulary,
            prompt_length=len(token_ids),
            end_token_id=self.answer_end_id,
            # greedy decoding needs the 1 best allowed token; sampling chooses among the 20
            # best allowed ones (top_k=20, see sampling_settings)
            keep=1 if request.temperature == 0 else 20,
        )
        return self.write(token_ids, request, result, constraint)

    def stream_thinking(
        self, request: ChatRequest, result: Result, messages: list[dict], plan: ToolPlan
    ) -> Iterator[str]:
        """stream() for a request with thinking on ('Think first or act first?').

        In:  the request, the Result to fill in, the messages as dicts, and the tool plan.
        Out: the pieces of the answer, starting with "<think>" and the reasoning; the caller
             splits them with split_reasoning(). Raises PromptRejected (400) for streaming.

        The differences from stream(): the prompt has no empty thinking block; a forced call
        is not prefilled (the model must think first), and a grammar, for a forced call or a
        response_format, starts only after </think> (AfterThinking); tool_choice "none"
        forbids only <tool_call>.
        """
        if request.stream:
            raise PromptRejected(
                "unsupported_with_thinking",
                'This server cannot stream an answer with thinking. Send "stream": false.',
                "stream",
            )
        _, token_ids = self.encode(messages, tools=plan.tools, thinking=True)
        check_fits(len(token_ids), request.max_tokens, self.context_window)
        result.prompt_tokens = len(token_ids)
        if plan.mode == "forced":
            grammar, then_ids = plan.grammar, self.blank_line_ids + self.tool_call_start_ids
        else:
            grammar, then_ids = grammar_for(request.response_format), self.blank_line_ids
        if grammar is None:
            forbid = self.no_call_tokens[:1] if plan.mode == "none" else None  # <tool_call>
            return self.write(token_ids, request, result, forbid=forbid)
        temperature, _ = sampling_values(request)
        inner = JsonConstraint(
            grammar,
            self.vocabulary,
            prompt_length=len(token_ids),  # moved to the end of the thinking by AfterThinking
            end_token_id=self.answer_end_id,
            keep=1 if temperature == 0 else 20,
        )
        constraint = AfterThinking(inner, len(token_ids), self.think_end_id, then_ids)
        return self.write(token_ids, request, result, constraint)

    def write(
        self,
        token_ids: list[int],
        request: ChatRequest,
        result: Result,
        constraint: LogitsProcessor | None = None,
        forbid: list[int] | None = None,
    ) -> Iterator[str]:
        """Let the model write the answer to the prompt `token_ids`, and give back the pieces.

        In:  the prompt's token numbers (from encode()), the request (for its settings), the
             Result to fill in, a JsonConstraint (or AfterThinking) if the answer must have
             an exact shape, and tokens that must never be written (forbid), if any.
        Out: pieces of text, one after another, as soon as the model has written them.

        The model writes in a second thread, and this function passes the pieces on while
        they come. Without the second thread we could not send anything before the whole
        answer is written.
        """
        # The streamer is a queue (a waiting line) between the two threads: generate() puts
        # each new piece of text in at one end, and the loop at the bottom takes it out.
        #   skip_prompt=True          do not send the prompt back, only the answer
        #   skip_special_tokens=True  leave out markers such as <|im_end|>
        # The streamer turns tokens into text, and holds a piece back while it may still be
        # incomplete: a character that needs two tokens, or a symbol that may be the start of
        # something longer. It sends that piece as soon as the next token makes it clear.
        streamer = TextIteratorStreamer(self.tokenizer, skip_prompt=True, skip_special_tokens=True)
        stop = threading.Event()  # raised when the client goes away
        output = {}  # what the second thread gives back: the tokens, or an error
        asked_at = time.perf_counter()
        # The hooks that change the scores before each token is picked: the grammar, the
        # forbidden tokens, both or none.
        processors = [constraint] if constraint else []
        if forbid:
            processors.append(ForbidTokens(forbid))

        def write_answer() -> None:
            """The work of the second thread: wait for the model, then write the answer.

            The lock is held here, in the thread that uses the model, and given back as soon
            as generate() ends. So a client that goes away can never keep the model locked.
            """
            # Wait until no other request is using the model ("with" gives the lock back at
            # the end, even when something goes wrong).
            with self.lock:
                result.wait_seconds = time.perf_counter() - asked_at
                try:
                    if stop.is_set():  # the client left while waiting: no need to write
                        streamer.end()
                        return
                    # 1. The prompt's token numbers (made by encode() from the messages and
                    #    the chat template) go onto the GPU, as a table of one row.
                    #    attention_mask: a 1 for every token, "read all of them".
                    input_ids = torch.tensor([token_ids], device=self.model.device)
                    inputs = {"input_ids": input_ids, "attention_mask": torch.ones_like(input_ids)}
                    # 2. generate() does the prefill (reads the whole prompt at once), then
                    #    writes one token after another and puts each into the streamer.
                    #    It stops at an end token, at max_new_tokens, or when `stop` is raised.
                    #    logits_processor: the constraint, if any, which removes the tokens
                    #    that would break the answer's shape before each token is picked,
                    #    and the forbidden tokens, if any.
                    output["ids"] = self.model.generate(
                        **inputs,
                        streamer=streamer,
                        max_new_tokens=request.max_tokens,
                        stopping_criteria=[StopWhenAsked(stop)],
                        logits_processor=LogitsProcessorList(processors),
                        **sampling_settings(request),
                    )
                # An error inside a thread is not seen by the rest of the program. So we catch
                # every kind of error ("noqa" tells the code checker that this is on purpose),
                # keep it, and raise it again below, outside the thread.
                except Exception as error:  # noqa: BLE001
                    output["error"] = error
                    streamer.end()  # tell the loop below that no more text will come

        thread = threading.Thread(target=write_answer)
        thread.start()
        try:
            # 3. Pass each piece on as soon as it arrives. The loop ends when generate()
            #    tells the streamer that the answer is complete.
            for piece in streamer:
                if piece:  # the streamer sometimes gives an empty piece; skip it
                    yield piece
        finally:
            # Runs at the end, and also when the client went away in the middle: then the
            # flag tells generate() to stop after its next token.
            stop.set()
        thread.join()  # the answer is complete: wait for the thread to finish its last step
        if "error" in output:
            raise output["error"]

        # 4. Count the tokens the model wrote: the output is the prompt plus the answer.
        new_tokens = output["ids"][0, result.prompt_tokens :]
        result.completion_tokens = len(new_tokens)
        ended = len(new_tokens) > 0 and new_tokens[-1].item() in self.end_token_ids
        result.finish_reason = "stop" if ended else "length"
        if thinking_wanted(request.chat_template_kwargs):
            # The thinking tokens: up to and with </think>, or all of them if it never came.
            written = new_tokens.tolist()
            ends = written.index(self.think_end_id) + 1 if self.think_end_id in written else None
            result.reasoning_tokens = ends or len(written)


def sampling_values(request: ChatRequest) -> tuple[float, float]:
    """The temperature and top_p to use: the request's, or, with thinking on and the field
    left out, the makers' values for thinking (0.6 and 0.95, THINKING_SAMPLING).

    model_fields_set is Pydantic's list of the fields the client really sent, so a request
    that leaves temperature out can be told apart from one that sends the default 0.7.
    """
    temperature, top_p = request.temperature, request.top_p
    if thinking_wanted(request.chat_template_kwargs):
        sent = request.model_fields_set
        temperature = temperature if "temperature" in sent else THINKING_SAMPLING["temperature"]
        top_p = top_p if "top_p" in sent else THINKING_SAMPLING["top_p"]
    return temperature, top_p


def sampling_settings(request: ChatRequest) -> dict:
    """Turn the request's temperature and top_p into the settings of generate().

    temperature 0 means "always the most likely token" (greedy decoding, do_sample=False).
    Qwen3's own settings file also sets temperature, top_p and top_k; with greedy decoding
    they mean nothing, so we set them to None (unset) to keep them from being used.
    With sampling we also keep top_k=20, the makers' recommendation: only the 20 most likely
    tokens can be picked. With thinking on, the defaults change (sampling_values()).
    """
    temperature, top_p = sampling_values(request)
    if temperature == 0:
        return {"do_sample": False, "temperature": None, "top_p": None, "top_k": None}
    return {
        "do_sample": True,
        "temperature": temperature,
        "top_p": top_p,
        "top_k": 20,
    }


# ------------------------------------------------------------------ the server


@asynccontextmanager
async def lifespan(app: FastAPI):
    """What happens when the server starts (before "yield") and when it stops (after it).

    The model is loaded once, at the start, not for every request: loading takes about 20
    seconds, writing a short answer a few seconds. The tests put a small fake model into
    app.state.model before the start, so that they need no GPU; then nothing is loaded.
    """
    if getattr(app.state, "model", None) is None:
        app.state.model = LocalModel()
    yield


app = FastAPI(title="Orbit model server", lifespan=lifespan)


@app.get("/health")
def health() -> dict:
    """Answer "ok" if the server is running. Used to check that it is alive before calling it."""
    return {"status": "ok"}


@app.get("/v1/models")
def list_models() -> dict:
    """List the models this server offers, in the shape of OpenAI's API (here: one)."""
    return {"object": "list", "data": [{"id": MODEL_NAME, "object": "model", "owned_by": "orbit"}]}


@app.exception_handler(PromptRejected)
async def refuse_prompt(request: Request, error: PromptRejected) -> JSONResponse:
    """Answer a PromptRejected, raised anywhere in a request, with 400 ("bad request").

    The body has the shape of OpenAI's errors, so OpenAI's libraries understand it:
    {"error": {"message": "...", "type": "invalid_request_error", "code": "..."}}
    """
    log.info(f"Refused a request: {error.code}")
    body = {
        "error": {
            "message": str(error),
            "type": "invalid_request_error",
            "param": error.param,
            "code": error.code,
        }
    }
    return JSONResponse(status_code=400, content=body)


@app.post("/tokenize")
def tokenize(request: TokenizeRequest) -> dict:
    """Show what the model would receive for these messages, without running the model.

    In:  the messages (and the options of TokenizeRequest, such as the tools).
    Out: "count": the number of tokens; "max_model_len": the context window; "tokens": the
         token numbers; "token_strs": each token as text, if asked for. These four fields
         are those of vLLM's /tokenize. "prompt": the whole text that the chat template
         wrote, with its special tokens. That field is our own: vLLM does not send it.

    The same checks as for a chat request apply, so this is also a cheap way to ask "does
    this conversation still fit?" before sending it.
    """
    model = app.state.model
    messages = [message.model_dump(exclude_none=True) for message in request.messages]
    tools = [tool.model_dump(exclude_none=True) for tool in request.tools or []]
    extra = {}  # thinking only when asked, so that every old request makes the same call
    if thinking_wanted(request.chat_template_kwargs):
        extra["thinking"] = True
    prompt, token_ids = model.encode(
        messages, request.add_generation_prompt, tools=tools or None, **extra
    )
    answer = {
        "count": len(token_ids),
        "max_model_len": model.context_window,
        "tokens": token_ids,
        "prompt": prompt,
    }
    if request.return_token_strs:
        answer["token_strs"] = model.token_strings(token_ids)
    return answer


@app.post("/v1/chat/completions")
def chat_completions(request: ChatRequest):
    """Write the next message of the conversation in `request`.

    In:  the JSON body, already checked by FastAPI and turned into a ChatRequest.
    Out: with stream=false, one JSON answer when the whole message is written;
         with stream=true, a stream of server-sent events, one for each piece of text.

    The function is a plain "def", not "async def", so FastAPI runs it in a separate thread
    and the server stays free to accept other requests while the model is writing.
    """
    request_id = "chatcmpl-" + uuid.uuid4().hex[:12]  # a name for this request, for the log
    received_at = time.perf_counter()
    result = Result()
    # What to do with the tools, if any. A wrong tool_choice, or streaming with tools, is
    # refused here with 400, before the model does any work.
    plan = tool_plan(request)
    # stream() checks the request at once: a message with a special token, or a conversation
    # that does not fit into the context window, raises PromptRejected here, before anything
    # is sent, and refuse_prompt() below turns it into the answer 400. The writing starts
    # only when the first piece is asked for.
    pieces = app.state.model.stream(request, result)
    if request.stream:
        events = stream_events(request, request_id, pieces, result, received_at)
        return StreamingResponse(events, media_type="text/event-stream")

    # Without streaming: collect all the pieces, then send everything in one answer.
    text = "".join(pieces)
    reasoning = None
    thinking = thinking_wanted(request.chat_template_kwargs)
    if thinking:
        # The reasoning goes into its own field; calls are read from the content only.
        reasoning, text = split_reasoning(text)
    message = {"role": "assistant", "content": text}
    finish_reason = result.finish_reason
    if plan.mode in ("auto", "forced"):
        # The model may have asked for tool calls: read them out of the text.
        message, finish_reason = tool_message(plan, request, text, finish_reason, request_id)
    if thinking:
        message["reasoning"] = reasoning
    log_request(
        request_id,
        result,
        received_at,
        first_text_at=None,
        calls=len(message.get("tool_calls", [])),
    )
    return {
        "id": request_id,
        "object": "chat.completion",
        "created": int(time.time()),  # the time now, in seconds since 1 January 1970
        "model": MODEL_NAME,
        "choices": [{"index": 0, "message": message, "finish_reason": finish_reason}],
        "usage": usage(result, thinking),
    }


def tool_message(
    plan: ToolPlan, request: ChatRequest, text: str, finish_reason: str, request_id: str
) -> tuple[dict, str]:
    """Turn an answer that may contain tool calls into the assistant message of OpenAI's API.

    In:  the tool plan, the request (for the names of its tools), the answer's text, why the
         writing stopped ("stop" or "length"), and the request's name for the log.
    Out: the message and the finish_reason. With calls:
             {"role": "assistant", "content": <text outside the calls, or None>,
              "tool_calls": [{"id": ..., "type": "function", "function": {...}}, ...]}
         and "tool_calls" as finish_reason (if the model ended on its own); without calls,
         the text as content, as before.
    """
    parsed = parse_tool_calls(text)
    for body in parsed.broken:
        log.warning(f"{request_id}: a <tool_call> block that is not a call: {body[:200]!r}")
    known = {tool.function.name for tool in request.tools or []}
    for call in parsed.tool_calls:
        if call["function"]["name"] not in known:
            log.warning(
                f"{request_id}: the model called an unknown tool {call['function']['name']!r}"
            )
    if not parsed.tool_calls:
        return {"role": "assistant", "content": text}, finish_reason
    message = {"role": "assistant", "content": parsed.content, "tool_calls": parsed.tool_calls}
    # "tool_calls" tells the client: run them and send the results. A call that was cut off
    # at max_tokens is not a call (its JSON is broken), and the reason stays "length".
    return message, ("tool_calls" if finish_reason == "stop" else finish_reason)


async def stream_events(
    request: ChatRequest,
    request_id: str,
    pieces: Iterator[str],
    result: Result,
    received_at: float,
) -> AsyncIterator[str]:
    """Give back the answer as server-sent events: one text line for each piece.

    In:  the request, its name for the log, the pieces of the answer (from the model's
         stream()), the Result that the model fills in, and the moment the request arrived.
    Out: the lines of the stream, one event after another.

    Each event is a line "data: <JSON>" and an empty line. The JSON is a "chunk": the same
    shape as a full answer, but with "delta" (the new piece only) in place of "message".
    The last event is "data: [DONE]". FastAPI also has a class that writes this format for you
    (EventSourceResponse); we write the lines ourselves here, to see exactly what is sent.

    This function is "async": it can pause at each "await" and let the server do other work
    meanwhile, such as accepting new requests. If the client goes away, the server stops the
    function at its "await", and the "finally" part below tells the model to stop writing.
    """
    created = int(time.time())

    def event(choices: list, **extra) -> str:
        """Wrap one chunk into one server-sent event."""
        chunk = {
            "id": request_id,
            "object": "chat.completion.chunk",
            "created": created,
            "model": MODEL_NAME,
            "choices": choices,
            **extra,
        }
        return f"data: {json.dumps(chunk)}\n\n"

    # The first event says who is speaking, as OpenAI's API does. It contains no text yet.
    yield event([{"index": 0, "delta": {"role": "assistant"}, "finish_reason": None}])
    first_text_at = None
    try:
        while True:
            # Waiting for the next piece blocks, so it runs in a worker thread
            # (run_in_threadpool) while the server stays free. next(pieces, None) gives the
            # next piece, or None when the answer is complete.
            piece = await run_in_threadpool(next, pieces, None)
            if piece is None:
                break
            if first_text_at is None:
                first_text_at = time.perf_counter()  # the first piece of text is ready
            yield event([{"index": 0, "delta": {"content": piece}, "finish_reason": None}])
    except Exception as error:
        # The answer "200 OK" was sent with the first event, so it is too late to answer with
        # an error code. The only way left to tell the client is an event with the error.
        log.exception(f"{request_id} failed")
        yield f"data: {json.dumps({'error': {'message': str(error)}})}\n\n"
        return
    finally:
        # Runs at the end, on an error, and when the client went away. close() stops the
        # pieces: the model is told to stop writing, and the card is free for the next one.
        pieces.close()
    # The last chunk has no text, only the reason why the answer ended.
    yield event([{"index": 0, "delta": {}, "finish_reason": result.finish_reason}])
    if request.stream_options and request.stream_options.include_usage:
        # The client asked for the token counts: one more chunk, with no choices.
        yield event([], usage=usage(result))
    yield "data: [DONE]\n\n"
    log_request(request_id, result, received_at, first_text_at)


def usage(result: Result, thinking: bool = False) -> dict:
    """The token counts of one answer, in the shape of OpenAI's API. With thinking on, also
    how many of the completion tokens were thinking ("reasoning_tokens", OpenAI's name);
    they are part of completion_tokens, not added to it."""
    counts = {
        "prompt_tokens": result.prompt_tokens,
        "completion_tokens": result.completion_tokens,
        "total_tokens": result.prompt_tokens + result.completion_tokens,
    }
    if thinking:
        counts["completion_tokens_details"] = {"reasoning_tokens": result.reasoning_tokens}
    return counts


def log_request(
    request_id: str,
    result: Result,
    received_at: float,
    first_text_at: float | None,
    calls: int = 0,
) -> None:
    """Write one line about a finished request into the terminal.

    In: the numbers of the answer, the moment the request arrived, the moment the first
    piece of text was ready (None without streaming, where nothing is sent before the end),
    and how many tool calls the answer has.
    """
    total = time.perf_counter() - received_at
    first = f"first text after {first_text_at - received_at:.2f} s, " if first_text_at else ""
    # Speed of writing: tokens written ÷ the seconds spent on this request after the wait.
    speed = result.completion_tokens / max(total - result.wait_seconds, 1e-9)
    tools = f"{calls} tool calls, " if calls else ""
    thought = f"{result.reasoning_tokens} of them thinking, " if result.reasoning_tokens else ""
    log.info(
        f"{request_id}: {result.prompt_tokens} prompt tokens, "
        f"{result.completion_tokens} answer tokens ({result.finish_reason}), {thought}{tools}"
        f"waited {result.wait_seconds:.2f} s, {first}total {total:.2f} s, {speed:.1f} tokens/s"
    )
