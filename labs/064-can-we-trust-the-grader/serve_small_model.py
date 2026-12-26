"""Serve Qwen3-1.7B with Orbit's model server, for the experiments of 'Can we trust the grader?'.

Run it from the project folder, on a graphics card of your choice and a free port:

    CUDA_VISIBLE_DEVICES=0 uv run python labs/064-can-we-trust-the-grader/serve_small_model.py --port 8001

What this script does:
    1. It loads Qwen3-1.7B (the small model on disk) into the model server of 'Serve the model
       as an API' BEFORE the server starts. The server then sees a model already loaded and
       loads nothing else, so its code does not change (the trick of 'A model as the grader').
    2. It starts the server with uvicorn (the program that runs a web server) on the port.

Words used below:
    port       the door number of the server on this computer, such as 8001
    LocalModel the server's class that loads a model onto the graphics card and answers with it
Replies still name the model "qwen3-8b": the server only echoes that name.
"""

import argparse
from pathlib import Path

import uvicorn

from orbit.serving import llm_server


def main() -> None:
    """Read the port, load the small model, and run the server until Ctrl+C."""
    parser = argparse.ArgumentParser(description="Serve Qwen3-1.7B with Orbit's model server.")
    parser.add_argument("--port", type=int, default=8001, help="the port to listen on")
    args = parser.parse_args()
    # 1. load the small model; lifespan() skips loading when app.state.model is already set
    llm_server.app.state.model = llm_server.LocalModel(Path.home() / "models" / "Qwen3-1.7B")
    # 2. run the server; 127.0.0.1 means only programs on this computer can reach it
    uvicorn.run(llm_server.app, host="127.0.0.1", port=args.port)


if __name__ == "__main__":
    main()
