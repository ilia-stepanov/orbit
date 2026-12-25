"""Drill: count things with Python. Fill the six gaps marked "# YOUR CODE".

Check your lines (from the project folder, ~/orbit):

    uv run pytest gym/018-drill-count-things-with-python

Then run your code on the made-up access log of the model server (make it first with
`uv run python labs/018-drill-count-things-with-python/make_log.py`):

    uv run python gym/018-drill-count-things-with-python/task.py data/logs/access.log

What the file does:
    1. parse_line() cuts one line of the log into its fields (ready, no gap).
    2. Three ways to count with a dictionary: requests per address with a plain dict, the same
       with Counter, and the tokens per address (a sum instead of a count).
    3. Two ways to find the top k: sort everything, or keep only the best k with a heap.
    4. The interview classic "two sum": find two numbers with a given sum, with a dictionary.
    5. main() reads the log line by line and prints the ten busiest addresses, with the time.

Words used below:
    dictionary (dict)  Python's table of key -> value pairs, such as {"10.0.0.2": 40320}; it
                       finds the value of a key in about the same time, however big it is,
                       because it is a hash map (it computes where the key lives from the key)
    Counter            a dictionary from Python's standard library made for counting: a missing
                       key counts as 0, and most_common(k) gives the k biggest counts
    heap               a list kept in a special order in which the smallest item is always at
                       position 0; Python's module heapq keeps it in that order for us
    top k              the k items with the biggest values, such as the ten busiest addresses
    tie-breaker        a second rule for items that are equal on the first one: here, equal
                       counts are ordered by the address, as text, from smallest to biggest
    iterable           anything a for loop can walk through: a list, or an open file, which
                       gives one line at a time without loading the whole file into memory
"""

import heapq
import sys
import time
from collections import Counter
from collections.abc import Iterable
from typing import NamedTuple


class Request(NamedTuple):
    """One line of the log, cut into named fields (a NamedTuple is a tuple with names)."""

    ip: str  # the address of the computer that sent the request
    method: str  # GET or POST
    path: str  # which service was asked, such as /v1/chat/completions
    status: int  # the status code: 200 OK, 400, 422, 503 ...
    prompt_tokens: int  # tokens the model read
    answer_tokens: int  # tokens the model wrote
    seconds: float  # how long the request took


def parse_line(line: str) -> Request:
    """Cut one line of the access log into its fields. (Ready: no gap here.)

    In:  a line such as
         10.37.201.18 - - [07/Dec/2026:00:01:06 +0000] "POST /v1/chat/completions HTTP/1.1"
         200 1762 318 353 19.799   (one line in the file)
    Out: Request(ip='10.37.201.18', method='POST', path='/v1/chat/completions', status=200,
         prompt_tokens=318, answer_tokens=353, seconds=19.799)
    """
    # split() with no setting cuts at every run of spaces (and drops the line break at the
    # end). The line has 13 pieces; their positions never change:
    #   0 ip | 1 - | 2 - | 3 [date | 4 zone] | 5 "method | 6 path | 7 HTTP/1.1" | 8 status
    #   9 bytes | 10 prompt tokens | 11 answer tokens | 12 seconds
    parts = line.split()
    return Request(
        ip=parts[0],
        method=parts[5].lstrip('"'),  # lstrip('"') removes the quote in front of POST
        path=parts[6],
        status=int(parts[8]),  # int() turns the text "200" into the number 200
        prompt_tokens=int(parts[10]),
        answer_tokens=int(parts[11]),
        seconds=float(parts[12]),  # float() turns "19.799" into a number with a point
    )


# --- 2. Count with a dictionary -----------------------------------------------------------------


def count_requests_per_ip(lines: Iterable[str]) -> dict[str, int]:
    """Count the requests of each address with a plain dictionary.

    In:  the lines of the log (a list, or an open file).
    Out: {address: number of requests}, such as {"10.0.0.2": 40320, ...}.
    """
    counts = {}
    for line in lines:
        # YOUR CODE (2 lines): take the address, ip = parse_line(line).ip, and add 1 to its
        # count. An address seen for the first time is not in counts yet: counts.get(ip, 0)
        # gives its count, or 0 when it is missing.
        pass  # "do nothing": a loop needs at least one line; replace it with yours
    return counts


def count_with_counter(lines: Iterable[str]) -> Counter:
    """The same count as count_requests_per_ip(), with Counter.

    In:  the lines of the log.
    Out: a Counter of {address: number of requests}.
    """
    # YOUR CODE (1 line): return a Counter made from the address of every line. Counter() takes
    # anything a for loop can walk through, for example (parse_line(l).ip for l in lines).
    return Counter()


def tokens_per_ip(lines: Iterable[str]) -> dict[str, int]:
    """Add up the tokens (prompt + answer) that each address made the model read and write.

    In:  the lines of the log.
    Out: {address: total tokens}.
    """
    totals = {}
    for line in lines:
        # YOUR CODE (3 lines): request = parse_line(line); its tokens are
        # request.prompt_tokens + request.answer_tokens; add them to the total of request.ip
        # (which starts at 0 when the address is new).
        pass
    return totals


# --- 3. The top k -------------------------------------------------------------------------------
# The rule for both functions: the biggest count first; equal counts are ordered by the address
# as text, smallest first (the tie-breaker), so that the answer is always the same.


def top_k_by_sorting(counts: dict[str, int], k: int) -> list[tuple[str, int]]:
    """The k addresses with the most requests, by sorting all of them.

    In:  {address: count} and k, how many to keep.
    Out: a list of (address, count) pairs, the biggest first, at most k of them.
    """
    # YOUR CODE (1 line): sort counts.items() (the (address, count) pairs) with
    # key=lambda pair: (-pair[1], pair[0])  -- minus the count, so that the biggest count comes
    # first, then the address for equal counts -- and keep the first k with [:k].
    return []


def top_k_with_heap(counts: dict[str, int], k: int) -> list[tuple[str, int]]:
    """The same answer as top_k_by_sorting(), without sorting everything.

    In:  {address: count} and k.
    Out: the same list as top_k_by_sorting(counts, k).
    """
    # YOUR CODE (1 line): heapq.nsmallest(k, items, key=...) keeps only the k "smallest"
    # items in a heap while it walks once through all of them. Give it the same key as above:
    # with minus the count, "smallest" means "the most requests".
    return heapq.nsmallest(k, [])  # replace this line: here it walks through an empty list


# --- 4. Two sum -----------------------------------------------------------------------------------


def find_pair_with_sum(numbers: list[int], target: int) -> tuple[int, int] | None:
    """Find two different positions whose numbers add up to target, in one pass.

    The Orbit version: numbers are the token counts of waiting requests, and target is the room
    left in one batch; which two requests fill it exactly?

    In:  a list of whole numbers and the sum we look for.
    Out: (i, j) with i < j and numbers[i] + numbers[j] == target, or None if no pair exists.
         Example: find_pair_with_sum([300, 120, 500, 380], 500) gives (1, 3): 120 + 380.
    """
    # YOUR CODE (6 lines):
    #   seen = {}  -- each number already passed -> the position where we saw it
    #   walk with: for j, number in enumerate(numbers)  (enumerate gives the position j too)
    #   the partner we need is target - number; if it is in seen, return (seen[partner], j)
    #   otherwise remember this number: seen[number] = j
    return None


# --- 5. Run on the real log ---------------------------------------------------------------------


def main() -> None:
    """Print the ten busiest addresses of the log file given on the command line."""
    path = sys.argv[1] if len(sys.argv) > 1 else "data/logs/access.log"
    start = time.perf_counter()  # a stopwatch
    # open() gives the file line by line: the loop never holds the whole 104 MB in memory.
    with open(path) as log_file:
        counts = count_requests_per_ip(log_file)
    with open(path) as log_file:  # a second pass for the tokens
        tokens = tokens_per_ip(log_file)
    top = top_k_with_heap(counts, 10)
    seconds = time.perf_counter() - start
    print(f"{sum(counts.values()):,} requests from {len(counts):,} addresses")
    print(f"{'address':<16}{'requests':>10}{'tokens':>14}")
    for ip, n in top:
        print(f"{ip:<16}{n:>10,}{tokens.get(ip, 0):>14,}")
    print(f"Two passes over the file and the top ten took {seconds:.1f} s")


if __name__ == "__main__":
    main()
