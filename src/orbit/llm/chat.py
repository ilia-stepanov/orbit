"""A chat that remembers: one conversation with Orbit's language model, turn after turn.

Use it from Python, with the model server running (src/orbit/serving/llm_server.py):

    from orbit.llm.chat import Chat

    chat = Chat()
    print(chat.ask("Hi, my name is Dana.").text)
    print(chat.ask("What is my name?").text)   # it knows: the first message was sent again

or talk to it in the terminal with `uv run python scripts/chat.py`.

What this file does:
    1. It keeps the conversation: the system prompt, then every user and assistant message.
    2. For every new question it sends the WHOLE conversation to the server. The model keeps
       nothing between two requests, so the history is the only memory it has.
    3. Before sending, it checks that the conversation still fits into the context window,
       and drops the oldest turns when it does not. The model then forgets them.
    4. It asks the server's /tokenize address for the exact text the model receives, so that
       you can look at it.

Words used below:
    message        one entry of the conversation: a role (who speaks) and a content (the text)
    role           "system" (instructions from the people who build the app), "user" (the
                   person) or "assistant" (the model)
    system prompt  the first message, with the role "system": the standing instructions that
                   come before every conversation
    turn           one question of the user and the assistant's answer to it
    token          a small piece of text (a word or a part of one) that the model reads and
                   writes as one unit
    context window the most tokens the model can handle at once, prompt and answer together.
                   40,960 for Qwen3-8B.
    stateless      keeping nothing from one request to the next. The model server is
                   stateless: every request must carry everything the model needs.
    budget         how many tokens the conversation may take, so that the answer still fits

This chat keeps the whole history, and forgets the oldest turns once it is too long. Later
iterations replace that simple rule: 'Short-term memory' summarizes old messages instead of
dropping them, and 'Long-term memory' keeps what matters across conversations. The function
that sends the requests (`post`) can be swapped, so a better client (one that waits a limited
time and tries again, in 'A client that survives errors') can take its place without changing
this file.
"""

from collections.abc import Callable
from dataclasses import dataclass, field

# httpx is a library for sending HTTP requests (the language of the web) from Python.
import httpx

SERVER = "http://127.0.0.1:8000"  # our model server: this computer, door number 8000


# ------------------------------------------------------------------ the system prompt


@dataclass(frozen=True)
class SystemPrompt:
    """A system prompt with a name and a version number.

    The text of a system prompt changes the answers of the whole product, so it is treated
    like code: it lives in a file under version control, every change gets a new version,
    and every answer can be traced back to the version that produced it (see `prompt_id`).
    frozen=True: a SystemPrompt cannot be changed after it is made. A new text means a new
    version, never an edit of the old one.
    """

    name: str
    version: int
    text: str

    @property
    def prompt_id(self) -> str:
        """The short name to write into logs, such as "orbit-assistant-v1"."""
        return f"{self.name}-v{self.version}"


# Orbit's assistant, first version. Each line answers one question that the model would
# otherwise have to guess: who it is, who it talks to, how long to answer, and what to do
# when it does not know. The model has no facts about Orbit yet (those come with search over
# Orbit's documents, in a later phase), so the most important line is the one that forbids
# inventing them.
ASSISTANT_PROMPT = SystemPrompt(
    name="orbit-assistant",
    version=1,
    text=(
        "You are the assistant of Orbit, a company with an online shop, a ride service and "
        "food delivery. You talk to Orbit's customers.\n"
        "- Answer in the language of the customer's message.\n"
        "- Be brief: at most three sentences, unless the customer asks for more.\n"
        "- You do not have access to orders, prices or Orbit's rules yet. If the customer "
        "asks about them, say so and offer to pass the question to a person. Never invent "
        "them."
    ),
)


# ------------------------------------------------------------------ talking to the server

# The type of the function that sends one request: it gets a path (such as "/tokenize") and
# a JSON body (a dict), and gives back the server's JSON answer (a dict).
Post = Callable[[str, dict], dict]


class ChatError(Exception):
    """The server refused the request, or the conversation cannot be made to fit."""


def http_post(server: str = SERVER, timeout: float = 300) -> Post:
    """Make the function that sends requests to the model server over HTTP.

    In:  the server's address, and how many seconds to wait for an answer before giving up.
    Out: a function post(path, body) -> the JSON answer as a dict.

    If the server answers 400 ("bad request", for example "the conversation does not fit"),
    the function raises ChatError with the server's own explanation.
    """

    def post(path: str, body: dict) -> dict:
        response = httpx.post(server + path, json=body, timeout=timeout)
        if response.status_code == 400:
            # Our server explains a refusal in the shape of OpenAI's errors.
            raise ChatError(response.json()["error"]["message"])
        response.raise_for_status()  # any other error code: stop with an error
        return response.json()

    return post


# ------------------------------------------------------------------ the chat


@dataclass
class Reply:
    """The answer to one question, and the numbers that come with it."""

    text: str  # what the assistant wrote
    prompt_tokens: int  # tokens the model read: the whole conversation, in the chat template
    completion_tokens: int  # tokens the model wrote
    finish_reason: str  # "stop": the answer is complete; "length": cut off at max_tokens
    dropped: int = 0  # how many old messages were dropped before this question, to make room


@dataclass
class Chat:
    """One conversation with the model, which remembers by sending its whole history.

    Settings (all can be left out):
        system_prompt      the standing instructions; None for no system prompt
        max_tokens         the longest answer allowed, in tokens
        temperature        the randomness of the answer (0 = always the most likely token)
        max_prompt_tokens  the most tokens the conversation may take. None: as much as fits,
                           which is the context window minus max_tokens. Set it lower to see
                           the chat forget, or to keep the requests small and fast.
        post               the function that sends a request (see http_post)
    """

    system_prompt: SystemPrompt | None = ASSISTANT_PROMPT
    max_tokens: int = 512
    temperature: float = 0.7
    max_prompt_tokens: int | None = None
    post: Post = field(default_factory=http_post)
    # The conversation so far, without the system prompt: user and assistant messages, in
    # order. It is the chat's only memory.
    history: list[dict] = field(default_factory=list)

    def messages(self) -> list[dict]:
        """The messages that go to the model: the system prompt first, then the history."""
        system = []
        if self.system_prompt is not None:
            system = [{"role": "system", "content": self.system_prompt.text}]
        return system + self.history

    def tokenize(self, messages: list[dict] | None = None) -> dict:
        """Ask the server what the model receives for some messages.

        In:  the messages; None means the conversation as it is now (self.messages()).
        Out: the server's answer from /tokenize: "count" (the number of tokens),
             "max_model_len" (the context window), "tokens" (the token numbers) and
             "prompt" (the exact text, written by the chat template, ending with the start
             of the assistant's turn).
        """
        if messages is None:
            messages = self.messages()
        return self.post("/tokenize", {"messages": messages})

    def last_prompt(self) -> dict:
        """What the model read for its last answer: /tokenize of the conversation without
        that answer. (Before the first answer: the conversation as it is.)"""
        messages = self.messages()
        if messages and messages[-1]["role"] == "assistant":
            messages = messages[:-1]
        return self.tokenize(messages)

    def ask(self, text: str) -> Reply:
        """Send a new user message, with the whole conversation before it, and get the answer.

        In:  the user's text.
        Out: a Reply with the answer and its numbers. The question and the answer are added
             to the history, so the next question is sent together with them.
        """
        saved = list(self.history)  # a copy, to go back to if the question fails
        self.history.append({"role": "user", "content": text})
        try:
            dropped = self.make_room()
            body = {
                "messages": self.messages(),
                "max_tokens": self.max_tokens,
                "temperature": self.temperature,
            }
            answer = self.post("/v1/chat/completions", body)
        except Exception:
            # Nothing was answered: go back to the history as it was before the question,
            # with no question left without an answer and no old turn lost.
            self.history = saved
            raise
        choice = answer["choices"][0]
        reply_text = choice["message"]["content"]
        self.history.append({"role": "assistant", "content": reply_text})
        return Reply(
            text=reply_text,
            prompt_tokens=answer["usage"]["prompt_tokens"],
            completion_tokens=answer["usage"]["completion_tokens"],
            finish_reason=choice["finish_reason"],
            dropped=dropped,
        )

    def make_room(self) -> int:
        """Drop the oldest turns until the conversation fits into its budget.

        Out: the number of messages dropped (0 when everything fits).

        The budget is max_prompt_tokens, or else the context window minus max_tokens, so
        that the answer always has room. The rule:
          - the system prompt is never dropped: it holds the instructions;
          - the newest message (the question being asked) is never dropped;
          - messages go in whole turns, oldest first, so that the conversation still starts
            with a user message after the system prompt, as the model saw in its training.
        If even the system prompt and the newest message do not fit, it raises ChatError.
        """
        dropped = 0
        while True:
            info = self.tokenize()  # the server counts the tokens of the whole conversation
            budget = self.max_prompt_tokens or info["max_model_len"] - self.max_tokens
            if info["count"] <= budget:
                return dropped
            if len(self.history) <= 1:
                raise ChatError(
                    f"The newest message and the system prompt take {info['count']} tokens, "
                    f"more than the budget of {budget}. Shorten the message."
                )
            # Drop the oldest message, then any assistant messages that would now come first.
            self.history.pop(0)
            dropped += 1
            while len(self.history) > 1 and self.history[0]["role"] == "assistant":
                self.history.pop(0)
                dropped += 1

    def reset(self) -> None:
        """Forget the whole conversation. The system prompt stays."""
        self.history.clear()
