"""Chat with Orbit's assistant in the terminal. It remembers the conversation.

Run (the model server must already be running in another terminal, see
src/orbit/serving/llm_server.py):

    uv run python scripts/chat.py                          # a chat that remembers
    uv run python scripts/chat.py --no-memory              # every question sent alone
    uv run python scripts/chat.py --max-prompt-tokens 200  # a tiny memory: watch it forget

Type a message and press Enter. Commands, typed instead of a message:
    /prompt   show the exact text that the model read for its last answer
    /history  list the messages that the chat keeps
    /reset    forget the conversation (the system prompt stays)
    /quit     stop (Ctrl+C works too)

What the script does:
    1. Reads the settings from the command line.
    2. Makes a Chat (src/orbit/llm/chat.py), which keeps the conversation.
    3. Reads your message, sends it with the whole conversation before it, and prints the
       answer with its numbers: how many tokens the model read (the whole conversation, so
       this number grows every turn) and how many it wrote.

Words used below:
    token          a small piece of text that the model reads and writes as one unit
    prompt         everything the model reads for one answer: the whole conversation,
                   written out by the chat template (the recipe that turns messages into text)
    system prompt  the first message, with the standing instructions for the assistant
    context window the most tokens the model can handle at once
"""

import argparse

# Chat keeps the conversation; ChatError is raised when the server refuses a message.
from orbit.llm.chat import SERVER, Chat, ChatError, http_post


def main() -> None:
    """Run the chat until the user types /quit or presses Ctrl+C."""
    # 1. The settings. argparse reads options like --no-memory from the command line.
    parser = argparse.ArgumentParser(description="Chat with Orbit's assistant.")
    parser.add_argument("--server", default=SERVER, help="the model server's address")
    parser.add_argument(
        "--no-memory", action="store_true", help="forget everything after each answer"
    )
    parser.add_argument(
        "--max-prompt-tokens",
        type=int,
        default=None,
        help="the most tokens the conversation may take; older turns are dropped",
    )
    args = parser.parse_args()

    # 2. The chat. temperature=0: always the most likely token, so a run can be repeated.
    chat = Chat(
        post=http_post(args.server),
        max_tokens=300,
        temperature=0,
        max_prompt_tokens=args.max_prompt_tokens,
    )
    print(f"System prompt: {chat.system_prompt.prompt_id}. Type /quit to stop.\n")

    # 3. One turn per pass of the loop.
    while True:
        try:
            text = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):  # Ctrl+D or Ctrl+C
            print()
            break
        if not text:
            continue
        if text == "/quit":
            break
        if text == "/prompt":
            # The exact text the model read for its last answer, with its special tokens,
            # and its length in tokens.
            info = chat.last_prompt()
            print(info["prompt"])
            print(f"[{info['count']} tokens of a context window of {info['max_model_len']}]\n")
            continue
        if text == "/history":
            for number, message in enumerate(chat.history, start=1):
                print(f"{number:>3}. {message['role']:>9}: {message['content'][:70]!r}")
            print()
            continue
        if text == "/reset":
            chat.reset()
            print("[conversation forgotten]\n")
            continue

        if args.no_memory:
            chat.reset()  # throw away the history: the model gets this question alone
        try:
            reply = chat.ask(text)
        except ChatError as error:
            print(f"[refused: {error}]\n")
            continue
        print(f"orbit> {reply.text}")
        dropped = f", dropped {reply.dropped} old messages" if reply.dropped else ""
        print(
            f"[read {reply.prompt_tokens} tokens, wrote {reply.completion_tokens}"
            f" ({reply.finish_reason}){dropped}]\n"
        )


if __name__ == "__main__":
    main()
