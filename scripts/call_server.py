"""Call Orbit's model server from Python, and measure how fast it answers.

Run (the server must already be running in another terminal, see
src/orbit/serving/llm_server.py):

    uv run python scripts/call_server.py

What the script does:
    1. Asks the server whether it is alive, and sends one tiny request to warm it up: the first
       request after the server starts is slower, because the GPU prepares its programs then.
    2. Sends a question and waits for the whole answer (no streaming). Measures the wait.
    3. Sends the same question with streaming, prints the answer piece by piece while it
       arrives, and measures the time to the first piece and the speed of the rest.
    4. Plays ten users who send a short question at the same moment. Measures how long each
       one waits for the first word, and the percentiles of those waits.

Words used below:
    server      the program that keeps the model loaded and answers requests
    request     one question sent to the server over HTTP (the language of the web)
    JSON        a text format for data, such as {"role": "user", "content": "Hi"}
    streaming   getting the answer piece by piece while it is being written
    token       a small piece of text (a word or a part of one) that the model reads and writes
    TTFT        time to first token: from sending the request to the first piece of the answer
    TPOT        time per output token: the average time between two tokens after the first
    throughput  how many tokens the server writes per second, for all users together
    percentile  p50 is the value that half of the requests stay under, p90 the value that
                90 out of 100 stay under
"""

import json
import math
import time
from concurrent.futures import ThreadPoolExecutor

# httpx is a library for sending HTTP requests from Python: the same job that curl does in the
# terminal, but from inside a program.
import httpx

SERVER = "http://127.0.0.1:8000"  # 127.0.0.1 means "this same computer"; 8000 is the port
QUESTION = "In two sentences: what is the difference between a data warehouse and a data lake?"
USERS = 10  # how many users send a request at the same moment in step 4


def ask(question: str, max_tokens: int) -> dict:
    """Send one question without streaming and wait for the whole answer.

    In:  the question, and the longest answer allowed, in tokens.
    Out: the server's JSON answer (as a Python dict), plus "seconds": how long we waited.
    """
    body = {
        "messages": [{"role": "user", "content": question}],
        "max_tokens": max_tokens,
        "temperature": 0,  # greedy: the same question always gets the same answer
    }
    start = time.perf_counter()
    # timeout=300: give up if the server has not answered within 5 minutes.
    response = httpx.post(f"{SERVER}/v1/chat/completions", json=body, timeout=300)
    response.raise_for_status()  # stop with an error if the answer is not "200 OK"
    answer = response.json()
    answer["seconds"] = time.perf_counter() - start
    return answer


def ask_streaming(question: str, max_tokens: int, show: bool) -> dict:
    """Send one question with streaming, and read the answer piece by piece.

    In:  the question, the longest answer in tokens, and whether to print the pieces.
    Out: a dict with the text, the token counts, "ttft" (seconds to the first piece of text)
         and "seconds" (seconds to the end of the answer).
    """
    body = {
        "messages": [{"role": "user", "content": question}],
        "max_tokens": max_tokens,
        "temperature": 0,
        "stream": True,
        # Ask for the token counts at the end of the stream (an OpenAI option).
        "stream_options": {"include_usage": True},
    }
    start = time.perf_counter()
    ttft, pieces, usage = None, [], {}
    # httpx.stream() hands us the answer while it is still arriving, instead of waiting for
    # all of it. iter_lines() gives it back one line at a time.
    with httpx.stream("POST", f"{SERVER}/v1/chat/completions", json=body, timeout=300) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            # A server-sent event is a line "data: <JSON>", then an empty line. Skip the
            # empty lines, and stop at "data: [DONE]", which means the stream is over.
            if not line.startswith("data: "):
                continue
            data = line[len("data: ") :]
            if data == "[DONE]":
                break
            chunk = json.loads(data)
            if "error" in chunk:
                raise RuntimeError(chunk["error"]["message"])
            usage = chunk.get("usage") or usage  # only the last chunk has the counts
            for choice in chunk["choices"]:
                piece = choice["delta"].get("content")
                if piece:
                    if ttft is None:
                        ttft = time.perf_counter() - start  # the first text has arrived
                    pieces.append(piece)
                    if show:
                        # flush=True: put the piece on the screen now, not when the line is full
                        print(piece, end="", flush=True)
    seconds = time.perf_counter() - start
    if show:
        print()
    return {"text": "".join(pieces), "ttft": ttft, "seconds": seconds, **usage}


def percentile(values: list, p: float) -> float:
    """The p-th percentile of `values`, by the nearest-rank method.

    Sort the values; the p-th percentile is the value at place ceil(p/100 × n), counting from
    1, where n is the number of values. With 10 values: p50 is the 5th, p90 the 9th.
    (ceil = round up to the next whole number.)
    """
    ordered = sorted(values)
    place = math.ceil(p / 100 * len(ordered))
    return ordered[place - 1]  # Python counts from 0, so place 1 is ordered[0]


def main() -> None:
    # --- 1. Is the server alive? ---------------------------------------------------------------
    print("Health:", httpx.get(f"{SERVER}/health").json())
    # The first request after a start does one-time work (the GPU loads and prepares the small
    # programs it runs, called kernels). Do it here, so that it does not spoil step 2.
    warm_up = ask("Hi", max_tokens=1)
    print(f"Warm-up request: {warm_up['seconds']:.2f} s")

    # --- 2. One request, the whole answer at once ----------------------------------------------
    answer = ask(QUESTION, max_tokens=200)
    print("\n--- Without streaming ---")
    print(answer["choices"][0]["message"]["content"])
    tokens = answer["usage"]["completion_tokens"]
    print(
        f"Nothing to read for {answer['seconds']:.2f} s, then all {tokens} tokens at once "
        f"({tokens / answer['seconds']:.1f} tokens/s)"
    )

    # --- 3. The same request, streamed -----------------------------------------------------------
    print("\n--- With streaming ---")
    result = ask_streaming(QUESTION, max_tokens=200, show=True)
    tokens = result["completion_tokens"]
    # TPOT: the time after the first piece, shared out over the tokens that came after it.
    tpot = (result["seconds"] - result["ttft"]) / max(tokens - 1, 1)
    print(
        f"First text after {result['ttft']:.2f} s (TTFT), whole answer after "
        f"{result['seconds']:.2f} s, {tokens} tokens"
    )
    print(f"Time per token after the first (TPOT): {tpot * 1000:.0f} ms = {1 / tpot:.1f} tokens/s")

    # --- 4. Ten users at the same moment ---------------------------------------------------------
    # A thread pool runs the ten requests side by side, so that they reach the server together.
    # Each one asks for a short answer (30 tokens) to keep the test quick.
    print(f"\n--- {USERS} users at the same moment ---")
    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=USERS) as pool:
        futures = [
            pool.submit(ask_streaming, "Name one famous database.", 30, False) for _ in range(USERS)
        ]
        results = [future.result() for future in futures]
    wall = time.perf_counter() - start  # from the first request sent to the last answer read
    waits = sorted(r["ttft"] for r in results)
    print("Seconds to the first word, for each user:", " ".join(f"{w:.1f}" for w in waits))
    print(
        f"TTFT p50 {percentile(waits, 50):.2f} s, p90 {percentile(waits, 90):.2f} s, "
        f"max {waits[-1]:.2f} s"
    )
    total_tokens = sum(r["completion_tokens"] for r in results)
    print(
        f"Throughput: {total_tokens} tokens in {wall:.1f} s = "
        f"{total_tokens / wall:.1f} tokens/s for all users together"
    )


# Run main() when this file is started as a program, but not when another file imports it.
if __name__ == "__main__":
    main()
