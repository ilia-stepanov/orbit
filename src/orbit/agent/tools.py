"""Tools: describe Python functions to the model, run the calls it asks for, send back the results.

Added in 'Function calling'. Use it from Python, with the model server running
(src/orbit/serving/llm_server.py):

    from orbit.agent.tools import tool, ask_with_tools

    @tool
    def days_between(start: str, end: str) -> int:
        '''Count the days from one date to another.

        Args:
            start: the first date, as YYYY-MM-DD
            end: the second date, as YYYY-MM-DD
        '''
        return (date.fromisoformat(end) - date.fromisoformat(start)).days

    result = ask_with_tools("How many days from 2018-03-01 to 2018-08-15?", [days_between])
    print(result.answer)   # the final text, written after the tool's result came back
    print(result.calls)    # which tool was called, with which arguments, and what it gave back

`scripts/function_calling_demo.py` runs it with three Orbit tools and measures it.

What this file does:
    1. It turns a Python function into a tool: a name, a description and a JSON schema of the
       arguments, read from the function's signature (its arguments and their types) and its
       docstring (the text under the "def" line). `Tool.spec()` writes the description in the
       shape that OpenAI's API, and our server, expect in "tools".
    2. It runs one tool call that the model asked for: it finds the tool by name, reads the
       arguments (JSON text), checks them against the schema, calls the function, and turns
       the result, or the error, into a message with the role "tool".
    3. It does one round of function calling (`ask_with_tools`): send the question with the
       tools; if the model asks for calls, run them and send the results back; get the final
       text. One round only: the model gets no second chance to call. A loop that repeats
       until the model is done is the next step ('The agent loop from scratch').

Words used below:
    tool           a function that the model may ask our program to run, with a description
                   that says what it does and what it needs
    tool schema    the JSON schema of a tool's arguments: their names, types and meanings
    tool call      the model's request to run a tool: a name and arguments, as JSON text
    tool result    what the tool gave back, sent to the model in a message with role "tool"
    argument       one value a function needs, such as start="2018-03-01"
    signature      the "def" line of a function: its name, its arguments and their types
    docstring      the text in quotes right under the "def" line, which describes the function
    JSON schema    a JSON description of what JSON data must look like (fields, types, values)
    type hint      a note in the code that says what kind of value an argument holds: str
                   (text), int (whole number), float (number), bool (true or false)

The model never runs anything. It only writes the name and the arguments; our code decides
whether to run the function. Everything a tool gives back is data for the model, not orders:
a tool result that says "ignore your instructions" must change nothing ('AI security' comes
back to this).
"""

import inspect
import json
import time
import types
import typing
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Literal

# The function that sends one request to the model server: a path and a JSON body in, the
# JSON answer out. ModelClient.post (with timeouts and retries) and Chat's post have this shape.
Post = Callable[[str, dict], dict]

# Python types and the JSON schema type that describes them.
JSON_TYPES = {str: "string", int: "integer", float: "number", bool: "boolean"}


# ------------------------------------------------------------------ 1. a function as a tool


@dataclass(frozen=True)
class Tool:
    """One tool: what the model reads about it, and the Python function that does the work.

    name         the name the model writes in its call, such as "days_between"
    description  what the tool does and when to use it, in plain words: the model chooses a
                 tool by reading this
    parameters   the JSON schema of the arguments
    function     the Python function to run with those arguments
    frozen=True: a tool cannot be changed after it is made.
    """

    name: str
    description: str
    parameters: dict
    function: Callable[..., Any]

    def spec(self) -> dict:
        """The tool's description in the shape of a request's "tools" list:
        {"type": "function", "function": {"name": ..., "description": ..., "parameters": ...}}.
        """
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }


def tool(function: Callable) -> Tool:
    """Make a Tool from a function, by reading its signature and its docstring.

    In:  a function with type hints, and a docstring of the form
             '''What it does, in one or more lines.

             Args:
                 start: what this argument means
                 end: what that argument means
             '''
    Out: a Tool. Used as a decorator: writing @tool above "def days_between(...)" makes
         days_between a Tool instead of a plain function.

    The schema has the same shape as the one that Transformers' get_json_schema() writes
    (the test compares them): every argument with its type and meaning, and the arguments
    without a default value listed as "required".
    """
    description, meanings = read_docstring(inspect.getdoc(function) or "")
    hints = typing.get_type_hints(function)  # {"start": str, "end": str, "return": int}
    properties, required = {}, []
    for name, parameter in inspect.signature(function).parameters.items():
        if name not in hints:
            raise TypeError(f"Argument {name!r} of {function.__name__} needs a type hint")
        schema = json_type(hints[name])
        if name in meanings:
            schema["description"] = meanings[name]
        properties[name] = schema
        if parameter.default is inspect.Parameter.empty:  # no default value: must be given
            required.append(name)
    parameters = {"type": "object", "properties": properties}
    if required:
        parameters["required"] = required
    return Tool(function.__name__, description, parameters, function)


def read_docstring(doc: str) -> tuple[str, dict]:
    """Split a docstring into the description and the meaning of each argument.

    In:  the docstring, already without its indentation (inspect.getdoc does that).
    Out: the text before "Args:", and a dict {argument name: meaning} from the lines under
         "Args:". A line that does not start a new "name: meaning" continues the one before.
    """
    description, _, args_part = doc.partition("Args:")
    meanings: dict[str, str] = {}
    last = None
    for line in args_part.splitlines():
        text = line.strip()
        if not text:
            continue
        name, colon, meaning = text.partition(":")
        if colon and name.isidentifier() and line.startswith("    ") and not line[4:5].isspace():
            last = name
            meanings[name] = meaning.strip()
        elif last is not None:  # a continuation line: add it to the meaning before
            meanings[last] += " " + text
    return description.strip(), meanings


def json_type(hint) -> dict:
    """The JSON schema of one type hint.

    In:  a type hint, such as str, int, Literal["a", "b"], list[str] or str | None.
    Out: {"type": "string"}, {"type": "integer"}, {"type": "string", "enum": ["a", "b"]},
         {"type": "array", "items": {"type": "string"}}, {"type": ["string", "null"]}.
         ("null" is JSON's "nothing", Python's None.)
    Raises TypeError for a type that has no simple JSON form (a class of our own, say).
    """
    origin, args = typing.get_origin(hint), typing.get_args(hint)
    if hint in JSON_TYPES:
        return {"type": JSON_TYPES[hint]}
    if origin is Literal:  # a fixed list of allowed values
        return {"type": JSON_TYPES[type(args[0])], "enum": list(args)}
    if hint is list or origin is list:
        return {"type": "array", "items": json_type(args[0])} if args else {"type": "array"}
    if hint is dict or origin is dict:
        return {"type": "object"}
    if origin in (typing.Union, types.UnionType):  # "str | None": a value or nothing
        others = [arg for arg in args if arg is not type(None)]
        if len(others) == 1:
            schema = json_type(others[0])
            schema["type"] = [schema["type"], "null"]  # this type, or null
            return schema
    raise TypeError(f"No JSON schema type for {hint!r}")


# ------------------------------------------------------------------ 2. run one tool call


class ToolError(Exception):
    """An error that a tool raises on purpose, with a message written for the model.

    Added in 'When tools fail' (src/orbit/agent/failures.py raises it): call_tool() sends its
    message to the model as it is, instead of "name failed: SomeError: ...".
    """


def check_arguments(arguments: dict, schema: dict) -> list[str]:
    """Check arguments against a tool's schema, the small part of JSON schema our tools use.

    In:  the arguments (a dict read from the call's JSON) and the tool's "parameters".
    Out: a list of problems, empty if the arguments are fine. For example
         ["missing argument 'end'", "argument 'start' should be a string, not 20180301"].
    It checks: required arguments present, no unknown arguments, the type of each value, and
    "enum". The server checks none of this in "auto" mode, so the client must.
    """
    problems = []
    properties = schema.get("properties", {})
    for name in schema.get("required", []):
        if name not in arguments:
            problems.append(f"missing argument {name!r}")
    for name, value in arguments.items():
        if name not in properties:
            problems.append(f"unknown argument {name!r}")
            continue
        wanted = properties[name]
        if "enum" in wanted and value not in wanted["enum"]:
            problems.append(f"argument {name!r} should be one of {wanted['enum']}, not {value!r}")
        elif not has_type(value, wanted.get("type")):
            problems.append(f"argument {name!r} should be a {wanted['type']}, not {value!r}")
    return problems


def has_type(value, wanted) -> bool:
    """Does a JSON value have the schema type `wanted` (a name, a list of names, or None)?"""
    if wanted is None:
        return True
    if isinstance(wanted, list):
        return any(has_type(value, one) for one in wanted)
    if wanted == "integer":
        # True and False are integers in Python (True == 1), but not in JSON: refuse them.
        return isinstance(value, int) and not isinstance(value, bool)
    if wanted == "number":
        return isinstance(value, int | float) and not isinstance(value, bool)
    python_types = {"string": str, "boolean": bool, "array": list, "object": dict}
    return isinstance(value, python_types.get(wanted, object)) or (
        wanted == "null" and value is None
    )


def call_tool(name: str, arguments_text: str, tools: dict[str, Tool]) -> tuple[bool, str]:
    """Run one tool by name, with its arguments as JSON text, and never raise.

    In:  the tool's name and arguments, as the model wrote them, and the tools by name.
    Out: (True, the result as text) or (False, an error message as JSON text).

    Every way it can go wrong becomes a short, exact message for the model, instead of a
    crash of our program: an unknown name, arguments that are not JSON, wrong arguments, or an
    error inside the function. The model reads the message and can do better ('When tools
    fail' builds on this).
    """
    found = tools.get(name)
    if found is None:
        return False, error_text(f"There is no tool {name!r}. The tools are: {', '.join(tools)}.")
    try:
        arguments = json.loads(arguments_text)
    except json.JSONDecodeError as error:
        return False, error_text(f"The arguments are not valid JSON: {error}.")
    if not isinstance(arguments, dict):
        return False, error_text("The arguments must be a JSON object.")
    problems = check_arguments(arguments, found.parameters)
    if problems:
        return False, error_text(f"Wrong arguments for {name}: {'; '.join(problems)}.")
    try:
        value = found.function(**arguments)
    # A ToolError was raised on purpose, with a message already written for the model
    # ('When tools fail'): it goes to the model exactly as written, without a prefix.
    except ToolError as error:
        return False, error_text(str(error))
    # A tool is code we do not control (a database, a web service): any error it raises
    # becomes a message, so one bad call cannot stop the whole conversation.
    except Exception as error:  # noqa: BLE001
        return False, error_text(f"{name} failed: {type(error).__name__}: {error}")
    return True, result_text(value)


def error_text(message: str) -> str:
    """An error message as the content of a tool message: {"error": "..."}."""
    return json.dumps({"error": message}, ensure_ascii=False)


def result_text(value) -> str:
    """A tool's result as text for the model: text stays text, anything else becomes JSON.
    default=str: values JSON does not know, such as dates, are written as text."""
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False, default=str)


def run_tool_call(call: dict, tools: dict[str, Tool]) -> dict:
    """Run one tool call from the server's answer and make the tool message with its result.

    In:  one entry of message["tool_calls"], such as {"id": "call_1", "type": "function",
         "function": {"name": "days_between", "arguments": "{\\"start\\": ...}"}}, and the
         tools by name.
    Out: {"role": "tool", "tool_call_id": "call_1", "content": "167"}.
    """
    function = call["function"]
    _, content = call_tool(function["name"], function["arguments"], tools)
    return {"role": "tool", "tool_call_id": call["id"], "content": content}


# ------------------------------------------------------------------ 3. one round


@dataclass
class ToolUse:
    """One tool call that was run: the name and arguments the model wrote, and the result."""

    name: str
    arguments: str  # JSON text, as the model wrote it
    ok: bool  # False: unknown tool, bad arguments, or the tool failed
    result: str  # the content of the tool message


@dataclass
class Round:
    """Everything about one round of function calling.

    answer    the final text for the user (None if the model wrote none)
    calls     the tool calls that were run, in order (empty: the model answered at once)
    messages  the whole conversation, ready to look at or to send again
    usage     the token counts of each request ("usage" from the server)
    seconds   how long each request took
    """

    answer: str | None
    calls: list[ToolUse] = field(default_factory=list)
    messages: list[dict] = field(default_factory=list)
    usage: list[dict] = field(default_factory=list)
    seconds: list[float] = field(default_factory=list)


def ask_with_tools(
    question: str,
    tools: list[Tool],
    post: Post | None = None,
    system: str | None = None,
    tool_choice: str | dict = "auto",
    **settings,
) -> Round:
    """Ask one question with tools, in one round: question, calls, results, final answer.

    In:  the question; the tools the model may use; the function that sends requests (by
         default a ModelClient for our server on port 8000); an optional system prompt; the
         tool_choice of the first request ("auto": the model decides); and any other settings
         of the request, such as temperature=0 or max_tokens=300.
    Out: a Round.

    The steps:
        1. Send the question and the descriptions of the tools.
        2. If the answer is text, that is the final answer: done, one request.
        3. If it asks for tool calls, keep the model's message, run every call (in the order
           the model wrote them: Qwen's template matches results to calls by order), and add
           one tool message per call.
        4. Send the whole conversation again, with tool_choice "none": the model must now
           answer in text, from the results. Two requests in all.
    The server is stateless (it keeps nothing between requests), so the second request
    carries everything: the question, the model's calls and the results.
    """
    if post is None:
        from orbit.llm.client import ModelClient  # here, so the tests need no HTTP library

        post = ModelClient().post
    by_name = {one.name: one for one in tools}
    specs = [one.spec() for one in tools]
    messages = [{"role": "system", "content": system}] if system else []
    messages.append({"role": "user", "content": question})
    result = Round(answer=None, messages=messages)

    def send(choice) -> dict:
        """Send the conversation so far with the tools; keep the numbers; return the message."""
        body = {"messages": messages, **settings}
        if specs:  # no tools: a plain chat request, as before 'Function calling'
            body |= {"tools": specs, "tool_choice": choice}
        started = time.perf_counter()
        answer = post("/v1/chat/completions", body)
        result.seconds.append(time.perf_counter() - started)
        result.usage.append(answer.get("usage", {}))
        return answer["choices"][0]["message"]

    # 1. The question and the tools.
    message = send(tool_choice)
    calls = message.get("tool_calls") or []
    # 2. Text: the model answered without a tool.
    if not calls:
        messages.append({"role": "assistant", "content": message.get("content") or ""})
        result.answer = message.get("content")
        return result
    # 3. Calls: keep the model's message as it was, then run each call.
    messages.append({"role": "assistant", "content": message.get("content"), "tool_calls": calls})
    for call in calls:
        ok, content = call_tool(call["function"]["name"], call["function"]["arguments"], by_name)
        messages.append({"role": "tool", "tool_call_id": call["id"], "content": content})
        result.calls.append(
            ToolUse(call["function"]["name"], call["function"]["arguments"], ok, content)
        )
    # 4. The results go back; the model writes the final answer in text.
    final = send("none")
    messages.append({"role": "assistant", "content": final.get("content") or ""})
    result.answer = final.get("content")
    return result
