"""Tests for shadow scoring in the late-delivery service: delivery_shadow.py and the service.

From 'A stronger model takes over'. No server, no database: two small models trained on
made-up orders (the champion a logistic regression, the shadow a LightGBM), the five-area zip
map of tests/test_delivery_service.py, and FastAPI's TestClient.

    off by default   without ORBIT_SHADOW_ALIAS nothing is loaded and nothing is logged
    never changes    the answer with a shadow is exactly the answer without one, also when
                     the shadow model breaks
    the log          one JSON line per order: the order id, both versions, both
                     probabilities, the inputs
    compare          the two models against known outcomes, as the command prints them
"""

import json
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from test_delivery_service import TO_RECIFE, ZIPS  # the order and zip map of 'A prediction service'

from orbit.models.delivery.data import LABEL
from orbit.models.delivery.features import FEATURES
from orbit.models.delivery.registry import InUse
from orbit.models.delivery.settings import Settings
from orbit.models.delivery.synthetic import synthetic_orders
from orbit.models.delivery.train import build_pipeline, train
from orbit.serving import delivery_shadow
from orbit.serving.delivery_service import create_app, notes_for
from orbit.serving.delivery_shadow import Shadow, compare, load_shadow, read_log, report_lines


@pytest.fixture(scope="module")
def champion():
    """A logistic regression on 2,000 made-up orders, as the registry would give it."""
    orders = synthetic_orders(2_000, seed=1)
    model = build_pipeline().fit(orders[FEATURES], orders[LABEL])
    return InUse(model, "late-delivery", "1", "champion", "run-1", "0" * 64, "test", "now")


@pytest.fixture(scope="module")
def challenger():
    """A LightGBM model on 20,000 made-up orders (early stopping needs months of them)."""
    model = train(Settings(model_kind="lightgbm"), synthetic_orders(20_000, seed=2)).model
    return InUse(model, "late-delivery", "2", "challenger", "run-2", "1" * 64, "test", "now")


def answer(app, body):
    """POST one order to /predict of a fresh service and return the JSON answer."""
    with TestClient(app) as client:
        response = client.post("/predict", json=body)
        assert response.status_code == 200
        return response.json(), response.headers["server-timing"]


def test_no_shadow_without_the_variable(monkeypatch, champion, tmp_path):
    monkeypatch.delenv(delivery_shadow.SHADOW_ALIAS_ENV, raising=False)
    assert load_shadow(path=tmp_path / "log.jsonl") is None
    _, timing = answer(create_app(champion, ZIPS), TO_RECIFE)
    assert "shadow" not in timing


def test_the_answer_is_the_same_with_and_without_a_shadow(champion, challenger, tmp_path):
    plain, _ = answer(create_app(champion, ZIPS), TO_RECIFE)
    shadow = Shadow(challenger, tmp_path / "log.jsonl")
    shadowed, timing = answer(create_app(champion, ZIPS, shadow=shadow), TO_RECIFE)
    assert shadowed == plain  # the caller cannot tell
    assert "shadow;dur=" in timing
    assert shadow.written == 1 and shadow.failed == 0


def test_one_log_line_per_order_with_both_answers(champion, challenger, tmp_path):
    shadow = Shadow(challenger, tmp_path / "log.jsonl")
    app = create_app(champion, ZIPS, shadow=shadow)
    with TestClient(app) as client:
        served = client.post("/predict", json=TO_RECIFE).json()["late_probability"]
        batch = {"orders": [TO_RECIFE, {**TO_RECIFE, "order_id": "test-2"}]}
        assert client.post("/predict/batch", json=batch).status_code == 200
        found = client.get("/model").json()["shadow"]
    lines = [json.loads(line) for line in (tmp_path / "log.jsonl").read_text().splitlines()]
    assert [line["order_id"] for line in lines] == ["test-1", "test-1", "test-2"]
    first = lines[0]
    assert first["served"] == {
        "alias": "champion",
        "version": "1",
        "run_id": "run-1",
        "p": pytest.approx(served),
    }
    assert first["shadow"]["version"] == "2" and 0 < first["shadow"]["p"] < 1
    assert first["shadow"]["p"] != pytest.approx(served)  # another model, another number
    assert set(first["inputs"]) == set(FEATURES)
    assert (found["version"], found["written"], found["failed"]) == ("2", 3, 0)


def test_a_broken_shadow_never_breaks_the_answer(champion, challenger, tmp_path):
    class Broken:  # a "model" whose every prediction raises
        feature_names_in_ = np.array(FEATURES)

        def predict_proba(self, X):
            raise RuntimeError("the challenger fell over")

    plain, _ = answer(create_app(champion, ZIPS), TO_RECIFE)
    shadow = Shadow(replace(challenger, model=Broken()), tmp_path / "log.jsonl")
    shadowed, _ = answer(create_app(champion, ZIPS, shadow=shadow, warm_up=False), TO_RECIFE)
    assert shadowed == plain
    assert (shadow.written, shadow.failed) == (0, 1)
    assert not (tmp_path / "log.jsonl").exists()


def test_a_shadow_that_cannot_be_loaded_is_skipped(tmp_path):
    def no_registry(alias):
        raise RuntimeError("no registry answers")

    assert load_shadow("challenger", tmp_path / "log.jsonl", loader=no_registry) is None


def test_the_variable_switches_the_shadow_on(monkeypatch, challenger, tmp_path):
    monkeypatch.setenv(delivery_shadow.SHADOW_ALIAS_ENV, "challenger")
    monkeypatch.setenv(delivery_shadow.SHADOW_LOG_ENV, str(tmp_path / "sub" / "log.jsonl"))
    asked = []
    shadow = load_shadow(loader=lambda alias: asked.append(alias) or challenger)
    assert asked == ["challenger"] and shadow is not None
    assert shadow.path == tmp_path / "sub" / "log.jsonl" and shadow.path.parent.is_dir()


def test_a_tree_model_without_medians_gets_its_own_note():
    row = pd.Series({"distance_km": np.nan, "weight_kg": 2.5, "promised_days": 15.0})
    assert notes_for(row, {}, list(FEATURES)) == [
        "distance_km is unknown; the model sends unknown values its own way"
    ]
    medians = {"distance_km": 430.0, "weight_kg": 1.0, "promised_days": 22.0}
    assert "median" in notes_for(row, medians)[0]  # the logistic model's note, as before


def test_compare_scores_both_models_on_the_known_outcomes(tmp_path):
    rng = np.random.default_rng(0)
    n = 400
    late = (rng.uniform(size=n) < 0.2).astype(int)
    good = np.clip(0.2 + 0.3 * late + rng.normal(0, 0.1, n), 0.01, 0.99)  # knows the answer
    coin = rng.uniform(0.05, 0.4, n)  # knows nothing
    path = tmp_path / "log.jsonl"
    with path.open("w") as handle:
        for i in range(n):
            record = {
                "time": "t",
                "order_id": f"o{i}",
                "served": {"alias": "champion", "version": "1", "run_id": "r1", "p": good[i]},
                "shadow": {"alias": "challenger", "version": "2", "run_id": "r2", "p": coin[i]},
                "inputs": {},
            }
            handle.write(json.dumps(record) + "\n")
        handle.write('{"half a line')  # a line still being written is skipped
    outcomes = pd.Series(late[:300], index=[f"o{i}" for i in range(300)])  # 100 not known yet
    result = compare(read_log(path), outcomes)
    assert (result["logged"], result["known"], result["flagged"]) == (400, 300, 15)
    assert result["served"]["auc"] > 0.9 and abs(result["shadow"]["auc"] - 0.5) < 0.1
    assert result["served"]["leo"] > result["shadow"]["leo"]
    text = "\n".join(report_lines(result))
    assert "version   1" in text and "version   2" in text and "on both lists" in text


def test_compare_waits_for_outcomes(tmp_path):
    path = tmp_path / "log.jsonl"
    path.write_text("")
    result = compare(read_log(path), pd.Series(dtype=int))
    assert "not enough known outcomes" in "\n".join(report_lines(result))
