"""A deliberately unreliable line to the model server: it breaks some requests on purpose.

Run it on its own, in front of the real model server (which listens on port 8000):

    uv run python scripts/flaky_proxy.py --upstream http://127.0.0.1:8000 --port 8001

or with no model at all, answering with a fixed text after half a second:

    uv run python scripts/flaky_proxy.py --port 8001

Then send requests to port 8001 instead of 8000, for example with curl. scripts/client_demo.py
starts this proxy by itself, inside its own program, so you do not need to start it by hand.

What the program does:
    1. It listens for HTTP requests, like a server.
    2. For each request it rolls a die. Most of the time it passes the request on to the real
       server (the "upstream") and passes the answer back. Sometimes, on purpose, it breaks:
         503   answers "503 Service Unavailable" with "Retry-After: 1", like a busy server
         500   answers "500 Internal Server Error", like a server with a bug
         drop  closes the connection without answering, like a server that crashed
         hang  says nothing for a long time, then closes, like a server that froze
    3. With no upstream, it plays the model itself: it waits `answer_seconds` and answers
       every chat request with the same short text, in the shape of OpenAI's API.

Words used below:
    proxy       a program that stands between a client and a server and passes the traffic
                on. Real proxies balance load or check logins; this one breaks things.
    upstream    the server that the proxy passes requests on to
    fault       one deliberate failure: 503, 500, drop or hang
    socket      one end of a network connection; a program reads from it and writes to it
    asyncio     Python's library for async code: one thread that juggles many connections,
                switching to whichever one has something to do (see src/orbit/llm/client.py)
"""

import argparse
import asyncio
import json
import random
import threading
import time
from collections import Counter

# httpx sends HTTP requests from Python; the proxy uses it to pass requests on to the upstream.
import httpx

FAULTS = ["503", "500", "drop", "hang"]


class FlakyProxy:
    """The unreliable line. Settings:

    upstream        the real server, such as "http://127.0.0.1:8000"; None = play the model
    fault_rate      the share of requests that fail on purpose: 0.3 = 3 out of 10
    faults          which kinds of failure to choose from (see FAULTS)
    hang_seconds    how long a "hang" stays silent before closing the connection
    answer_seconds  how long the played model takes to answer (only without an upstream)
    seed            the start of the random numbers, so that a run can be repeated exactly
    """

    def __init__(
        self,
        upstream: str | None = None,
        fault_rate: float = 0.3,
        faults: list[str] = FAULTS,
        hang_seconds: float = 5.0,
        answer_seconds: float = 0.5,
        seed: int = 7,
    ):
        self.upstream = upstream
        self.fault_rate = fault_rate
        self.faults = faults
        self.hang_seconds = hang_seconds
        self.answer_seconds = answer_seconds
        self.rng = random.Random(seed)
        self.seen = Counter()  # how many requests got each treatment: "ok", "503", ...

    async def handle(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        """Serve one connection: read one HTTP request, then answer, or break on purpose.

        In:  the reader and the writer of the connection's socket (given by asyncio).
        Out: nothing; the answer is written into the socket, and the connection is closed.
        """
        try:
            method, path, body = await read_request(reader)
            # Roll the die: a fault with probability fault_rate, otherwise "ok".
            fate = "ok"
            if self.rng.random() < self.fault_rate:
                fate = self.rng.choice(self.faults)
            self.seen[fate] += 1

            if fate == "drop":
                return  # close without a word (the "finally" below closes the socket)
            if fate == "hang":
                await asyncio.sleep(self.hang_seconds)  # silence, then close
                return
            if fate in ("503", "500"):
                error = {"error": {"message": f"fault injected by the proxy: {fate}"}}
                # Retry-After: 1 asks the client to wait one second before trying again.
                extra = {"Retry-After": "1"} if fate == "503" else {}
                write_response(writer, int(fate), json.dumps(error).encode(), extra)
                return
            status, answer = await self.answer(method, path, body)
            write_response(writer, status, answer)
        except (ConnectionError, asyncio.IncompleteReadError):
            pass  # the client went away first: nothing to do
        finally:
            writer.close()  # end the connection

    async def answer(self, method: str, path: str, body: bytes) -> tuple[int, bytes]:
        """A real answer: from the upstream, or from the played model.

        In:  the method ("GET" or "POST"), the path and the body of the request.
        Out: the status code and the body of the answer.
        """
        if self.upstream is not None:
            # Pass the request on, unchanged, and wait as long as the model needs (timeout=None:
            # the proxy itself never gives up; giving up is the client's job).
            async with httpx.AsyncClient(timeout=None) as http:
                response = await http.request(
                    method,
                    self.upstream + path,
                    content=body,
                    headers={"Content-Type": "application/json"},
                )
            return response.status_code, response.content
        # The played model: refuse an empty conversation the way our server does (422),
        # otherwise "think" for answer_seconds and answer with a fixed text.
        request = json.loads(body or b"{}")
        if not request.get("messages"):
            detail = {"detail": [{"msg": "messages: List should have at least 1 item"}]}
            return 422, json.dumps(detail).encode()
        await asyncio.sleep(self.answer_seconds)  # pauses this connection only
        reply = {
            "object": "chat.completion",
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": "Hello from the fake model."},
                    "finish_reason": "stop",
                }
            ],
            "usage": {"prompt_tokens": 10, "completion_tokens": 6, "total_tokens": 16},
        }
        return 200, json.dumps(reply).encode()


async def read_request(reader: asyncio.StreamReader) -> tuple[str, str, bytes]:
    """Read one HTTP request from a socket.

    In:  the reader of the connection.
    Out: the method, the path and the body.

    An HTTP request is text: a first line such as "POST /v1/chat/completions HTTP/1.1", then
    header lines such as "Content-Length: 85", then an empty line, then the body. The
    Content-Length header says how many bytes the body has.
    """
    head = await reader.readuntil(b"\r\n\r\n")  # everything up to the empty line
    lines = head.decode("latin-1").split("\r\n")
    method, path, _ = lines[0].split(" ", 2)
    headers = {}
    for line in lines[1:]:
        if ":" in line:
            name, value = line.split(":", 1)
            headers[name.strip().lower()] = value.strip()
    length = int(headers.get("content-length", 0))
    body = await reader.readexactly(length) if length else b""
    return method, path, body


def write_response(
    writer: asyncio.StreamWriter, status: int, body: bytes, extra: dict | None = None
) -> None:
    """Write one HTTP answer into the socket: the status line, the headers, the body.

    "Connection: close" tells the client that this connection ends after the answer, so the
    proxy can handle each request on a fresh connection.
    """
    reasons = {200: "OK", 422: "Unprocessable Entity", 500: "Internal Server Error"}
    reasons |= {503: "Service Unavailable", 400: "Bad Request", 404: "Not Found"}
    head = [f"HTTP/1.1 {status} {reasons.get(status, 'Error')}"]
    head += ["Content-Type: application/json", f"Content-Length: {len(body)}"]
    head += ["Connection: close"] + [f"{k}: {v}" for k, v in (extra or {}).items()]
    writer.write(("\r\n".join(head) + "\r\n\r\n").encode() + body)


def start_in_background(proxy: FlakyProxy, port: int = 0) -> int:
    """Start the proxy in a thread of its own, and give back the port it listens on.

    In:  the proxy, and the port; 0 asks the operating system for any free port.
    Out: the port number. The thread is a "daemon": it ends when the main program ends.

    The proxy needs an event loop that runs all the time, while the main program does other
    things. So it gets a second thread, with an event loop of its own.
    """
    ready = threading.Event()
    found = {}

    def run() -> None:
        async def main() -> None:
            # start_server() listens on the port and calls proxy.handle() for every new
            # connection, each as its own task, so many connections are served at once.
            server = await asyncio.start_server(proxy.handle, "127.0.0.1", port)
            found["port"] = server.sockets[0].getsockname()[1]
            ready.set()
            await server.serve_forever()

        asyncio.run(main())

    threading.Thread(target=run, daemon=True).start()
    ready.wait()
    return found["port"]


def main() -> None:
    parser = argparse.ArgumentParser(description="An unreliable line to the model server.")
    parser.add_argument("--upstream", default=None, help="the real server; none = fake model")
    parser.add_argument("--port", type=int, default=8001, help="the port to listen on")
    parser.add_argument("--fault-rate", type=float, default=0.3, help="share of broken requests")
    args = parser.parse_args()
    proxy = FlakyProxy(upstream=args.upstream, fault_rate=args.fault_rate)
    port = start_in_background(proxy, args.port)
    print(f"Flaky proxy on http://127.0.0.1:{port}, upstream: {args.upstream or 'fake model'}")
    print("Press Ctrl+C to stop.")
    try:
        while True:
            time.sleep(10)
            print("Requests so far:", dict(proxy.seen))
    except KeyboardInterrupt:
        print("Stopped. Requests:", dict(proxy.seen))


# Run main() when this file is started as a program, but not when another file imports it.
if __name__ == "__main__":
    main()
