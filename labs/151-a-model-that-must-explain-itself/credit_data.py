"""The public loans of the lab 'A model that must explain itself': load them, name the
columns, make the inputs of the readable model, and split the clients three ways.

This file is not run on its own: scorecard_lab.py, reasons.py and fairness.py import it.

Download the data once (1.8 MB, no account and no login needed), into a folder that git
ignores:

    mkdir -p data/raw/credit-default
    curl -L -o data/raw/credit-default/dataset_42477.pq \\
        https://data.openml.org/datasets/0004/42477/dataset_42477.pq

The data: "Default of credit card clients" by I-Cheng Yeh (UCI Machine Learning Repository,
donated 25 January 2016, DOI 10.24432/C55S3H, license CC BY 4.0 on the UCI page). The file is
the copy on OpenML (an open website of datasets for machine learning), dataset 42477,
"default-of-credit-card-clients", https://www.openml.org/d/42477 (license "CC0" there).
Please cite: Yeh, I. C. and Lien, C. H. (2009), "The comparisons of data mining techniques for
the predictive accuracy of probability of default of credit card clients", Expert Systems
with Applications 36(2), 2473-2480.

    30,000 credit card clients of a bank in Taiwan, 25 columns, no missing value:
    id                 the row number, 1 to 30,000 (not an input)
    x1  limit          the credit limit, in New Taiwan dollars (NT$)
    x2  sex            1 = male, 2 = female
    x3  education      1 = graduate school, 2 = university, 3 = high school, 4 = others
                       (0, 5 and 6 also appear: not documented, treated as "others" here)
    x4  marriage       1 = married, 2 = single, 3 = others (0 also appears: "others" here)
    x5  age            in years
    x6-x11  status     the repayment status of September 2005 (x6) back to April 2005 (x11):
                       -1 = paid on time, 1 = one month late, 2 = two months late, ... 8 = eight
                       months, 9 = nine or more; -2 and 0 also appear and are not defined on
                       the UCI page (read in the literature as "no balance to pay" and "paid
                       the minimum, the rest carried over"). Here: any value <= 0 = not late.
    x12-x17 bill       the amount of the bill statement, September (x12) back to April (x17), NT$
    x18-x23 paid       the amount paid, September (x18) back to April (x23), NT$
    y                  1 = the client defaulted on the payment of October 2005 ("bad"), 0 = paid
                       ("good"); stored as the text categories '0' and '1', turned into 0 and 1

What this file does:
    1. load_clients() reads the Parquet file with pandas (the file is untrusted data: it is only
       read, never run), checks its shape and columns, and gives the columns readable names.
    2. add_inputs() makes the six inputs of the readable models from the raw columns: things a
       loan officer can say out loud ("two months late in September", "uses 90% of the limit").
    3. split_clients() cuts the clients at random, keeping the share of bad clients equal in
       every part (stratified), into training (60%), validation (20%) and the exam (20%). The
       data has no dates per client (every client is the same six months of 2005), so a split
       by time is not possible here: the page says what a real lender must do instead.

Words used below:
    client     one row: one credit card holder and six months of their history
    bad        a client who defaulted (did not pay) in October 2005; good: one who paid
    input      a column the model may use to decide (a feature)
    protected  a column about who the person is (sex, age, marital status) that the law says a
               lender must not hold against an applicant; education is kept with them here,
               because it is not about how the person handled credit
    stratified a random split that keeps the share of bad clients the same in every part
"""

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

# Where the downloaded file lives: data/raw/credit-default/ at the top of the project (git
# ignores data/). This file is labs/151-.../credit_data.py: the project is two levels up.
PROJECT = Path(__file__).resolve().parents[2]
DATA_FILE = PROJECT / "data" / "raw" / "credit-default" / "dataset_42477.pq"
DOWNLOAD_URL = "https://data.openml.org/datasets/0004/42477/dataset_42477.pq"
DOWNLOAD_COMMAND = (
    "mkdir -p data/raw/credit-default && "
    f"curl -L -o data/raw/credit-default/dataset_42477.pq {DOWNLOAD_URL}"
)

MONTHS = ["sep", "aug", "jul", "jun", "may", "apr"]  # September 2005 back to April 2005

# The readable name of each column of the file, in the file's order.
NAMES = {
    "id": "id",
    "x1": "limit",
    "x2": "sex",
    "x3": "education",
    "x4": "marriage",
    "x5": "age",
    **{f"x{6 + i}": f"status_{m}" for i, m in enumerate(MONTHS)},
    **{f"x{12 + i}": f"bill_{m}" for i, m in enumerate(MONTHS)},
    **{f"x{18 + i}": f"paid_{m}" for i, m in enumerate(MONTHS)},
    "y": "bad",
}
LABEL = "bad"
PROTECTED = ["sex", "age", "marriage", "education"]  # kept out of every model's inputs

# The raw columns about how the client used credit: the black box gets all 19 of them.
RAW_INPUTS = (
    ["limit"]
    + [f"status_{m}" for m in MONTHS]
    + [f"bill_{m}" for m in MONTHS]
    + [f"paid_{m}" for m in MONTHS]
)

# The six inputs of the readable models, and the direction of risk that common sense and the
# lender's policy expect: +1 = more of it, more risk; -1 = more of it, less risk.
INPUTS = ["delay_now", "worst_delay", "months_late", "limit", "utilization", "paid_share"]
DIRECTION = {
    "delay_now": +1,  # months late on the September bill
    "worst_delay": +1,  # the worst delay of the six months
    "months_late": +1,  # in how many of the six months the client was late
    "limit": -1,  # a bank gives larger limits to clients it trusts
    "utilization": +1,  # September bill / limit: how much of the limit is used
    "paid_share": -1,  # September payment / August bill: how much of the last bill was paid
}
# What each input means, for the scorecard table and the reason codes.
MEANING = {
    "delay_now": "months late on the latest bill",
    "worst_delay": "worst delay in the last six months",
    "months_late": "months with a delay, of the last six",
    "limit": "credit limit (NT$)",
    "utilization": "share of the limit in use",
    "paid_share": "share of the last bill paid",
}

SEED = 151  # the seed of every random step of the lab


def load_clients(path: Path = DATA_FILE) -> pd.DataFrame:
    """Read the downloaded file and give the columns readable names.

    In:  the path of the Parquet file (data/raw/credit-default/dataset_42477.pq by default).
    Out: a DataFrame of 30,000 rows: id, limit, sex, education, marriage, age, status_*,
         bill_*, paid_* and bad (0 or 1). The undocumented codes of education (0, 5, 6) and
         marriage (0) become "others" (4 and 3).
    Stops with the download command if the file is missing, and with a message if its shape
    or columns are not the ones described at the top of this file.
    """
    if not path.exists():
        raise SystemExit(
            f"The loans are not downloaded yet. Run, from ~/orbit:\n  {DOWNLOAD_COMMAND}"
        )
    # pandas reads Parquet with pyarrow; nothing in the file is executed
    raw = pd.read_parquet(path)
    if list(raw.columns) != list(NAMES):
        raise SystemExit(f"Unexpected columns in {path}: {list(raw.columns)}")
    if raw.shape != (30_000, 25) or raw.isna().any().any():
        raise SystemExit(f"Unexpected file {path}: shape {raw.shape} or missing values")
    clients = raw.rename(columns=NAMES)
    clients["id"] = clients["id"].astype(int)
    clients[LABEL] = clients[LABEL].astype(int)  # the categories '0', '1' -> 0, 1
    for column in ["sex", "education", "marriage", "age"] + [f"status_{m}" for m in MONTHS]:
        clients[column] = clients[column].astype(int)
    clients["education"] = clients["education"].where(clients["education"].between(1, 4), 4)
    clients["marriage"] = clients["marriage"].where(clients["marriage"].between(1, 3), 3)
    return clients


def add_inputs(clients: pd.DataFrame) -> pd.DataFrame:
    """Add the six inputs of the readable models (INPUTS) to a copy of the table.

    In:  the table of load_clients().
    Out: the same table with six more columns:
         delay_now    status of September, with every value <= 0 counted as 0 (not late)
         worst_delay  the largest of the six statuses, the same way
         months_late  how many of the six statuses are 1 or more
         limit        unchanged (NT$)
         utilization  bill of September / limit; can be below 0 (a credit balance) or above 1
         paid_share   paid in September / bill of August, capped at 2; NaN (missing) when the
                      August bill was 0 or below: there was nothing to pay, and "share paid"
                      has no meaning. Example: bill 10,000, paid 2,500 -> 0.25.
    """
    out = clients.copy()
    status = out[[f"status_{m}" for m in MONTHS]].clip(lower=0)  # <= 0 means "not late"
    out["delay_now"] = status["status_sep"]
    out["worst_delay"] = status.max(axis=1)
    out["months_late"] = (status > 0).sum(axis=1)
    out["utilization"] = out["bill_sep"] / out["limit"]
    owed = out["bill_aug"].where(out["bill_aug"] > 0)  # NaN where nothing was owed
    out["paid_share"] = (out["paid_sep"] / owed).clip(upper=2.0)
    return out


def split_clients(clients: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Cut the clients into training (60%), validation (20%) and the exam (20%).

    In:  the table of clients.
    Out: three tables (train, validation, exam), 18,000, 6,000 and 6,000 rows, each with the
         same share of bad clients (stratified by the label), with the seed SEED.
    The models learn on train, every choice (bands, settings, the cut-off) is made on
    validation, and the exam is scored once at the end.
    """
    train, rest = train_test_split(
        clients, test_size=0.4, stratify=clients[LABEL], random_state=SEED
    )
    validation, exam = train_test_split(
        rest, test_size=0.5, stratify=rest[LABEL], random_state=SEED
    )
    return (
        train.reset_index(drop=True),
        validation.reset_index(drop=True),
        exam.reset_index(drop=True),
    )


def age_band(age: pd.Series) -> pd.Series:
    """The age groups of the fairness check: 'under 30', '30-44', '45 and over'."""
    bands = np.select([age < 30, age < 45], ["under 30", "30-44"], "45 and over")
    return pd.Series(bands, index=age.index)


def group_columns(clients: pd.DataFrame) -> pd.DataFrame:
    """The protected groups of each client, as readable words, for the fairness check.

    Out: a table with the columns sex ('male', 'female'), age ('under 30', '30-44',
         '45 and over') and marriage ('married', 'single', 'others').
    """
    return pd.DataFrame(
        {
            "sex": clients["sex"].map({1: "male", 2: "female"}),
            "age": age_band(clients["age"]),
            "marriage": clients["marriage"].map({1: "married", 2: "single", 3: "others"}),
        }
    )
