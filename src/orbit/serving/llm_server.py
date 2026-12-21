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
    3. For a chat request it checks the request, builds the prompt from the messages, lets the
       model write the answer and sends it back: all at once, or piece by piece while it is
       being written ("streaming").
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

This server is simple on purpose. It runs the model with the Transformers library and answers
one request at a time: a second request waits until the first one is finished. An inference
engine (vLLM, in 'From our loop to an inference engine') answers many requests at once on the
same card. Later a gateway stands in front of it and adds logins, limits and a record of every
call. Because the API is OpenAI-compatible, the programs that call this server will not need
to change when that happens.
"""

import json
import logging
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
from fastapi import FastAPI
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    StoppingCriteria,
    TextIteratorStreamer,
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


class Message(BaseModel):
    """One message of the conversation: who says it (role) and what they say (content)."""

    role: Literal["system", "user", "assistant"]
    content: str


class StreamOptions(BaseModel):
    """Extra wishes for a stream. include_usage=True: send the token counts at the end."""

    include_usage: bool = False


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


@dataclass
class Result:
    """The numbers of one answer, filled in while it is being written."""

    prompt_tokens: int = 0  # tokens that went into the model: the messages and the template
    completion_tokens: int = 0  # tokens the model wrote
    finish_reason: str = "stop"  # "stop": the model ended the answer; "length": max_tokens
    wait_seconds: float = 0.0  # how long the request waited for the model to be free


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
        # Only one generate() may run at a time: two would fight over the same card and
        # memory, and Transformers' generate() is not built for that.
        self.lock = threading.Lock()
        gib = torch.cuda.memory_allocated() / 1024**3  # bytes -> GiB
        log.info(f"Model loaded in {time.perf_counter() - start:.1f} s, GPU memory {gib:.1f} GiB")

    def stream(self, request: ChatRequest, result: Result) -> Iterator[str]:
        """Write the answer to `request` and give it back piece by piece.

        In:  the request (messages and settings), and an empty Result.
        Out: pieces of text, one after another, as soon as the model has written them.
             When the last piece is out, `result` holds the token counts and why it stopped.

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
                    # 1. The messages become one prompt text in the model's chat format (the
                    #    chat template, see 'Tokens and generation'), then token numbers on
                    #    the GPU. enable_thinking=False: Qwen3 answers at once, without
                    #    writing out its reasoning first.
                    messages = [message.model_dump() for message in request.messages]
                    prompt = self.tokenizer.apply_chat_template(
                        messages, tokenize=False, add_generation_prompt=True, enable_thinking=False
                    )
                    inputs = self.tokenizer(prompt, return_tensors="pt").to(self.model.device)
                    result.prompt_tokens = inputs.input_ids.shape[1]
                    # 2. generate() does the prefill (reads the whole prompt at once), then
                    #    writes one token after another and puts each into the streamer.
                    #    It stops at an end token, at max_new_tokens, or when `stop` is raised.
                    output["ids"] = self.model.generate(
                        **inputs,
                        streamer=streamer,
                        max_new_tokens=request.max_tokens,
                        stopping_criteria=[StopWhenAsked(stop)],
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


def sampling_settings(request: ChatRequest) -> dict:
    """Turn the request's temperature and top_p into the settings of generate().

    temperature 0 means "always the most likely token" (greedy decoding, do_sample=False).
    Qwen3's own settings file also sets temperature, top_p and top_k; with greedy decoding
    they mean nothing, so we set them to None (unset) to keep them from being used.
    With sampling we also keep top_k=20, the makers' recommendation: only the 20 most likely
    tokens can be picked.
    """
    if request.temperature == 0:
        return {"do_sample": False, "temperature": None, "top_p": None, "top_k": None}
    return {
        "do_sample": True,
        "temperature": request.temperature,
        "top_p": request.top_p,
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
    if request.stream:
        return StreamingResponse(stream_events(request, request_id), media_type="text/event-stream")

    # Without streaming: collect all the pieces, then send everything in one answer.
    result = Result()
    received_at = time.perf_counter()
    text = "".join(app.state.model.stream(request, result))
    log_request(request_id, result, received_at, first_text_at=None)
    return {
        "id": request_id,
        "object": "chat.completion",
        "created": int(time.time()),  # the time now, in seconds since 1 January 1970
        "model": MODEL_NAME,
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": text},
                "finish_reason": result.finish_reason,
            }
        ],
        "usage": usage(result),
    }


async def stream_events(request: ChatRequest, request_id: str) -> AsyncIterator[str]:
    """Give back the answer as server-sent events: one text line for each piece.

    Each event is a line "data: <JSON>" and an empty line. The JSON is a "chunk": the same
    shape as a full answer, but with "delta" (the new piece only) in place of "message".
    The last event is "data: [DONE]". FastAPI also has a class that writes this format for you
    (EventSourceResponse); we write the lines ourselves here, to see exactly what is sent.

    This function is "async": it can pause at each "await" and let the server do other work
    meanwhile, such as accepting new requests. If the client goes away, the server stops the
    function at its "await", and the "finally" part below tells the model to stop writing.
    """
    received_at = time.perf_counter()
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
    result = Result()
    pieces = app.state.model.stream(request, result)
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


def usage(result: Result) -> dict:
    """The token counts of one answer, in the shape of OpenAI's API."""
    return {
        "prompt_tokens": result.prompt_tokens,
        "completion_tokens": result.completion_tokens,
        "total_tokens": result.prompt_tokens + result.completion_tokens,
    }


def log_request(
    request_id: str, result: Result, received_at: float, first_text_at: float | None
) -> None:
    """Write one line about a finished request into the terminal.

    In: the numbers of the answer, the moment the request arrived, and the moment the first
    piece of text was ready (None without streaming, where nothing is sent before the end).
    """
    total = time.perf_counter() - received_at
    first = f"first text after {first_text_at - received_at:.2f} s, " if first_text_at else ""
    # Speed of writing: tokens written ÷ the seconds spent on this request after the wait.
    speed = result.completion_tokens / max(total - result.wait_seconds, 1e-9)
    log.info(
        f"{request_id}: {result.prompt_tokens} prompt tokens, "
        f"{result.completion_tokens} answer tokens ({result.finish_reason}), "
        f"waited {result.wait_seconds:.2f} s, {first}total {total:.2f} s, {speed:.1f} tokens/s"
    )
