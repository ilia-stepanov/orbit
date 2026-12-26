"""Random numbers you can repeat, and the three numbers that describe a list of scores
('Randomness you can repeat').

Use it from Python:

    from scratch.numbers.randomness import ToyGenerator, mean, standard_deviation, variance

    scores = [2, 4, 4, 4, 5, 5, 7, 9]
    print(mean(scores))                       # 5.0
    print(variance(scores))                   # 4.0     (population: divide by n = 8)
    print(variance(scores, ddof=1))           # 4.571...(sample: divide by n - 1 = 7)
    print(standard_deviation(scores))         # 2.0

    toy = ToyGenerator(seed=7, multiplier=5, increment=3, modulus=16)
    print([toy.next_int() for _ in range(5)]) # [6, 1, 8, 11, 10], the same on every run

What this file does:
    1. mean() adds the numbers up and divides by how many there are.
    2. variance() measures how far the numbers lie from their mean: the average of the squared
       distances. ddof=0 divides by n (the population variance), ddof=1 by n - 1 (the sample
       variance, used when the numbers are a sample of something bigger).
    3. standard_deviation() is the square root of the variance, in the same unit as the numbers.
    4. summarize() gives the count, mean, sample standard deviation, smallest and largest value
       of a list of scores, the table a seed experiment reports.
    5. ToyGenerator is a linear congruential generator: the oldest and simplest way to make
       "random" numbers from a seed with one line of arithmetic. It is a TOY, to show what a seed
       is. Never use it for real work: its numbers have patterns that real generators avoid.
    6. seed_everything() and spawn_generators() are the helpers for repeatable runs with the
       real generators of Python and NumPy.

Words used below:
    mean                the average: the sum divided by the count; (2 + 4 + 9) / 3 = 5
    deviation           how far one number lies from the mean: number - mean
    variance            the average squared deviation; its unit is the unit of the numbers
                        squared (days squared, for example), which is why we take its root
    standard deviation  the square root of the variance: the typical distance from the mean
    population          all the numbers there are (every order of the shop)
    sample              some of them, picked from the population (1,000 orders, or 30 seeds)
    ddof                "delta degrees of freedom", NumPy's name for what is taken from n
                        before dividing: 0 for the population formula, 1 for the sample formula
    random number generator  a program that gives a long list of numbers that look random
    seed                the number a generator starts from; the same seed gives the same list
    state               the number a generator keeps between two calls; each call updates it
    mod (%)             the remainder of a division: 38 % 16 = 6, because 38 = 2 * 16 + 6

The rule of scratch: NumPy and the standard library only. tests/test_scratch_numbers_randomness.py
compares every number with NumPy (np.mean, np.var, np.std with ddof) and Python's statistics.
"""

import math
import random

import numpy as np


def mean(values) -> float:
    """The average of a list of numbers: their sum divided by how many there are.

    In:  a non-empty list (or NumPy array) of numbers.
    Out: one number. Example: [2, 4, 4, 4, 5, 5, 7, 9] -> 40 / 8 = 5.0.
    """
    values = np.asarray(values, dtype=np.float64).ravel()  # ravel: one flat row of numbers
    if values.size == 0:
        raise ValueError("the mean of an empty list is not defined")
    return float(values.sum() / values.size)


def variance(values, ddof: int = 0) -> float:
    """How spread out the numbers are: the sum of squared deviations divided by n - ddof.

    In:  a list of numbers, and ddof: 0 for the population variance (divide by n), 1 for the
         sample variance (divide by n - 1, Bessel's correction).
    Out: one number >= 0. Example: [2, 4, 4, 4, 5, 5, 7, 9] has mean 5, deviations
         -3, -1, -1, -1, 0, 0, 2, 4, squares 9, 1, 1, 1, 0, 0, 4, 16 that add up to 32:
         ddof=0 gives 32 / 8 = 4.0, ddof=1 gives 32 / 7 = 4.571...

    Why n - 1 for a sample: the deviations are measured from the sample's own mean, which sits
    in the middle of the sample by construction. So they come out a little smaller than the
    deviations from the true mean of the population, and dividing by n would guess too low on
    average. Dividing by n - 1 makes the guess right on average.
    """
    values = np.asarray(values, dtype=np.float64).ravel()
    n = values.size
    if n - ddof <= 0:
        raise ValueError(f"{n} numbers are too few for ddof={ddof}: n - ddof must be above 0")
    deviations = values - mean(values)  # one deviation per number
    # Two passes (first the mean, then the squares) are more precise than the one-pass
    # shortcut mean(x**2) - mean(x)**2, which can lose all its digits on large numbers.
    return float(np.sum(deviations**2) / (n - ddof))


def standard_deviation(values, ddof: int = 0) -> float:
    """The square root of the variance: the typical distance from the mean, in the numbers' unit.

    In:  a list of numbers and ddof (0 population, 1 sample), as in variance().
    Out: one number >= 0. Example: [2, 4, 4, 4, 5, 5, 7, 9] -> sqrt(4.0) = 2.0.
    """
    return math.sqrt(variance(values, ddof=ddof))


def summarize(scores) -> dict[str, float]:
    """The five numbers a seed experiment reports about its scores.

    In:  at least two scores, for example one score per seed.
    Out: a dict with n (how many), mean, std (the SAMPLE standard deviation, ddof=1, because
         the seeds we tried are a sample of all the seeds we could have tried), min and max.
    Example: [74, 76, 79] -> n 3, mean 76.33, std 2.52, min 74, max 79.
    """
    values = np.asarray(scores, dtype=np.float64).ravel()
    return {
        "n": float(values.size),
        "mean": mean(values),
        "std": standard_deviation(values, ddof=1),
        "min": float(values.min()),
        "max": float(values.max()),
    }


class ToyGenerator:
    """A linear congruential generator (LCG): a TOY random number generator, never for real use.

    Each call computes the next state from the last one with one line of arithmetic:

        next state = (multiplier * state + increment) mod modulus

    The seed is the first state. So the whole list of numbers is decided by the seed: the same
    seed gives the same list on every computer, every time. That is all a seed is.

    The default numbers (multiplier 1,664,525, increment 1,013,904,223, modulus 2**32) are a
    classic choice from the book Numerical Recipes. With modulus 16 the list visibly repeats
    after at most 16 numbers; with 2**32 after at most about 4.3 billion. Real generators
    (Python's Mersenne Twister, NumPy's PCG64) are much harder to tell from true chance; this
    one has known patterns (for example, its lowest bit simply alternates 0, 1, 0, 1).
    """

    def __init__(
        self,
        seed: int,
        multiplier: int = 1_664_525,
        increment: int = 1_013_904_223,
        modulus: int = 2**32,
    ) -> None:
        """Start the generator from a seed.

        In:  seed (any whole number; it is reduced mod modulus), and the three constants of
             the formula. Out: nothing; the state is stored in self.state.
        """
        if modulus <= 0:
            raise ValueError("the modulus must be a positive whole number")
        self.multiplier = multiplier
        self.increment = increment
        self.modulus = modulus
        self.state = seed % modulus  # the seed is the first state

    def next_int(self) -> int:
        """Move to the next state and return it: a whole number from 0 to modulus - 1.

        Example with multiplier 5, increment 3, modulus 16 and seed 7: (5 * 7 + 3) mod 16 =
        38 mod 16 = 6, then (5 * 6 + 3) mod 16 = 33 mod 16 = 1, then 8, 11, 10, ...
        """
        self.state = (self.multiplier * self.state + self.increment) % self.modulus
        return self.state

    def random(self) -> float:
        """A number from 0 (included) to 1 (excluded): the next whole number divided by modulus."""
        return self.next_int() / self.modulus

    def randrange(self, n: int) -> int:
        """A whole number from 0 to n - 1, for example a random position in a list of n items.

        It scales random() to n and cuts off the decimals. (Real libraries take more care, so
        that every value is exactly equally likely; for a toy this is close enough.)
        """
        if n <= 0:
            raise ValueError("n must be at least 1")
        return int(self.random() * n)


def seed_everything(seed: int) -> np.random.Generator:
    """Seed the global generators of Python and NumPy, and return a fresh NumPy generator.

    In:  a seed (a whole number >= 0).
    Out: np.random.default_rng(seed), a new NumPy generator for your own code to pass around.

    What it seeds, and why both:
        random.seed(seed)      Python's own module `random` (Mersenne Twister), used by
                               random.random(), random.shuffle(), random.choice()
        np.random.seed(seed)   NumPy's OLD global generator (RandomState, Mersenne Twister),
                               used by np.random.rand(), np.random.shuffle() and by older
                               libraries that draw from it without telling you
    Code that uses PyTorch adds torch.manual_seed(seed) (it seeds the processor and every
    graphics card); scratch does not import PyTorch, so it is not called here.
    Seeding is not everything: hash randomization of Python's text (PYTHONHASHSEED), threads
    that add numbers in a different order, and some graphics card operations can still change
    a result. The iteration page lists them.
    """
    random.seed(seed)
    np.random.seed(seed)
    return np.random.default_rng(seed)


def spawn_generators(seed: int, count: int) -> list[np.random.Generator]:
    """Independent NumPy generators, all derived from one seed: one generator per job.

    In:  a seed and how many generators you need. Out: a list of `count` generators.
    Why: give the split, the sample of rows and the model each their own generator. Then
    drawing one more number for the split does not shift the numbers the model gets, and one
    seed in a log file still rebuilds all of them. NumPy's SeedSequence(seed).spawn(count)
    turns the one seed into `count` well-mixed starting states.
    """
    children = np.random.SeedSequence(seed).spawn(count)
    return [np.random.default_rng(child) for child in children]
