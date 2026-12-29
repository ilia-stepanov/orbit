"""The same model server, with the small model Qwen3-1.7B instead of Qwen3-8B.

Run it from the project folder, instead of the usual server (it uses the same port, so stop
the usual server first):

    CUDA_VISIBLE_DEVICES=0 uv run uvicorn --app-dir labs/161-think-first-or-act-first small_server:app --port 8000

What the file does:
    1. It imports our model server, src/orbit/serving/llm_server.py, without changing it.
    2. It replaces the server's LocalModel (the class that loads the model when the server
       starts) by one that loads ~/models/Qwen3-1.7B, the model five times smaller that
       'Thinking models and choosing a model' downloaded and measured.
    3. Everything else is the same server: the same chat template, tool calls, structured
       output and thinking switch. Only the field "model" of the answers still says
       "qwen3-8b", because the server writes a fixed name there.

Words used below:
    uvicorn     the program that runs the server; --app-dir says in which folder to find
                this file, and small_server:app names the server object in it
    Qwen3-1.7B  a model of the same family with 1.7 billion parameters (3.2 GiB in fp16)
"""

from pathlib import Path

from orbit.serving import llm_server

SMALL = Path.home() / "models" / "Qwen3-1.7B"
LargeModel = llm_server.LocalModel  # the server's own class, which takes the model folder


def small_model():
    """Load Qwen3-1.7B with the server's own loading code; called once, when the server starts."""
    return LargeModel(SMALL)


# The server's start-up code calls LocalModel() by name, so this one line is enough.
llm_server.LocalModel = small_model
app = llm_server.app
