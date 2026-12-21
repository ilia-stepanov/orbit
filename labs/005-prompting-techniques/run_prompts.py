"""Score six ways of prompting on the same 20 refund questions, and pick the winner by numbers.

Run (the model server must already be running in another terminal, see
src/orbit/serving/llm_server.py):

    uv run python labs/005-prompting-techniques/run_prompts.py

Other ways to run it:

    ... run_prompts.py --only clear few_shot      score only these prompts
    ... run_prompts.py --show 16 zero_shot        show one case: the exact text the model
                                                  receives, and its whole reply
    ... run_prompts.py --server http://127.0.0.1:8001   use a server on another port

What the script does:
    1. Reads the 20 cases (customer messages with the right decision) and the 3 solved examples
       from cases.json, and the prompts from prompts.py.
    2. For every prompt and every case, sends the messages to the model server with
       temperature 0, so that the same prompt always gets the same reply.
    3. Reads the decision out of each reply, and checks two things: is the decision right, and
       did the reply keep exactly the format we asked for?
    4. Prints a table: right decisions, replies in the right format, tokens written and seconds
       spent, for each prompt, and the numbers of the cases each prompt got wrong.
    5. Saves every reply into results.json next to this file, to read the mistakes later.

Words used below:
    prompt       everything we send to the model: here, a short list of messages
    case         one exam question: a customer message and the right decision
    label        the one-word decision: REFUND or NO_REFUND
    accuracy     the share of cases where the decision was right, here "right out of 20"
    format       the exact shape we asked for: one word, or reasoning and then "ANSWER: <label>"
    token        a small piece of text (a word or part of one) that the model reads and writes
    temperature  how much randomness the model uses when it picks the next token. 0 means none:
                 always the most likely token (greedy decoding)
    chat template  the model's own way of writing a list of messages as one text, with markers
                 such as <|im_start|>system. The server does this before the model reads it.
"""

import argparse
import json
import re
import time
from pathlib import Path

# httpx sends HTTP requests (the requests of the web) from Python, like curl in the terminal.
import httpx

# prompts.py, next to this file, holds the prompts as code.
from prompts import PROMPTS

HERE = Path(__file__).resolve().parent  # the folder of this script
MODEL_PATH = Path.home() / "models" / "Qwen3-8B"  # only its tokenizer is used, for --show
# The longest reply allowed, in tokens. Enough for reasoning; a one-word reply stops far earlier.
MAX_TOKENS = 600


def ask(server: str, messages: list[dict]) -> dict:
    """Send one list of messages to the model server and wait for the whole reply.

    In:  the server's address and the messages.
    Out: the text of the reply, why it ended ("stop" or "length"), how many tokens the prompt
         had and the reply had, and the seconds the request took.
    """
    body = {"messages": messages, "max_tokens": MAX_TOKENS, "temperature": 0}
    start = time.perf_counter()
    # timeout=300: give up if the server has not answered within 5 minutes.
    response = httpx.post(f"{server}/v1/chat/completions", json=body, timeout=300)
    response.raise_for_status()  # stop with an error if the answer is not "200 OK"
    answer = response.json()
    return {
        "reply": answer["choices"][0]["message"]["content"],
        "finish_reason": answer["choices"][0]["finish_reason"],
        "prompt_tokens": answer["usage"]["prompt_tokens"],
        "reply_tokens": answer["usage"]["completion_tokens"],
        "seconds": time.perf_counter() - start,
    }


def read_label(reply: str, reasons_first: bool) -> tuple[str | None, bool]:
    """Read the decision out of a reply, the way a program that uses it would.

    In:  the reply text, and whether the prompt asked for reasoning first.
    Out: (the label, or None if the reply contains none; True if the reply kept the exact
         format we asked for).

    Exact format: without reasoning, the whole reply is one label. With reasoning, the last
    line is "ANSWER: <label>". A reply in another shape is still read, leniently: the last
    label that appears anywhere in it counts. So the table can show both numbers: how often
    the decision was right, and how often the format was kept.
    """
    text = reply.strip()
    last_line = text.splitlines()[-1].strip() if text else ""
    if reasons_first:
        exact = re.fullmatch(r"ANSWER:\s*(REFUND|NO_REFUND)", last_line)
    else:
        exact = re.fullmatch(r"(REFUND|NO_REFUND)", text)
    if exact:
        return exact.group(1), True
    # \b means "a word starts or ends here". "_" counts as part of a word, so \bREFUND\b does
    # not match the REFUND inside NO_REFUND.
    found = re.findall(r"\b(NO_REFUND|REFUND)\b", text)
    return (found[-1] if found else None), False


def build(name: str, case: dict, examples: list[dict]) -> list[dict]:
    """The messages that the prompt called `name` sends for one case."""
    make, uses_examples, _ = PROMPTS[name]
    return make(case, examples) if uses_examples else make(case)


def show(server: str, case_id: int, name: str, cases: list[dict], examples: list[dict]) -> None:
    """Print, for one case and one prompt, the exact text the model receives and its reply.

    This is the first step when the model ignores an instruction: look at what it really got.
    """
    # The tokenizer is the part of the model that cuts text into tokens. It also holds the
    # chat template. Loading it takes a second and needs no graphics card.
    from transformers import AutoTokenizer

    case = next(c for c in cases if c["id"] == case_id)
    messages = build(name, case, examples)
    tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
    # The same call the server makes: the messages become one text in the chat template.
    #   tokenize=False           give back text, not token numbers
    #   add_generation_prompt    end with the marker that says "now the assistant speaks"
    #   enable_thinking=False    Qwen3 answers without writing hidden reasoning first,
    #                            as our server always asks
    text = tokenizer.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True, enable_thinking=False
    )
    print(f"===== What the model receives ({len(tokenizer(text).input_ids)} tokens) =====")
    print(text)
    result = ask(server, messages)
    print(f"===== Its reply ({result['reply_tokens']} tokens, {result['finish_reason']}) =====")
    print(result["reply"])
    print(f"===== The right decision: {case['answer']}. {case['why']}")


def main() -> None:
    # --- read the command line ------------------------------------------------------------------
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--server", default="http://127.0.0.1:8000", help="the server's address")
    parser.add_argument("--only", nargs="+", choices=list(PROMPTS), help="score only these")
    parser.add_argument("--show", nargs=2, metavar=("CASE", "PROMPT"), help="show one case")
    args = parser.parse_args()

    # --- 1. the exam and the solved examples ------------------------------------------------------
    data = json.loads((HERE / "cases.json").read_text())
    cases, examples = data["cases"], data["examples"]

    if args.show:
        show(args.server, int(args.show[0]), args.show[1], cases, examples)
        return

    # The first request after the server starts is slower (one-time work on the card), so send
    # a tiny one first, to keep it out of the timings.
    ask(args.server, [{"role": "user", "content": "Hi"}])

    names = args.only or list(PROMPTS)
    saved = {}  # every reply, by prompt name, for results.json
    print(f"{'prompt':<18} {'right':>6} {'format':>7} {'tokens/reply':>13} {'seconds':>8}  wrong")
    for name in names:
        reasons_first = PROMPTS[name][2]
        rows = []
        # --- 2. send every case with this prompt ---------------------------------------------
        for case in cases:
            result = ask(args.server, build(name, case, examples))
            # --- 3. read and check the decision ----------------------------------------------
            label, exact = read_label(result["reply"], reasons_first)
            rows.append(
                {
                    "id": case["id"],
                    "label": label,
                    "right": label == case["answer"],
                    "format_ok": exact,
                    **result,
                }
            )
        # --- 4. one line of the table for this prompt -----------------------------------------
        right = sum(row["right"] for row in rows)
        format_ok = sum(row["format_ok"] for row in rows)
        tokens = sum(row["reply_tokens"] for row in rows) / len(rows)  # average per reply
        seconds = sum(row["seconds"] for row in rows)  # for all 20 cases together
        wrong = ", ".join(str(row["id"]) for row in rows if not row["right"]) or "-"
        print(
            f"{name:<18} {right:>3}/{len(rows)} {format_ok:>4}/{len(rows)} "
            f"{tokens:>13.1f} {seconds:>8.1f}  {wrong}"
        )
        saved[name] = rows

    # --- 5. keep every reply, to read the mistakes ------------------------------------------------
    out = HERE / "results.json"
    out.write_text(json.dumps(saved, indent=1, ensure_ascii=False))
    print(f"\nEvery reply is saved in {out}")


# Run main() when this file is started as a program, but not when another file imports it.
if __name__ == "__main__":
    main()
