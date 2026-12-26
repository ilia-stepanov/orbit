"""Measure the ways to count and to find the top ten, and how their time grows with the input.

Run (from the project folder, ~/orbit), after making the log with make_log.py:

    uv run python labs/018-drill-count-things-with-python/time_counting.py

It takes under a minute and prints seven parts. It reads data/logs/access.log (or the file
given with --log) and changes nothing. It does not use your task.py from gym/: it has its own
finished versions, so it works before you fill your gaps.

What the script does:
    1. The whole job, as task.py does it: read the file line by line, count, take the top ten.
       Also how long the reading and the cutting of lines take on their own.
    2. Counting the 1,000,000 addresses five ways: a dict with get(), a dict with "if in",
       defaultdict, Counter, and "sort everything, then count the runs" (no dictionary).
    3. The top ten of the 155,155 counts four ways: sort everything, heapq.nsmallest,
       Counter.most_common, and a heap of ten kept by hand.
    4. Growth: the same work on the first 10,000, 100,000 and 1,000,000 lines, as time per line.
    5. Looking up a missing key in a list and in a dictionary, for three sizes.
    6. Two sum: two loops inside each other against one pass with a dictionary.
    7. Memory: the whole file as a list of lines, the list of addresses, the dictionary of
       counts, and the heap of ten.
    Every time is the median of several runs (other programs share the server).

Words used below:
    median            the middle value after sorting: of 3, 9 and 4 ms it is 4 ms, so one slow
                      run, caused by another program, does not move it
    ns, µs, ms        nanosecond (a billionth of a second), microsecond (a millionth),
                      millisecond (a thousandth)
    dict, hash map    Python's table of key -> value; a lookup takes about the same time for 10
                      keys or 10 million, because the key itself says where to look
    Counter           a dictionary made for counting, from the standard library
    defaultdict       a dictionary that creates a missing key with a start value (0 for int)
    heap              a list in which the smallest item is always first; adding or removing an
                      item takes about log2(size) steps
    tracemalloc       Python's own tool that counts the memory Python's objects take
    O(n), O(n log n)  "big O": how the work grows with the size n of the input. O(n): twice the
                      lines, twice the time. O(n log n): a little more than twice
"""

import argparse
import heapq
import itertools
import random
import statistics
import time
import tracemalloc
from collections import Counter, defaultdict
from pathlib import Path


def median_ms(work, runs: int) -> float:
    """Run work() `runs` times and return the median time in milliseconds."""
    times = []
    for _ in range(runs):
        start = time.perf_counter()  # perf_counter: the most precise stopwatch Python has
        work()
        times.append((time.perf_counter() - start) * 1000)
    return statistics.median(times)


# --- The ways to count, each a finished function ------------------------------------------------


def count_get(ips):
    """Count with a plain dict and get(): counts.get(ip, 0) is 0 for a new address."""
    counts = {}
    for ip in ips:
        counts[ip] = counts.get(ip, 0) + 1
    return counts


def count_if_in(ips):
    """Count with a plain dict, asking first whether the address is already there."""
    counts = {}
    for ip in ips:
        if ip in counts:
            counts[ip] += 1
        else:
            counts[ip] = 1
    return counts


def count_defaultdict(ips):
    """Count with defaultdict(int): a missing address starts at int(), which is 0."""
    counts = defaultdict(int)
    for ip in ips:
        counts[ip] += 1
    return counts


def count_by_sorting(ips):
    """Count without a dictionary: sort all addresses, so equal ones sit together, then count
    each run of equal neighbours. This is what the shell command `sort | uniq -c` does."""
    # groupby() walks through the sorted list and hands out each run of equal values.
    return {ip: sum(1 for _ in run) for ip, run in itertools.groupby(sorted(ips))}


# --- The ways to take the top ten ----------------------------------------------------------------


def rule(pair):
    """The order of the course: the biggest count first, equal counts by address."""
    return (-pair[1], pair[0])


def top_sorted(counts, k=10):
    return sorted(counts.items(), key=rule)[:k]


def top_nsmallest(counts, k=10):
    return heapq.nsmallest(k, counts.items(), key=rule)


def top_by_hand(counts, k=10):
    """A heap of at most k (count, address) pairs, kept by hand. heap[0] is the smallest count
    kept so far: a new pair enters only if it beats it, and then pushes it out.
    (Equal counts are not ordered by the course's rule here; the counts are the same.)"""
    heap = []
    for ip, n in counts.items():
        if len(heap) < k:
            heapq.heappush(heap, (n, ip))  # the heap is not full yet: take it
        elif n > heap[0][0]:
            heapq.heapreplace(heap, (n, ip))  # remove the smallest and add the new one
    # Only k items to sort at the end; give them back as (address, count) like the others.
    return [(ip, n) for n, ip in sorted(heap, reverse=True)]


def two_sum_loops(numbers, target):
    """Try every pair: about n × n / 2 additions."""
    for j in range(len(numbers)):
        for i in range(j):
            if numbers[i] + numbers[j] == target:
                return (i, j)
    return None


def two_sum_dict(numbers, target):
    """One pass: for each number, ask the dictionary whether its partner was already seen."""
    seen = {}
    for j, number in enumerate(numbers):
        if target - number in seen:
            return (seen[target - number], j)
        seen[number] = j
    return None


def part_1_whole_job(log: Path, runs: int) -> list[str]:
    """Time the whole job and its parts. Return all lines of the file, for the next parts."""
    print(f"1. The whole job on {log} (median of {runs} runs)")

    def whole_job():
        counts = {}
        with open(log) as log_file:  # line by line: the file is never all in memory
            for line in log_file:
                ip = line.split(" ", 1)[0]  # cut once, at the first space: the address
                counts[ip] = counts.get(ip, 0) + 1
        return heapq.nsmallest(10, counts.items(), key=rule)

    def read_only():
        with open(log) as log_file:
            for _ in log_file:
                pass

    print(
        f"   read + count + top ten (cut at the first space) {median_ms(whole_job, runs):8.0f} ms"
    )
    print(
        f"   only reading the lines                          {median_ms(read_only, runs):8.0f} ms"
    )
    with open(log) as log_file:
        lines = log_file.readlines()  # all lines in one list, for the parts below
    cut_once = median_ms(lambda: [line.split(" ", 1)[0] for line in lines], runs)
    cut_all = median_ms(lambda: [line.split()[0] for line in lines], runs)
    print(f"   only cutting: split(' ', 1)[0] (one cut)        {cut_once:8.0f} ms")
    print(f"   only cutting: split() (all 13 pieces)           {cut_all:8.0f} ms")
    return lines


def part_2_counting(ips: list[str], runs: int) -> Counter:
    """Time five ways to count the addresses. Return the counts."""
    print(f"\n2. Counting {len(ips):,} addresses (median of {runs} runs)")
    ways = {
        "dict with get()": count_get,
        'dict with "if in"': count_if_in,
        "defaultdict(int)": count_defaultdict,
        "Counter(ips)": Counter,
        "sort everything, count the runs": count_by_sorting,
    }
    for name, way in ways.items():
        # w=way binds this way to the lambda now (a lambda in a loop would otherwise see
        # only the last one)
        print(f"   {name:<34}{median_ms(lambda w=way: w(ips), runs):8.0f} ms")
    counts = Counter(ips)
    assert count_get(ips) == counts == count_by_sorting(ips)  # all ways agree
    return counts


def part_3_top_ten(counts: Counter, runs: int) -> None:
    """Time four ways to take the top ten of the counts."""
    print(f"\n3. The top ten of {len(counts):,} counts (median of {runs} runs)")
    tops = {
        "sort everything, keep 10": top_sorted,
        "heapq.nsmallest(10, ...)": top_nsmallest,
        "Counter.most_common(10)": lambda c: c.most_common(10),
        "a heap of 10, by hand": top_by_hand,
    }
    for name, way in tops.items():
        print(f"   {name:<34}{median_ms(lambda w=way: w(counts), runs):8.1f} ms")
    assert top_sorted(counts) == top_nsmallest(counts)  # the same ten, in the same order
    assert [c for _, c in top_by_hand(counts)] == [c for _, c in top_sorted(counts)]
    print("   top ten:", ", ".join(f"{ip} {n:,}" for ip, n in top_sorted(counts)))


def part_4_growth(ips: list[str], runs: int) -> None:
    """Time counting and top ten on the first 10,000, 100,000 and 1,000,000 addresses."""
    print(f"\n4. Growth: the first n lines (median of {runs} runs; ns = nanoseconds per line)")
    print("           n  addresses  dict count         sort+count          top: sort  top: heap")
    for size in (10_000, 100_000, 1_000_000):
        part = ips[:size]
        part_counts = count_get(part)
        dict_ms = median_ms(lambda: count_get(part), runs)  # noqa: B023 (used at once)
        sort_ms = median_ms(lambda: count_by_sorting(part), runs)  # noqa: B023
        top_sort_ms = median_ms(lambda: top_sorted(part_counts), runs)  # noqa: B023
        top_heap_ms = median_ms(lambda: top_nsmallest(part_counts), runs)  # noqa: B023
        dict_ns = dict_ms * 1e6 / size  # milliseconds -> nanoseconds, divided by the lines
        sort_ns = sort_ms * 1e6 / size
        print(
            f"   {size:>9,} {len(part_counts):>9,}   {dict_ms:6.1f} ms {dict_ns:3.0f} ns"
            f"  {sort_ms:7.1f} ms {sort_ns:4.0f} ns  {top_sort_ms:7.1f} ms  {top_heap_ms:7.1f} ms"
        )


def part_5_lookup(ips: list[str]) -> None:
    """Time looking up a missing address in a list and in a dictionary."""
    print("\n5. Is a missing address there? (median of 7 runs of 100 lookups, per lookup)")
    missing = "10.255.255.255"  # make_log.py never makes it (its last number is at most 254)
    for size in (10_000, 100_000, 1_000_000):
        as_list = ips[:size]
        as_dict = dict.fromkeys(as_list)  # the same addresses, as keys of a dictionary
        list_ms = median_ms(lambda: [missing in as_list for _ in range(100)], 7) / 100  # noqa: B023
        dict_ms = median_ms(lambda: [missing in as_dict for _ in range(100)], 7) / 100  # noqa: B023
        print(f"   {size:>9,} items   list {list_ms * 1000:9.1f} µs   dict {dict_ms * 1e6:6.0f} ns")


def part_6_two_sum() -> None:
    """Time two sum with two loops and with a dictionary, on lists with no answer."""
    print("\n6. Two sum with no answer (every pair must be ruled out; median of 3 runs)")
    rng = random.Random(18)
    target = 1_000_001  # odd: two even numbers never add up to it
    for size in (1_000, 2_000, 4_000):
        numbers = [2 * rng.randrange(1_000_000) for _ in range(size)]  # even numbers only
        loops_ms = median_ms(lambda: two_sum_loops(numbers, target), 3)  # noqa: B023
        dict_ms = median_ms(lambda: two_sum_dict(numbers, target), 3)  # noqa: B023
        print(
            f"   {size:>6,} numbers   two loops {loops_ms:8.1f} ms   dictionary {dict_ms:6.2f} ms"
        )


def part_7_memory(log: Path) -> None:
    """Measure with tracemalloc what the lines, the addresses, the counts and the top ten take."""
    print("\n7. Memory (tracemalloc: what Python's objects take)")
    tracemalloc.start()
    with open(log) as log_file:
        lines = log_file.readlines()
    lines_mb = tracemalloc.get_traced_memory()[0] / 1e6  # [0]: the memory in use now, bytes
    ips = [line.split(" ", 1)[0] for line in lines]
    ips_mb = tracemalloc.get_traced_memory()[0] / 1e6 - lines_mb
    n = len(ips)
    del lines, ips  # give the memory back before the next measurement
    tracemalloc.reset_peak()  # forget the highest value so far
    before = tracemalloc.get_traced_memory()[0]
    counts = {}
    with open(log) as log_file:  # line by line, as task.py does
        for line in log_file:
            ip = line.split(" ", 1)[0]
            counts[ip] = counts.get(ip, 0) + 1
    current, peak = tracemalloc.get_traced_memory()  # in use now, and the most at any moment
    counts_mb = (current - before) / 1e6
    peak_mb = (peak - before) / 1e6
    before = tracemalloc.get_traced_memory()[0]
    top = heapq.nsmallest(10, counts.items(), key=rule)
    top_kb = (tracemalloc.get_traced_memory()[0] - before) / 1e3
    tracemalloc.stop()
    print(f"   all {n:,} lines in a list                  {lines_mb:7.1f} MB")
    print(f"   the list of {n:,} addresses                {ips_mb:7.1f} MB")
    print(f"   the dict of {len(counts):,} counts, read line by line {counts_mb:5.1f} MB")
    print(f"     (the most it held at any moment while reading {peak_mb:5.1f} MB)")
    print(f"   the top ten ({len(top)} pairs)                        {top_kb:7.1f} kB")


def main() -> None:
    parser = argparse.ArgumentParser(description="Time counting and top-k on the access log")
    parser.add_argument("--log", type=Path, default=Path("data/logs/access.log"))
    parser.add_argument("--runs", type=int, default=7, help="runs per measurement")
    args = parser.parse_args()

    lines = part_1_whole_job(args.log, args.runs)
    ips = [line.split(" ", 1)[0] for line in lines]  # the address of every line
    del lines
    counts = part_2_counting(ips, args.runs)
    part_3_top_ten(counts, args.runs)
    part_4_growth(ips, args.runs)
    part_5_lookup(ips)
    part_6_two_sum()
    del ips, counts  # free the memory before measuring it
    part_7_memory(args.log)


if __name__ == "__main__":
    main()
