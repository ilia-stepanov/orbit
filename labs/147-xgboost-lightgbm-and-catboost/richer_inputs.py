"""Richer inputs in a LAB COPY: do more facts about an order help the boosted trees (and the
logistic regression) on the backtest?

Run (from the project folder, ~/orbit), with the database container running:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/147-xgboost-lightgbm-and-catboost/richer_inputs.py

It takes about two minutes on our server. It reads the shop's database (only reads: nothing
is written) and never opens the exam: exam.py imports add_richer_inputs() and add_slack()
from this file and opens it once for every candidate together.

IMPORTANT: this code lives in the lab on purpose. The product has ONE path for its inputs,
src/orbit/models/delivery/features.py ('One feature, two codes: training-serving skew'),
and the service and the consistency check read only that file. If an input of this lab ever
goes into the product, it must be written THERE (and served from there), not imported from
here. 'A stronger model takes over' decides whether that happens.

What the script does:
    1. Loads the 96,470 delivered orders with the course's three inputs, then adds, with one
       more query, facts that are all known at the moment of the purchase:
         n_items          how many items the order has
         n_sellers        how many different sellers ship it
         price, freight   the total price of the items and the total delivery fee (reais)
         same_state       1 if the (first) seller and the customer are in the same state
         customer_state   the customer's state, a category (27 values)
         seller_state     the first seller's state, a category
         category         the product category of the first item, a category (73 values)
         weekday, month   the day of the week (0 = Monday) and the month of the purchase
                          (tried, then left out: see step 3)
         seller_late_rate the first seller's share of late orders among ITS OWN orders that
                          were DELIVERED BEFORE this purchase (a time-respecting history),
                          pulled towards the shop's share at that time when the seller has
                          few past orders (see seller_history below)
         seller_orders    how many of the seller's orders had been delivered before then
    2. Inside every fold, one more input learned from the fold's training orders only:
         slack            promised_days minus the usual delivery days for the order's
                          distance (the median of 20 distance bands, learned on the fold's
                          training orders): how generous the promise is for that distance
    3. The backtest of the richer models, against the course model and the same models on
       the three inputs: logistic regression with the slack and with the extra numbers,
       LightGBM with the slack, with the extra numbers, and with the categories too, XGBoost
       and CatBoost with the numbers and the categories. All with the settings fixed before
       (LightGBM: the best change of settings_study.py; XGBoost and CatBoost: their shared
       recipes of race.py), the number of trees by early stopping in each fold.
       The calendar (weekday, month) was in the first version of the richer set; one row
       shows the LightGBM with it. It made the backtest worse (the month names the period:
       a tree learns "November is late", true in November 2017, the month of Black Friday,
       and wrong a year later), so the richer set leaves it out.

Words used below:
    leakage         an input that would not be known when the prediction is made, so that
                    the model "sees the answer" ('Leakage: when the answer hides in the data')
    time-respecting computed only from what had happened before the moment of the prediction
    category        a column of words with no order (a state, a product category); LightGBM
                    and XGBoost read pandas' "category" type, CatBoost reads the words
    merge_asof      pandas' join "the last row of the right table whose time is before the
                    time of the left row", here per seller
    smoothing       (late + m x prior) / (orders + m): with few orders the rate stays near the
                    prior; with many it becomes the seller's own share; m = SMOOTHING
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so that `import common` works

from common import Recipe, backtest, show_backtest

from orbit.data.shop_db import connect
from orbit.models.delivery.features import FEATURES
from orbit.models.delivery.split import TIME_COLUMN
from orbit.models.delivery.train import load_examples

SMOOTHING = 20  # m: a seller's history counts as much as 20 orders at the shop's rate
BANDS = 20  # distance bands for the slack

# One row per order: facts from the items, the products, the sellers and the customer. The
# "first" item is the one with order_item_id 1 (array_agg ... ORDER BY picks it).
ORDER_FACTS_SQL = """
SELECT o.order_id,
       c.customer_state,
       count(*)                                   AS n_items,
       count(DISTINCT i.seller_id)                AS n_sellers,
       sum(i.price)::float8                       AS price,
       sum(i.freight_value)::float8               AS freight,
       (array_agg(i.seller_id ORDER BY i.order_item_id))[1]    AS seller_id,
       (array_agg(s.seller_state ORDER BY i.order_item_id))[1] AS seller_state,
       (array_agg(coalesce(t.product_category_name_english, p.product_category_name)
                  ORDER BY i.order_item_id))[1]   AS category
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
JOIN order_items i ON i.order_id = o.order_id
JOIN sellers s ON s.seller_id = i.seller_id
JOIN products p ON p.product_id = i.product_id
LEFT JOIN category_translation t ON t.product_category_name = p.product_category_name
WHERE o.order_status = 'delivered' AND o.order_delivered_customer_date IS NOT NULL
GROUP BY o.order_id, c.customer_state
"""

NUMBERS = ["n_items", "n_sellers", "price", "freight", "same_state"]
CALENDAR = ["weekday", "month"]  # tried, then left out of the richer set: see step 3
HISTORY = ["seller_late_rate", "seller_orders"]
CATEGORIES = ["customer_state", "seller_state", "category"]


def seller_history(orders: pd.DataFrame) -> pd.DataFrame:
    """The seller's own record BEFORE each purchase, from orders delivered before it.

    In:  the orders with seller_id, the purchase time, the delivery time and the label.
    Out: two columns for the same rows: seller_late_rate (smoothed) and seller_orders.

    How: every delivered order is an "event" at its DELIVERY time (that is when its lateness
    became known). For each seller, running totals of events and late events are kept; for
    each order, merge_asof finds the seller's last event strictly before the purchase time
    (allow_exact_matches=False), so nothing from the moment of the purchase or later is used.
    The prior is the shop's own share of late orders among all deliveries before then.
    """
    events = orders[["seller_id", "order_delivered_customer_date", "late"]].rename(
        columns={"order_delivered_customer_date": "known_at"}
    )
    events = events.sort_values("known_at", kind="stable")
    events["seller_done"] = events.groupby("seller_id").cumcount() + 1  # running count
    events["seller_late"] = events.groupby("seller_id")["late"].cumsum()
    events["shop_done"] = np.arange(1, len(events) + 1)
    events["shop_late"] = events["late"].cumsum()
    asks = orders[["seller_id", TIME_COLUMN]].reset_index().sort_values(TIME_COLUMN, kind="stable")
    # the shop's record right before the purchase (all sellers)
    shop = pd.merge_asof(
        asks,
        events[["known_at", "shop_done", "shop_late"]],
        left_on=TIME_COLUMN,
        right_on="known_at",
        allow_exact_matches=False,
    )
    # the seller's own record right before the purchase
    own = pd.merge_asof(
        asks,
        events[["known_at", "seller_id", "seller_done", "seller_late"]],
        left_on=TIME_COLUMN,
        right_on="known_at",
        by="seller_id",
        allow_exact_matches=False,
    )
    prior = (shop["shop_late"] / shop["shop_done"]).fillna(0.07).to_numpy()  # 0.07 if none yet
    done = own["seller_done"].fillna(0).to_numpy()
    late = own["seller_late"].fillna(0).to_numpy()
    rate = (late + SMOOTHING * prior) / (done + SMOOTHING)
    result = pd.DataFrame(
        {"seller_late_rate": rate, "seller_orders": done}, index=asks["index"].to_numpy()
    )
    return result.reindex(orders.index)


def add_richer_inputs(orders: pd.DataFrame) -> pd.DataFrame:
    """The orders of load_examples() with the extra inputs of step 1 added (one query)."""
    with connect() as conn:
        rows = conn.execute(ORDER_FACTS_SQL).fetchall()
        names = [column.name for column in conn.execute(ORDER_FACTS_SQL + " LIMIT 0").description]
    facts = pd.DataFrame(rows, columns=names)
    rich = orders.merge(facts, on="order_id", how="left", validate="one_to_one")
    rich.index = orders.index
    rich["same_state"] = (rich["customer_state"] == rich["seller_state"]).astype(int)
    rich["weekday"] = rich[TIME_COLUMN].dt.day_of_week
    rich["month"] = rich[TIME_COLUMN].dt.month
    rich[HISTORY] = seller_history(rich)
    # the categories get pandas' category type, with every value seen anywhere (the words
    # only, no labels): train and test then use the same codes
    for column in CATEGORIES:
        rich[column] = rich[column].fillna("unknown").astype("category")
    return rich


def add_slack(train: pd.DataFrame, test: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Add `slack` to both tables, learned on the training orders only.

    slack = promised_days - the median delivery days of the order's distance band. The 20
    bands are the distance quantiles of the training orders; the medians are their delivery
    days. An order without a distance gets the median of all training orders.
    """
    days = (train["order_delivered_customer_date"] - train[TIME_COLUMN]).dt.total_seconds() / 86400
    edges = np.unique(np.nanquantile(train["distance_km"], np.linspace(0, 1, BANDS + 1)))
    edges[0], edges[-1] = -np.inf, np.inf  # every later distance falls into some band
    band = pd.cut(train["distance_km"], edges)
    usual = days.groupby(band, observed=True).median()
    overall = float(days.median())
    out = []
    for frame in (train, test):
        frame = frame.copy()
        typical = pd.cut(frame["distance_km"], edges).map(usual).astype(float).fillna(overall)
        frame["slack"] = frame["promised_days"] - typical
        out.append(frame)
    return out[0], out[1]


BASE = list(FEATURES)
RICH_NUMBERS = BASE + ["slack"] + NUMBERS + HISTORY
RICH_ALL = RICH_NUMBERS + CATEGORIES
LGBM = {"learning_rate": 0.05, "num_leaves": 15, "min_child_samples": 1000}  # study's best
CATB = {"learning_rate": 0.05, "depth": 4, "boost_from_average": True}  # shared recipe
XGB = {"learning_rate": 0.05, "max_depth": 4}  # shared recipe

RICH_CANDIDATES = {
    "logistic regression (course)": Recipe("logistic"),
    "logistic + slack": Recipe("logistic", features=tuple(BASE + ["slack"])),
    "logistic + extra numbers": Recipe("logistic", features=tuple(RICH_NUMBERS)),
    "LightGBM 3 inputs (study's best)": Recipe("lightgbm", LGBM, early=True),
    "LightGBM + slack": Recipe("lightgbm", LGBM, early=True, features=tuple(BASE + ["slack"])),
    "LightGBM + extra numbers": Recipe("lightgbm", LGBM, early=True, features=tuple(RICH_NUMBERS)),
    "LightGBM + numbers + categories": Recipe(
        "lightgbm", LGBM, early=True, features=tuple(RICH_ALL), cats=tuple(CATEGORIES)
    ),
    "LightGBM + all + calendar": Recipe(
        "lightgbm", LGBM, early=True, features=tuple(RICH_ALL + CALENDAR), cats=tuple(CATEGORIES)
    ),
    "XGBoost + numbers + categories": Recipe(
        "xgboost", XGB, early=True, features=tuple(RICH_ALL), cats=tuple(CATEGORIES)
    ),
    "CatBoost 3 inputs": Recipe("catboost", CATB, early=True),
    "CatBoost + extra numbers": Recipe("catboost", CATB, early=True, features=tuple(RICH_NUMBERS)),
    "CatBoost + numbers + categories": Recipe(
        "catboost", CATB, early=True, features=tuple(RICH_ALL), cats=tuple(CATEGORIES)
    ),
}


def for_catboost(frame: pd.DataFrame) -> pd.DataFrame:
    """CatBoost reads categories as words: turn pandas' category columns back into text."""
    frame = frame.copy()
    for column in CATEGORIES:
        frame[column] = frame[column].astype(str)
    return frame


def prepare_for(recipe: Recipe):
    """The per-fold preparation of a recipe: the slack, and words for CatBoost's categories."""

    def prepare(train, test):
        train, test = add_slack(train, test)
        if recipe.kind == "catboost" and recipe.cats:
            train, test = for_catboost(train), for_catboost(test)
        return train, test

    return prepare


def main() -> None:
    print("1. The orders and the extra inputs")
    orders = add_richer_inputs(load_examples())  # two queries; only reads
    extra = NUMBERS + CALENDAR + HISTORY + CATEGORIES
    print(f"   {len(orders):,} orders; extra inputs: {', '.join(extra)}")
    print(f"   distinct values: {', '.join(f'{c} {orders[c].nunique()}' for c in CATEGORIES)}")
    print(
        f"   orders whose seller had no delivered order before: "
        f"{(orders['seller_orders'] == 0).mean():.1%}"
    )
    late_by_history = orders.groupby(pd.qcut(orders["seller_late_rate"], 4), observed=True)["late"]
    print(
        "   share late by quarter of seller_late_rate:",
        ", ".join(f"{v:.2%}" for v in late_by_history.mean()),
    )
    print("\n2-3. The backtest of the richer models (slack learned inside each fold)")
    print(f"   {'model':<34} {'AUC of folds 1-4':<34}   means over the four folds")
    for name, recipe in RICH_CANDIDATES.items():
        show_backtest(name, backtest(recipe, orders, prepare_for(recipe)))


if __name__ == "__main__":
    main()
