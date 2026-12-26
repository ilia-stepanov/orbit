"""Many classes: softmax, on paper and on the shop. Which of ten product categories is this?

Run (from the project folder, ~/orbit), with the database container running:

    uv run python labs/077-many-classes-softmax/ten_categories.py

It takes about 2 minutes. Parts 0 and 1 need no database; parts 2 to 7 read the shop's
database (only read: nothing is written). No graphics card.

It uses the finished code: src/scratch/linear/softmax.py (softmax, log-sum-exp, the
cross-entropy, its gradient, the model), src/scratch/linear/logistic_regression.py (the
yes/no model of 'Logistic regression by hand', for the two-class comparison) and
src/scratch/numbers/ (the gradient check), not your gym task.

What the script does:
    0. The page's worked example: three scores (2, 1, 0.1), their softmax, the cross-entropy
       and its gradient P − Y, checked by nudging; then two classes, where softmax is the
       sigmoid, and the four orders of 'Logistic regression by hand' trained both ways.
    1. Breaking the naive softmax: large scores in float64 and float32 give "inf" and "nan";
       how many rows of random scores break as the scores grow; the max trick repairs them;
       log-sum-exp keeps the logarithm of a probability that rounds to 0; the time the trick
       costs (median of 7).
    2. Loads the products of the ten most common categories with seven numbers each, splits
       them by the day each product was first sold (before or after 1 June 2018), and
       computes the baseline that always picks the most common category.
    3. Checks the gradient Xᵀ (P − Y) ÷ n on the shop against nudging, and times it.
    4. Trains our softmax regression with several learning rates, and once on the inputs
       without their logarithm.
    5. Our model next to scikit-learn's LogisticRegression with several classes and no penalty
       (alpha=0): weights, accuracy, cross-entropy, how often they pick the same category,
       and the time to train.
    6. The confusion table: which categories the model mixes up most, and the share of each
       category it gets right.
    7. The same model on a random split, for comparison.

Words used below:
    category       the product's kind in the shop, such as bed_bath_table or toys; the class
    score (logit)  one number per category for each product: bias + weights · inputs
    softmax        turns the 10 scores into 10 probabilities that add up to 1
    cross-entropy  the average of −ln(probability given to the right category)
    gradient       the list of slopes of the cross-entropy, one per weight: Xᵀ (P − Y) ÷ n
    one-hot        a row of zeros with a 1 at the right category
    learning rate  η (eta): every step moves the weights by −η × gradient
    standardize    (value − training average) ÷ training spread, column by column
    log1p          ln(1 + value): squeezes long tails (a 30 kg box next to 300 g ones)
    accuracy       the share of products whose predicted category is the right one
    baseline       the do-nothing guess to beat: always the most common training category
    confusion table  counts of (right category, predicted category) pairs
    median         the middle value of several timings after sorting them
"""

import warnings

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression as ScikitLogisticRegression

from orbit.data.shop_db import connect
from scratch.complexity.measure import time_call
from scratch.linear.linear_regression import add_bias_column
from scratch.linear.linear_regression_gd import NotConvergedWarning, Standardizer, steepness
from scratch.linear.logistic_regression import LogisticRegression, sigmoid
from scratch.linear.softmax import (
    SoftmaxRegression,
    cross_entropy,
    cross_entropy_gradient,
    cross_entropy_gradient_scores,
    cross_entropy_of_weights,
    log_softmax,
    logsumexp,
    softmax,
    softmax_naive,
)
from scratch.numbers.derivatives import gradient_check

# Some walks below run out of steps on purpose; the tables say why each one stopped.
warnings.simplefilter("ignore", NotConvergedWarning)

# The split of 'The first model, end to end': products first sold before this day train the
# model; products first sold on or after it are the exam.
CUT_DATE = pd.Timestamp("2018-06-01")

# The seven numbers every product has (the shop's column names keep Olist's spelling
# "lenght").
INPUTS = [
    "product_weight_g",
    "product_length_cm",
    "product_height_cm",
    "product_width_cm",
    "product_photos_qty",
    "product_name_lenght",
    "product_description_lenght",
]

# One row per product of the ten most common categories: its English category name, the
# first day it was sold, and its seven numbers. The CTE (a named sub-query, 'CTEs,
# subqueries and views') first_sale finds each product's first order; top finds the ten
# categories with the most products.
SQL = """
WITH first_sale AS (
    SELECT oi.product_id, min(o.order_purchase_timestamp) AS first_sold
    FROM order_items AS oi
    JOIN orders AS o USING (order_id)
    GROUP BY oi.product_id
),
top AS (
    SELECT product_category_name
    FROM products
    WHERE product_category_name IS NOT NULL
    GROUP BY product_category_name
    ORDER BY count(*) DESC
    LIMIT 10
)
SELECT p.product_id, t.product_category_name_english AS category, f.first_sold,
       p.product_weight_g, p.product_length_cm, p.product_height_cm, p.product_width_cm,
       p.product_photos_qty, p.product_name_lenght, p.product_description_lenght
FROM products AS p
JOIN top USING (product_category_name)
JOIN category_translation AS t USING (product_category_name)
JOIN first_sale AS f USING (product_id)
ORDER BY p.product_id
"""


def part0_worked_example() -> None:
    print("0. The worked example: scores (2, 1, 0.1) for three classes, the right class is 0")
    z = np.array([[2.0, 1.0, 0.1]])
    p = softmax(z)
    print(f"   e^z {np.round(np.exp(z[0]), 4).tolist()}, sum {np.exp(z[0]).sum():.4f}")
    print(f"   softmax {np.round(p[0], 4).tolist()} (adds up to {p.sum():.4f})")
    print(
        f"   cross-entropy: logsumexp {logsumexp(z[0]):.4f} − 2 = {cross_entropy(z, [0]):.4f}"
        f" = −ln({p[0, 0]:.4f}); if the right class were 2: {cross_entropy(z, [2]):.4f}"
    )
    g = cross_entropy_gradient_scores(z, [0])[0]
    check = gradient_check(
        lambda v: cross_entropy(v.reshape(1, 3), [0]),
        lambda v: cross_entropy_gradient_scores(v.reshape(1, 3), [0]).ravel(),
        z.ravel(),
    )
    print(
        f"   gradient P − Y {np.round(g, 4).tolist()}; nudging agrees: relative error"
        f" {check.relative_error:.1e} (ok: {check.ok})"
    )
    # The long way: the slope of each probability along each score, p_i (δ_ij − p_j), times
    # the slope of the loss along each probability, −1 ÷ p_0 for the right class only.
    jacobian = np.diag(p[0]) - np.outer(p[0], p[0])
    long_way = jacobian.T @ np.array([-1.0 / p[0, 0], 0.0, 0.0])
    print(
        f"   the long way, through the table of slopes of softmax: {np.round(long_way, 4).tolist()}"
    )

    print("   two classes: softmax(0.5, 2.0) =", np.round(softmax([0.5, 2.0]), 4).tolist())
    print(f"   sigmoid(2.0 − 0.5) = sigmoid(1.5) = {sigmoid(1.5):.4f}")
    x4 = np.array([[0.5], [1.0], [1.5], [2.0]])  # thousands of km
    y4 = np.array([0, 1, 0, 1])  # late or not
    soft = SoftmaxRegression(learning_rate=4.0).fit(x4, y4)
    logistic = LogisticRegression(learning_rate=4.0).fit(x4, y4)
    print(
        f"   four orders, softmax (2 classes): {soft.steps} steps, biases"
        f" {np.round(soft.bias, 4).tolist()}, weights {np.round(soft.weights[0], 4).tolist()}"
    )
    print(
        f"      class 1 minus class 0: bias {soft.bias[1] - soft.bias[0]:.4f},"
        f" weight {soft.weights[0, 1] - soft.weights[0, 0]:.4f};"
        f" logistic regression: bias {logistic.bias:.4f}, weight {logistic.weights[0]:.4f}"
    )
    print(
        f"      probabilities of late: softmax {np.round(soft.predict_proba(x4)[:, 1], 4).tolist()},"
        f" logistic {np.round(logistic.predict_proba(x4), 4).tolist()}"
    )
    print()


def naive_breaks(scores: np.ndarray) -> float:
    """The share of rows whose naive softmax holds inf or nan somewhere."""
    with np.errstate(all="ignore"):
        p = softmax_naive(scores)
    return float(np.mean(~np.isfinite(p).all(axis=1)))


def part1_breaking() -> None:
    print("1. Breaking the naive softmax, and the repair")
    cases = [
        ("(1000, 1001, 1002) float64", np.array([1000.0, 1001.0, 1002.0])),
        ("(-1000, -1001, -1002) float64", np.array([-1000.0, -1001.0, -1002.0])),
        ("(100, 101, 102) float64", np.array([100.0, 101.0, 102.0])),
        ("(100, 101, 102) float32", np.array([100.0, 101.0, 102.0], dtype=np.float32)),
    ]
    for name, z in cases:
        with np.errstate(all="ignore"):
            naive = softmax_naive(z)
        print(
            f"   {name:31} naive {np.round(naive.astype(np.float64), 4).tolist()}  safe"
            f" {np.round(softmax(z).astype(np.float64), 4).tolist()}"
        )
    f64, f32 = np.finfo(np.float64), np.finfo(np.float32)
    print(
        f"   e^z overflows above z = ln(largest number): float64 {np.log(f64.max):.2f},"
        f" float32 {np.log(f32.max):.2f}"
    )
    print(
        f"   e^z underflows to 0 below about: float64 {np.log(f64.smallest_subnormal):.2f},"
        f" float32 {np.log(float(f32.smallest_subnormal)):.2f}"
    )

    # Random scores of growing size: 10,000 rows of 10 classes each.
    rng = np.random.default_rng(77)
    base = rng.normal(size=(10_000, 10))
    print("   rows of 10 random scores (10,000 rows) whose naive softmax holds inf or nan:")
    print("   scores spread by    float32    float64     safe softmax, both")
    for spread in (10, 30, 100, 300):
        z64 = base * spread
        z32 = z64.astype(np.float32)
        safe_ok = np.isfinite(softmax(z32)).all() and np.isfinite(softmax(z64)).all()
        print(
            f"   {spread:15}    {naive_breaks(z32):7.2%}    {naive_breaks(z64):7.2%}"
            f"     {'no inf, no nan' if safe_ok else 'BROKEN'}"
        )

    z = np.array([0.0, -800.0])
    with np.errstate(all="ignore"):
        log_naive = np.log(softmax(z))
        naive_loss = -np.log(softmax(z)[1])
    print(f"   scores (0, -800): softmax {softmax(z).tolist()}")
    print(f"      ln(softmax) {log_naive.tolist()}, log_softmax {log_softmax(z).tolist()}")
    print(
        f"      cross-entropy if the right class is 1: naive −ln(p) {naive_loss},"
        f" from the scores {cross_entropy(z, [1]):.1f}"
    )

    big = rng.normal(size=(100_000, 10))
    naive_time = time_call(softmax_naive, big, repeats=7).median
    safe_time = time_call(softmax, big, repeats=7).median
    print(
        f"   time for 100,000 rows of 10 (median of 7): naive {naive_time * 1000:.2f} ms,"
        f" safe {safe_time * 1000:.2f} ms"
    )
    print()


def load_products() -> pd.DataFrame:
    """The products of the ten most common categories, with their first day of sale."""
    with connect() as conn:
        cursor = conn.execute(SQL)
        columns = [d.name for d in cursor.description]
        table = pd.DataFrame(cursor.fetchall(), columns=columns)
    return table


def as_inputs(table: pd.DataFrame, use_log: bool = True) -> np.ndarray:
    """The seven numbers of each product as a table, with ln(1 + value) when use_log is True."""
    x = table[INPUTS].to_numpy(dtype=np.float64)
    return np.log1p(x) if use_log else x


def confusion_pairs(truth: np.ndarray, predicted: np.ndarray, top: int = 6) -> pd.DataFrame:
    """The `top` most common (right category, predicted category) pairs that are mistakes."""
    pairs = pd.DataFrame({"truth": truth, "predicted": predicted})
    wrong = pairs[pairs.truth != pairs.predicted]
    counts = wrong.value_counts().rename("products").reset_index()
    return counts.head(top)


def main() -> None:
    part0_worked_example()
    part1_breaking()

    print("2. The data: ten categories, seven numbers, split by the first day of sale")
    products = load_products()
    missing = int(products[INPUTS].isna().any(axis=1).sum())
    products = products.dropna(subset=INPUTS)
    train = products[products.first_sold < CUT_DATE]
    test = products[products.first_sold >= CUT_DATE]
    y_train, y_test = train.category.to_numpy(), test.category.to_numpy()
    print(
        f"   {len(products):,} products ({missing} dropped for a missing number);"
        f" training {len(train):,} (first sold before {CUT_DATE.date()}), test {len(test):,}"
    )
    shares = pd.DataFrame(
        {
            "training": train.category.value_counts(normalize=True),
            "test": test.category.value_counts(normalize=True),
        }
    ).sort_values("training", ascending=False)
    print("   category                  training   test")
    for name, row in shares.iterrows():
        print(f"   {name:24}  {row.training:7.2%}  {row.test:6.2%}")
    most_common = train.category.value_counts().idxmax()
    baseline = float(np.mean(y_test == most_common))
    print(f"   baseline: always '{most_common}', accuracy on the test {baseline:.2%}")
    x_train, x_test = as_inputs(train), as_inputs(test)
    print()

    print("3. The gradient Xᵀ (P − Y) ÷ n on the training products (standardized log inputs)")
    scaler = Standardizer().fit(x_train)
    xb = add_bias_column(scaler.transform(x_train))
    classes, labels = np.unique(y_train, return_inverse=True)
    rng = np.random.default_rng(77)
    for name, w in (("0", np.zeros((8, 10))), ("random", rng.normal(scale=0.5, size=(8, 10)))):
        check = gradient_check(
            lambda v: cross_entropy_of_weights(xb, labels, v.reshape(8, 10)),
            lambda v: cross_entropy_gradient(xb, labels, v.reshape(8, 10)).ravel(),
            w.ravel(),
        )
        print(
            f"   at W = {name:6}: cross-entropy {cross_entropy_of_weights(xb, labels, w):.4f},"
            f" nudging: relative error {check.relative_error:.1e} (ok: {check.ok})"
        )
    print(f"   at W = 0 every probability is 1/10, and ln(10) = {np.log(10):.4f}")
    t = time_call(cross_entropy_gradient, xb, labels, np.zeros((8, 10)), repeats=20).median
    print(
        f"   one gradient ({len(xb):,} rows, 8 columns, 10 classes): {t * 1000:.2f} ms (median of 20)"
    )
    print()

    print("4. Learning rates (at most 2,000 steps each, tolerance 1e-6)")
    steepest, flattest = steepness(xb)
    print(
        f"   steepest {steepest:.4f}, flattest {flattest:.4f}; safe at the start (every p = 1/10):"
        f" 2 × 10 / steepest = {20 / steepest:.2f}; safe everywhere: 4 / steepest = {4 / steepest:.2f}"
    )
    model = None
    for rate in (2.0, 4.0, 8.0):
        fitted = SoftmaxRegression(learning_rate=rate, max_steps=2_000).fit(x_train, y_train)
        accuracy = float(np.mean(fitted.predict(x_test) == y_test))
        print(
            f"   η = {rate:3}  {fitted.steps:5,} steps, stopped: {fitted.stopped_because:9}"
            f" training cross-entropy {fitted.descent.loss:.6f}, test accuracy {accuracy:.2%}"
        )
        if rate == 4.0:
            model = fitted
    raw = SoftmaxRegression(learning_rate=4.0, max_steps=2_000).fit(
        as_inputs(train, use_log=False), y_train
    )
    raw_accuracy = float(np.mean(raw.predict(as_inputs(test, use_log=False)) == y_test))
    print(
        f"   without the logarithm, η = 4: {raw.steps:,} steps, stopped: {raw.stopped_because},"
        f" training cross-entropy {raw.descent.loss:.6f}, test accuracy {raw_accuracy:.2%}"
    )
    print()

    print("5. Ours (η = 4) against scikit-learn's LogisticRegression(alpha=0), 10 classes")
    ours_time = time_call(
        lambda: SoftmaxRegression(learning_rate=4.0).fit(x_train, y_train), repeats=1, warmup=0
    ).median
    reference = ScikitLogisticRegression(alpha=0.0, tol=1e-8, max_iter=10_000)
    scaled_train, scaled_test = scaler.transform(x_train), scaler.transform(x_test)
    reference.fit(scaled_train, y_train)
    sk_time = time_call(
        lambda: ScikitLogisticRegression(alpha=0.0, tol=1e-8, max_iter=10_000).fit(
            scaled_train, y_train
        ),
        repeats=5,
    ).median
    ours_scaled = model.descent.point  # (8, 10): biases in row 0, then the scaled weights
    sk_scaled = np.vstack([reference.intercept_, reference.coef_.T])
    print(f"   same class order: {bool(np.all(reference.classes_ == model.classes_))}")
    print(
        f"   rows of W add up to 0: ours {np.abs(ours_scaled.sum(axis=1)).max():.1e},"
        f" scikit-learn {np.abs(sk_scaled.sum(axis=1)).max():.1e}"
    )
    print(
        f"   largest difference of the scaled weights: {np.abs(ours_scaled - sk_scaled).max():.1e}"
    )
    p_ours, p_sk = model.predict_proba(x_test), reference.predict_proba(scaled_test)
    print(f"   largest difference of the test probabilities: {np.abs(p_ours - p_sk).max():.1e}")
    pred_ours, pred_sk = model.predict(x_test), reference.predict(scaled_test)
    test_labels = np.searchsorted(classes, y_test)
    print(
        f"   ours          accuracy {np.mean(pred_ours == y_test):.2%},"
        f" test cross-entropy {cross_entropy(model.decision_function(x_test), test_labels):.4f}"
    )
    print(
        f"   scikit-learn  accuracy {np.mean(pred_sk == y_test):.2%},"
        f" test cross-entropy {cross_entropy(reference.decision_function(scaled_test), test_labels):.4f}"
    )
    print(
        f"   same category picked for {np.mean(pred_ours == pred_sk):.2%} of the"
        f" {len(y_test):,} test products ({int(np.sum(pred_ours != pred_sk))} differ)"
    )
    print(
        f"   time to train: ours {ours_time:.2f} s ({model.steps} steps),"
        f" scikit-learn {sk_time * 1000:.0f} ms ({int(reference.n_iter_[0])} rounds, median of 5)"
    )
    print()

    print("6. What it mixes up: the most common mistakes on the test")
    print(confusion_pairs(y_test, pred_ours).to_string(index=False))
    right = pd.Series(pred_ours == y_test).groupby(y_test).mean().sort_values(ascending=False)
    picked = pd.Series(pred_ours).value_counts()
    print("   category                  right    predicted (times)")
    for name, share in right.items():
        print(f"   {name:24}  {share:6.1%}   {int(picked.get(name, 0)):5}")
    print()

    print("7. The same model on a random split (80% training, seed 77), for comparison")
    order = np.random.default_rng(77).permutation(len(products))
    cut = int(0.8 * len(products))
    a, b = products.iloc[order[:cut]], products.iloc[order[cut:]]
    random_model = SoftmaxRegression(learning_rate=4.0).fit(as_inputs(a), a.category.to_numpy())
    random_accuracy = float(np.mean(random_model.predict(as_inputs(b)) == b.category.to_numpy()))
    random_baseline = float(np.mean(b.category == a.category.value_counts().idxmax()))
    print(
        f"   training {len(a):,}, test {len(b):,}: accuracy {random_accuracy:.2%},"
        f" baseline {random_baseline:.2%}"
    )


if __name__ == "__main__":
    main()
