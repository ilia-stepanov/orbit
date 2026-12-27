"""Does Qwen3's thinking mode stop the SQL that PostgreSQL refuses? One candidate fix of
'Where the SQL goes wrong', measured on the development questions.

How to run it, from the project folder (~/orbit). It loads Qwen3-8B itself (about 17 GB on
one graphics card), so stop the model server first if both do not fit on your card:

    CUDA_VISIBLE_DEVICES=0 uv run python labs/112-where-the-sql-goes-wrong/thinking_lab.py \
        --name dev-shots-embed-3-thinking --only library_state_shares,sessions_by_device

Our measured run used another card of the same server (CUDA_VISIBLE_DEVICES=5) and the nine
development questions whose primary kind is sql-rule (the list is printed by
`failure_kinds.py fix dev-shots-embed-3 dev-shots-embed-3-hints`).

What this script does:
    1. It loads Qwen3-8B with the transformers library, in half precision (float16, the
       V100 has no bfloat16).
    2. It plays the model server for generate.ask(): ThinkingModel.post() takes the same
       request body as the server, writes the chat prompt with enable_thinking=True, lets
       the model think and answer, cuts the thinking (everything up to "</think>") off, and
       returns the answer in the server's form. The sampling settings are those of Qwen3's
       model card for thinking (temperature 0.6, top-p 0.95, top-k 20), because greedy
       decoding can make the thinking repeat itself forever ('Thinking models and choosing
       a model'); the random generator is started from a seed made of the request, so the
       same request gives the same reply on this machine.
    3. It runs the exam's own `run` command of orbit.evals.sql_exam with the variant
       shots-embed-3 (the product), the examples half, and this client in place of the
       server's: same prompt, same examples, same repair loop, same comparison, same report
       (evals/reports/sql-exam-<name>.json). Replies are kept in their own cache file,
       data/text_to_sql/thinking-cache.jsonl, under the model name "qwen3-8b-thinking", so a
       thinking reply can never answer a request of the product without thinking.

Words used below:
    thinking mode   Qwen3 writes its reasoning between <think> and </think> before the answer
    seed            the number that starts the random generator: the same seed, the same picks
    float16         numbers of 16 bits: half the memory of 32-bit numbers
"""

import argparse
import hashlib
import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODEL_PATH = Path.home() / "models" / "Qwen3-8B"
CACHE = ROOT / "data" / "text_to_sql" / "thinking-cache.jsonl"
MODEL_NAME = "qwen3-8b-thinking"  # part of every cache key: never the product's "qwen3-8b"
END_OF_THINKING = 151668  # the token "</think>" of Qwen3's tokenizer
THINK_BUDGET = 6000  # the most tokens thinking and answer may take together
# The model card's settings for thinking (sampling, never greedy).
SAMPLING = {"do_sample": True, "temperature": 0.6, "top_p": 0.95, "top_k": 20}


class ThinkingModel:
    """Plays the model server with Qwen3's thinking switched on.

    post(path, body) takes the body of POST /v1/chat/completions and returns the server's
    answer: {"choices": [{"message": {"content": ...}, "finish_reason": ...}], "usage": ...}.
    """

    def __init__(self, path: Path = MODEL_PATH):
        """Load the tokenizer and the model onto the graphics card (float16)."""
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.torch = torch
        self.tokenizer = AutoTokenizer.from_pretrained(path)
        self.model = AutoModelForCausalLM.from_pretrained(
            path, dtype=torch.float16, device_map="cuda"
        )
        self.thinking_tokens: list[int] = []  # per reply, for the summary

    def post(self, path: str, body: dict) -> dict:
        """Think, answer, and return the answer without the thinking."""
        messages = body["messages"]
        # enable_thinking=True: the template lets the model write <think> ... </think> first.
        prompt = self.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True, enable_thinking=True
        )
        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.model.device)
        # A seed made of the request: the same request always gets the same random picks.
        seed = int(hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:8], 16)
        self.torch.manual_seed(seed)
        started = time.perf_counter()
        output = self.model.generate(**inputs, max_new_tokens=THINK_BUDGET, **SAMPLING)
        seconds = time.perf_counter() - started
        reply = output[0, inputs.input_ids.shape[1] :].tolist()
        if END_OF_THINKING in reply:
            cut = len(reply) - reply[::-1].index(END_OF_THINKING)
            answer_ids, finish = reply[cut:], "stop"
        else:  # the thinking never ended: no answer (ask() repairs it as "cut off")
            cut, answer_ids, finish = len(reply), [], "length"
        self.thinking_tokens.append(cut)
        text = self.tokenizer.decode(answer_ids, skip_special_tokens=True).strip()
        print(f"      thinking {cut} tokens, answer {len(answer_ids)} tokens, {seconds:.0f} s")
        return {
            "choices": [{"message": {"content": text}, "finish_reason": finish}],
            "usage": {"prompt_tokens": inputs.input_ids.shape[1], "completion_tokens": len(reply)},
        }


def main() -> None:
    """Run the exam's `run` command with the thinking model in place of the server."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--name", default="dev-shots-embed-3-thinking", help="the report's name")
    parser.add_argument("--only", default="", help="only these questions, names with commas")
    parser.add_argument("--half", choices=["exam", "examples"], default="examples")
    args = parser.parse_args()

    from orbit.evals import sql_exam
    from orbit.evals.harness import CachingClient, ModelCache
    from orbit.text_to_sql import generate

    thinker = ThinkingModel()

    def thinking_client(server: str, fresh: bool = False, cache_file=None):
        """make_client's place: the thinking model behind its own cache."""
        return CachingClient(thinker.post, ModelCache(CACHE), MODEL_NAME, fresh)

    # The exam's run command asks generate for its client and its model's name: give it ours.
    generate.make_client = thinking_client
    generate.server_model = lambda server: MODEL_NAME
    run_args = argparse.Namespace(
        name=args.name, variant="shots-embed-3", fresh=False, rerun_sql=False,
        only=args.only, half=args.half, server="local transformers, thinking on",
    )  # fmt: skip
    sql_exam.cmd_run(run_args)
    if thinker.thinking_tokens:
        counts = sorted(thinker.thinking_tokens)
        print(json.dumps({"replies written now": len(counts), "thinking tokens, median": counts[len(counts) // 2], "largest": counts[-1]}))  # fmt: skip


if __name__ == "__main__":
    main()
