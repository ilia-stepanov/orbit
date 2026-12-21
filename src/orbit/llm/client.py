"""The client that every part of Orbit uses to call the language model: it survives errors.

Use it from Python, with the model server running (src/orbit/serving/llm_server.py):

    from orbit.llm.client import ModelClient

    client = ModelClient()                                   # our server, port 8000
    answer = client.post("/v1/chat/completions", {"messages": [{"role": "user", "content": "Hi"}]})
    print(answer["choices"][0]["message"]["content"])

    answers = client.post_many("/v1/chat/completions", [body1, body2, body3])  # side by side

    from orbit.llm.chat import Chat
    chat = Chat(post=client.post)                            # the chat, with this client inside

What this file does:
    1. It sends one request and waits a LIMITED time for the answer (the timeout), instead of
       waiting forever for a server that hangs.
    2. When the request fails in a way that may pass (the server is busy, restarting or
       overloaded, the connection broke, the answer took too long), it waits and tries again.
       Each wait is about twice as long as the one before (exponential backoff), and a random
       part of it (jitter) keeps many clients from coming back at the same moment.
    3. When the request fails in a way that will not pass (the request itself is wrong: 400,
       404, 422), it stops at once. Asking again would get the same "no".
    4. It gives up after a fixed number of tries, or when the total time is used up, and can
       then hand the request to a second server (the fallback).
    5. It can send many requests at the same time with async and await, but never more than
       a fixed number at once (a semaphore), so that it does not flood the server.

Words used below:
    request        one question sent to the server over HTTP (the language of the web)
    status code    the three-digit number of an answer: 200 OK, 400 bad request, 429 too many
                   requests, 500 server error, 503 not available right now
    timeout        the longest time to wait for something before giving up on it
    retry          sending the same request again after it failed
    attempt        one try of a request: the first send, or one retry
    backoff        waiting before a retry; exponential backoff doubles the wait every time
    jitter         a random part of the wait, so that clients do not all retry together
    deadline       the latest moment by which the whole call (all its attempts) must end
    idempotent     a request that can be sent twice with the same effect as once
    fallback       a second server to ask when the first one gives up
    async / await  a way to write code that waits for many things at once in ONE thread:
                   "await" means "pause me here and do other work until this is ready"
    event loop     the part of Python that runs async code: it switches between the waiting
                   tasks, running whichever one has something to do
    semaphore      a counter of free places: a task takes a place before it starts and gives
                   it back at the end; when no place is free, the next task waits
"""

import asyncio
import logging
import random
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field

# httpx is a library for sending HTTP requests from Python. It can do it the plain way
# (httpx.Client) and the async way (httpx.AsyncClient), which is why we use it here.
import httpx

from orbit.llm.chat import SERVER, ChatError

# Messages about retries go through this logger. A script that wants to see them turns them
# on with logging.basicConfig(level=logging.INFO).
log = logging.getLogger("orbit.llm.client")

# Status codes worth a retry, because the problem may pass:
#   408  request timeout: the server waited too long for our request
#   429  too many requests: slow down (often with a Retry-After header saying how long)
#   500  internal server error: something broke inside; it may work the next time
#   502  bad gateway / 504 gateway timeout: a program in between (a proxy) got no good answer
#   503  service unavailable: busy, starting up or restarting
# Every other error code (400 bad request, 401 not logged in, 404 not found, 422 invalid
# request) means the request itself is wrong: the same request will get the same answer.
RETRY_STATUS = {408, 429, 500, 502, 503, 504}

# Errors of the connection itself, which httpx raises as exceptions (there is no status code
# because no answer arrived). All of them may pass, so all of them are worth a retry:
#   httpx.TimeoutException   no answer within the timeout (connecting, sending or reading)
#   httpx.NetworkError       the connection could not be made, or broke in the middle
#   httpx.RemoteProtocolError  the server closed the connection without a proper answer
RETRY_ERRORS = (httpx.TimeoutException, httpx.NetworkError, httpx.RemoteProtocolError)


class RequestRefused(ChatError):
    """The server said no, and asking again will not help (400, 404, 422 and the like).

    It is a kind of ChatError (the error of 'Messages, roles and the context window'), so the
    code that already catches ChatError, such as scripts/chat.py, catches this one too.
    `status` is the status code the server answered with.
    """

    def __init__(self, status: int, message: str):
        super().__init__(f"{status}: {message}")
        self.status = status


class ModelUnavailable(Exception):
    """Every attempt failed, or the deadline passed: the model could not be reached.

    `attempts` says how many times the request was sent, and `last_error` what went wrong the
    last time, so that the log tells what happened.
    """

    def __init__(self, message: str, attempts: int, last_error: str):
        super().__init__(f"{message} after {attempts} attempt(s); last error: {last_error}")
        self.attempts = attempts
        self.last_error = last_error


@dataclass
class RetryPolicy:
    """When to try again, and how long to wait before each new attempt.

    Settings:
        max_attempts  how many times to send a request at most, the first send included
        base_delay    the longest wait, in seconds, before the first retry
        max_delay     the longest wait before any retry (the cap)
        deadline      seconds that the whole call may take, all attempts and waits together

    The wait before retry number n (n = 1, 2, 3, ...) is a random number of seconds between 0
    and min(max_delay, base_delay × 2^(n-1)). This is called "full jitter". With the
    defaults the upper limits are 0.5, 1, 2, 4, 8, 8, ... seconds.
    """

    max_attempts: int = 4
    base_delay: float = 0.5
    max_delay: float = 8.0
    deadline: float = 300.0

    def backoff(self, retry: int, rng: random.Random) -> float:
        """The wait before retry number `retry` (1 for the first retry), in seconds.

        In:  the number of the retry, and the random number generator to draw from.
        Out: a random number between 0 and min(max_delay, base_delay × 2^(retry-1)).
        """
        ceiling = min(self.max_delay, self.base_delay * 2 ** (retry - 1))
        return rng.uniform(0, ceiling)  # uniform: every value in the range is equally likely


def retry_after(response: httpx.Response) -> float | None:
    """How many seconds the server asked us to wait, from its Retry-After header, or None.

    A server that answers 429 or 503 may add the header "Retry-After: 2", meaning "come back
    in 2 seconds". (The header can also hold a date; we only read the number of seconds.)
    """
    value = response.headers.get("retry-after")
    try:
        return float(value) if value is not None else None
    except ValueError:
        return None


def error_message(response: httpx.Response) -> str:
    """The explanation of an error answer: OpenAI's shape {"error": {"message": ...}}, or the
    plain text of the body, shortened."""
    try:
        return response.json()["error"]["message"]
    except (ValueError, KeyError, TypeError):
        return response.text[:200]


# The timeouts of one attempt, in seconds:
#   connect  making the connection: our server is on the same computer, so 5 s is plenty
#   read     the longest silence while reading the answer. Without streaming, the server
#            sends nothing until the whole answer is written, so this must be longer than the
#            slowest normal answer (512 tokens at about 18 tokens per second is about 28 s)
#            PLUS the time in the queue behind other requests.
#   write    sending our request
#   pool     waiting for a free connection inside httpx's own pool of connections
DEFAULT_TIMEOUT = httpx.Timeout(connect=5.0, read=120.0, write=10.0, pool=10.0)


@dataclass
class ModelClient:
    """Calls the model server, waits a limited time, and tries again politely when it fails.

    Settings (all can be left out):
        server          the address of the server
        timeout         the timeouts of ONE attempt (see DEFAULT_TIMEOUT), or one number for all
        retry           the RetryPolicy: how many attempts, how long the waits
        max_concurrent  post_many() sends at most this many requests at the same time
        fallback        a second ModelClient to ask when this one gives up (or None)
        transport       for the tests: a fake network (httpx.MockTransport); None = the real one
        sleep           for the tests: the function that waits (time.sleep in real use)
        rng             the random number generator for the jitter (a fixed seed in tests)
    """

    server: str = SERVER
    # (default_factory: a dataclass needs a function that makes the default, for objects
    # like httpx.Timeout.)
    timeout: httpx.Timeout | float = field(default_factory=lambda: DEFAULT_TIMEOUT)
    retry: RetryPolicy = field(default_factory=RetryPolicy)
    max_concurrent: int = 4
    fallback: "ModelClient | None" = None
    transport: httpx.BaseTransport | httpx.AsyncBaseTransport | None = None
    sleep: Callable[[float], None] = time.sleep
    rng: random.Random = field(default_factory=random.Random)

    # ------------------------------------------------------------ one request, plain Python

    def post(self, path: str, body: dict) -> dict:
        """Send one request, with timeouts and retries, and give back the JSON answer.

        In:  the path (such as "/v1/chat/completions") and the JSON body (a dict).
        Out: the server's JSON answer, as a dict.
        Raises RequestRefused when the server says the request is wrong (no retry), and
        ModelUnavailable when every attempt failed (after trying the fallback, if any).

        This function has the same shape as the `post` that Chat uses, so it can be put into
        a chat: Chat(post=client.post).
        """
        # One key for all attempts of this call. A server that supports it uses the key to
        # see that a retry is the same request again, and not a new one (see the theory part
        # on idempotent requests). Our server ignores it, which is harmless.
        headers = {"Idempotency-Key": uuid.uuid4().hex}
        started = time.monotonic()  # a clock that never jumps, for measuring durations
        last_error = "none"
        # "with" closes the connections at the end, even when something goes wrong.
        with httpx.Client(timeout=self.timeout, transport=self.transport) as http:
            for attempt in range(1, self.retry.max_attempts + 1):
                try:
                    response = http.post(self.server + path, json=body, headers=headers)
                except RETRY_ERRORS as error:
                    # No answer at all: a timeout or a broken connection. Worth a retry.
                    last_error, wait = describe(error), None
                else:
                    if response.status_code < 400:
                        return response.json()  # success: 200 and the like
                    if response.status_code not in RETRY_STATUS:
                        # The request is wrong. The same request will get the same answer.
                        raise RequestRefused(response.status_code, error_message(response))
                    last_error = f"{response.status_code} {error_message(response)}"
                    wait = retry_after(response)
                delay = self.next_delay(attempt, wait, started)
                if delay is None:
                    break  # no attempts or no time left
                log.info(f"attempt {attempt} failed ({last_error}); retrying in {delay:.2f} s")
                self.sleep(delay)
        return self.give_up(attempt, last_error, lambda: self.fallback.post(path, body))

    # ------------------------------------------------------------ many requests, async

    async def apost(self, path: str, body: dict, http: httpx.AsyncClient | None = None) -> dict:
        """The async twin of post(): the same rules, but it waits with "await".

        In:  the path and the body, and an open httpx.AsyncClient to share its connections
             (None: open one for this request only).
        Out: the server's JSON answer, as a dict. The same errors as post().

        "async def" makes this a coroutine: calling it does not run it, it makes a task that
        the event loop runs. At every "await" the task pauses, and the event loop runs other
        tasks until the network or the timer has something for this one.
        """
        if http is None:
            async with httpx.AsyncClient(timeout=self.timeout, transport=self.transport) as own:
                return await self.apost(path, body, own)
        headers = {"Idempotency-Key": uuid.uuid4().hex}
        started = time.monotonic()
        last_error = "none"
        for attempt in range(1, self.retry.max_attempts + 1):
            try:
                # await: while this request travels and the server works, other tasks run.
                response = await http.post(self.server + path, json=body, headers=headers)
            except RETRY_ERRORS as error:
                last_error, wait = describe(error), None
            else:
                if response.status_code < 400:
                    return response.json()
                if response.status_code not in RETRY_STATUS:
                    raise RequestRefused(response.status_code, error_message(response))
                last_error = f"{response.status_code} {error_message(response)}"
                wait = retry_after(response)
            delay = self.next_delay(attempt, wait, started)
            if delay is None:
                break
            log.info(f"attempt {attempt} failed ({last_error}); retrying in {delay:.2f} s")
            # asyncio.sleep() pauses only this task; time.sleep() would freeze every task.
            await asyncio.sleep(delay)
        if self.fallback is not None:
            log.warning(f"{self.server} gave up after {attempt} attempt(s); using the fallback")
            return await self.fallback.apost(path, body)
        raise ModelUnavailable(f"{self.server} did not answer", attempt, last_error)

    async def apost_many(self, path: str, bodies: list[dict]) -> list[dict | Exception]:
        """Send many requests at the same time, but at most `max_concurrent` at once.

        In:  the path and a list of bodies, one per request.
        Out: a list in the same order as `bodies`: the JSON answer of each request, or the
             error it ended with (one failed request does not stop the others).
        """
        # The semaphore has max_concurrent places. A request takes a place before it is sent
        # and gives it back when it is done; the others wait for a free place. Like a shop
        # that lets 4 customers in at a time, with the rest waiting at the door.
        places = asyncio.Semaphore(self.max_concurrent)
        # Every request is allowed a connection of its own, so the limit is the semaphore.
        limits = httpx.Limits(max_connections=self.max_concurrent)

        async with httpx.AsyncClient(
            timeout=self.timeout, transport=self.transport, limits=limits
        ) as http:

            async def one(body: dict) -> dict:
                async with places:  # wait here until a place is free
                    return await self.apost(path, body, http)

            # gather() starts all the tasks and waits until every one of them has ended.
            # return_exceptions=True: an error becomes the result of its task, instead of
            # cancelling the rest.
            return await asyncio.gather(*(one(body) for body in bodies), return_exceptions=True)

    def post_many(self, path: str, bodies: list[dict]) -> list[dict | Exception]:
        """apost_many() for plain (not async) code: starts an event loop, runs, and ends it.

        In and out: as apost_many(). Do not call it from code that is already async (an
        event loop is already running there): use "await client.apost_many(...)" instead.
        """
        return asyncio.run(self.apost_many(path, bodies))

    # ------------------------------------------------------------ the shared rules

    def next_delay(self, attempt: int, asked: float | None, started: float) -> float | None:
        """How long to wait before the next attempt, or None if there is no next attempt.

        In:  the number of the attempt that just failed (1 for the first), the wait the
             server asked for in Retry-After (or None), and when the call started.
        Out: the seconds to wait, or None when the attempts are used up or the wait would
             end after the deadline.

        The wait is the backoff (random, growing), or the server's Retry-After if that is
        longer: a polite client never comes back sooner than the server asked.
        """
        if attempt >= self.retry.max_attempts:
            return None
        delay = self.retry.backoff(attempt, self.rng)
        if asked is not None:
            delay = max(delay, asked)
        if time.monotonic() - started + delay > self.retry.deadline:
            return None  # waiting would take us past the deadline: give up now
        return delay

    def give_up(self, attempts: int, last_error: str, ask_fallback: Callable[[], dict]) -> dict:
        """Ask the fallback if there is one; otherwise raise ModelUnavailable."""
        if self.fallback is not None:
            log.warning(f"{self.server} gave up after {attempts} attempt(s); using the fallback")
            return ask_fallback()
        raise ModelUnavailable(f"{self.server} did not answer", attempts, last_error)


def describe(error: Exception) -> str:
    """A short name for a connection error, for the log: its class name, such as ReadTimeout."""
    return type(error).__name__
