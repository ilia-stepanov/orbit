"""Tests for Orbit Pay's fraud loader, split and plain model (src/orbit/models/fraud/).

All but the last test need no download: they write a tiny made-up file of payments in the
same layout as the OpenML file (Class stored as a category of the texts '0' and '1'). The
last test reads the real file and checks the sizes that 'ROC or precision-recall?' reports;
it is skipped when data/raw/creditcard/dataset_1597.pq is missing.
"""

import numpy as np
import pandas as pd
import pytest

from orbit.models.fraud.data import (
    COLUMNS,
    CUT_SECONDS,
    DATA_FILE,
    DOWNLOAD_URL,
    FEATURES,
    LABEL,
    describe,
    load_payments,
    split_by_time,
)
from orbit.models.fraud.model import build_pipeline, fraud_probability


def made_up_payments(n: int = 40, seed: int = 0) -> pd.DataFrame:
    """n made-up payments in the file's layout: Time, V1-V28, Amount, Class (a category).

    Every fourth payment is a fraud, with V1 shifted up so that a model can find it. The
    times run from hour 0 to hour 47, half before the cut and half after, shuffled."""
    rng = np.random.default_rng(seed)
    labels = (np.arange(n) % 4 == 0).astype(int)
    data = {"Time": np.linspace(0, 47 * 3600, n)}
    for i in range(1, 29):
        data[f"V{i}"] = rng.normal(size=n)
    data["V1"] = data["V1"] + 3 * labels
    data["Amount"] = rng.uniform(0, 500, size=n).round(2)
    data["Class"] = pd.Categorical(labels.astype(str), categories=["0", "1"])
    frame = pd.DataFrame(data)
    return frame.sample(frac=1, random_state=seed)  # out of time order, on purpose


@pytest.fixture
def payments_file(tmp_path):
    path = tmp_path / "payments.pq"
    made_up_payments().to_parquet(path)
    return path


def test_the_cut_is_hour_40():
    assert CUT_SECONDS == 144_000


def test_features_are_v1_to_v28_and_amount_without_time():
    assert FEATURES == [f"V{i}" for i in range(1, 29)] + ["Amount"]
    assert "Time" not in FEATURES and LABEL not in FEATURES
    assert len(COLUMNS) == 31


def test_load_turns_the_category_label_into_integers(payments_file):
    payments = load_payments(payments_file)
    assert payments[LABEL].dtype == np.int64
    assert sorted(payments[LABEL].unique()) == [0, 1]
    assert payments[LABEL].sum() == 10  # every fourth of 40
    assert list(payments.columns) == COLUMNS


def test_load_sorts_by_time(payments_file):
    payments = load_payments(payments_file)
    assert payments["Time"].is_monotonic_increasing
    assert list(payments.index) == list(range(len(payments)))


def test_a_missing_file_says_how_to_download(tmp_path):
    with pytest.raises(FileNotFoundError, match="curl"):
        load_payments(tmp_path / "nothing.pq")
    assert DOWNLOAD_URL.endswith("dataset_1597.pq")


def test_a_missing_column_stops(tmp_path):
    path = tmp_path / "bad.pq"
    made_up_payments().drop(columns=["Amount"]).to_parquet(path)
    with pytest.raises(ValueError, match="Amount"):
        load_payments(path)


def test_a_label_other_than_0_and_1_stops(tmp_path):
    path = tmp_path / "bad.pq"
    frame = made_up_payments()
    frame["Class"] = frame["Class"].astype(str).replace({"1": "2"})
    frame.to_parquet(path)
    with pytest.raises(ValueError, match="only 0 and 1"):
        load_payments(path)


def test_split_puts_the_cut_itself_in_the_exam():
    frame = pd.DataFrame(
        {"Time": [0.0, CUT_SECONDS - 1, CUT_SECONDS, CUT_SECONDS + 1], LABEL: [0, 1, 0, 1]}
    )
    train, exam = split_by_time(frame)
    assert train["Time"].tolist() == [0.0, CUT_SECONDS - 1]
    assert exam["Time"].tolist() == [CUT_SECONDS, CUT_SECONDS + 1]


def test_split_keeps_every_row_once(payments_file):
    payments = load_payments(payments_file)
    train, exam = split_by_time(payments)
    assert len(train) + len(exam) == len(payments)
    assert set(train.index).isdisjoint(exam.index)
    assert train["Time"].max() < CUT_SECONDS <= exam["Time"].min()


def test_split_refuses_an_empty_part_or_a_missing_time():
    frame = pd.DataFrame({"Time": [0.0, 10.0], LABEL: [0, 1]})
    with pytest.raises(ValueError, match="empty"):
        split_by_time(frame)  # both payments before the cut
    with pytest.raises(ValueError, match="Time"):
        split_by_time(pd.DataFrame({"Time": [0.0, np.nan], LABEL: [0, 1]}), cut=5.0)


def test_describe_counts_payments_and_frauds():
    frame = pd.DataFrame({"Time": [0.0, 3600.0, 7200.0, 10800.0], LABEL: [0, 1, 0, 0]})
    d = describe(frame)
    assert (d["payments"], d["frauds"]) == (4, 1)
    assert d["base_rate"] == 0.25 and d["one_in"] == 4.0
    assert (d["first_hour"], d["last_hour"]) == (0.0, 3.0)


def test_the_plain_model_learns_the_made_up_frauds(payments_file):
    payments = load_payments(payments_file)
    model = build_pipeline().fit(payments[FEATURES], payments[LABEL])
    p = fraud_probability(model, payments)
    assert p.shape == (len(payments),)
    assert np.all((p >= 0) & (p <= 1))
    assert p[payments[LABEL] == 1].mean() > p[payments[LABEL] == 0].mean()
    assert model.named_steps["model"].alpha == 1.0  # scikit-learn's default L2 price


@pytest.mark.skipif(not DATA_FILE.exists(), reason="the fraud data is not downloaded")
def test_the_real_file_and_its_split():
    payments = load_payments()
    assert payments.shape == (284_807, 31)
    assert int(payments[LABEL].sum()) == 492
    train, exam = split_by_time(payments)
    assert (len(train), int(train[LABEL].sum())) == (224_865, 415)
    assert (len(exam), int(exam[LABEL].sum())) == (59_942, 77)
