"""Measure the caches of 'Drill: an LRU cache': speed, hit rate, threads, and the lru_cache traps.

Run it from the project folder (about 40 seconds; no graphics card, no database):

    uv run python labs/125-drill-an-lru-cache/time_caches.py

What the script does:
    1. Builds a made-up stream of 300,000 requests about 50,000 orders, in which a few orders are
       asked about very often and most of them rarely (a "skewed" stream, see below).
    2. Times one request ("look in the cache; on a miss, compute and store") for six caches:
       the hand-made LRU, the OrderedDict LRU, functools.lru_cache, the LRU behind a lock, the
       LFU and a plain dict with no limit. Medians of 5 runs.
    3. Counts the hit rate of LRU, LFU and FIFO for several capacities on the same stream, and
       checks that functools.lru_cache gets exactly the same hits as the hand-made LRU.
    4. Two streams that change: a nightly job that reads every order once (a "scan"), and a
       day on which the popular orders change. They show where LRU or LFU loses.
    5. Eight threads use the hand-made LRU without a lock, 20 times, and then with a lock.
    6. Shows the traps of functools.lru_cache: a cached method keeps its object alive, a list
       cannot be an argument, and a returned dict that the caller changes changes the cache.
    7. Times one prediction of the late-delivery model, to compare with a cache hit (skipped if
       the model file models/delivery/first_model.joblib is missing).

Words used below:
    cache        a small memory of answers already computed; asking again is cheap
    hit / miss   the answer was in the cache / it was not, and had to be computed
    hit rate     hits divided by all requests: 0.75 means 3 requests in 4 were served from memory
    LRU          least recently used: when full, throw out the entry used longest ago
    LFU          least frequently used: when full, throw out the entry used the fewest times
    FIFO         first in, first out: throw out the entry stored longest ago, uses do not count
    capacity     the most entries the cache may hold
    skewed       a few keys get most of the requests. Here the order of rank r (1 = the most
                 popular) is asked with a chance proportional to 1 / r: order 1 twice as often
                 as order 2, ten times as often as order 10 (a "Zipf" distribution, after the
                 linguist who saw the same shape in how often words are used)
    median       the middle value after sorting; it ignores the few runs the shared server slowed
    thread       a line of work inside a program; threads share the same memory
    lock         an object only one thread can hold at a time; it makes the threads take turns
"""

import functools
import gc
import statistics
import sys
import threading
import time
import weakref
from collections import OrderedDict

import numpy as np

# --- The caches: the model answer of the drill, complete -----------------------------------------


class Node:
    """One entry: a key, a value, and arrows to the node before and after it."""

    __slots__ = ("key", "next", "prev", "value")

    def __init__(self, key=None, value=None):
        self.key, self.value, self.prev, self.next = key, value, None, None


class LRUCache:
    """The hand-made LRU: a dict (key -> node) plus a doubly linked list with two sentinels."""

    def __init__(self, capacity):
        self.capacity, self.map = capacity, {}
        self.head, self.tail = Node(), Node()  # sentinels: newest end, oldest end
        self.head.next, self.tail.prev = self.tail, self.head
        self.hits = self.misses = self.evictions = 0

    def _unlink(self, node):
        node.prev.next = node.next
        node.next.prev = node.prev

    def _push_front(self, node):
        node.prev = self.head
        node.next = self.head.next
        self.head.next.prev = node
        self.head.next = node

    def _evict_oldest(self):
        oldest = self.tail.prev
        self._unlink(oldest)
        del self.map[oldest.key]
        self.evictions += 1
        return oldest.key

    def get(self, key, default=None):
        node = self.map.get(key)
        if node is None:
            self.misses += 1
            return default
        self.hits += 1
        self._unlink(node)
        self._push_front(node)
        return node.value

    def put(self, key, value):
        node = self.map.get(key)
        if node is not None:
            node.value = value
            self._unlink(node)
            self._push_front(node)
            return
        if len(self.map) >= self.capacity:
            self._evict_oldest()
        node = Node(key, value)
        self.map[key] = node
        self._push_front(node)

    def is_consistent(self):
        """True if every arrow forward has its arrow back and the list holds the dict's nodes."""
        count, node = 0, self.head
        while node.next is not self.tail:
            if node.next is None or node.next.prev is not node or count > len(self.map):
                return False
            node = node.next
            count += 1
        return self.tail.prev is node and count == len(self.map) <= self.capacity


class OrderedDictLRU:
    """The same LRU with collections.OrderedDict (move_to_end, popitem(last=False))."""

    def __init__(self, capacity):
        self.capacity, self.data = capacity, OrderedDict()

    def get(self, key, default=None):
        if key not in self.data:
            return default
        self.data.move_to_end(key)
        return self.data[key]

    def put(self, key, value):
        if key in self.data:
            self.data.move_to_end(key)
        self.data[key] = value
        if len(self.data) > self.capacity:
            self.data.popitem(last=False)


class LockedLRU:
    """The hand-made LRU behind a threading.Lock: every get and put takes the lock."""

    def __init__(self, capacity):
        self.cache, self.lock = LRUCache(capacity), threading.Lock()

    def get(self, key, default=None):
        with self.lock:
            return self.cache.get(key, default)

    def put(self, key, value):
        with self.lock:
            self.cache.put(key, value)


class LFUCache:
    """LFU in O(1): one OrderedDict of keys per number of uses, and the smallest such number."""

    def __init__(self, capacity):
        self.capacity, self.values, self.freq, self.buckets, self.min_freq = capacity, {}, {}, {}, 0

    def _touch(self, key):
        f = self.freq[key]
        del self.buckets[f][key]
        if not self.buckets[f]:
            del self.buckets[f]
            if self.min_freq == f:
                self.min_freq = f + 1
        self.freq[key] = f + 1
        self.buckets.setdefault(f + 1, OrderedDict())[key] = None

    def get(self, key, default=None):
        if key not in self.values:
            return default
        self._touch(key)
        return self.values[key]

    def put(self, key, value):
        if key in self.values:
            self.values[key] = value
            self._touch(key)
            return
        if len(self.values) >= self.capacity:
            victim, _ = self.buckets[self.min_freq].popitem(last=False)
            if not self.buckets[self.min_freq]:
                del self.buckets[self.min_freq]
            del self.values[victim], self.freq[victim]
        self.values[key], self.freq[key] = value, 1
        self.buckets.setdefault(1, OrderedDict())[key] = None
        self.min_freq = 1


class FIFOCache:
    """First in, first out: a get changes nothing; when full, the entry stored first goes."""

    def __init__(self, capacity):
        self.capacity, self.data = capacity, OrderedDict()

    def get(self, key, default=None):
        return self.data.get(key, default)

    def put(self, key, value):
        if key not in self.data and len(self.data) >= self.capacity:
            self.data.popitem(last=False)
        self.data[key] = value


class DictNoLimit:
    """A plain dict that never evicts: the fastest, and its memory grows without end."""

    def __init__(self, capacity):
        self.data = {}

    def get(self, key, default=None):
        return self.data.get(key, default)

    def put(self, key, value):
        self.data[key] = value


# --- Helpers --------------------------------------------------------------------------------------

MISSING = object()  # a marker that no stored value equals, so that a stored None is not a miss


def skewed_stream(n_orders, n_requests, seed, exponent=1.0):
    """A list of order ids (whole numbers) in which order rank r comes with chance ~ 1 / r**exponent.

    The ids are shuffled so that "popular" is not the same as "small id".
    """
    rng = np.random.default_rng(seed)  # a fixed seed: the same stream on every run
    weights = 1.0 / np.arange(1, n_orders + 1) ** exponent
    ranks = rng.choice(n_orders, size=n_requests, p=weights / weights.sum())
    ids = rng.permutation(n_orders)  # rank -> order id
    return ids[ranks].tolist()  # plain Python ints, as a service would see them


def hit_rate(cache, stream):
    """Replay the stream through cache ("get; on a miss, put"); return hits / requests."""
    hits = 0
    for key in stream:
        if cache.get(key, MISSING) is MISSING:
            cache.put(key, key)  # the "computed" answer: here the key itself
        else:
            hits += 1
    return hits / len(stream)


def time_requests(make_cache, stream, runs=5):
    """Median time of one request, in nanoseconds, over `runs` replays of the stream."""
    times = []
    for _ in range(runs):
        cache = make_cache()
        start = time.perf_counter()
        for key in stream:
            if cache.get(key, MISSING) is MISSING:
                cache.put(key, key)
        times.append((time.perf_counter() - start) / len(stream) * 1e9)
    return statistics.median(times)


def time_lru_cache(capacity, stream, runs=5):
    """The same measurement for functools.lru_cache: one call of the cached function per request."""
    times = []
    for _ in range(runs):
        cached = functools.lru_cache(maxsize=capacity)(lambda key: key)
        start = time.perf_counter()
        for key in stream:
            cached(key)
        times.append((time.perf_counter() - start) / len(stream) * 1e9)
    return statistics.median(times)


# --- The parts ------------------------------------------------------------------------------------


def part_speed(stream):
    print("2. One request (get; on a miss, put), capacity 1,000, median of 5 runs of 300,000")
    rows = [
        ("plain dict, no limit", lambda: DictNoLimit(1000)),
        ("OrderedDict LRU", lambda: OrderedDictLRU(1000)),
        ("hand-made LRU", lambda: LRUCache(1000)),
        ("hand-made LRU + lock", lambda: LockedLRU(1000)),
        ("LFU (frequency buckets)", lambda: LFUCache(1000)),
    ]
    for name, make in rows:
        print(f"   {name:<28} {time_requests(make, stream):7.0f} ns")
    print(f"   {'functools.lru_cache(1000)':<28} {time_lru_cache(1000, stream):7.0f} ns")


def part_hit_rates(stream):
    print("3. Hit rate on the skewed stream (300,000 requests, 50,000 orders)")
    print("   capacity   share of orders   LRU      LFU      FIFO     lru_cache (hits / misses)")
    for capacity in [100, 500, 1_000, 5_000, 10_000]:
        lru = hit_rate(LRUCache(capacity), stream)
        lfu = hit_rate(LFUCache(capacity), stream)
        fifo = hit_rate(FIFOCache(capacity), stream)
        cached = functools.lru_cache(maxsize=capacity)(lambda key: key)
        for key in stream:
            cached(key)
        info = cached.cache_info()
        print(
            f"   {capacity:>8,}   {capacity / 50_000:>14.1%}   {lru:.3f}    {lfu:.3f}    "
            f"{fifo:.3f}    {info.hits / len(stream):.3f} ({info.hits:,} / {info.misses:,})"
        )
    print(f"   cache_info() at the end: {info}")
    distinct = len(set(stream))
    print(
        f"   the stream asks about {distinct:,} distinct orders; even an endless cache misses "
        f"each of them once: best possible hit rate {1 - distinct / len(stream):.3f}"
    )


def part_changing_streams():
    print("4. Streams that change (capacity 1,000)")
    # one stream of 120,000 requests: the same orders are popular before and after the scan
    stream = skewed_stream(50_000, 120_000, seed=1251)
    before, after = stream[:100_000], stream[100_000:]
    scan = list(range(50_000))  # a nightly job reads every order once, in id order
    for name, make in [("LRU", LRUCache), ("LFU", LFUCache)]:
        cache = make(1000)
        hit_rate(cache, before)
        hit_rate(cache, scan)
        right_after = hit_rate(cache, after[:2_000])
        later = hit_rate(cache, after[2_000:])
        print(
            f"   after a scan of all 50,000 orders, {name}: hit rate {right_after:.3f} in the "
            f"next 2,000 requests, {later:.3f} in the 18,000 after them"
        )
    day1 = skewed_stream(50_000, 100_000, seed=1254)
    day2 = skewed_stream(50_000, 100_000, seed=1255)  # other orders are popular now
    for name, make in [("LRU", LRUCache), ("LFU", LFUCache)]:
        cache = make(1000)
        first = hit_rate(cache, day1)
        second = hit_rate(cache, day2)
        print(
            f"   new popular orders on day 2, {name}: hit rate day 1 {first:.3f}, day 2 {second:.3f}"
        )


def part_threads(trials=20):
    print(
        f"5. Eight threads, 20,000 requests each, on one hand-made LRU (capacity 50), {trials} runs"
    )
    print(f"   Python {sys.version.split()[0]}, thread switch interval {sys.getswitchinterval()} s")
    for use_lock in [False, True]:
        broken = crashed_threads = 0
        kinds = set()  # the kinds of error that stopped a thread
        start = time.perf_counter()
        for trial in range(trials):
            cache = LRUCache(50)
            lock = threading.Lock()
            crashes = []

            def work(seed, cache=cache, lock=lock, crashes=crashes, use_lock=use_lock):
                rng = np.random.default_rng(seed)
                keys = rng.integers(0, 200, size=20_000).tolist()
                try:
                    for key in keys:
                        if use_lock:
                            with lock:
                                if cache.get(key) is None:
                                    cache.put(key, key)
                        elif cache.get(key) is None:
                            cache.put(key, key)
                except (KeyError, AttributeError) as error:  # a crash: record it; the thread stops
                    crashes.append(type(error).__name__)

            threads = [threading.Thread(target=work, args=(trial * 8 + i,)) for i in range(8)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
            crashed_threads += len(crashes)
            kinds.update(crashes)
            broken += not cache.is_consistent()
        label = "with a lock   " if use_lock else "without a lock"
        print(
            f"   {label}: list broken after {broken} of {trials} runs; {crashed_threads} of "
            f"{trials * 8} threads crashed{' ' + ', '.join(sorted(kinds)) if kinds else ''}; "
            f"{time.perf_counter() - start:.1f} s"
        )


def part_lru_cache_traps():
    print("6. The traps of functools.lru_cache")

    class Order:
        """A made-up order with a cached method: lru_cache keeps `self` in its keys."""

        def __init__(self, order_id):
            self.order_id = order_id

        @functools.lru_cache(maxsize=128)  # noqa: B019 (the trap, shown on purpose)
        def late_chance(self, hour):
            return 0.1

    order, other = Order("o1"), Order("o2")
    order.late_chance(9)
    other.late_chance(9)
    alive = weakref.ref(order)  # a weak reference does not keep the object alive
    del order
    gc.collect()  # run Python's garbage collector, which frees objects nobody refers to
    print(f"   cached method: after `del order`, the object is still alive: {alive() is not None}")
    print(f"   one cache for all objects of the class: {Order.late_chance.cache_info()}")

    @functools.lru_cache(maxsize=128)
    def total(prices):
        return sum(prices)

    try:
        total([10, 20])
    except TypeError as error:
        print(f"   a list as argument: TypeError: {error}")
    print(f"   a tuple works: total((10, 20)) = {total((10, 20))}")

    @functools.lru_cache(maxsize=128)
    def features(order_id):
        return {"distance_km": 350.0}  # a NEW dict only on the first call

    first = features("o1")
    first["distance_km"] = 0.0  # the caller changes "its" answer...
    print(f"   a returned dict changed by one caller: the next caller gets {features('o1')}")
    print(f"   defaults: {total.cache_parameters()} (maxsize 128, typed False)")


def part_model():
    print("7. One prediction of the late-delivery model, against one cache hit")
    try:
        from orbit.models.delivery.train import (
            MODEL_FILE,
            load_model,
            made_up_orders,
            time_one_order,
        )
    except ImportError as error:
        print(f"   skipped: {error}")
        return
    if not MODEL_FILE.exists():
        print(
            f"   skipped: {MODEL_FILE} is missing (run `uv run python -m orbit.models.delivery.train`)"
        )
        return
    model = load_model()
    order = made_up_orders().iloc[[0]]  # one order, as a live service would ask
    model_ns = statistics.median(time_one_order(model, order, repeats=200) for _ in range(5)) * 1e9
    cache = LRUCache(1000)
    cache.put("o1", 0.12)
    hits = []
    for _ in range(5):
        start = time.perf_counter()
        for _ in range(100_000):
            cache.get("o1")
        hits.append((time.perf_counter() - start) / 100_000 * 1e9)
    hit_ns = statistics.median(hits)
    print(f"   model.predict_proba on one order: {model_ns / 1000:,.0f} µs (median of 5 x 200)")
    print(f"   hand-made LRU, one hit:           {hit_ns:,.0f} ns (median of 5 x 100,000)")
    print(f"   a hit is about {model_ns / hit_ns:,.0f} times faster than the model alone")


def main():
    print(
        "1. The made-up stream: 300,000 requests about 50,000 orders, chance ~ 1 / rank (seed 125)"
    )
    stream = skewed_stream(50_000, 300_000, seed=125)
    counts = np.bincount(stream, minlength=50_000)
    top = np.sort(counts)[::-1]
    print(
        f"   the most asked order: {top[0]:,} requests; the top 1,000 orders (2%) get "
        f"{top[:1000].sum() / len(stream):.1%} of all requests; {np.sum(counts == 0):,} orders "
        "are never asked"
    )
    part_speed(stream)
    part_hit_rates(stream)
    part_changing_streams()
    part_threads()
    part_lru_cache_traps()
    part_model()


if __name__ == "__main__":
    main()
