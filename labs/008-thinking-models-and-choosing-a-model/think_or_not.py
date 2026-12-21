"""Thinking on or off? Ask Qwen3-8B the same questions both ways, and measure the difference.

Run (from the project folder, on GPU 0):

    CUDA_VISIBLE_DEVICES=0 uv run python labs/008-thinking-models-and-choosing-a-model/think_or_not.py --quick
    CUDA_VISIBLE_DEVICES=0 uv run python labs/008-thinking-models-and-choosing-a-model/think_or_not.py

The first command asks two questions (one easy, one hard) and takes about two minutes. The
second asks all 16 questions of questions.py, three times each way, and takes almost an hour and
a half on our server: start it at the end of a day. Both print a table at the end and save every
answer, with the model's thinking, into a JSON file in this folder, for example
results-Qwen3-8B.json.

To try a smaller model of the same family, download it once (3.8 GB) and name its folder:

    uv run hf download Qwen/Qwen3-1.7B --local-dir ~/models/Qwen3-1.7B
    CUDA_VISIBLE_DEVICES=0 uv run python labs/008-thinking-models-and-choosing-a-model/think_or_not.py --model ~/models/Qwen3-1.7B

What the script does:
    1. Loads Qwen3-8B onto the graphics card, with the same code as Orbit's model server, and
       prints its "model card": size, memory, the longest text it can read, its license.
    2. Sends one tiny warm-up request, so that the one-time work of the card (the cold start
       from 'Serve the model as an API') does not slow down the first real question.
    3. Asks every question twice: with thinking off, then with thinking on. For each answer
       it measures the tokens of thinking, the tokens of the answer, the seconds until the
       answer starts, and the seconds in total, and checks the number on the last line.
    4. Prints, for the easy and the hard questions, how many answers were right and what
       they cost on average, and saves everything into a JSON file.

Words used below:
    token        a small piece of text (a word or a part of one) that the model reads and
                 writes as one unit
    thinking     Qwen3 can write out its reasoning before it answers, between the markers
                 <think> and </think>. A chat app usually hides that part; the person sees
                 only what comes after </think>.
    thinking tokens   the tokens between <think> and </think>. They take as long to write as
                 any other token, and paid services bill them like answer tokens.
    chat template     the model's exact chat format: the messages are put into it before the
                 model reads them (see 'Messages, roles and the context window')
    sampling     picking each next token at random, weighted by how likely the model finds it,
                 instead of always taking the most likely one (see 'Tokens and generation')
    seed         the starting number of the random number generator. The same seed gives
                 the same "random" picks, so a run can be repeated exactly on the same machine.
    JSON         a text format for data, such as {"id": "e1-sum", "right": true}
"""

import argparse
import json
import re
import statistics
import time
from pathlib import Path

import torch
from transformers import StoppingCriteria

# The code that loads the model is the one of Orbit's model server, from 'Serve the model as
# an API'. Here we only use its loading part, and call the model directly, because the
# server always switches thinking off.
from orbit.serving.llm_server import MODEL_PATH, LocalModel

# questions.py lies in the same folder as this script; Python looks there first.
from questions import QUESTIONS

HERE = Path(__file__).parent  # the folder of this script

# The number of the token "</think>" in Qwen3's vocabulary (the list of all its tokens). It
# ends the thinking; the answer for the person starts after it. The model card of Qwen3 gives
# this number, and the script checks it against the tokenizer when it starts.
END_OF_THINKING = 151668

# What we add to every question, so that a program can find the answer: the number on the
# model's last line, after "Answer:".
ANSWER_FORMAT = "\n\nEnd your reply with one last line of the form 'Answer: <number>'."

# The sampling settings that the makers of Qwen3 recommend for each mode (in the model card,
# ~/models/Qwen3-8B/README.md, "Best Practices"). For thinking they warn against greedy
# decoding (always taking the most likely token): the thinking can then repeat itself forever.
#   temperature  below 1 makes likely tokens even more likely, so the text is less random
#   top_p        pick only among the most likely tokens that together reach this probability
#   top_k        pick only among the 20 most likely tokens
SETTINGS = {
    "off": {"do_sample": True, "temperature": 0.7, "top_p": 0.8, "top_k": 20},
    "on": {"do_sample": True, "temperature": 0.6, "top_p": 0.95, "top_k": 20},
}


class ClockAtEndOfThinking(StoppingCriteria):
    """Notes the moment at which the model writes "</think>", the end of its thinking.

    generate() asks a "stopping criteria" after every new token whether to stop. This one
    never stops anything: it only looks at the newest token and writes down the time when it
    is "</think>". From that moment the person would start to see the answer.
    """

    def __init__(self):
        self.at = None  # the moment, from time.perf_counter(), or None if it never came

    def __call__(self, input_ids: torch.LongTensor, scores, **kwargs) -> torch.BoolTensor:
        if self.at is None and input_ids[0, -1].item() == END_OF_THINKING:
            self.at = time.perf_counter()
        # One "no, do not stop" for each text being written (we write one).
        return torch.zeros(input_ids.shape[0], dtype=torch.bool, device=input_ids.device)


def find_answer(text: str) -> float | None:
    """Find the number on the last "Answer: ..." line of a reply.

    In:  the reply, without the thinking.
    Out: the number, for example 153.85, or None if there is no such line.
    Commas between thousands ("1,000") and a dollar sign ("$75") are allowed.
    """
    # A regular expression (a pattern for text): "Answer:", spaces, maybe a "$", then a number
    # made of digits, commas and at most one decimal point, maybe with a minus in front.
    found = re.findall(r"Answer:\**\s*\$?\s*(-?[\d,]*\.?\d+)", text)
    if not found:
        return None
    return float(found[-1].replace(",", ""))  # the last match, without commas


def split_thinking(token_ids: list[int], thinking: str) -> tuple[list[int], list[int]]:
    """Cut the tokens of a reply into the thinking and the answer.

    In:  the token numbers the model wrote, and "on" or "off".
    Out: (the tokens up to and including the last "</think>", the tokens after it).
    With thinking off there is no "</think>", and everything is answer. With thinking on and
    no "</think>", the model never finished thinking (the reply was cut off by the limit), so
    everything is thinking and there is no answer.
    """
    if END_OF_THINKING not in token_ids:
        return (token_ids, []) if thinking == "on" else ([], token_ids)
    # The place of the last "</think>": search the reversed list for the first one.
    cut = len(token_ids) - token_ids[::-1].index(END_OF_THINKING)
    return token_ids[:cut], token_ids[cut:]


def ask(loaded: LocalModel, question: dict, thinking: str, seed: int, max_tokens: int) -> dict:
    """Ask the model one question with thinking "on" or "off", and measure the reply.

    In:  the loaded model, one question from questions.py, "on" or "off", the seed for the
         random picks, and the longest reply allowed, in tokens (thinking included).
    Out: a dict with the reply, its token counts, its times, and whether it was right.
    """
    tokenizer, model = loaded.tokenizer, loaded.model
    messages = [{"role": "user", "content": question["question"] + ANSWER_FORMAT}]
    # enable_thinking switches the thinking on or off inside the chat template. With False,
    # the template adds an empty "<think>\n\n</think>" block itself, so the model starts
    # the answer at once.
    prompt = tokenizer.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True, enable_thinking=(thinking == "on")
    )
    inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
    prompt_tokens = inputs.input_ids.shape[1]

    torch.manual_seed(seed)  # the same seed gives the same random picks on the next run
    clock = ClockAtEndOfThinking()
    start = time.perf_counter()
    output = model.generate(
        **inputs,
        max_new_tokens=max_tokens,  # stop here even if the model has not finished
        stopping_criteria=[clock],
        **SETTINGS[thinking],
    )
    seconds = time.perf_counter() - start

    # The output is the prompt followed by the reply: keep only the reply.
    reply_ids = output[0, prompt_tokens:].tolist()
    thinking_ids, answer_ids = split_thinking(reply_ids, thinking)
    answer_text = tokenizer.decode(answer_ids, skip_special_tokens=True).strip()
    found = find_answer(answer_text)
    return {
        "id": question["id"],
        "group": question["group"],
        "thinking": thinking,
        "seed": seed,
        "right_answer": question["answer"],
        "model_answer": found,
        # Right if the number is equal to the right one (a tiny difference is allowed,
        # because 153.85 stored as a decimal number is not exact).
        "right": found is not None and abs(found - question["answer"]) < 1e-6,
        "thinking_tokens": len(thinking_ids),
        "answer_tokens": len(answer_ids),
        # Hit the limit: the reply was cut off before the model finished it.
        "cut_off": len(reply_ids) >= max_tokens,
        # The seconds until the answer starts: until "</think>" with thinking on (the
        # person waits for all the thinking), zero with thinking off. If the thinking never
        # ended, no answer ever started: the person waited the whole time for nothing.
        "seconds_to_answer": round(
            clock.at - start if clock.at else (seconds if thinking == "on" else 0.0), 2
        ),
        "seconds_total": round(seconds, 2),
        "answer_text": answer_text,
        "thinking_text": tokenizer.decode(thinking_ids, skip_special_tokens=True).strip(),
    }


def summarize(runs: list[dict]) -> list[dict]:
    """Sum up the runs for each group of questions and each mode.

    In:  the list of all measured replies.
    Out: one row for each (group, mode): how many replies were right, and the averages of the
         token counts and the times. The average is the sum divided by the number of replies.
    """
    rows = []
    for group in ("easy", "hard"):
        for thinking in ("off", "on"):
            these = [r for r in runs if r["group"] == group and r["thinking"] == thinking]
            if not these:
                continue
            rows.append(
                {
                    "group": group,
                    "thinking": thinking,
                    "right": sum(r["right"] for r in these),
                    "replies": len(these),
                    "thinking_tokens": statistics.mean(r["thinking_tokens"] for r in these),
                    "answer_tokens": statistics.mean(r["answer_tokens"] for r in these),
                    "seconds_to_answer": statistics.mean(r["seconds_to_answer"] for r in these),
                    "seconds_total": statistics.mean(r["seconds_total"] for r in these),
                    "seconds_max": max(r["seconds_total"] for r in these),
                    "cut_off": sum(r["cut_off"] for r in these),
                }
            )
    return rows


def model_card(loaded: LocalModel, path: Path) -> dict:
    """Collect the facts about the model that matter when you choose one.

    In:  the loaded model, and the folder it was loaded from.
    Out: the number of parameters (the learned numbers), the memory they take on the card,
         the longest text the model can read (its context window, from its settings file),
         and the first line of its license file.
    """
    model = loaded.model
    license_file = path / "LICENSE"
    return {
        "parameters_billions": round(sum(p.numel() for p in model.parameters()) / 1e9, 2),
        "gpu_memory_gib": round(torch.cuda.memory_allocated() / 1024**3, 1),  # bytes -> GiB
        # max_position_embeddings: the most tokens (prompt and reply together) it can handle.
        "context_tokens": model.config.max_position_embeddings,
        "license": license_file.read_text().strip().splitlines()[0].strip(),
    }


def main() -> None:
    # --- read the settings from the command line --------------------------------------------
    parser = argparse.ArgumentParser(description="Thinking on or off: what it costs and buys.")
    parser.add_argument("--quick", action="store_true", help="two questions, one run each")
    parser.add_argument("--repeats", type=int, default=3, help="runs per question and mode")
    parser.add_argument("--max-tokens", type=int, default=8192, help="longest reply, in tokens")
    parser.add_argument("--model", type=Path, default=MODEL_PATH, help="the model's folder")
    args = parser.parse_args()
    if args.quick:
        questions = [q for q in QUESTIONS if q["id"] in ("e3-ride", "h3-date")]
        repeats, out_file = 1, HERE / f"results-{args.model.name}-quick.json"
    else:
        questions, repeats = QUESTIONS, args.repeats
        out_file = HERE / f"results-{args.model.name}.json"

    # --- 1. load the model and print its model card ------------------------------------------
    loaded = LocalModel(args.model)
    assert loaded.tokenizer.convert_ids_to_tokens(END_OF_THINKING) == "</think>"
    card = model_card(loaded, args.model)
    print(
        f"Model card of {args.model.name}:",
        ", ".join(f"{name} = {value}" for name, value in card.items()),
    )

    # --- 2. warm up the card -----------------------------------------------------------------
    ask(loaded, QUESTIONS[0], "off", seed=0, max_tokens=4)

    # --- 3. ask every question with thinking off and on --------------------------------------
    runs = []
    print(
        f"\n{'question':14} {'thinking':8} {'right?':6} {'think tok':>9} {'answer tok':>10}"
        f" {'to answer':>9} {'total':>7}"
    )
    for repeat in range(repeats):
        for question in questions:
            for thinking in ("off", "on"):
                # A different seed for each question and run. The question's place in the full
                # list is part of it, so --quick repeats exactly the first run of the full lab.
                seed = 1000 * repeat + QUESTIONS.index(question)
                run = ask(loaded, question, thinking, seed, args.max_tokens)
                runs.append(run)
                print(
                    f"{run['id']:14} {thinking:8} {'yes' if run['right'] else 'NO':6}"
                    f" {run['thinking_tokens']:9} {run['answer_tokens']:10}"
                    f" {run['seconds_to_answer']:8.1f}s {run['seconds_total']:6.1f}s"
                    + ("  (cut off)" if run["cut_off"] else "")
                )

    # --- 4. sum up and save ------------------------------------------------------------------
    rows = summarize(runs)
    print(
        f"\n{'group':5} {'thinking':8} {'right':>7} {'think tok':>9} {'answer tok':>10}"
        f" {'to answer':>9} {'total':>7} {'slowest':>8}"
    )
    for row in rows:
        print(
            f"{row['group']:5} {row['thinking']:8} {row['right']:>3}/{row['replies']:<3}"
            f" {row['thinking_tokens']:9.0f} {row['answer_tokens']:10.0f}"
            f" {row['seconds_to_answer']:8.1f}s {row['seconds_total']:6.1f}s"
            f" {row['seconds_max']:7.1f}s"
        )
    # The speed of writing: all tokens written, divided by all the seconds spent writing.
    tokens = sum(r["thinking_tokens"] + r["answer_tokens"] for r in runs)
    seconds = sum(r["seconds_total"] for r in runs)
    print(f"\nSpeed: {tokens} tokens in {seconds:.0f} s = {tokens / seconds:.1f} tokens/s")
    out_file.write_text(json.dumps({"model_card": card, "summary": rows, "runs": runs}, indent=1))
    print(f"Every reply, with its thinking, is in {out_file}")


if __name__ == "__main__":
    main()
