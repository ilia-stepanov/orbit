"""Your task for 'Gradient descent by hand': walk downhill to the lowest point, by hand.

Fill in the three places marked "# YOUR CODE". Each needs one or two lines. Then run, from the
project folder (~/orbit):

    uv run pytest gym/054-gradient-descent-by-hand

The tests say which part is still wrong. When all of them pass, print your walk on the
examples of the page:

    uv run python gym/054-gradient-descent-by-hand/task.py

The solution is at the end of the iteration page, under "Answers: practice". The finished
version is in src/scratch/numbers/gradient_descent.py.

What this file does:
    1. length() measures how long a gradient is (given).
    2. gradient_descent() starts at a point and repeats: measure the gradient, stop if it is
       small enough (gap 1), otherwise take one step against it (gap 2). It writes down every
       point with its loss, and stops early when the loss flies out of control (given).
    3. mse_loss() is the loss of one delivery fee c against a list of real fees (given), and
       mse_gradient() is its slope (gap 3).
    4. main() prints your walks on the examples of the page (given).

Words used below:
    loss           one number that says how bad a choice is; lower is better
    gradient       the slopes of the loss, one per input; it points uphill
    learning rate  the number the gradient is multiplied by to make one step, such as 0.1
    step           new point = old point − learning rate × gradient
    tolerance      how small the gradient must be to count as flat: 1e-6 is 0.000001
    mean squared error   the average of the squared differences: for fees 10 and 14 and a
                   guess of 11, ((10 − 11)² + (14 − 11)²) ÷ 2 = (1 + 9) ÷ 2 = 5
    NumPy array    NumPy's fast list of numbers; fees - c subtracts c from every fee at once,
                   np.mean(...) is the average
"""

import numpy as np

# Ten real delivery fees, in Brazilian reais: the first ten items sold of the shop's
# best-selling product (the query is on the page).
FEES = np.array([13.08, 20.02, 20.02, 13.08, 13.08, 13.08, 13.08, 13.08, 24.98, 13.08])


def length(gradient) -> float:
    """The length of a gradient seen as one vector: √(sum of squares). (3, 4) has length 5."""
    return float(np.sqrt(np.sum(np.square(gradient))))


def gradient_descent(loss, gradient, start, learning_rate, max_steps=10_000, tolerance=1e-6):
    """Walk downhill from `start` until the gradient is flat, the walk flies away, or the
    steps run out.

    In:  the loss function, a function that gives the gradient at a point, the start, the
         learning rate, the most steps allowed, and the tolerance for "flat".
    Out: (last point, path, reason). The path is a list of (point, loss), starting with the
         start; the reason is "gradient" (flat enough), "diverged" or "max_steps".
    Example: the bowl (x − 3)² from 0 with learning rate 0.1 visits 0, 0.6, 1.08, 1.464 ...
    and stops after 70 steps at about 3.
    """
    point = np.array(start, dtype=np.float64)  # our own copy, in decimal numbers
    first_loss = float(loss(point))
    path = [(point.copy(), first_loss)]
    for _ in range(max_steps):
        g = np.asarray(gradient(point), dtype=np.float64)  # which way is uphill, and how steep
        if not np.all(np.isfinite(g)):  # the slope is no longer a number: the walk flew away
            return point, path, "diverged"
        # YOUR CODE (gap 1, 2 lines): if the length of g is at most the tolerance, the ground
        # is flat: return point, path, "gradient".

        # YOUR CODE (gap 2, 1 line): take one step against the gradient: the new point is the
        # old point minus learning_rate times g.

        new_loss = float(loss(point))
        path.append((point.copy(), new_loss))
        # The walk flies away: the loss is no longer a number, or a million times the start.
        if not np.isfinite(new_loss) or new_loss > 1e6 * (abs(first_loss) + 1):
            return point, path, "diverged"
    return point, path, "max_steps"


def mse_loss(c, fees=FEES) -> float:
    """The mean squared error of one fee c: the average of (fee − c)² over all fees."""
    return float(np.mean((fees - c) ** 2))


def mse_gradient(c, fees=FEES) -> float:
    """The slope of mse_loss with respect to c: −2 × the average of (fee − c).

    Example: fees 10 and 14, c = 11: the differences are −1 and 3, their average 1,
    so the slope is −2 × 1 = −2: raising c makes the loss smaller.
    """
    # YOUR CODE (gap 3, 1 line): return −2 times the average of (fees − c).
    return 0.0


def main() -> None:
    """Print your walks on the examples of the page."""

    def bowl(x):
        return (x - 3) ** 2

    def bowl_gradient(x):
        return 2 * (x - 3)

    print("the bowl (x − 3)² from x = 0:")
    print("    rate   steps  why it stopped   last x")
    for rate in [0.01, 0.1, 0.5, 0.9, 1.0, 1.1]:
        point, path, reason = gradient_descent(bowl, bowl_gradient, 0.0, rate)
        print(f"{rate:8.2f} {len(path) - 1:7,d}  {reason:15s}  {float(point):.7f}")

    print("the one fee that fits the ten real fees best, from c = 0 with rate 0.1:")
    point, path, reason = gradient_descent(mse_loss, mse_gradient, 0.0, 0.1)
    for number in [0, 1, 2, 3, len(path) - 1]:
        c, loss = path[number]
        print(f"  step {number:3d}: c = {float(c):8.4f}  loss = {loss:9.4f}")
    print(f"  stopped because: {reason}; the average of the fees is {FEES.mean():.4f}")


if __name__ == "__main__":
    main()
