"""Read 16 customer messages into support tickets, in five ways, and count what goes wrong.

Run it with the model server running (src/orbit/serving/llm_server.py), from the project folder:

    uv run python scripts/structured_demo.py                        # five ways, ~5 minutes
    uv run python scripts/structured_demo.py --temperature 1.0      # with randomness
    uv run python scripts/structured_demo.py --ways repair json     # the two other ways
    uv run python scripts/structured_demo.py --server http://127.0.0.1:8061

What the script does:
    1. It holds 16 made-up messages to Orbit's support, in five languages, each with the
       category a person would give it. Some are tricky on purpose: quotes inside the
       text, two order numbers, an order number in the wrong form.
    2. It reads every message into a SupportTicket (the form in src/orbit/llm/structured.py)
       in up to seven ways. Three use a short prompt that does NOT show the schema, to see
       what the server alone can enforce; four show the schema in the system prompt:
         naive      short prompt, nothing enforced, the answer read exactly as written
         json_mode  short prompt, JSON mode: the server makes sure the answer is JSON
         forced     short prompt, constrained decoding: the server makes sure the answer
                    fits the schema, which the model never saw
         prompt     schema in the prompt, nothing enforced, read exactly as written
         repair     schema in the prompt, nothing enforced, JSON cut out of any ```json
                    fences, up to 3 tries with feedback when a check fails
         json       schema in the prompt, JSON mode, 1 try
         schema     schema in the prompt, constrained decoding, and up to 3 tries with
                    feedback for the rules that the server cannot enforce. Orbit's way.
       By default it runs naive, json_mode, forced, prompt and schema.
    3. For each way it prints how many answers passed all checks, how many tries it took,
       the first problem it met, how often the category matched ours, and the time.

Words used below:
    JSON          a text format for data: {"name": value}, lists, "text", numbers, true/false/null
    schema        the description of the form: its fields, their types and allowed values
    ticket        one customer message, read into the form (SupportTicket)
    attempt       one try: one request to the model, and the checks of its answer
    valid         an answer that passed all three checks: JSON, schema, and our own rules
    token         a small piece of text that the model writes in one step
"""

import argparse
import time

from orbit.llm.chat import http_post
from orbit.llm.structured import SupportTicket, ask_structured, form_instructions, ticket_rules

# The 16 messages, each with the categories that a person would accept for it. Most have one
# right category; message 14 could fairly be either of two.
MESSAGES = [
    ("Where is my food?? Order OR-20417, it's been an hour and a half.", {"late_delivery"}),
    (
        "Hi, the bag from order OR-31852 had no fries in it. Not a big deal, just letting you know.",
        {"missing_item"},
    ),
    (
        "Olá, o meu pedido OR-55120 chegou com a pizza errada: pedi margherita e veio de atum.",
        {"wrong_item"},
    ),
    (
        "My driver was rude and drove way too fast. I want to talk to a real person.",
        {"driver"},
    ),
    (
        "I was charged twice for order OR-77031! Fix this now or I call my bank.",
        {"payment"},
    ),
    ("Can't log in since yesterday, the app says my password is wrong but it isn't.", {"account"}),
    (
        "Mi pedido OR-48213 llegó sin las bebidas y ya pagué. ¡Quiero hablar con una persona ya!",
        {"missing_item"},
    ),
    ("Just wanted to say the driver today was lovely, thank you!", {"other"}),
    ("The soup in OR-60498 spilled all over the bag, everything is soaked.", {"damaged_item"}),
    ("When will I get my refund for order OR-13377? You said 5 days, it's been 12.", {"refund"}),
    ("My order number is 4471, the delivery is late again.", {"late_delivery"}),
    ("طلبي رقم OR-90215 لم يصل بعد، مر أكثر من ساعتين", {"late_delivery"}),
    (
        "I left my umbrella in the car after my ride this morning. Can someone help me get it back?",
        {"driver"},
    ),
    (
        'The app says my order OR-28890 is "delivered" but nothing came. Where is it?',
        {"late_delivery", "missing_item"},
    ),
    ("Please delete my account and all my data.", {"account"}),
    (
        "I ordered OR-11111 and OR-22222 yesterday. The second one never arrived.",
        {"late_delivery", "missing_item"},
    ),
]

# A prompt with no schema: what people often write first.
NAIVE_PROMPT = "Turn the customer's message into a JSON support ticket."

# Each way: (the system prompt, the mode of ask_structured, tidy, the most tries).
#   mode   "prompt" = nothing enforced by the server, "json" = JSON mode, "schema" = the schema
#   tidy   True: cut the JSON out of ```json fences and words around it before reading it
WITH_SCHEMA = form_instructions(SupportTicket)  # the system prompt that shows the schema
WAYS = {
    "naive": (NAIVE_PROMPT, "prompt", False, 1),
    "json_mode": (NAIVE_PROMPT, "json", False, 1),
    "forced": (NAIVE_PROMPT, "schema", False, 1),
    "prompt": (WITH_SCHEMA, "prompt", False, 1),
    "repair": (WITH_SCHEMA, "prompt", True, 3),
    "json": (WITH_SCHEMA, "json", False, 1),
    "schema": (WITH_SCHEMA, "schema", True, 3),
}
DEFAULT_WAYS = ["naive", "json_mode", "forced", "prompt", "schema"]


def run_way(name: str, post, temperature: float, show: bool = False) -> dict:
    """Read all 16 messages in one way, print what went wrong, and give back the numbers.

    In:  the name of the way (a key of WAYS), the function that sends requests, the
         temperature (0 = always the most likely token; higher = more random), and show:
         True to print every answer and what was wrong with it.
    Out: a dict with the numbers of this way, for the table at the end.
    """
    print(f"--- {name}: {WAYS_TEXT[name]}")
    system_prompt, mode, tidy, tries = WAYS[name]
    valid = right_category = attempts = tokens = first_ok = shown = 0
    seconds = 0.0
    for message, categories in MESSAGES:
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": message},
        ]
        reply = ask_structured(
            SupportTicket,
            messages,
            mode=mode,
            max_attempts=tries,
            rules=ticket_rules(message),  # the order number must appear in the message
            tidy=tidy,
            temperature=temperature,
            post=post,
        )
        # Add up the numbers of every try of this message.
        attempts += len(reply.attempts)
        tokens += sum(attempt.tokens for attempt in reply.attempts)
        seconds += sum(attempt.seconds for attempt in reply.attempts)
        first_ok += reply.attempts[0].problem is None
        for attempt in reply.attempts:
            if show:  # --show: every answer, as the exact text the model wrote
                print(f"  {attempt.text!r}")
                print(f"    -> {attempt.problem or 'valid'}")
            elif attempt.problem:  # otherwise: the first 3 problems, shortened to one line
                shown += 1
                if shown <= 3:
                    print(f"    -> {attempt.problem[:110]}")
        if reply.ok:
            valid += 1
            right_category += reply.value.category in categories
    if shown > 3:
        print(f"    ... and {shown - 3} more problems (--show prints every answer)")
    print()
    return {
        "valid": valid,
        "first_ok": first_ok,
        "tries": attempts,
        "right": right_category,
        "seconds": seconds / len(MESSAGES),
        "speed": tokens / seconds,
    }


WAYS_TEXT = {
    "naive": "no schema in the prompt, nothing enforced, 1 try",
    "json_mode": "no schema in the prompt, JSON mode, 1 try",
    "forced": "no schema in the prompt, schema enforced, 1 try",
    "prompt": "schema in the prompt, nothing enforced, 1 try",
    "repair": "schema in the prompt, nothing enforced, fences cut away, up to 3 tries",
    "json": "schema in the prompt, JSON mode, 1 try",
    "schema": "schema in the prompt, schema enforced, up to 3 tries with feedback",
}


def main() -> None:
    # The settings that can be given on the command line (argparse reads them).
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--server", default="http://127.0.0.1:8000", help="the model server")
    parser.add_argument("--temperature", type=float, default=0, help="0 = no randomness")
    parser.add_argument("--ways", nargs="+", default=DEFAULT_WAYS, choices=list(WAYS))
    parser.add_argument("--show", action="store_true", help="print every answer")
    args = parser.parse_args()

    post = http_post(args.server)  # the function that sends one request to the server
    # One small request first, so that the one-time work of a fresh server (the cold start)
    # is not counted in the first way's time.
    post("/v1/chat/completions", {"messages": [{"role": "user", "content": "Hi"}], "max_tokens": 1})

    start = time.perf_counter()
    results = {name: run_way(name, post, args.temperature, args.show) for name in args.ways}

    # The table: one line per way.
    #   valid      tickets that passed all checks in the end
    #   1st try    tickets whose first answer passed all checks
    #   tries      requests sent in all (more than 16 means some answers were repaired)
    #   category   valid tickets whose category matched ours
    #   s/msg      seconds per message, all tries together
    #   tokens/s   how fast the model wrote, all tries together
    n = len(MESSAGES)
    print(
        f"{'way':<10} {'valid':>6} {'1st try':>8} {'tries':>6} {'category':>9} {'s/msg':>6}", end=""
    )
    print(f" {'tokens/s':>8}")
    for name, r in results.items():
        print(
            f"{name:<10} {r['valid']:>3}/{n} {r['first_ok']:>5}/{n} {r['tries']:>6} "
            f"{r['right']:>6}/{r['valid']:<2} {r['seconds']:>6.2f} {r['speed']:>8.1f}"
        )
    print(f"Done in {time.perf_counter() - start:.0f} s")


if __name__ == "__main__":
    main()
