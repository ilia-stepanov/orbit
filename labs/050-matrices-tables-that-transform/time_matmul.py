"""Multiply matrices with three loops and with NumPy, time both, and see why NumPy wins.

Run (from the project folder, ~/orbit):

    uv run python labs/050-matrices-tables-that-transform/time_matmul.py     # about 1 minute

No database and no graphics card: the matrices are random numbers made here, always the same
ones (a fixed seed), plus one real order of the shop written into the script. It changes
nothing on disk. It uses the finished code of src/scratch/numbers/matrices.py (not your gym
task) and the timer of src/scratch/complexity/ ('How fast is your code?').

What the script does:
    1. Says which BLAS library NumPy uses, for which processor, with how many threads.
    2. The order of the shop as a matrix times a vector, several orders as a matrix times a
       matrix, the error NumPy gives when the shapes do not fit, and the silent bug of a
       square matrix used the wrong way round.
    3. Two square n x n matrices multiplied with three loops (n = 50, 100, 200) and with
       NumPy's `@` (n = 50 to 4,000): the median time, the number of multiplications
       (n x n x n), and how many operations per second each way does.
    4. Reads from the times how they grow: the exponent k of "time = c x n to the power k".
    5. The same three loops reading a NumPy array one number at a time: slower than lists.
    6. NumPy's product of two 2,000 x 2,000 matrices with 1, 4, 16 and 64 threads (one
       thread is one worker on one core of the processor), and in float32 against float64.
    7. The order of a chain of products: (A B) v against A (B v), the same answer for very
       different work; and a tall times a wide matrix against a wide times a tall one.

Words used below:
    matrix          a table of numbers; n x m means n rows and m columns
    median          the middle value of several timings after sorting them
    ms, s           millisecond (a thousandth of a second), second
    BLAS            Basic Linear Algebra Subprograms: the standard set of functions for vectors
                    and matrices (dot product, matrix times vector, matrix times matrix).
                    OpenBLAS is one free library that provides them, tuned for each processor.
    thread          one stream of work that the processor runs; OpenBLAS splits a big product
                    into blocks and gives them to many threads at once, one per core
    GFLOP/s         billions of floating-point operations (multiplications and additions of
                    numbers with a decimal point) per second. A product of two n x n matrices
                    makes n^3 multiplications and about as many additions: about 2 x n^3.
    float64/float32 numbers of 8 bytes (about 16 correct digits) / of 4 bytes (about 7 digits)
"""

import os

import numpy as np
from threadpoolctl import threadpool_info, threadpool_limits  # installed with scikit-learn

from scratch.complexity.measure import auto_number, fit_power_law, read_exponent, time_call
from scratch.numbers.matrices import count_operations, matmul, matvec, transpose

LOOP_SIZES = [50, 100, 200]  # three loops: 200 x 200 takes about a second per product
NUMPY_SIZES = [50, 100, 200, 500, 1_000, 2_000, 4_000]


def random_pair(n: int, dtype=np.float64) -> tuple[np.ndarray, np.ndarray]:
    """Two random n x n matrices, the same ones on every run (the seed depends on n)."""
    rng = np.random.default_rng(50 + n)
    return rng.normal(size=(n, n)).astype(dtype), rng.normal(size=(n, n)).astype(dtype)


def numpy_seconds(a: np.ndarray, b: np.ndarray) -> float:
    """The median time of a @ b: enough calls per timing to last 0.2 s, 7 timings."""
    number = auto_number(lambda: a @ b)  # 1, 2, 5, 10, ... calls until a timing lasts 0.2 s
    return time_call(lambda: a @ b, repeats=7, number=number).median


def loops_over_numpy_array(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """The three loops of matmul(), but reading the NumPy arrays one number at a time.

    Each a[i, k] makes a new Python number object out of the array's raw bytes, so this is
    slower than the same loops over Python lists (part 5 measures how much).
    """
    n, m = a.shape
    p = b.shape[1]
    c = np.zeros((n, p))
    for i in range(n):
        for j in range(p):
            total = 0.0
            for k in range(m):
                total += a[i, k] * b[k, j]
            c[i, j] = total
    return c


def fmt(seconds: float) -> str:
    """A time in the unit that reads best: '12.3 ms' or '1.23 s'."""
    return f"{seconds * 1000:,.3f} ms" if seconds < 1 else f"{seconds:,.2f} s"


def part_1_blas() -> None:
    """Print the BLAS library that NumPy calls for `@`, and the processor it is tuned for."""
    print(f"1. NumPy {np.__version__}; logical processors on this server: {os.cpu_count()}")
    for lib in threadpool_info():  # one entry per library of threads loaded in this program
        print(
            f"   {lib['user_api']}: {lib['internal_api']} {lib['version']}, "
            f"tuned for {lib.get('architecture')}, {lib['num_threads']} threads"
        )


def part_2_orders() -> None:
    """The order of the shop, several orders at once, and two shape bugs."""
    # Order 168d3552147af1da6282c46975968c45 of the shop (housewares, July 2017): units of
    # three products. Columns: product A (00ba6d76...), B (ff95ac47...), C (cd489785...).
    # Rows: price of one unit (R$), freight of one unit (R$), weight of one unit (kg).
    per_unit = np.array([[47.99, 71.00, 70.00], [14.36, 13.52, 6.76], [7.85, 5.30, 5.30]])
    basket = np.array([2, 2, 1])  # 2 units of A, 2 of B, 1 of C
    print("\n2. The order of the shop: (3 x 3) per-unit table times (3,) basket")
    print(f"   price, freight, weight = {matvec(per_unit, basket).round(2)}")

    baskets = np.array(
        [[2, 1], [2, 0], [1, 3]]
    )  # each COLUMN is a basket: the real one, a made-up one
    print("   two baskets as columns: (3 x 3) times (3 x 2) =")
    print("  ", matmul(per_unit, baskets).round(2).tolist())

    orders_as_rows = baskets.T  # the usual way data arrives: one order per ROW, shape (2, 3)
    try:
        per_unit @ orders_as_rows  # (3 x 3) times (2 x 3): 3 columns, 2 rows: does not fit
    except ValueError as error:
        print(f"   per_unit @ orders_as_rows -> ValueError: {error}")
    print("   orders_as_rows @ per_unit.T, shape (2 x 3) times (3 x 3) = (2 x 3), right:")
    print("  ", (orders_as_rows @ per_unit.T).round(2).tolist())
    print("   orders_as_rows @ per_unit (no transpose): the shapes fit, the numbers are WRONG:")
    print("  ", (orders_as_rows @ per_unit).round(2).tolist())
    print(
        f"   transpose() by hand equals NumPy's .T: {np.array_equal(transpose(per_unit), per_unit.T)}"
    )


def part_3_and_4_timing() -> None:
    """Time the three loops and NumPy on square matrices, and read the growth."""
    print("\n3. Two n x n matrices: three loops (Python lists) against NumPy's @ (median times)")
    print(
        "        n   multiplications     three loops    NumPy @      NumPy faster by   NumPy GFLOP/s"
    )
    loop_times, numpy_times = {}, {}
    for n in NUMPY_SIZES:
        a, b = random_pair(n)
        mults, adds = count_operations(n, n, n)
        numpy_times[n] = numpy_seconds(a, b)
        gflops = (mults + adds) / numpy_times[n] / 1e9
        if n in LOOP_SIZES:
            assert np.allclose(matmul(a, b), a @ b)  # the same numbers both ways
            loop_times[n] = time_call(matmul, a, b, repeats=5).median
            loops = fmt(loop_times[n])
            faster = f"{loop_times[n] / numpy_times[n]:,.0f}x"
        else:
            loops, faster = "(too slow)", ""
        print(
            f"   {n:6,} {mults:17,} {loops:>15} {fmt(numpy_times[n]):>12} {faster:>14} {gflops:13,.1f}"
        )
    for n in LOOP_SIZES:
        mults, adds = count_operations(n, n, n)
        print(
            f"   three loops, n = {n}: {(mults + adds) / loop_times[n] / 1e6:,.1f} million operations per second"
        )

    print("\n4. How the time grows")
    law = fit_power_law(LOOP_SIZES, [loop_times[n] for n in LOOP_SIZES])
    print(f"   three loops, n = 50 to 200: k = {law.k:.2f}, {read_exponent(law.k)}")
    print(
        f"   three loops predicted for n = 1,000: {law.predict(1_000):,.0f} s, for n = 4,000: {law.predict(4_000) / 3600:,.1f} hours"
    )
    for lo, hi in [(50, 200), (1_000, 4_000)]:
        sizes = [n for n in NUMPY_SIZES if lo <= n <= hi]
        law = fit_power_law(sizes, [numpy_times[n] for n in sizes])
        print(f"   NumPy @, n = {lo:,} to {hi:,}: k = {law.k:.2f}, {read_exponent(law.k)}")


def part_5_numpy_elements() -> None:
    """The three loops reading NumPy arrays number by number, against the same loops on lists."""
    a, b = random_pair(100)
    lists = time_call(matmul, a, b, repeats=5).median
    elements = time_call(loops_over_numpy_array, a, b, repeats=5).median
    print(
        "\n5. Three loops, n = 100: over Python lists against over a NumPy array, number by number"
    )
    print(
        f"   lists {fmt(lists)}, NumPy array read one number at a time {fmt(elements)} ({elements / lists:.1f}x slower)"
    )


def part_6_threads_and_types() -> None:
    """NumPy's product of two 2,000 x 2,000 matrices with fewer threads, and in float32."""
    n = 2_000
    a, b = random_pair(n)
    mults, adds = count_operations(n, n, n)
    print(f"\n6. NumPy @, n = {n:,}: threads and number types (median of 7)")
    times = {}
    for threads in (1, 4, 16, 64):
        with threadpool_limits(limits=threads, user_api="blas"):  # OpenBLAS uses at most this many
            times[threads] = time_call(lambda: a @ b, repeats=7).median
        gflops = (mults + adds) / times[threads] / 1e9
        print(
            f"   {threads:2} threads: {fmt(times[threads]):>11}  {gflops:7,.1f} GFLOP/s  ({times[1] / times[threads]:4.1f}x one thread)"
        )
    a32, b32 = a.astype(np.float32), b.astype(np.float32)
    t32 = time_call(lambda: a32 @ b32, repeats=7).median
    print(f"   float32, 64 threads: {fmt(t32)} ({times[64] / t32:.1f}x faster than float64)")
    exact = a @ b
    worst = float(np.abs((a32 @ b32) - exact).max())
    typical = float(np.abs(exact).mean())  # how big the numbers of the result are
    print(
        f"   largest difference float32 against float64: {worst:.6f}; a typical number of the result: {typical:.1f}"
    )


def part_7_order_of_work() -> None:
    """The same answer with very different work, depending on which product comes first."""
    n = 2_000
    a, b = random_pair(n)
    v = np.random.default_rng(7).normal(size=n)
    print(f"\n7. The order of the work, n = {n:,} (median of 7)")
    left_first = time_call(lambda: (a @ b) @ v, repeats=7).median  # n^3 + n^2 multiplications
    right_first = time_call(lambda: a @ (b @ v), repeats=7).median  # n^2 + n^2 multiplications
    print(f"   (A @ B) @ v: {n**3 + n**2:,} multiplications, {fmt(left_first)}")
    print(f"   A @ (B @ v): {2 * n**2:,} multiplications, {fmt(right_first)}")
    print(
        f"   same answer: {np.allclose((a @ b) @ v, a @ (b @ v))}; {left_first / right_first:,.0f}x faster"
    )
    tall = np.random.default_rng(8).normal(size=(n, 10))  # 2,000 x 10
    wide = tall.T.copy()  # 10 x 2,000
    outer = time_call(lambda: tall @ wide, repeats=7, number=10).median  # (2000 x 10)(10 x 2000)
    inner = time_call(lambda: wide @ tall, repeats=7, number=1000).median  # (10 x 2000)(2000 x 10)
    mult_outer, _ = count_operations(n, 10, n)
    mult_inner, _ = count_operations(10, n, 10)
    print(
        f"   (2,000 x 10) @ (10 x 2,000) = (2,000 x 2,000): {mult_outer:,} multiplications, {fmt(outer)}"
    )
    print(
        f"   (10 x 2,000) @ (2,000 x 10) = (10 x 10):       {mult_inner:,} multiplications, {fmt(inner)}"
    )


def main() -> None:
    """Run the seven parts in order."""
    part_1_blas()
    part_2_orders()
    part_3_and_4_timing()
    part_5_numpy_elements()
    part_6_threads_and_types()
    part_7_order_of_work()


if __name__ == "__main__":
    main()
