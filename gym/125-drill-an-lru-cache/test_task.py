"""Tests for the drill "an LRU cache". They say when your lines in task.py are right.

Run:  uv run pytest gym/125-drill-an-lru-cache
      (add -k lru, -k ordered, -k ttl, -k thread or -k lfu to run one group)

What the tests check:
    1. LRUCache (your three gaps): the classic example of the interview question, an update of a
       key that is already there, capacity 1, the counts of hits, misses and evictions, 3,000
       random operations compared with a slow and clearly right cache built on a plain list
       (with the arrows of the linked list checked after every operation), and speed: 100,000
       operations on a full cache of 50,000 must not walk the list.
    2. OrderedDictLRU (ready): the same random operations against the same slow cache.
    3. TTLCache (ready): an entry expires exactly ttl seconds after it was written, a new write
       starts a new time to live, a read does not, purge_expired(), and the LRU eviction still
       works. A fake clock moves time forward: no test sleeps.
    4. ThreadSafeLRU (ready, but it uses your gaps): 8 threads hammer one cache at the same time;
       afterwards the list and the dict must still agree, and no thread may have crashed.
    5. LFUCache (ready): the classic example, ties broken by the least recent use, and random
       operations compared with a slow LFU.

Words used below:
    pytest       the tool that finds the functions whose names start with test_ and runs them;
                 a test fails when one of its assert lines is false
    assert       "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    reference    a slow but clearly right version that the fast one is compared with
    seed         the starting number of a random number generator: the same seed gives the same
                 "random" operations on every run, so a failure can be repeated
"""

import random
import threading
import time

import pytest
import task

# --- Slow, clearly right references ---------------------------------------------------------------


class SlowLRU:
    """An LRU cache on a plain list of keys, oldest first. Every use walks the list: O(n)."""

    def __init__(self, capacity):
        self.capacity = capacity
        self.values = {}
        self.order = []  # oldest first, newest last

    def get(self, key, default=None):
        if key not in self.values:
            return default
        self.order.remove(key)  # O(n): this walk is what the linked list avoids
        self.order.append(key)
        return self.values[key]

    def put(self, key, value):
        if key in self.values:
            self.order.remove(key)
        elif len(self.values) >= self.capacity:
            oldest = self.order.pop(0)
            del self.values[oldest]
        self.values[key] = value
        self.order.append(key)


class SlowLFU:
    """An LFU cache that searches every key for the victim: O(n) per eviction."""

    def __init__(self, capacity):
        self.capacity = capacity
        self.values, self.freq, self.last_use = {}, {}, {}
        self.tick = 0  # a counter that grows with every use, to know which use is older

    def _use(self, key):
        self.tick += 1
        self.freq[key] = self.freq.get(key, 0) + 1
        self.last_use[key] = self.tick

    def get(self, key, default=None):
        if key not in self.values:
            return default
        self._use(key)
        return self.values[key]

    def put(self, key, value):
        if key not in self.values and len(self.values) >= self.capacity:
            victim = min(self.values, key=lambda k: (self.freq[k], self.last_use[k]))
            for table in (self.values, self.freq, self.last_use):
                del table[victim]
        self.values[key] = value
        self._use(key)


class FakeClock:
    """A clock that only moves when the test says so: clock() returns the current time."""

    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def random_operations(cache, reference, seed, n_ops=3_000, n_keys=12, check=None):
    """Apply the same random gets and puts to both caches and compare every answer."""
    rng = random.Random(seed)
    for step in range(n_ops):
        key = rng.randrange(n_keys)
        if rng.random() < 0.5:
            got, expected = cache.get(key, "missing"), reference.get(key, "missing")
            assert got == expected, f"step {step}: get({key}) gave {got!r}, expected {expected!r}"
        else:
            value = rng.randrange(1000)
            cache.put(key, value)
            reference.put(key, value)
        assert len(cache) == len(reference.values), (
            f"step {step}: the cache holds {len(cache)} entries, the reference "
            f"{len(reference.values)}"
        )
        if check is not None:
            check()


# --- 1. LRUCache: your gaps -----------------------------------------------------------------------


def test_lru_classic_example():
    cache = task.LRUCache(2)
    cache.put(1, 1)
    cache.put(2, 2)
    assert cache.get(1) == 1
    cache.put(3, 3)  # full: 2 is the least recently used, because get(1) used 1
    assert cache.get(2) is None, "2 should have been evicted: it was used longest ago"
    cache.put(4, 4)  # full: now 1 is the oldest
    assert cache.get(1) is None, "1 should have been evicted"
    assert cache.get(3) == 3
    assert cache.get(4) == 4
    cache.check_links()


def test_lru_order_after_each_step():
    cache = task.LRUCache(3)
    cache.put("a", 1)
    assert cache.keys_newest_first() == ["a"], "after one put, the list holds that key only"
    cache.put("b", 2)
    cache.put("c", 3)
    assert cache.keys_newest_first() == ["c", "b", "a"]
    cache.get("a")
    assert cache.keys_newest_first() == ["a", "c", "b"], "a get() must move the key to the front"
    cache.put("d", 4)
    assert cache.keys_newest_first() == ["d", "a", "c"], "b was the oldest and should be gone"
    assert "b" not in cache, "an evicted key must leave the dict too, not only the list"
    cache.check_links()


def test_lru_update_existing_key():
    cache = task.LRUCache(2)
    cache.put("a", 1)
    cache.put("b", 2)
    cache.put("a", 10)  # an update: no new entry, and a becomes the newest
    assert len(cache) == 2
    assert cache.keys_newest_first() == ["a", "b"]
    cache.put("c", 3)  # b is the oldest now
    assert cache.get("b") is None
    assert cache.get("a") == 10, "the update must keep the new value"
    cache.check_links()


def test_lru_capacity_one_and_bad_capacity():
    cache = task.LRUCache(1)
    for i in range(5):
        cache.put(i, i * i)
        assert cache.keys_newest_first() == [i]
        cache.check_links()
    assert cache.get(4) == 16
    assert cache.get(3) is None
    with pytest.raises(ValueError):
        task.LRUCache(0)


def test_lru_counts_hits_misses_evictions():
    cache = task.LRUCache(2)
    for key in ["x", "y", "x", "z", "y", "x"]:
        if cache.get(key) is None:
            cache.put(key, key.upper())
    # x miss, y miss, x hit, z miss (evicts y), y miss (evicts x), x miss (evicts z)
    assert (cache.hits, cache.misses, cache.evictions) == (1, 5, 3), (
        f"hits {cache.hits}, misses {cache.misses}, evictions {cache.evictions}; "
        "expected 1, 5, 3: does _evict_oldest() add 1 to self.evictions?"
    )
    assert cache.get("nothing", "default") == "default"


def test_lru_matches_slow_reference_on_random_operations():
    for seed, capacity in [(1, 1), (2, 3), (3, 5), (4, 11)]:
        cache = task.LRUCache(capacity)
        random_operations(cache, SlowLRU(capacity), seed, check=cache.check_links)


def test_lru_is_constant_time():
    n = 50_000
    cache = task.LRUCache(n)
    start = time.perf_counter()
    for i in range(n):  # fill it
        cache.put(i, i)
    for i in range(n):  # every get moves a node from the far end to the front
        cache.get(i)
    for i in range(n, n + 50_000):  # every put evicts
        cache.put(i, i)
    elapsed = time.perf_counter() - start
    assert len(cache) == n
    assert elapsed < 3.0, (
        f"150,000 operations took {elapsed:.1f} s: each one should take about a microsecond. "
        "Does a helper walk the list?"
    )


# --- 2. OrderedDictLRU (ready) --------------------------------------------------------------------


def test_ordered_dict_lru_matches_slow_reference():
    for seed, capacity in [(5, 1), (6, 4), (7, 9)]:
        random_operations(task.OrderedDictLRU(capacity), SlowLRU(capacity), seed)


def test_ordered_dict_lru_matches_hand_made():
    rng = random.Random(8)
    mine, ordered = task.LRUCache(6), task.OrderedDictLRU(6)
    for _ in range(3_000):
        key = rng.randrange(15)
        if rng.random() < 0.5:
            assert mine.get(key) == ordered.get(key)
        else:
            mine.put(key, key)
            ordered.put(key, key)
    assert list(reversed(ordered.data)) == mine.keys_newest_first()


# --- 3. TTLCache (ready) --------------------------------------------------------------------------


def test_ttl_expires_exactly_at_ttl():
    clock = FakeClock()
    cache = task.TTLCache(capacity=10, ttl=60, clock=clock)
    cache.put("o1", 0.12)
    clock.now += 59.999
    assert cache.get("o1") == 0.12, "still valid a moment before 60 seconds"
    clock.now += 0.001  # exactly 60 seconds after the write
    assert cache.get("o1") is None, "gone at exactly ttl seconds"
    assert len(cache) == 0, "an expired entry that was asked for is removed"


def test_ttl_write_restarts_read_does_not():
    clock = FakeClock()
    cache = task.TTLCache(capacity=10, ttl=60, clock=clock)
    cache.put("o1", 0.12)
    clock.now += 50
    assert cache.get("o1") == 0.12  # a read at 50 s does not extend the life
    clock.now += 20  # 70 s after the write
    assert cache.get("o1") is None
    cache.put("o2", 0.30)
    clock.now += 50
    cache.put("o2", 0.31)  # a new write at 50 s: a new life of 60 s
    clock.now += 50
    assert cache.get("o2") == 0.31
    cache.put("o3", 0.5, ttl=5)  # its own, shorter time to live
    clock.now += 5
    assert cache.get("o3") is None


def test_ttl_purge_and_lru_eviction():
    clock = FakeClock()
    cache = task.TTLCache(capacity=3, ttl=10, clock=clock)
    cache.put("a", 1)
    cache.put("b", 2)
    clock.now += 6
    cache.put("c", 3)
    cache.get("a")  # a is the newest now
    cache.put("d", 4)  # full: b is the least recently used
    assert cache.get("b") is None
    clock.now += 5  # a (written at 0) has expired; c and d (written at 6) have not
    assert cache.purge_expired() == 1
    assert sorted(cache.data) == ["c", "d"]
    with pytest.raises(ValueError):
        task.TTLCache(capacity=3, ttl=0)


# --- 4. ThreadSafeLRU (ready, uses your gaps) -----------------------------------------------------


def test_thread_safe_lru_survives_eight_threads():
    cache = task.ThreadSafeLRU(50)
    errors = []

    def work(seed):
        rng = random.Random(seed)
        try:
            for _ in range(5_000):
                key = rng.randrange(200)
                if cache.get(key) is None:
                    cache.put(key, key)
        except (KeyError, AttributeError) as error:  # a crash in a thread is otherwise unseen
            errors.append(repr(error))

    threads = [threading.Thread(target=work, args=(seed,)) for seed in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert not errors, f"threads crashed: {errors[:3]}"
    cache.cache.check_links()
    assert len(cache) == 50


def test_get_or_compute_computes_once_per_miss():
    cache = task.ThreadSafeLRU(2)
    calls = []

    def compute(key):
        calls.append(key)
        return key * 2

    assert [cache.get_or_compute(k, compute) for k in [1, 1, 2, 1, 3, 2]] == [2, 2, 4, 2, 6, 4]
    assert calls == [1, 2, 3, 2], "2 was evicted by 3 (1 was used more recently), so 2 again"


# --- 5. LFUCache (ready) --------------------------------------------------------------------------


def test_lfu_classic_example():
    cache = task.LFUCache(2)
    cache.put(1, 1)
    cache.put(2, 2)
    assert cache.get(1) == 1  # 1 used twice, 2 once
    cache.put(3, 3)  # evicts 2, the least frequently used
    assert cache.get(2) is None
    assert cache.get(3) == 3  # 1 and 3 used twice each; 1's last use is older
    cache.put(4, 4)  # evicts 1: same count, least recently used
    assert cache.get(1) is None
    assert cache.get(3) == 3
    assert cache.get(4) == 4


def test_lfu_matches_slow_reference():
    for seed, capacity in [(9, 1), (10, 3), (11, 7)]:
        random_operations(task.LFUCache(capacity), SlowLFU(capacity), seed)
