"""Your task for 'Randomness you can repeat': the mean, the variance, and a toy generator with a seed.

Fill in the three places marked "# YOUR CODE". Each needs one to three lines. Then run, from the
project folder (~/orbit):

    uv run pytest gym/056-randomness-you-can-repeat

The tests say which function is still wrong. When all of them pass, run the file to see your
functions on the examples of the page:

    uv run python gym/056-randomness-you-can-repeat/task.py

The solution is at the end of the iteration page, under "Answers: practice". The finished
version is in src/scratch/numbers/randomness.py.

What this file does:
    1. mean() adds the numbers up and divides by how many there are.            (gap 1)
    2. variance() averages the squared distances from the mean, dividing by
       n - ddof: n for the population variance, n - 1 for a sample.            (gap 2)
    3. standard_deviation() takes the square root of the variance (given).
    4. ToyGenerator.next_int() makes the next "random" number from the last one
       with one line of arithmetic, starting from the seed.                     (gap 3)
    5. ToyGenerator.random() turns that number into a decimal from 0 to 1 (given).
    6. main() prints your functions on the examples of the page (given).

Words used below:
    mean          the average: sum / count. [2, 4, 9] -> 15 / 3 = 5
    deviation     number - mean: how far one number lies from the mean
    variance      the sum of the squared deviations, divided by n - ddof
    ddof          what is taken from n before dividing: 0 for the population formula (all the
                  numbers there are), 1 for the sample formula (some numbers picked from more)
    standard deviation  the square root of the variance, in the same unit as the numbers
    NumPy array   NumPy's fast list of numbers. x - 5 subtracts 5 from every number, x ** 2
                  squares every number, np.sum(x) adds them all, x.size counts them
    seed          the number a random number generator starts from
    state         the number the generator remembers between two calls
    %             the remainder of a division (mod): 38 % 16 = 6, because 38 = 2 * 16 + 6
    toy           ToyGenerator is a linear congruential generator, the oldest and simplest kind;
                  it shows what a seed is, and must never be used for real work
"""

import math

import numpy as np


def mean(values) -> float:
    """The average: the sum of the numbers divided by how many there are.

    In:  a non-empty list of numbers.  Out: one number.
    Example: [2, 4, 4, 4, 5, 5, 7, 9] -> 40 / 8 = 5.0.
    """
    values = np.asarray(values, dtype=np.float64)
    # YOUR CODE (gap 1, 1 line): return the sum of values (np.sum) divided by values.size,
    # as a float.
    return 0.0


def variance(values, ddof: int = 0) -> float:
    """The sum of the squared deviations from the mean, divided by n - ddof.

    In:  a list of numbers, and ddof: 0 divides by n (population), 1 by n - 1 (sample).
    Out: one number >= 0. Example: [2, 4, 4, 4, 5, 5, 7, 9]: mean 5, squared deviations
         9, 1, 1, 1, 0, 0, 4, 16, sum 32; ddof=0 -> 32 / 8 = 4.0, ddof=1 -> 32 / 7 = 4.571...
    """
    values = np.asarray(values, dtype=np.float64)
    n = values.size
    if n - ddof <= 0:
        raise ValueError(f"{n} numbers are too few for ddof={ddof}")
    # YOUR CODE (gap 2, about 3 lines): compute the deviations (values minus your mean()),
    # add up their squares with np.sum, and return that sum divided by (n - ddof), as a float.
    return 0.0


def standard_deviation(values, ddof: int = 0) -> float:
    """The square root of the variance. Example: [2, 4, 4, 4, 5, 5, 7, 9] -> sqrt(4.0) = 2.0."""
    return math.sqrt(variance(values, ddof=ddof))


class ToyGenerator:
    """A TOY random number generator (a linear congruential generator): never for real use.

    Every call computes   next state = (multiplier * state + increment) % modulus
    and the seed is the first state. So the seed decides the whole list of numbers.
    """

    def __init__(
        self,
        seed: int,
        multiplier: int = 1_664_525,
        increment: int = 1_013_904_223,
        modulus: int = 2**32,
    ) -> None:
        """Remember the three constants of the formula, and start from the seed."""
        self.multiplier = multiplier
        self.increment = increment
        self.modulus = modulus
        self.state = seed % modulus  # the seed is the first state

    def next_int(self) -> int:
        """Move to the next state with the formula, store it in self.state, and return it.

        Example with multiplier 5, increment 3, modulus 16 and seed 7: (5 * 7 + 3) % 16 = 6,
        then (5 * 6 + 3) % 16 = 1, then 8, 11, 10, ...
        """
        # YOUR CODE (gap 3, 2 lines): set self.state to
        # (self.multiplier * self.state + self.increment) % self.modulus, then return it.
        return 0

    def random(self) -> float:
        """A decimal from 0 (included) to 1 (excluded): the next number divided by the modulus."""
        return self.next_int() / self.modulus


def main() -> None:
    """Print your functions on the examples of the page."""
    scores = [2, 4, 4, 4, 5, 5, 7, 9]
    print("scores:", scores)
    print("mean                        =", mean(scores), "(page: 5.0)")
    print("variance, divide by n       =", variance(scores), "(page: 4.0)")
    print("variance, divide by n - 1   =", round(variance(scores, ddof=1), 4), "(page: 4.5714)")
    print("standard deviation (n)      =", standard_deviation(scores), "(page: 2.0)")
    print("standard deviation (n - 1)  =", round(standard_deviation(scores, ddof=1), 4))
    # The toy generator of the page: multiplier 5, increment 3, modulus 16.
    for seed in (7, 7, 8):
        toy = ToyGenerator(seed=seed, multiplier=5, increment=3, modulus=16)
        print(f"toy generator, seed {seed}:", [toy.next_int() for _ in range(17)])
    # The full-size toy: the same seed twice gives the same decimals, another seed others.
    for seed in (2026, 2026, 2027):
        toy = ToyGenerator(seed=seed)
        print(f"toy random(), seed {seed}:", [round(toy.random(), 4) for _ in range(4)])


if __name__ == "__main__":
    main()
