"""Read the late-delivery model as statements about the world, and test where the readings
hold and where they mislead ('What the weights mean').

Run (from the project folder, ~/orbit), with the database container running:

    uv run python labs/074-what-the-weights-mean/read_the_weights.py

It takes about a minute (most of it in parts 3 and 7, which train the model many
times). Part 0 needs no database; the other parts read the shop's database (only read:
nothing is written). No graphics card.

It uses the finished code: the hand-written LogisticRegression of 'Logistic regression by
hand' (src/scratch/linear/logistic_regression.py), its Standardizer, and the orders, inputs
and split of 'The first model, end to end' (src/orbit/models/delivery/).

What the script does:
    0. The four made-up orders of 'Logistic regression by hand': odds, log-odds and the odds
       ratio of their model, and the likelihood (how probable the model finds what really
       happened) at three settings of the weights, next to their log loss.
    1. Trains the late-delivery model on the 77,867 training orders (three inputs: distance,
       weight, promised days) and reads it: the weights per spread and per unit, turned back
       with the Standardizer; the odds of an average order; the odds ratio per 100 km, per
       kg, per promised day and per week; what one odds ratio does to different
       probabilities.
    2. Checks "each extra 100 km multiplies the odds by 1.09" against the data: the late
       share in two distance bands, first as they are, then for orders with the same
       promise only.
    3. How sure the weights are: standard errors from the curvature of the log loss (the
       Hessian), and a check by training the model again on 100 resampled training sets.
    4. Correlated inputs: adds the delivery fee, which moves with the weight and the
       distance, and watches the weights trade off.
    5. Confounding: each input alone and together; how the shop sets its promises; the
       late share by promise; what really happens if every promise is a week longer (the
       data allow the exact count), next to what the weight says; and the purchase date as
       one more input.
    6. Scale: the same weights ranked per unit and per spread.
    7. Non-linearity: the distance cut into ten bands, one column per band, next to the
       straight line's "same push for every 100 km".

Words used below:
    label           late = 1 if the order arrived after the promised day, 0 if not
    input           a column the model reads: distance_km, weight_kg, promised_days
    score (logit)   bias + weights · inputs; the probability is sigmoid(score)
    probability p   a number from 0 to 1: how likely "late" is
    odds            p ÷ (1 − p): late orders per on-time order; 0.25 means 1 late for 4 on time
    log-odds        ln(odds): the natural logarithm of the odds; equal to the score
    odds ratio      the odds after a change ÷ the odds before it; e^(weight × change)
    standardize     (value − training average) ÷ training spread, column by column
    spread          the standard deviation: the typical distance of the values from their
                    average
    likelihood      the probability that the model gives to all the observed labels at
                    once: the product, over the orders, of the probability given to what
                    really happened
    Hessian         the table of second slopes of the log loss: how sharply its bowl curves
                    at the bottom along each weight and each pair of weights
    standard error  how much a weight would change if we drew another sample of orders from
                    the same world
    bootstrap       drawing a new training set of the same size from the old one, with
                    replacement (some orders twice, some not at all), to see how much a
                    result wobbles
    band            a range of values of one input, for example 200 to 400 km
"""

import warnings

import numpy as np
import pandas as pd

from orbit.data.shop_db import connect
from orbit.models.delivery.data import LABEL, load_orders
from orbit.models.delivery.features import FEATURES, add_features, load_features
from orbit.models.delivery.split import split_by_time
from scratch.linear.linear_regression import add_bias_column
from scratch.linear.linear_regression_gd import NotConvergedWarning
from scratch.linear.logistic_regression import LogisticRegression, log_loss, sigmoid

# The learning rate of 'Logistic regression by hand': 95 steps to the bottom on the shop.
RATE = 4.0

# The four made-up orders of 'Logistic regression by hand': distance in thousands of km, late.
X4 = np.array([[0.5], [1.0], [1.5], [2.0]])
Y4 = np.array([0.0, 1.0, 0.0, 1.0])

# One SQL query, read only: the delivery fee of each order (the sum over its items).
FEE_SQL = """
SELECT order_id, sum(freight_value)::float8 AS fee   -- ::float8: a plain decimal number
FROM order_items
GROUP BY order_id
"""


def odds(p):
    """The odds of a probability: p ÷ (1 − p). Example: 0.2 → 0.25 (1 late for 4 on time)."""
    return p / (1.0 - p)


def from_odds(o):
    """The probability of some odds: o ÷ (1 + o). Example: 0.25 → 0.2."""
    return o / (1.0 + o)


def fit(x, y, **settings) -> LogisticRegression:
    """Train our LogisticRegression (η = 4 unless a setting says otherwise) and return it."""
    return LogisticRegression(**{"learning_rate": RATE, **settings}).fit(x, y)


def load_shop():
    """The training orders with the three inputs, holes filled with the training medians.

    The same steps as the first model's pipeline and the lab of 'Logistic regression by
    hand': orders + inputs, split by time on 1 June 2018, each missing value replaced by the
    median of its column over the training orders.
    Out: the training DataFrame, its inputs as a NumPy table (n, 3), its labels (n,).
    """
    orders = add_features(load_orders(), load_features())
    train, _test = split_by_time(orders)  # the exam orders are not needed on this page
    x = train[FEATURES].to_numpy(dtype=np.float64)
    medians = np.nanmedian(x, axis=0)  # 443.97 km, 0.8 kg, 24 days
    x = np.where(np.isnan(x), medians, x)
    return train.reset_index(drop=True), x, train[LABEL].to_numpy(dtype=np.float64)


def part0_four_orders() -> None:
    """Part 0: odds, log-odds, odds ratio and likelihood on the four made-up orders. Prints."""
    print("0. The four made-up orders: x = 0.5, 1, 1.5, 2 thousand km, late = 0, 1, 0, 1")
    model = fit(X4, Y4)
    b, w = model.bias, model.weights[0]
    print(
        f"   model: score = {b:.4f} + {w:.4f} × x;  odds ratio per thousand km e^w = {np.exp(w):.4f}"
    )
    for x in (1.0, 2.0):
        z = b + w * x
        p = sigmoid(z)
        print(
            f"   at x = {x}: score (log-odds) {z:.4f}, probability {p:.4f},"
            f" odds {odds(p):.4f}, ln(odds) {np.log(odds(p)):.4f}"
        )
    print(
        f"   odds at 2 ÷ odds at 1 = {odds(sigmoid(b + 2 * w)) / odds(sigmoid(b + w)):.4f}"
        f" (= e^w); per 100 km: e^(w ÷ 10) = {np.exp(w / 10):.4f}"
    )
    xb = add_bias_column(X4)
    settings = [
        ("bias 0, weight 0", np.array([0.0, 0.0])),
        ("bias -1, weight 1", np.array([-1.0, 1.0])),
        ("trained", np.array([b, w])),
    ]
    print(
        "   setting             probabilities of what happened     likelihood  -ln(L)/4  log loss"
    )
    for name, ww in settings:
        p = sigmoid(xb @ ww)
        given = np.where(Y4 == 1, p, 1 - p)  # the probability given to what really happened
        likelihood = float(np.prod(given))
        print(
            f"   {name:<19} {np.round(given, 4).tolist()!s:<34} {likelihood:.4f}"
            f"      {-np.log(likelihood) / 4:.4f}    {log_loss(Y4, p):.4f}"
        )
    print()


def part1_read(x, y):
    """Part 1: train the model on (x, y) and print its weights as odds ratios.

    In:  the training inputs (n, 3) and labels (n,). Out: the trained LogisticRegression.
    """
    print("1. The late-delivery model, read")
    model = fit(x, y)
    scaled = model.descent.point  # bias and weights on standardized inputs
    scaler = model.scaler
    back_bias, back_weights = scaler.to_original_units(scaled[0], scaled[1:])
    print(
        f"   {model.steps} steps; training orders {len(y):,}, late {int(y.sum()):,} ({y.mean():.2%})"
    )
    print(
        f"   training averages {np.round(scaler.mean, 2).tolist()}, spreads {np.round(scaler.scale, 2).tolist()}"
    )
    print(f"   per spread: bias {scaled[0]:.4f}, weights {np.round(scaled[1:], 4).tolist()}")
    print(
        f"   per unit (Standardizer.to_original_units): bias {back_bias:.4f},"
        f" weights {np.round(back_weights, 8).tolist()}"
    )
    print(
        f"   per unit (model.weights):                    bias {model.bias:.4f}, weights {np.round(model.weights, 8).tolist()}"
    )
    share = y.mean()
    print(
        f"   late share {share:.4f}: odds {odds(share):.4f} (1 late per {1 / odds(share):.1f} on time),"
        f" log-odds {np.log(odds(share)):.4f}"
    )
    p_train = model.predict_proba(x)
    print(
        f"   average probability over the training orders {p_train.mean():.4f};"
        f" probability of the average order sigmoid(scaled bias) = {sigmoid(scaled[0]):.4f};"
        f" at 0 km, 0 kg, 0 days sigmoid(bias) = {sigmoid(model.bias):.4f}"
    )
    w_km, w_kg, w_day = model.weights
    steps = [
        ("100 km", w_km * 100),
        ("1,000 km", w_km * 1000),
        ("1 kg", w_kg),
        ("10 kg", w_kg * 10),
        ("1 promised day", w_day),
        ("7 promised days", w_day * 7),
    ]
    # Each row: a change of one input (the others held fixed), the change of the score
    # (weight × change) and the odds ratio e^(weight × change).
    print("   change                 weight × change   odds ratio   in words")
    for name, s in steps:
        ratio = np.exp(s)
        print(f"   +{name:<20} {s:+.4f}           {ratio:.4f}       odds {100 * (ratio - 1):+.1f}%")
    for name, ws, sd in zip(FEATURES, scaled[1:], scaler.scale, strict=True):
        print(
            f"   +1 spread of {name:<14} ({sd:.2f}): weight {ws:+.4f}, odds ratio {np.exp(ws):.4f}"
        )
    print("   one odds ratio (+100 km, × 1.0882) on different starting probabilities:")
    for p0 in (0.02, 0.0753, 0.20, 0.50):
        p1 = from_odds(odds(p0) * np.exp(100 * w_km))
        print(f"      {p0:.4f} → {p1:.4f}  ({100 * (p1 - p0):+.2f} points, × {p1 / p0:.4f})")
    average = scaler.mean.copy()
    farther = average + np.array([100.0, 0.0, 0.0])
    print(
        f"   the average order ({average[0]:.0f} km, {average[1]:.2f} kg, {average[2]:.1f} days):"
        f" p = {model.predict_proba([average])[0]:.4f}; 100 km farther: {model.predict_proba([farther])[0]:.4f}"
    )
    print()
    return model


def part2_check(model, x, y) -> None:
    """Part 2: the late share in two distance bands, raw and at the same promise. Prints."""
    print("2. Check against the data: two distance bands, 200-400 km and 1,000-1,200 km")
    km, days = x[:, 0], x[:, 2]
    p = model.predict_proba(x)
    near = (km >= 200) & (km < 400)
    far = (km >= 1000) & (km < 1200)
    alone = fit(x[:, [0]], y)  # the distance as the only input
    for title, keep in (
        ("all orders", np.ones(len(y), dtype=bool)),
        ("promise of 20-25 days only", (days >= 20) & (days <= 25)),
    ):
        a, b = near & keep, far & keep
        gap = km[b].mean() - km[a].mean()
        real_ratio = odds(y[b].mean()) / odds(y[a].mean())
        print(
            f"   {title}: near {a.sum():,} orders, {y[a].mean():.2%} late, avg {km[a].mean():.0f} km,"
            f" {days[a].mean():.1f} days | far {b.sum():,}, {y[b].mean():.2%} late,"
            f" avg {km[b].mean():.0f} km, {days[b].mean():.1f} days"
        )
        print(
            f"      real odds ratio far/near {real_ratio:.2f}; three-input model e^(w × {gap:.0f} km)"
            f" = {np.exp(model.weights[0] * gap):.2f}; distance-only model"
            f" e^({alone.weights[0]:.8f} × {gap:.0f}) = {np.exp(alone.weights[0] * gap):.2f};"
            f" model's average p: near {p[a].mean():.2%}, far {p[b].mean():.2%}"
        )
    print()


def part3_how_sure(model, x, y) -> None:
    """Part 3: standard errors from the Hessian, the bootstrap check and 95% ranges. Prints."""
    print("3. How sure: standard errors from the Hessian, checked by the bootstrap")
    xs = add_bias_column(model.scaler.transform(x))  # standardized inputs, ones in front
    p = sigmoid(xs @ model.descent.point)
    curvature = p * (1 - p)  # how much each order still bends the bowl
    hessian = xs.T @ (xs * curvature[:, None])  # Xᵀ diag(p(1 − p)) X, a 4 × 4 table (sum, not mean)
    covariance = np.linalg.inv(hessian)  # its inverse: variances on the diagonal
    se_scaled = np.sqrt(np.diag(covariance))
    se = se_scaled[1:] / model.scaler.scale  # per spread → per unit, as for the weights
    print(
        f"   average p(1 - p) {curvature.mean():.4f}; Hessian diagonal {np.round(np.diag(hessian), 1).tolist()}"
    )
    print(
        f"   standard errors per spread: bias {se_scaled[0]:.4f}, weights {np.round(se_scaled[1:], 4).tolist()}"
    )
    rough = 1 / np.sqrt(len(y) * curvature.mean())
    print(f"   one-input rough guess 1 ÷ √(n × average p(1 - p)) = {rough:.4f} per spread")
    rng = np.random.default_rng(74)
    draws = []
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", NotConvergedWarning)
        for _ in range(100):
            rows = rng.integers(0, len(y), len(y))  # n rows drawn with replacement
            draws.append(fit(x[rows], y[rows]).weights)
    spread = np.std(np.array(draws), axis=0)
    print(
        "   input           weight per unit   se (Hessian)   se (100 bootstraps)   95% range of the odds ratio"
    )
    units = [
        ("distance_km", 100, "per 100 km"),
        ("weight_kg", 1, "per kg"),
        ("promised_days", 7, "per week"),
    ]
    for (name, step, label), w, s, b in zip(units, model.weights, se, spread, strict=True):
        low, high = np.exp(step * (w - 1.96 * s)), np.exp(step * (w + 1.96 * s))
        print(
            f"   {name:<15} {w:+.8f}       {s:.8f}     {b:.8f}            {label}: {np.exp(step * w):.4f}"
            f" ({low:.4f} to {high:.4f})"
        )
    print()


def part4_correlated(model, train, x, y) -> None:
    """Part 4: add the delivery fee (read from the database) and compare the weights. Prints."""
    print("4. Correlated inputs: add the delivery fee")
    with connect() as conn:
        fees = pd.DataFrame(conn.execute(FEE_SQL).fetchall(), columns=["order_id", "fee"])
    fee = train[["order_id"]].merge(fees, on="order_id", how="left")["fee"].to_numpy(np.float64)
    print(
        f"   orders without a fee: {int(np.isnan(fee).sum())}; average fee {np.nanmean(fee):.2f} reais"
    )
    corr = np.corrcoef(np.column_stack([x, fee]).T)[-1, :3]
    print(f"   correlation of the fee with km, kg, days: {np.round(corr, 3).tolist()}")
    four = fit(np.column_stack([x, fee]), y)
    with_fee = four.predict_proba(np.column_stack([x, fee]))  # one probability per order
    print(
        f"   without the fee: per km {model.weights[0]:.8f}, per kg {model.weights[1]:.6f}, per day {model.weights[2]:.6f}"
    )
    print(
        f"   with the fee:    per km {four.weights[0]:.8f}, per kg {four.weights[1]:.6f},"
        f" per day {four.weights[2]:.6f}, per real of fee {four.weights[3]:.6f}"
    )
    print(
        f"   odds ratio per 10 kg: {np.exp(10 * model.weights[1]):.4f} → {np.exp(10 * four.weights[1]):.4f};"
        f" per 10 reais of fee: {np.exp(10 * four.weights[3]):.4f}"
    )
    print(
        f"   training log loss {model.descent.loss:.6f} → {four.descent.loss:.6f};"
        f" probabilities differ by {np.mean(np.abs(model.predict_proba(x) - with_fee)):.4f} on average"
    )
    print()


def part5_confounding(model, train, x, y) -> None:
    """Part 5: each input alone and together, the promise by distance, the real count of
    "every promise k days longer", and the purchase date as a 4th input. Prints."""
    print("5. Confounding: the promise and the distance")
    km, days = x[:, 0], x[:, 2]
    print(f"   correlation of distance and promised days: {np.corrcoef(km, days)[0, 1]:.3f}")
    km_alone = fit(x[:, [0]], y)
    days_alone = fit(x[:, [2]], y)
    print(
        f"   distance alone: per km {km_alone.weights[0]:.8f} → per 100 km × {np.exp(100 * km_alone.weights[0]):.4f};"
        f" with kg and days: × {np.exp(100 * model.weights[0]):.4f}"
    )
    print(
        f"   promise alone:  per day {days_alone.weights[0]:.6f} → per week × {np.exp(7 * days_alone.weights[0]):.4f};"
        f" with km and kg: × {np.exp(7 * model.weights[2]):.4f}"
    )
    frame = pd.DataFrame({"km": km, "days": days, "late": y})
    frame["km_band"] = pd.qcut(frame["km"], 10)
    table = frame.groupby("km_band", observed=True).agg(
        late=("late", "mean"), days=("days", "mean")
    )
    print("   tenth of the distance     late share   average promise (days)")
    for band, row in table.iterrows():
        print(f"   {band!s:<25} {row['late']:.2%}       {row['days']:.1f}")
    frame["days_band"] = pd.cut(frame["days"], [0, 15, 21, 28, 35, 200], right=True)
    table = frame.groupby("days_band", observed=True).agg(
        orders=("late", "size"), late=("late", "mean"), km=("km", "mean")
    )
    print("   promise (days)   orders   late share   average km")
    for band, row in table.iterrows():
        print(f"   {band!s:<16} {int(row['orders']):>6,}   {row['late']:.2%}       {row['km']:.0f}")
    took = (
        train["order_delivered_customer_date"] - train["order_purchase_timestamp"]
    ).dt.total_seconds().to_numpy() / 86_400  # real delivery time in days
    band = (km >= 300) & (km < 500)
    sub = pd.DataFrame({"days": days[band], "late": y[band], "took": took[band]})
    sub["third"] = pd.qcut(sub["days"], 3)
    table = sub.groupby("third", observed=True).agg(
        orders=("late", "size"), late=("late", "mean"), took=("took", "mean")
    )
    print("   orders 300-500 km, by third of the promise: orders, late share, real delivery days")
    for third, row in table.iterrows():
        print(f"   {third!s:<16} {int(row['orders']):>6,}   {row['late']:.2%}   {row['took']:.2f}")
    delivered = train["order_delivered_customer_date"].dt.normalize()
    promised = train["order_estimated_delivery_date"].dt.normalize()
    print(
        "   every promise longer by k days (deliveries unchanged): real late share | the model says"
    )
    for extra in (0, 1, 3, 7, 14):
        real = float((delivered > promised + pd.Timedelta(days=extra)).mean())
        moved = x.copy()
        moved[:, 2] += extra
        said = model.predict_proba(moved).mean()
        print(f"   +{extra:<3} {real:.2%} (odds × {odds(real) / odds(y.mean()):.4f}) | {said:.2%}")
    start = train["order_purchase_timestamp"].min()
    day_number = (train["order_purchase_timestamp"] - start).dt.days.to_numpy(np.float64)
    with_date = fit(np.column_stack([x, day_number]), y)
    print(
        f"   correlation of promised days with the purchase date: {np.corrcoef(days, day_number)[0, 1]:.3f};"
        f" with the purchase date as a 4th input: per day of promise {with_date.weights[2]:.6f}"
        f" (per week × {np.exp(7 * with_date.weights[2]):.4f}), per km {with_date.weights[0]:.8f},"
        f" per calendar day {with_date.weights[3]:+.6f}"
    )
    print()


def part6_scale(model) -> None:
    """Part 6: rank the inputs by their weights per unit and per spread. Prints."""
    print("6. Scale: which input matters most?")
    per_unit = np.abs(model.weights)
    per_spread = np.abs(model.descent.point[1:])
    print(
        f"   |weight| per unit:   {dict(zip(FEATURES, np.round(per_unit, 6).tolist(), strict=True))}"
    )
    print(
        f"   |weight| per spread: {dict(zip(FEATURES, np.round(per_spread, 4).tolist(), strict=True))}"
    )
    print(f"   order by unit:   {[FEATURES[i] for i in np.argsort(-per_unit)]}")
    print(f"   order by spread: {[FEATURES[i] for i in np.argsort(-per_spread)]}")
    print(
        f"   the distance in thousands of km instead of km: weight {model.weights[0] * 1000:.4f}"
        f" (the same model, 1,000 times the number)"
    )
    print()


def part7_bands(model, x, y) -> None:
    """Part 7: one 0/1 column per tenth of the distance, next to the straight line. Prints."""
    print("7. Non-linearity: one column per tenth of the distance (with kg and days)")
    km = x[:, 0]
    edges = np.quantile(km, np.linspace(0, 1, 11))  # the 11 edges of 10 bands of equal size
    band = np.clip(np.searchsorted(edges, km, side="right") - 1, 0, 9)  # 0 to 9 for every order
    one_hot = np.eye(10)[band][:, 1:]  # 9 columns of 0/1; the nearest band is the reference
    banded = fit(np.column_stack([one_hot, x[:, 1:]]), y, max_steps=50_000)
    push = np.r_[0.0, banded.weights[:9]]  # log-odds of each band minus the nearest band's
    mean_km = np.array([km[band == i].mean() for i in range(10)])
    line = model.weights[0] * (mean_km - mean_km[0])  # what the straight line says
    print(
        f"   {banded.steps} steps; training log loss {banded.descent.loss:.6f} (straight line {model.descent.loss:.6f})"
    )
    print("   band (km)            avg km   late share   bands: log-odds vs nearest | line")
    for i in range(10):
        rows = band == i
        print(
            f"   {edges[i]:>7.0f}-{edges[i + 1]:<7.0f}    {mean_km[i]:>6.0f}   {y[rows].mean():.2%}"
            f"        {push[i]:+.3f} (× {np.exp(push[i]):.2f})            | {line[i]:+.3f} (× {np.exp(line[i]):.2f})"
        )
    first = (push[3] - push[0]) / (mean_km[3] - mean_km[0]) * 100
    later = (push[8] - push[3]) / (mean_km[8] - mean_km[3]) * 100
    print(
        f"   per 100 km from band 1 to band 4: × {np.exp(first):.3f}; from band 4 to band 9: × {np.exp(later):.3f};"
        f" the line everywhere: × {np.exp(100 * model.weights[0]):.3f}"
    )


def main() -> None:
    """Run the eight parts in order."""
    part0_four_orders()
    train, x, y = load_shop()
    model = part1_read(x, y)
    part2_check(model, x, y)
    part3_how_sure(model, x, y)
    part4_correlated(model, train, x, y)
    part5_confounding(model, train, x, y)
    part6_scale(model)
    part7_bands(model, x, y)


if __name__ == "__main__":
    main()
