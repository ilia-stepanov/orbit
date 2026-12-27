"""How long the model takes to READ each layer of the schema description, before it writes.

Every token of the system prompt is read again at every question. This script measures what
that costs in time: for each set of layers it sends the system prompt and one question with
max_tokens=1 (the model reads everything and writes a single token), several times, and
prints the median time. The difference between two lines is the reading time of the layers
in between.

How to run it, from the project folder (~/orbit), with the model server running and idle
(another request in the queue would be counted as waiting), and the database and reader
account of 'A safe SQL tool':

    uv run python labs/110-the-schema-as-context/measure_prefill.py
    uv run python labs/110-the-schema-as-context/measure_prefill.py --server http://127.0.0.1:8104 --runs 5

What this script does:
    1. It reads the schema, the data dictionary and the sample rows once.
    2. For each set of layers (names; + descriptions; + samples; + values; + definitions) it
       builds the system prompt exactly as the exam's variants do.
    3. It asks the server to count the prompt's tokens (POST /tokenize, the exact count with
       the chat template), then sends the request `runs` times with max_tokens=1 and
       temperature 0, straight to the server (no cache: a cached reply takes no time).
    4. It prints the tokens and the median seconds of each set.

Words used below:
    prefill     the model's reading of the whole prompt before its first written token; on a
                graphics card it handles many tokens at once, so it is much faster per token
                than writing, but it grows with the prompt
    median      the middle value of the runs: half were faster, half slower
"""

import argparse
import statistics
import time

import httpx

from orbit.text_to_sql.generate import read_schema, system_prompt
from orbit.text_to_sql.safe_sql import reader_connect
from orbit.text_to_sql.schema_context import LAYERS, build_context, load_dictionary, read_samples

QUESTION = "What was the revenue of each month of 2018?"  # any question: only its length counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--server", default="http://127.0.0.1:8000")
    parser.add_argument("--runs", type=int, default=5, help="requests per set of layers")
    args = parser.parse_args()

    # 1. The schema, the dictionary and the samples, once.
    with reader_connect(connect_timeout=5) as conn:
        schema = read_schema(conn)
        samples = read_samples(schema, conn=conn)
    dictionary = load_dictionary()

    print(f"{'layers':<54} {'tokens':>7} {'median s':>9}")
    for i in range(len(LAYERS)):
        layers = LAYERS[: i + 1]
        # 2. The system prompt as the exam's variant ctx-<last layer> builds it.
        system = system_prompt(schema, context=build_context(schema, dictionary, layers, samples))
        messages = [{"role": "system", "content": system}, {"role": "user", "content": QUESTION}]
        # 3. The exact token count, then the timed requests (max_tokens=1: read, write one).
        tokens = httpx.post(f"{args.server}/tokenize", json={"messages": messages}, timeout=60)
        body = {"messages": messages, "max_tokens": 1, "temperature": 0}
        seconds = []
        for _ in range(args.runs):
            started = time.perf_counter()
            reply = httpx.post(f"{args.server}/v1/chat/completions", json=body, timeout=300)
            reply.raise_for_status()
            seconds.append(time.perf_counter() - started)
        # 4. One line per set of layers.
        name = " + ".join(layers)
        print(f"{name:<54} {tokens.json()['count']:>7} {statistics.median(seconds):>9.3f}")


if __name__ == "__main__":
    main()
