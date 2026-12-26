"""Orbit Pay's card payments: load the fraud data and split it by time.

How to use it, from the project folder (~/orbit), once the file is downloaded:

    # download once (73 MB, no account needed), into a folder that git ignores:
    mkdir -p data/raw/creditcard
    curl -L -o data/raw/creditcard/dataset_1597.pq \\
        https://data.openml.org/datasets/0000/1597/dataset_1597.pq

    uv run python -m orbit.models.fraud.data     # load, split, print both parts

    # or from your own code:
    from orbit.models.fraud.data import FEATURES, LABEL, load_payments, split_by_time
    train, exam = split_by_time(load_payments())

The data: "Credit Card Fraud Detection" of the Machine Learning Group of ULB (Université
Libre de Bruxelles) and Worldline, card payments of European cardholders over two days of
September 2013. This file is the copy of OpenML (an open website of datasets for machine
learning), dataset 1597, https://www.openml.org/d/1597, licence "Public" there; the original
page on Kaggle lists the Open Database License (ODbL) with the Database Contents License
(DbCL). Please cite: Andrea Dal Pozzolo, Olivier Caelen, Reid A. Johnson and Gianluca
Bontempi, "Calibrating Probability with Undersampling for Unbalanced Classification", IEEE
Symposium on Computational Intelligence and Data Mining (CIDM), 2015.

    284,807 payments, 492 frauds (0.173%, about one in 579), 31 columns, no missing value:
    Time     seconds since the first payment of the file (0 to 172,792: 48 hours)
    V1-V28   28 numbers made from the real columns of the payment, which are secret: the
             bank turned them with PCA (a rotation of the columns into new ones that keep
             most of the spread), so nobody can read the card holder's details
    Amount   the amount of the payment, in euros (0 to 25,691.16)
    Class    1 = fraud, 0 = legitimate; stored in the file as a category ('0', '1'),
             turned into the integers 0 and 1 here
    1,081 rows are exact copies of another row; they are kept, as in the original data.

What this file does:
    1. load_payments() reads the Parquet file (a column-by-column file format, 'File
       formats') into a pandas DataFrame, checks the 31 columns, turns Class into 0/1
       integers and keeps the rows in time order. A missing file stops with the download
       command.
    2. split_by_time() cuts at CUT_SECONDS = 144,000 s (hour 40 of 48): payments before the
       cut train the model, payments from the cut on are the exam. Nothing is shuffled.
           training  224,865 payments (hours 0-40), 415 frauds (0.185%)
           exam       59,942 payments (hours 40-48),  77 frauds (0.128%)
       The training part is 79.0% of the payments.
    3. describe() counts payments and frauds in a part; run as a program, the file prints
       both parts.

Why by time: Orbit Pay will score tomorrow's payments with a model trained on yesterday's,
and fraud changes from hour to hour (a stolen card is used many times in a short burst). A
random split would put payments of the same burst on both sides and make the exam too easy.
The exam is the last 8 hours of the second day.

Words used below:
    payment       one row: one card payment with its 31 columns
    fraud         a payment the card holder did not make (Class = 1)
    feature       a column the model uses as an input: V1-V28 and Amount; Time is left out,
                  because "seconds since the file started" means nothing for a new payment
    DataFrame     pandas' table: named columns, one row per example
    exam          the test set: payments kept aside, never seen while training
    base rate     the share of frauds: frauds / payments
"""

from pathlib import Path

import pandas as pd

# Where the downloaded file lives: data/raw/creditcard/ at the top of the project (git
# ignores data/). This file is src/orbit/models/fraud/data.py: the project is four levels up.
PROJECT = Path(__file__).resolve().parents[4]
DATA_FILE = PROJECT / "data" / "raw" / "creditcard" / "dataset_1597.pq"
DOWNLOAD_URL = "https://data.openml.org/datasets/0000/1597/dataset_1597.pq"
DOWNLOAD_COMMAND = (
    f"mkdir -p data/raw/creditcard && curl -L -o data/raw/creditcard/dataset_1597.pq {DOWNLOAD_URL}"
)

LABEL = "Class"  # 1 = fraud, 0 = legitimate
TIME_COLUMN = "Time"  # seconds since the first payment of the file
FEATURES = [f"V{i}" for i in range(1, 29)] + ["Amount"]  # the model's 29 inputs
COLUMNS = [TIME_COLUMN, *FEATURES, LABEL]  # the 31 columns of the file, in its order

# The cut: hour 40 of the 48. Payments before it train the model, payments from it on are
# the exam. A round hour that leaves about four fifths of the payments for training.
CUT_SECONDS = 40 * 3600  # 144,000 seconds


def load_payments(path: Path | str = DATA_FILE) -> pd.DataFrame:
    """Read the card payments from the Parquet file, with Class as 0/1 integers.

    In:  path, the downloaded file (by default data/raw/creditcard/dataset_1597.pq).
    Out: a DataFrame with the 31 columns of COLUMNS, one row per payment, sorted by Time
         (the file is already in time order; the sort keeps equal times in file order).
    Raises FileNotFoundError with the download command when the file is missing, and
    ValueError when a column is missing or Class holds something other than 0 and 1.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing. Download it with:\n  {DOWNLOAD_COMMAND}")
    payments = pd.read_parquet(path)
    missing = [c for c in COLUMNS if c not in payments.columns]
    if missing:
        raise ValueError(f"the file lacks the columns {missing}")
    payments = payments[COLUMNS].copy()
    # Class is a category of the texts '0' and '1' in the OpenML file: text -> integer.
    labels = pd.to_numeric(payments[LABEL].astype(str), errors="coerce")
    if not labels.isin([0, 1]).all():
        raise ValueError("Class must hold only 0 and 1")
    payments[LABEL] = labels.astype("int64")
    # kind="stable": payments with the same Time keep their order in the file.
    return payments.sort_values(TIME_COLUMN, kind="stable").reset_index(drop=True)


def split_by_time(
    payments: pd.DataFrame, cut: float = CUT_SECONDS
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split the payments into training (Time < cut) and exam (Time >= cut).

    In:  payments, a DataFrame with the column Time (the one from load_payments() works);
         cut, in seconds since the first payment (default CUT_SECONDS, hour 40).
    Out: (train, exam), two DataFrames with all the columns, in their original order; every
         row lands in exactly one part and keeps its index.
    Raises ValueError if a row has no Time or if one part would be empty.
    """
    time = payments[TIME_COLUMN]
    if time.isna().any():
        raise ValueError("every payment needs a Time: a row without one would be lost")
    before = time < cut
    train, exam = payments[before], payments[~before]
    if train.empty or exam.empty:
        raise ValueError(f"the cut {cut} leaves one part empty: choose a time inside the data")
    return train, exam


def describe(part: pd.DataFrame) -> dict:
    """Count one part: payments, frauds, the base rate and the time span in hours.

    Out: {"payments": n, "frauds": k, "base_rate": k / n, "one_in": n / k,
          "first_hour": ..., "last_hour": ...}.
    """
    n, k = len(part), int(part[LABEL].sum())
    return {
        "payments": n,
        "frauds": k,
        "base_rate": k / n if n else float("nan"),
        "one_in": n / k if k else float("inf"),
        "first_hour": float(part[TIME_COLUMN].min() / 3600),
        "last_hour": float(part[TIME_COLUMN].max() / 3600),
    }


def main() -> None:
    """Load the file, split it, and print the size and the fraud share of every part."""
    payments = load_payments()
    train, exam = split_by_time(payments)
    for name, part in [("all", payments), ("training", train), ("exam", exam)]:
        d = describe(part)
        print(
            f"{name:9} {d['payments']:>8,} payments, {d['frauds']:>4} frauds"
            f" ({100 * d['base_rate']:.3f}%, one in {d['one_in']:.0f}),"
            f" hours {d['first_hour']:.1f} to {d['last_hour']:.1f}"
        )


if __name__ == "__main__":
    main()
