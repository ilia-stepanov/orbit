"""The late-delivery model as a web service: an order goes in, a probability comes out.

From 'A prediction service'. 'Serve the model as an API' put the language model behind an
address that other programs can call; this file does the same for Orbit's own model, the
late-delivery model of 'The first model, end to end', in the version that the registry
('Which model is the real one? A registry') marks as the champion.

Run it in a terminal of its own, from the project folder (~/orbit). It keeps running, and
waiting for requests, until you press Ctrl+C. It needs the shop's database (only to read the
map position of every zip code area, once, at the start) and either the tracking server
(MLFLOW_TRACKING_URI set) or the local copy of the champion that the registry left behind:

    uv run uvicorn orbit.serving.delivery_service:app --port 8120

Then, from a second terminal:

    curl http://127.0.0.1:8120/health
    curl http://127.0.0.1:8120/model
    curl http://127.0.0.1:8120/predict -H "Content-Type: application/json" -d '{
        "customer_zip": "50030", "purchase_time": "2018-06-02T10:15:00",
        "promised_date": "2018-06-17", "items": [{"seller_zip": "01310", "weight_g": 2500}]}'

What the program does:
    1. When it starts (the "lifespan" below), it loads two things, once:
         the model      load_in_use(): the champion from the registry, or its local copy
         the zip map    load_zip_positions(): one map position per zip code area, computed
                        by the same query that the training data come from
    2. POST /predict, one order. FastAPI reads the JSON body and Pydantic checks it against
       the class Order: the fields, their types, their ranges. A wrong request is refused
       with 422 and a list of what is wrong; our code never runs. A valid order goes to
       score(), the only path from a request to a probability:
         a. item_rows(): one row per item of the order, in the shape the training query
            gives (positions looked up in the zip map, promised days counted)
         b. features_from_items(): the SAME function that built the training inputs turns
            them into distance_km, weight_kg and promised_days
         c. late_probability(): the trained pipeline (fill the gaps with the training
            medians, scale, logistic regression) gives the probability of "late"
         d. the answer: the probability, the inputs as the model saw them, notes about
            anything unusual, and the stamp of the model version that answered
    3. POST /predict/batch: the same path for up to 1,000 orders in one request.
    4. GET /health: "is the service up?"; GET /model: which version answers, from where.
    5. Every answer carries a Server-Timing header: how many milliseconds the whole request
       took inside the service ("app"), and for /predict how long the features, the model
       and the answer took, so that a client can tell the time spent in our code from the
       time spent in FastAPI and on the way.
    6. Shadow scoring (from 'A stronger model takes over'; off unless ORBIT_SHADOW_ALIAS is
       set, for example to "challenger"): a second version judges every order too, with the
       same inputs; both probabilities go to a log (delivery_shadow.py), and the answer stays
       the champion's, unchanged. Its time is the "shadow" part of Server-Timing.

           ORBIT_SHADOW_ALIAS=challenger uv run uvicorn orbit.serving.delivery_service:app \\
               --port 8120

Words used below:
    API          application programming interface: the agreed way in which one program asks
                 another for something (which address, what to send, what comes back)
    HTTP         the language of the web: a request has a method (GET, POST), a path, headers
                 and a body; a response has a status code (200 OK, 422 invalid) and a body
    endpoint     one address of the service, such as POST /predict
    schema       the fixed form a request or a response must have: fields, types, ranges.
                 Here a Pydantic class (Order, Prediction)
    Pydantic     the library that checks data against such a class; FastAPI uses it
    422          the status code "I understood you, but the request is not valid"
    lifespan     code that runs once when the service starts (before the first request) and
                 once when it stops
    feature      an input of the model, known at the moment of the prediction
    stamp        name, version and run of the model that answered ('Which model is the real
                 one? A registry'): with it, any answer can be traced back to its model
    latency      how long one request takes, from sending it to receiving the answer
    event loop   the one thread that receives every request and runs every `async def`
                 endpoint, one at a time ('Threads, processes and async')
    thread pool  a fixed group of threads that take work from a queue; FastAPI runs every
                 plain `def` endpoint in one ('Threads, processes and async': 40 threads)
"""

import logging
import math
import time
from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager
from datetime import date, datetime
from typing import Annotated, Any
from zoneinfo import ZoneInfo

import pandas as pd
from fastapi import FastAPI, Request, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from orbit.models.delivery.checks import LIMITS
from orbit.models.delivery.features import (
    FEATURES,
    features_from_items,
    load_zip_positions,
    promised_days,
)
from orbit.models.delivery.registry import InUse, load_in_use
from orbit.models.delivery.train import late_probability
from orbit.serving.delivery_shadow import Shadow, load_shadow

# uvicorn (the program that runs the service) writes its messages through this logger; ours go
# through it too, so they appear in the same terminal in the same style ("INFO: ...").
log = logging.getLogger("uvicorn.error")

# The limits of the inputs, from the data checks of 'Tests for machine learning code'
# (checks.py, LIMITS.ranges): {"distance_km": (0.0, 4500.0), "weight_kg": (0.001, 300.0), ...}.
# One place for the limits: if the data checks change them, the service follows.
LIMIT = {name: (low, high) for name, low, high in LIMITS.ranges}
# A zip code area: exactly five digits, as text ("01310": the leading zero matters).
ZIP_PATTERN = r"^[0-9]{5}$"
# The most items one order may have. The largest real order has 21; 50 leaves room and stops
# a request with a million items from keeping a thread busy.
MAX_ITEMS = 50
# The most orders in one request to /predict/batch.
MAX_BATCH = 1_000
# The shop's clock: the purchase times in the database are local times in Brazil, without a
# time zone. A request that names a time zone is turned into this local time first.
SHOP_TIME = ZoneInfo("America/Sao_Paulo")
# The columns of one item row, in the order ITEM_ROWS_SQL of features.py returns them.
ITEM_COLUMNS = [
    "order_id",
    "promised_days",
    "weight_g",
    "customer_lat",
    "customer_lng",
    "seller_lat",
    "seller_lng",
]


# ------------------------------------------------------------- what a request looks like
#
# FastAPI reads the JSON body of a request into these classes, and Pydantic checks every
# field. If anything is wrong, the client gets 422 with one entry per problem (where, what,
# the value sent), and score() never runs: a broken request costs almost nothing.
# extra="forbid": a field we do not know is an error, not ignored. A typo such as "weight"
# instead of "weight_g" would otherwise be dropped in silence, the weight would count as
# unknown, and the model would quietly use the median weight instead.


# A weight in grams: a real number (not text, not NaN or infinity), from 0 to the heaviest
# parcel the data checks allow (300 kg). Written once here and used as a type below.
Grams = Annotated[
    float, Field(strict=True, ge=0, le=LIMIT["weight_kg"][1] * 1000, allow_inf_nan=False)
]


class Item(BaseModel):
    """One item of the order: where its seller is, and how much it weighs."""

    model_config = ConfigDict(extra="forbid")

    # The seller's zip code area, five digits as text.
    seller_zip: str = Field(pattern=ZIP_PATTERN, examples=["01310"])
    # The weight in grams; null when the shop does not know it (the model then uses the median
    # weight of the training orders, as it does for the 16 real orders without a weight).
    # strict=True: a number must be sent as a number; "2500" in quotes is refused, because a
    # client that sends numbers as text has a bug somewhere. The field has no default: it must
    # be there, even if its value is null.
    weight_g: Grams | None = Field(examples=[2500])


class Order(BaseModel):
    """One order, as the shop knows it at the moment of the purchase."""

    model_config = ConfigDict(extra="forbid")

    # The caller's own name for the order, sent back with the answer (optional).
    order_id: str | None = Field(default=None, max_length=64, examples=["web-2018-06-02-0001"])
    # The customer's zip code area, five digits as text.
    customer_zip: str = Field(pattern=ZIP_PATTERN, examples=["50030"])
    # When the order was placed: "2018-06-02T10:15:00" (shop time), or with a time zone.
    purchase_time: datetime = Field(examples=["2018-06-02T10:15:00"])
    # The delivery day the shop promised the customer: "2018-06-17".
    promised_date: date = Field(examples=["2018-06-17"])
    # The items: at least one, at most MAX_ITEMS.
    items: list[Item] = Field(min_length=1, max_length=MAX_ITEMS)

    @field_validator("purchase_time")
    @classmethod
    def to_shop_time(cls, value: datetime) -> datetime:
        """A time with a time zone becomes the shop's local time without one, as stored."""
        if value.tzinfo is not None:
            return value.astimezone(SHOP_TIME).replace(tzinfo=None)
        return value

    @model_validator(mode="after")
    def inside_the_limits(self) -> "Order":
        """Checks that need two fields at once: the promised days and the parcel's weight."""
        days = promised_days(self.purchase_time, self.promised_date)
        low, high = LIMIT["promised_days"]
        if not low <= days <= high:
            raise ValueError(
                f"promised_date is {days} days after the purchase; it must be "
                f"{low:.0f} to {high:.0f} days after it"
            )
        grams = sum(item.weight_g for item in self.items if item.weight_g is not None)
        if grams > LIMIT["weight_kg"][1] * 1000:
            raise ValueError(
                f"the items weigh {grams / 1000:,.1f} kg together; "
                f"the most is {LIMIT['weight_kg'][1]:,.0f} kg"
            )
        return self


class Batch(BaseModel):
    """Several orders in one request, for POST /predict/batch."""

    model_config = ConfigDict(extra="forbid")

    orders: list[Order] = Field(min_length=1, max_length=MAX_BATCH)


# ------------------------------------------------------------ what a response looks like


class Inputs(BaseModel):
    """The three inputs as the service computed them, before the model fills any gap.

    null means "unknown": the model then used the median of the training orders.
    """

    distance_km: float | None
    weight_kg: float | None
    promised_days: float


class Prediction(BaseModel):
    """The answer for one order."""

    order_id: str | None  # the caller's name for the order, as sent
    late_probability: float  # from 0 to 1: the model's chance that the order arrives late
    inputs: Inputs  # what the model saw
    notes: list[str]  # anything unusual about this order's inputs, in words
    model: dict[str, str]  # the stamp: {"model": "late-delivery", "version": "1", "run_id": ...}


class BatchPredictions(BaseModel):
    """The answers for a batch, in the order of the orders sent."""

    predictions: list[Prediction]


# A made-up order that the service judges once when it starts (the warm-up, see create_app):
# a 2.5 kg parcel from São Paulo to Recife.
WARM_UP_ORDER = Order(
    customer_zip="50030",
    purchase_time=datetime(2018, 6, 2, 10, 15),
    promised_date=date(2018, 6, 17),
    items=[Item(seller_zip="01310", weight_g=2500)],
)


# --------------------------------------------------- the one path from orders to answers


# The zip map as the service keeps it: {"01310": (-23.55, -46.63), ...}, zip area to
# (latitude, longitude). A plain dict answers one lookup in well under a microsecond.
ZipMap = dict[str, tuple[float, float]]
# The position of an area the map does not know: "not a number" twice, like NULL in SQL.
UNKNOWN = (math.nan, math.nan)


def zip_map(positions: pd.DataFrame) -> ZipMap:
    """Turn the table of load_zip_positions() (index zip; columns lat, lng) into a ZipMap."""
    return {zip_area: (lat, lng) for zip_area, lat, lng in positions.itertuples()}


def item_rows(orders: Sequence[Order], zips: ZipMap) -> pd.DataFrame:
    """One row per item of every order, in the shape of the training query (ITEM_ROWS_SQL).

    In:  valid orders, and the zip map.
    Out: a DataFrame with the columns ITEM_COLUMNS. order_id is the order's place in
         `orders` (0, 1, 2, ...), not the caller's name, which may be missing or repeated.
    An area that the zip map does not know gets NaN positions, exactly as the LEFT JOIN of the
    training query gives NULL for it: the distance is then missing, not invented. An unknown
    weight (null) becomes NaN, as a NULL weight from the database does.
    """
    rows = []
    for number, order in enumerate(orders):
        days = promised_days(order.purchase_time, order.promised_date)
        customer = zips.get(order.customer_zip, UNKNOWN)
        for item in order.items:
            weight = math.nan if item.weight_g is None else item.weight_g
            seller = zips.get(item.seller_zip, UNKNOWN)
            rows.append((number, days, weight, *customer, *seller))
    return pd.DataFrame(rows, columns=ITEM_COLUMNS)


def order_features(orders: Sequence[Order], zips: ZipMap) -> pd.DataFrame:
    """The three inputs of every order: one row per order, in the order of `orders`.

    Steps a and b of score(). features_from_items() is the function of features.py that also
    built the training inputs: one code for both, so the service cannot drift from training.
    """
    features = features_from_items(item_rows(orders, zips))
    return features.reindex(range(len(orders)))  # back to the order of the request


def fill_values(model: Any) -> dict[str, float]:
    """The medians the pipeline's fill step learned from the training orders, by input name.

    A model without a fill step (the LightGBM pipeline of 'A stronger model takes over', which
    handles unknown values itself) gives {}.
    """
    if "fill" not in model.named_steps:
        return {}
    used = list(model.feature_names_in_)
    return dict(zip(used, model.named_steps["fill"].statistics_, strict=True))


def notes_for(
    row: pd.Series, medians: dict[str, float], used: Sequence[str] | None = None
) -> list[str]:
    """What is unusual about one order's inputs, in words, for the answer's `notes`.

    `used` names the inputs the model reads (None = the inputs that have a median, as before).
    """
    used = list(medians) if used is None else used
    notes = []
    for name in FEATURES:
        if name not in used or not math.isnan(row[name]):
            continue
        if name in medians:
            notes.append(
                f"{name} is unknown; the model used the median of its training orders, "
                f"{medians[name]:,.1f}"
            )
        else:  # boosted trees: each question learned which side unknown values go to
            notes.append(f"{name} is unknown; the model sends unknown values its own way")
    distance = row["distance_km"]
    low, high = LIMIT["distance_km"]
    if not math.isnan(distance) and not low <= distance <= high:
        notes.append(
            f"distance_km {distance:,.0f} is outside {low:,.0f} to {high:,.0f} km: a zip area "
            "whose average map position lies outside Brazil (a known oddity of the map data)"
        )
    return notes


def score(
    orders: Sequence[Order], in_use: InUse, zips: ZipMap, shadow: Shadow | None = None
) -> tuple[list[Prediction], dict[str, float]]:
    """Judge valid orders: the only path from a request to a probability.

    In:  valid orders, the model in use, the zip map, and the shadow model (None = off).
    Out: one Prediction per order, and how many milliseconds each step took
         ({"features": 0.9, "model": 1.6}) for the Server-Timing header. With a shadow,
         also "shadow": the time the second model and its log line took. The predictions
         are the champion's in every case.
    """
    start = time.perf_counter()  # a clock for short durations, in seconds
    features = order_features(orders, zips)  # steps a and b
    computed = time.perf_counter()
    # The inputs this version was trained on (scikit-learn keeps their names): a version
    # trained without weight_kg (the challenger) is fed only the other two.
    used = list(in_use.model.feature_names_in_)
    probabilities = late_probability(in_use.model, features, used)  # step c
    predicted = time.perf_counter()
    # The medians the pipeline's fill step learned from the training orders, for the notes.
    medians = fill_values(in_use.model)
    stamp = in_use.stamp()
    answers = []
    for order, (_, row), probability in zip(
        orders, features.iterrows(), probabilities, strict=True
    ):
        answers.append(
            Prediction(
                order_id=order.order_id,
                late_probability=float(probability),
                inputs=Inputs(**{name: none_if_nan(row[name]) for name in FEATURES}),
                notes=notes_for(row, medians, used),
                model=stamp,
            )
        )
    answered = time.perf_counter()
    timings = {
        "features": (computed - start) * 1000,
        "model": (predicted - computed) * 1000,
        "answer": (answered - predicted) * 1000,
    }
    if shadow is not None:  # the same inputs, a second model, a log line; the answers stay
        shadow.score([order.order_id for order in orders], features, probabilities, in_use)
        timings["shadow"] = (time.perf_counter() - answered) * 1000
    return answers, timings


def none_if_nan(value: Any) -> float | None:
    """A number for the JSON answer: NaN (unknown) becomes null, which JSON understands."""
    return None if pd.isna(value) else float(value)


def server_timing(timings: dict[str, float]) -> str:
    """The Server-Timing header: "features;dur=0.912, model;dur=1.604, answer;dur=0.05".

    A standard header (W3C Server Timing): browsers' developer tools and our load script read
    it, so a client can see how much of its wait was spent inside our code.
    """
    return ", ".join(f"{name};dur={ms:.3f}" for name, ms in timings.items())


class TimeEachRequest:
    """Adds `app;dur=<ms>` to the Server-Timing header of every answer.

    A middleware: code that every request passes through on its way into the app and every
    answer on its way out. This one is an ASGI middleware (ASGI is the way uvicorn hands a
    request to FastAPI: three things, `scope` (what was asked), `receive` (read the body) and
    `send` (send the answer)). It notes the time when the request reaches the app, and when
    the answer starts to leave (the first `send`, with the status and headers), it adds the
    time in between. So "app" is everything FastAPI and our code did: read the body, check it,
    hand it to a thread, score, turn the answer into JSON. What the client waits on top of
    that was spent outside: the network, uvicorn reading the HTTP, the client library.
    """

    def __init__(self, app: Any) -> None:
        self.app = app  # the app behind this middleware (FastAPI's own stack)

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        """Pass the request on; on its way out, add the time to the answer's headers."""
        if scope["type"] != "http":  # the lifespan messages are not requests: pass them on
            await self.app(scope, receive, send)
            return
        start = time.perf_counter()

        async def send_with_time(message: dict[str, Any]) -> None:
            if message["type"] == "http.response.start":  # the status and headers go out
                ms = (time.perf_counter() - start) * 1000
                headers = [
                    *message.get("headers", []),
                    (b"server-timing", f"app;dur={ms:.3f}".encode()),
                ]
                message = {**message, "headers": headers}
            await send(message)

        await self.app(scope, receive, send_with_time)


# ------------------------------------------------------------------------- the service


def create_app(
    in_use: InUse | None = None,
    zips: pd.DataFrame | None = None,
    warm_up: bool = True,
    shadow: Shadow | None = None,
) -> FastAPI:
    """Build the service.

    In:  in_use   the model (None = load the champion with load_in_use() at start)
         zips     the zip positions (None = load them from the database at start)
         warm_up  judge one made-up order at start, before the first real request
         shadow   a second model that judges every order in silence (None = load the one
                  named by ORBIT_SHADOW_ALIAS at start, or none if it is not set)
    Out: the FastAPI app. The tests pass a small model and a small zip map; uvicorn passes
         nothing, so the real service loads the champion and the zip map when it starts.
    """

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        """Runs once before the first request: load the model and the zip map."""
        start = time.perf_counter()
        app.state.in_use = in_use if in_use is not None else load_in_use()
        model_seconds = time.perf_counter() - start
        app.state.zips = zip_map(zips if zips is not None else load_zip_positions())
        app.state.loaded_seconds = time.perf_counter() - start
        # The shadow model is loaded after the champion; if it fails, there is no shadow.
        app.state.shadow = shadow if shadow is not None else load_shadow()
        if warm_up:
            # The first prediction in a fresh Python is slow: scikit-learn imports 32 more of
            # its modules on its first predict_proba (about 30 ms, measured on the page). Pay
            # it here, not on the first customer's request.
            score([WARM_UP_ORDER], app.state.in_use, app.state.zips)
            if app.state.shadow is not None:  # warm the shadow model too, without a log line
                found = app.state.shadow.in_use.model
                features = order_features([WARM_UP_ORDER], app.state.zips)
                late_probability(found, features, list(found.feature_names_in_))
        app.state.started_at = datetime.now().astimezone().isoformat(timespec="seconds")
        found = app.state.in_use
        log.info(
            "model %s version %s from the %s in %.2f s; %s zip areas in %.2f s",
            found.name,
            found.version,
            found.source,
            model_seconds,
            f"{len(app.state.zips):,}",
            app.state.loaded_seconds - model_seconds,
        )
        yield  # the service runs here, until it is stopped

    app = FastAPI(title="Orbit late-delivery service", lifespan=lifespan)
    app.add_middleware(TimeEachRequest)

    # async def: these two only read what is in memory, so they run in the event loop itself
    # (the one thread that receives every request) and take a fraction of a millisecond.
    @app.get("/health")
    async def health() -> dict[str, str]:
        """Is the service up? (A load balancer or a person asks this before sending work.)"""
        return {"status": "ok"}

    @app.get("/model")
    async def model(request: Request) -> dict[str, Any]:
        """Which model answers, where it came from, and what the service loaded at start."""
        state = request.app.state
        found: InUse = state.in_use
        return {
            **found.stamp(),
            "alias": found.alias,
            "source": found.source,  # "registry" or "local copy (registry unreachable)"
            "confirmed_at": found.confirmed_at,  # when the registry last named this version
            "sha256": found.sha256,  # of the model file that was loaded
            "inputs": list(found.model.feature_names_in_),
            "zip_areas": len(state.zips),
            "loaded_in_s": round(state.loaded_seconds, 3),
            "started_at": state.started_at,
            # the silent second model, if any: its stamp and how many lines it logged
            "shadow": None
            if state.shadow is None
            else {
                **state.shadow.in_use.stamp(),
                "alias": state.shadow.in_use.alias,
                "log": str(state.shadow.path),
                "written": state.shadow.written,
                "failed": state.shadow.failed,
            },
        }

    # async def, so the work runs in the event loop itself, one request after another.
    # 'Threads, processes and async' expected a plain def (FastAPI's thread pool) to be the
    # right default; measured on this page, for a calculation of about 6 ms that holds the GIL,
    # the pool cost a third of the throughput with 8 requests at once (51 instead of 151 per
    # second), because the threads take turns on the GIL in the middle of the calculation.
    # The price of async def: while one order is scored, the loop does nothing else, so a
    # request that waits for anything (a database, another service) must never be added
    # here without `await`; and other requests, /health too, wait behind the queue.
    @app.post("/predict")
    async def predict(order: Order, request: Request, response: Response) -> Prediction:
        """Judge one order. FastAPI has already checked it against Order (else 422)."""
        state = request.app.state
        answers, timings = score([order], state.in_use, state.zips, state.shadow)
        response.headers["Server-Timing"] = server_timing(timings)
        return answers[0]

    @app.post("/predict/batch")
    async def predict_batch(batch: Batch, request: Request, response: Response) -> BatchPredictions:
        """Judge up to MAX_BATCH orders in one request, with the same path as /predict."""
        state = request.app.state
        answers, timings = score(batch.orders, state.in_use, state.zips, state.shadow)
        response.headers["Server-Timing"] = server_timing(timings)
        return BatchPredictions(predictions=answers)

    return app


# What uvicorn runs: `uv run uvicorn orbit.serving.delivery_service:app --port 8120`.
# Nothing is loaded here; the lifespan loads the model and the zip map when uvicorn starts.
app = create_app()


if __name__ == "__main__":  # `python -m orbit.serving.delivery_service` prints one answer
    from fastapi.testclient import TestClient

    example = {
        "customer_zip": "50030",
        "purchase_time": "2018-06-02T10:15:00",
        "promised_date": "2018-06-17",
        "items": [{"seller_zip": "01310", "weight_g": 2500}],
    }
    with TestClient(app) as client:  # `with`: runs the lifespan, as uvicorn would
        print(client.post("/predict", json=example).json())
