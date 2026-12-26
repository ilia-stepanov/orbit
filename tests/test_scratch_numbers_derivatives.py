"""Tests for scratch.numbers.derivatives, the slopes by nudging of 'Slopes: the derivative'.

The references:
    - Exact formulas: slopes worked out by hand, such as 3x² for x³ or (2x + 3y, 3x) for
      x² + 3xy, and the chain rule worked out on paper.
    - PyTorch's autograd, on the processor in float64: the same function is written once for
      NumPy and once for PyTorch (or once for both, with operators that both understand), and
      the gradient that PyTorch works out by itself must match ours.
No test needs a graphics card, a model or a database.
"""

import math

import numpy as np
import pytest
import torch

from scratch.numbers.derivatives import (
    CENTRAL_STEP,
    FORWARD_STEP,
    central_difference,
    chain_rule,
    compose,
    forward_difference,
    gradient_check,
    numerical_gradient,
    partial_derivative,
    relative_error,
    step_size_errors,
)


def cube(x):
    return x**3


def f_xy(v):
    """x² + 3xy: written with operators only, so it works on NumPy arrays and on tensors."""
    return v[0] ** 2 + 3 * v[0] * v[1]


def autograd_gradient(f, x: np.ndarray) -> np.ndarray:
    """The gradient of f at x according to PyTorch: a float64 tensor, backward(), .grad."""
    t = torch.tensor(x, dtype=torch.float64, requires_grad=True)
    f(t).backward()
    return t.grad.numpy()


# --- one input: the worked examples and exact slopes --------------------------------------


def test_worked_examples_of_the_page():
    assert forward_difference(cube, 2.0, 0.1) == pytest.approx(12.61)
    assert central_difference(cube, 2.0, 0.1) == pytest.approx(12.01)
    assert central_difference(cube, 2.0) == pytest.approx(12.0, abs=1e-8)
    assert forward_difference(cube, 2.0) == pytest.approx(12.0, abs=1e-6)


@pytest.mark.parametrize(
    ("f", "slope", "x"),
    [
        (cube, lambda x: 3 * x**2, 2.0),
        (math.sqrt, lambda x: 1 / (2 * math.sqrt(x)), 13.0),
        (math.exp, math.exp, 0.5),
        (math.log, lambda x: 1 / x, 3.0),
        (math.sin, math.cos, 1.0),
    ],
)
def test_both_differences_agree_with_exact_slopes(f, slope, x):
    assert central_difference(f, x) == pytest.approx(slope(x), rel=1e-8)
    assert forward_difference(f, x) == pytest.approx(slope(x), rel=1e-6)


def test_errors_shrink_then_grow_again():
    steps = [10.0**-k for k in range(1, 16)]
    rows = step_size_errors(cube, 12.0, 2.0, steps)
    forward = {h: fe for h, fe, _ in rows}
    central = {h: ce for h, _, ce in rows}
    # Big steps: the forward error is about 6h, the central error exactly h² (x³ at x = 2).
    assert forward[0.1] == pytest.approx(0.61)
    assert central[0.1] == pytest.approx(0.01)
    assert forward[1e-2] / forward[1e-3] == pytest.approx(10, rel=0.01)  # in step with h
    assert central[1e-2] / central[1e-3] == pytest.approx(100, rel=0.01)  # with h squared
    # The best steps are near the defaults, and tiny steps are much worse: rounding.
    assert min(central, key=central.get) == CENTRAL_STEP
    assert min(forward, key=forward.get) == FORWARD_STEP
    assert central[1e-13] > 1000 * central[CENTRAL_STEP]
    assert forward[1e-15] > 0.1


# --- many inputs: against exact formulas and PyTorch --------------------------------------


def test_gradient_of_the_page_example():
    x = np.array([1.0, 2.0])
    assert np.allclose(numerical_gradient(f_xy, x), [8.0, 3.0], atol=1e-8)
    assert partial_derivative(f_xy, x, 0) == pytest.approx(8.0)
    assert partial_derivative(f_xy, x, 1) == pytest.approx(3.0)
    assert x.tolist() == [1.0, 2.0], "the input must not change"


def test_gradient_agrees_with_autograd_on_a_vector():
    def f(v):  # operators only: works for NumPy and PyTorch alike
        return (v**3).sum() + v[0] * v[1] - 2 * v[2] ** 2

    x = np.random.default_rng(53).normal(size=6)
    assert np.allclose(numerical_gradient(f, x), autograd_gradient(f, x), rtol=1e-7, atol=1e-8)


def test_gradient_agrees_with_autograd_on_a_table():
    # A weight table W of shape (3, 4) times a fixed vector, squared and added up: the kind
    # of function the gradient of a model's weights comes from.
    rng = np.random.default_rng(530)
    w = rng.normal(size=(3, 4))
    v = rng.normal(size=4)

    def f_numpy(a):
        return float(np.sum((a @ v) ** 2))

    def f_torch(t):
        return ((t @ torch.tensor(v)) ** 2).sum()

    ours = numerical_gradient(f_numpy, w)
    assert ours.shape == (3, 4)
    assert np.allclose(ours, autograd_gradient(f_torch, w), rtol=1e-6, atol=1e-8)
    assert partial_derivative(f_numpy, w, (1, 2)) == pytest.approx(ours[1, 2])


def test_gradient_agrees_with_autograd_through_exp_and_log():
    # log(1 + e^(w·x)): a smooth function built from exp and log, written for each library.
    rng = np.random.default_rng(5)
    w, x = rng.normal(size=5), rng.normal(size=5)

    def f_numpy(a):
        return float(np.log1p(np.exp(a @ x)))

    def f_torch(t):
        return torch.log1p(torch.exp(t @ torch.tensor(x)))

    assert np.allclose(numerical_gradient(f_numpy, w), autograd_gradient(f_torch, w), rtol=1e-7)


# --- the chain rule ------------------------------------------------------------------------

FUNCTIONS = [lambda x: x * x, lambda u: 3 * u + 1, math.sqrt]
SLOPES = [lambda x: 2 * x, lambda u: 3.0, lambda v: 1 / (2 * math.sqrt(v))]


def test_compose_runs_the_functions_in_order():
    assert compose(*FUNCTIONS)(2.0) == pytest.approx(math.sqrt(13))
    assert compose(lambda x: x + 1, lambda x: 2 * x)(3) == 8  # (3 + 1) × 2, not 3 × 2 + 1


def test_chain_rule_matches_paper_nudging_and_autograd():
    exact = 6 / math.sqrt(13)  # d/dx √(3x² + 1) = 3x / √(3x² + 1), at x = 2
    assert chain_rule(FUNCTIONS, SLOPES, 2.0) == pytest.approx(exact)
    assert central_difference(compose(*FUNCTIONS), 2.0) == pytest.approx(exact, rel=1e-9)
    x = torch.tensor(2.0, dtype=torch.float64, requires_grad=True)
    torch.sqrt(3 * x * x + 1).backward()
    assert chain_rule(FUNCTIONS, SLOPES, 2.0) == pytest.approx(x.grad.item())


def test_chain_rule_refuses_a_missing_slope():
    with pytest.raises(ValueError):
        chain_rule(FUNCTIONS, SLOPES[:2], 2.0)


# --- relative error and the gradient check ------------------------------------------------


def test_relative_error():
    assert relative_error(12.01, 12.0) == pytest.approx(0.01 / 12.01)
    assert relative_error([0.0, 0.0], [0.0, 0.0]) == 0.0
    assert relative_error([3.0, 4.0], [0.0, 0.0]) == 1.0  # one side zero: as far off as can be
    with pytest.raises(ValueError):
        relative_error([1.0, 2.0], [1.0])


def test_gradient_check_passes_autograd_and_catches_a_wrong_formula():
    x = np.array([1.0, 2.0])
    right = gradient_check(f_xy, lambda a: autograd_gradient(f_xy, a), x)
    assert right.ok and right.relative_error < 1e-9
    wrong = gradient_check(f_xy, lambda a: np.array([2 * a[0], 3 * a[0]]), x)
    assert not wrong.ok and wrong.relative_error == pytest.approx(0.70, abs=0.01)
    assert np.allclose(wrong.numerical, [8.0, 3.0])
