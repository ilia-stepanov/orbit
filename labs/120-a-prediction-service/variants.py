"""The prediction service with two more endpoints, for the lab only: /predict in the thread pool.

From 'A prediction service'. The real service (src/orbit/serving/delivery_service.py) runs
its /predict as an `async def` function, in the event loop itself. This file adds the same
endpoint written two other ways, so that the three can be measured against each other on the
same running service:

    POST /predict-def              a plain `def`: FastAPI runs it in its thread pool, as
                                   'Threads, processes and async' expected to be best
    POST /predict-def-one-at-a-time  the same, but a lock lets only one thread score at a
                                   time, a fix one might try for the GIL

Run it, from the project folder (~/orbit), in a terminal of its own:

    uv run uvicorn variants:app --app-dir labs/120-a-prediction-service --port 8120

(--app-dir tells uvicorn in which folder to look for variants.py.) Then, from another one:

    uv run python labs/120-a-prediction-service/load_test.py --path /predict --concurrency 8
    uv run python labs/120-a-prediction-service/load_test.py --path /predict-def --concurrency 8

Words used below:
    event loop   the one thread that receives every request and runs every `async def`
                 endpoint, one at a time ('Threads, processes and async')
    thread pool  FastAPI's 40 worker threads for plain `def` endpoints; handing work over to
                 a thread and back is a "hop", and FastAPI makes two per request (one to run
                 the endpoint, one to check its answer)
    GIL          the global interpreter lock: only one thread of a Python program runs Python
                 code at a time
    lock         a key that only one thread can hold (threading.Lock); the others wait for it
"""

import threading

from fastapi import Request, Response

from orbit.serving.delivery_service import Order, Prediction, create_app, score, server_timing

app = create_app()  # the real service: same model, same zip map, same /predict

# The key of the second extra endpoint: only the thread that holds it may score.
ONE_AT_A_TIME = threading.Lock()


@app.post("/predict-def")
def predict_def(order: Order, request: Request, response: Response) -> Prediction:
    """The same work as /predict, as a plain def: it runs in one of FastAPI's 40 threads."""
    answers, timings = score([order], request.app.state.in_use, request.app.state.zips)
    response.headers["Server-Timing"] = server_timing(timings)
    return answers[0]


@app.post("/predict-def-one-at-a-time")
def predict_def_one_at_a_time(order: Order, request: Request, response: Response) -> Prediction:
    """The same, but only one thread scores at a time; the others wait at the lock."""
    with ONE_AT_A_TIME:
        answers, timings = score([order], request.app.state.in_use, request.app.state.zips)
    response.headers["Server-Timing"] = server_timing(timings)
    return answers[0]
