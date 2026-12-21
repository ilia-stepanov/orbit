"""Constrained decoding for JSON: the model may only write tokens that keep its answer valid.

Added in 'Structured output'. The model server (llm_server.py) uses this file when a request
asks for an exact shape with OpenAI's field "response_format":

    {"type": "json_object"}                       JSON mode: any valid JSON object
    {"type": "json_schema",
     "json_schema": {"name": "ticket", "schema": {...}}}   an object with exactly these fields

What this file does:
    1. JsonGrammar reads a JSON schema (a description of the allowed shape, in JSON) once, and
       checks that it only uses the parts we support (listed below).
    2. JsonGrammar.status(text) reads the answer written so far and says one of three things:
           "partial"   a valid start: something can still follow that makes it valid
           "complete"  a whole, valid answer: nothing more may follow
           "invalid"   no continuation can ever make this valid
    3. JsonConstraint plugs into Transformers' generate(). Before each new token is picked, it
       looks at the model's favourite tokens, best first, and keeps only those after which the
       answer is still "partial" or "complete". All other tokens get the score minus infinity,
       which softmax turns into a probability of exactly 0, so they can never be picked. When
       the answer is complete, only the end-of-answer token is left.

Words used below:
    JSON          a text format for data: objects {"name": value}, lists [1, 2], strings "hi",
                  numbers 12.5, true, false and null
    JSON schema   a JSON description of what a JSON value must look like: which fields, which
                  types, which values are allowed
    grammar       a set of rules that says which texts are valid. Here: the rules of JSON plus
                  the rules of one schema
    token         a small piece of text (a word or part of one) that the model writes in one step
    logit/score   the raw number the model gives each possible next token; higher = more likely
    byte          the computer's smallest unit of text. "a" is one byte, "é" two, "🚚" four. One
                  token can end in the middle of a character, so we check bytes, not characters.
    parser        a program that reads a text from left to right and checks it against a grammar

Supported schema parts: "type" (object, array, string, integer, number, boolean, null, or a
list of them), "properties", "items", "minItems", "maxItems", "enum", "const", "anyOf",
"$ref" with "$defs". An object must write ALL its properties, in the schema's order, as
OpenAI's strict mode does. Parts that limit length or form, such as "maxLength", "pattern" or
"minimum", are not checked here: Pydantic checks them in the client after the answer is
written. Anything else ("oneOf", "allOf", "not", ...) is refused, so that nobody believes the
answer is checked when it is not.

This is a teaching version, written to be read. Real inference engines (vLLM with xgrammar,
for example) turn the grammar into a machine that knows, for every state, the allowed tokens
in advance. We instead re-read the whole answer for every candidate token, which is simple
and, for answers of a few hundred bytes, fast enough.
"""

import json

import torch
from transformers import LogitsProcessor

PARTIAL, COMPLETE, INVALID = "partial", "complete", "invalid"

MAX_INDENT = 16  # the most spaces after a line break: the indentation of pretty-printed JSON
MAX_DIGITS = 18  # the most digits in one number, so the model cannot write digits forever
DIGITS = b"0123456789"
ESCAPES = b'"\\/bfnrt'  # the letters allowed after a backslash in a JSON string: \" \\ \n ...
HEX = b"0123456789abcdefABCDEF"
NOT_SUPPORTED = ("oneOf", "allOf", "not", "if", "patternProperties", "prefixItems")


class UnsupportedSchema(ValueError):
    """The schema uses a part that this grammar cannot enforce."""


class _Incomplete(Exception):
    """The text ended, and everything up to there was valid."""


class _Invalid(Exception):
    """The text broke a rule."""


# ------------------------------------------------------------------ reading the text


class _Reader:
    """Walks through the bytes of the answer, one at a time, from left to right."""

    def __init__(self, text: bytes):
        self.text = text
        self.pos = 0  # the place of the next byte to read

    def at_end(self) -> bool:
        return self.pos >= len(self.text)

    def peek(self) -> int:
        """The next byte, without moving on. At the end of the text: _Incomplete, because the
        answer stops here, but it could go on."""
        if self.at_end():
            raise _Incomplete
        return self.text[self.pos]

    def take(self) -> int:
        """The next byte, and move on by one."""
        byte = self.peek()
        self.pos += 1
        return byte

    def expect(self, word: bytes) -> None:
        """The next bytes must be exactly `word` (for example b"true"), else _Invalid."""
        for wanted in word:
            if self.take() != wanted:
                raise _Invalid

    def whitespace(self) -> None:
        """Skip the space allowed between two parts of the JSON: nothing, one space, or one
        line break followed by up to MAX_INDENT spaces (as in pretty-printed JSON).

        JSON itself allows any amount of spaces, tabs and line breaks there. We allow much
        less on purpose: a model that does not want to write JSON (because the prompt did
        not ask for it) escapes into whitespace, and with no limit it can write line breaks
        until max_tokens. We saw it: with the old limit of 20 in a row, "Say hello" in JSON
        mode began with 20 characters of spaces and line breaks.
        """
        if self.at_end():
            return
        if self.text[self.pos] == ord(" "):
            self.pos += 1
        elif self.text[self.pos] == ord("\n"):
            self.pos += 1
            spaces = 0
            while not self.at_end() and self.text[self.pos] == ord(" "):
                self.pos += 1
                spaces += 1
                if spaces > MAX_INDENT:
                    raise _Invalid


# ------------------------------------------------------------------ the grammar


class JsonGrammar:
    """The rules for one schema. JsonGrammar({}) means "any JSON value"; JSON mode uses
    JsonGrammar({"type": "object"}): any object."""

    def __init__(self, schema: dict):
        """Keep the schema and check, once, that every part of it is supported.

        In:  a JSON schema as a dict (for example from Pydantic's model_json_schema()).
        Out: nothing; raises UnsupportedSchema with the reason if a part is not supported.
        """
        self.schema = schema
        self.defs = schema.get("$defs", {})  # named parts that "$ref" points to
        self._check(schema, seen=set())

    # --- checking the schema once, before any answer is written

    def _check(self, schema: dict, seen: set) -> None:
        """Walk through the whole schema and refuse the parts we cannot enforce."""
        if not isinstance(schema, dict):
            raise UnsupportedSchema(f"A schema must be an object, not {schema!r}")
        if "$ref" in schema:
            name = schema["$ref"].removeprefix("#/$defs/")
            if name not in self.defs:
                raise UnsupportedSchema(f"Unknown $ref {schema['$ref']!r}: use #/$defs/<name>")
            if name not in seen:  # a part can point to itself (a tree); check it once
                self._check(self.defs[name], seen | {name})
            return
        for word in NOT_SUPPORTED:
            if word in schema:
                raise UnsupportedSchema(f"The schema keyword {word!r} is not supported")
        for option in schema.get("anyOf", []):
            self._check(option, seen)
        if "anyOf" in schema:
            self._first_bytes_differ(schema["anyOf"])
        for child in schema.get("properties", {}).values():
            self._check(child, seen)
        if isinstance(schema.get("items"), dict):
            self._check(schema["items"], seen)
        types = schema.get("type")
        if isinstance(types, list) and {"integer", "number"} <= set(types):
            raise UnsupportedSchema('Use "number" alone: "integer" and "number" both start alike')

    def _first_bytes_differ(self, options: list) -> None:
        """In "anyOf", our parser picks the option by the first byte of the value ("n" for
        null, '"' for a string, "{" for an object). So no two options may start alike."""
        used = set()
        for option in options:
            starts = self._first_bytes(self._resolve(option))
            if starts & used:
                raise UnsupportedSchema("Two anyOf options can start with the same character")
            used |= starts

    def _first_bytes(self, schema: dict) -> set:
        """The bytes with which a value of this schema can start."""
        if "enum" in schema or "const" in schema:
            values = schema.get("enum", [schema.get("const")])
            return {json.dumps(value).encode()[0] for value in values}
        starts = {
            "object": b"{",
            "array": b"[",
            "string": b'"',
            "integer": b"-" + DIGITS,
            "number": b"-" + DIGITS,
            "boolean": b"tf",
            "null": b"n",
        }
        types = schema.get("type")
        if types is None:  # no type: any value
            return set(b'{["-0123456789tfn')
        if isinstance(types, str):
            types = [types]
        return {byte for name in types for byte in starts[name]}

    def _resolve(self, schema: dict) -> dict:
        """Follow a "$ref" to the named part it points to."""
        while "$ref" in schema:
            schema = self.defs[schema["$ref"].removeprefix("#/$defs/")]
        return schema

    # --- reading an answer

    def status(self, text: bytes) -> str:
        """Is `text` a valid start, a whole valid answer, or broken?

        In:  the answer written so far, as bytes.
        Out: PARTIAL, COMPLETE or INVALID.
        Example, for the schema {"type": "object", "properties": {"ok": {"type": "boolean"}}}:
            b'{"ok": tr'      -> PARTIAL   ("ue}" can still follow)
            b'{"ok": true}'   -> COMPLETE
            b'{"ok": "yes"'   -> INVALID   (a string where true or false must stand)
        """
        reader = _Reader(text)
        try:
            self._value(reader, self.schema)  # the answer starts with the value itself
        except _Incomplete:
            return PARTIAL
        except _Invalid:
            return INVALID
        # A whole value was read. Anything after it breaks the answer.
        return COMPLETE if reader.at_end() else INVALID

    def _value(self, r: _Reader, schema: dict) -> None:
        """Read one value of `schema`. Picks the rule by the schema, then by the next byte."""
        schema = self._resolve(schema)
        if "enum" in schema or "const" in schema:
            return self._one_of_values(r, schema.get("enum", [schema.get("const")]))
        if "anyOf" in schema:
            byte = r.peek()
            for option in schema["anyOf"]:
                if byte in self._first_bytes(self._resolve(option)):
                    return self._value(r, option)
            raise _Invalid
        types = schema.get("type")
        if types is None or isinstance(types, list):
            # Several types allowed (or any): the first byte tells which one this is.
            byte = r.peek()
            for name in types or ["object", "array", "string", "number", "boolean", "null"]:
                if byte in self._first_bytes({"type": name}):
                    return self._value(r, {**schema, "type": name})
            raise _Invalid
        rule = {
            "object": self._object,
            "array": self._array,
            "string": self._string,
            "integer": self._integer,
            "number": self._number,
            "boolean": self._boolean,
            "null": self._null,
        }.get(types)
        if rule is None:
            raise _Invalid
        rule(r, schema)

    def _object(self, r: _Reader, schema: dict) -> None:
        """{ "field": value, ... }. With "properties": exactly those fields, in that order.
        Without: any fields with any values (JSON mode)."""
        r.expect(b"{")
        r.whitespace()
        properties = schema.get("properties")
        if properties is None:
            return self._any_object_body(r)
        for number, (name, child) in enumerate(properties.items()):
            if number > 0:
                r.expect(b",")
                r.whitespace()
            r.expect(json.dumps(name).encode())  # the field name, with its quotes
            r.whitespace()
            r.expect(b":")
            r.whitespace()
            self._value(r, child)
            r.whitespace()
        r.expect(b"}")

    def _any_object_body(self, r: _Reader) -> None:
        """The inside of an object with any fields, after its "{", up to its "}"."""
        if r.peek() == ord("}"):
            r.take()
            return
        while True:
            self._string(r, {})  # the field name
            r.whitespace()
            r.expect(b":")
            r.whitespace()
            self._value(r, {})
            r.whitespace()
            byte = r.take()
            if byte == ord("}"):
                return
            if byte != ord(","):
                raise _Invalid
            r.whitespace()

    def _array(self, r: _Reader, schema: dict) -> None:
        """[ value, value, ... ], each value of the schema "items", with minItems/maxItems."""
        items = schema.get("items", {})
        least, most = schema.get("minItems", 0), schema.get("maxItems")
        r.expect(b"[")
        r.whitespace()
        count = 0
        while True:
            if r.peek() == ord("]"):
                if count < least or count > 0:  # "]" right after "," or too few items
                    raise _Invalid
                r.take()
                return
            if most is not None and count >= most:
                raise _Invalid
            self._value(r, items)
            count += 1
            r.whitespace()
            byte = r.take()
            if byte == ord("]"):
                if count < least:
                    raise _Invalid
                return
            if byte != ord(","):
                raise _Invalid
            r.whitespace()
            if r.peek() == ord("]"):  # a comma before "]" is not JSON
                raise _Invalid

    def _string(self, r: _Reader, schema: dict) -> None:
        """ "text" : any bytes but a bare quote, backslash or control byte, with escapes
        such as \\" (a quote inside the text) or \\n (a line break). Bytes of 128 and more
        are parts of characters such as "é" and are always allowed inside a string."""
        r.expect(b'"')
        while True:
            byte = r.take()
            if byte == ord('"'):
                return
            if byte < 0x20:  # a real line break or tab must be written as \n or \t
                raise _Invalid
            if byte == ord("\\"):
                escape = r.take()
                if escape == ord("u"):  # \u00e9: four hexadecimal digits
                    for _ in range(4):
                        if r.take() not in HEX:
                            raise _Invalid
                elif escape not in ESCAPES:
                    raise _Invalid

    def _digits(self, r: _Reader) -> int:
        """Read digits, at most MAX_DIGITS. Out: how many."""
        count = 0
        while not r.at_end() and r.text[r.pos] in DIGITS:
            r.pos += 1
            count += 1
            if count > MAX_DIGITS:
                raise _Invalid
        return count

    def _integer(self, r: _Reader, schema: dict) -> None:
        """-12, 0, 345: an optional minus, then digits, with no leading zero (07 is not JSON)."""
        if r.peek() == ord("-"):
            r.take()
        first = r.take()
        if first not in DIGITS:
            raise _Invalid
        if first == ord("0"):
            if not r.at_end() and r.text[r.pos] in DIGITS:
                raise _Invalid
            return
        self._digits(r)

    def _number(self, r: _Reader, schema: dict) -> None:
        """An integer, then maybe a fraction (.5) and an exponent (e-3)."""
        self._integer(r, schema)
        if not r.at_end() and r.text[r.pos] == ord("."):
            r.take()
            if self._digits(r) == 0:
                r.peek()  # at the end: more digits may come; else a "." with no digit
                raise _Invalid
        if not r.at_end() and r.text[r.pos] in b"eE":
            r.take()
            if r.peek() in b"+-":
                r.take()
            if self._digits(r) == 0:
                r.peek()
                raise _Invalid

    def _boolean(self, r: _Reader, schema: dict) -> None:
        r.expect(b"true" if r.peek() == ord("t") else b"false")

    def _null(self, r: _Reader, schema: dict) -> None:
        r.expect(b"null")

    def _one_of_values(self, r: _Reader, values: list) -> None:
        """Exactly one of the listed values, written as JSON ("late_delivery", 3, null)."""
        words = [json.dumps(value).encode() for value in values]
        start = r.pos
        while True:
            written = r.text[start : r.pos]
            if written in words and not any(w != written and w.startswith(written) for w in words):
                return  # a whole value that is not the start of a longer one
            if not any(word.startswith(written) for word in words):
                raise _Invalid
            r.take()  # raises _Incomplete at the end of the text
            if not any(word.startswith(r.text[start : r.pos]) for word in words):
                raise _Invalid


# ------------------------------------------------------------------ the tokens as bytes


def _byte_alphabet() -> dict:
    """The table that the tokenizer uses to write bytes as printable characters.

    Qwen's tokenizer works on bytes, and writes each of the 256 possible bytes as one
    printable character: "Ġ" stands for a space, "Ċ" for a line break, printable letters
    stand for themselves. This is the table from GPT-2, which Qwen kept. Out: a dict from
    that character back to its byte value.
    """
    printable = (
        list(range(ord("!"), ord("~") + 1))
        + list(range(ord("¡"), ord("¬") + 1))
        + list(range(ord("®"), ord("ÿ") + 1))
    )
    chars = list(printable)
    extra = 0
    for byte in range(256):
        if byte not in printable:
            printable.append(byte)
            chars.append(256 + extra)  # bytes that are not printable get characters from 256 on
            extra += 1
    return {chr(char): byte for byte, char in zip(printable, chars)}


def token_bytes(tokenizer) -> list:
    """The bytes of every token in the vocabulary, or None for tokens that are not text.

    In:  the tokenizer.
    Out: a list: place i holds the bytes of token i ("Ġ\\"" -> b' "'), or None for the
         special tokens (<|im_end|>, <think>, ...), which a JSON answer must never contain.
    """
    alphabet = _byte_alphabet()
    table = []
    for token_id, token in enumerate(tokenizer.convert_ids_to_tokens(range(len(tokenizer)))):
        if token_id >= tokenizer.vocab_size:  # added tokens: <|im_end|>, <think>, <tool_call>...
            table.append(None)
        else:
            table.append(bytes(alphabet[char] for char in token))
    return table


# ------------------------------------------------------------------ the logits processor


class JsonConstraint(LogitsProcessor):
    """Plugs the grammar into generate(): before each token is picked, every token that would
    break the answer gets the score minus infinity.

    A LogitsProcessor is Transformers' hook for changing the scores (logits) of the next token
    before one is picked. generate() calls it once per new token, before temperature, top-k
    and top-p, so these settings then choose only among the allowed tokens.
    """

    def __init__(
        self,
        grammar: JsonGrammar,
        vocabulary: list,
        prompt_length: int,
        end_token_id: int,
        keep: int = 1,
        look_at: int = 64,
    ):
        """
        In:  the grammar; the bytes of every token (from token_bytes); how many tokens the
             prompt has, so we can tell the answer apart from it; the token that ends the
             answer (<|im_end|>); keep: how many allowed tokens to find (1 for greedy
             decoding, top_k when sampling); look_at: how many of the best tokens to check
             at most, when at least one of them is allowed. Tokens further down the list
             have so little probability that top-k and top-p (which run after us) would
             almost never pick them, and checking them would cost time at every step.
        """
        self.grammar = grammar
        self.vocabulary = vocabulary
        self.prompt_length = prompt_length
        self.end_token_id = end_token_id
        self.keep = keep
        self.look_at = look_at
        self.checks = 0  # how many candidate tokens we checked: for measuring the cost

    def __call__(self, input_ids: torch.LongTensor, scores: torch.FloatTensor) -> torch.Tensor:
        """In: the tokens so far (prompt and answer) and the scores of every possible next
        token. Out: the same scores, with minus infinity for every token that is not allowed."""
        answer_ids = input_ids[0, self.prompt_length :].tolist()
        written = b"".join(self.vocabulary[token_id] for token_id in answer_ids)
        allowed = self._allowed(written, scores[0])
        new_scores = torch.full_like(scores, float("-inf"))
        new_scores[0, allowed] = scores[0, allowed]
        return new_scores

    def _allowed(self, written: bytes, scores: torch.Tensor) -> list:
        """The allowed next tokens: the best `keep` of them, by the model's own scores."""
        if self.grammar.status(written) == COMPLETE:
            return [self.end_token_id]  # the answer is whole: the only way on is to end it
        allowed = []
        # 1. Check the model's favourite tokens first, best first. With greedy decoding we
        #    stop at the first allowed one, usually the very first token. With sampling we
        #    check the 64 best and keep up to 20 allowed ones. Never all 151,936.
        best = torch.topk(scores, min(self.look_at, scores.shape[0])).indices.tolist()
        allowed = self._check_in_order(written, best)
        if allowed:
            return allowed
        # 2. Rarely, none of them is allowed (the model wants to write prose, say). Then look
        #    through all the others, best first, until one is.
        rest = torch.argsort(scores, descending=True)[len(best) :].tolist()
        allowed = self._check_in_order(written, rest)
        if not allowed:  # cannot happen with our grammar: every single byte is a token
            raise RuntimeError("No token can continue the answer")
        return allowed

    def _check_in_order(self, written: bytes, candidates: list) -> list:
        """Go through the candidate tokens in order; keep those after which the answer is
        still valid, until we have `keep` of them."""
        allowed = []
        for token_id in candidates:
            if token_id >= len(self.vocabulary) or self.vocabulary[token_id] is None:
                continue  # a special token, or a place in the table with no token at all
            self.checks += 1
            if self.grammar.status(written + self.vocabulary[token_id]) != INVALID:
                allowed.append(token_id)
                if len(allowed) == self.keep:
                    break
        return allowed
