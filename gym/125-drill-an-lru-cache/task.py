"""Drill: an LRU cache. Fill the three gaps marked "# YOUR CODE" (all three in part 1).

Check your lines (from the project folder, ~/orbit):

    uv run pytest gym/125-drill-an-lru-cache

Then run the whole file, to see Kenji's repeated requests served from the cache:

    uv run python gym/125-drill-an-lru-cache/task.py

What the file does:
    1. LRUCache: a cache that keeps at most `capacity` answers and, when it is full, throws out
       the one that was used longest ago. A dict finds the entry of a key in one step; a doubly
       linked list with two sentinel nodes keeps the entries in the order of their last use.
       get() and put() are ready; they use three small helpers that you write:
       _unlink() (gap 1), _push_front() (gap 2) and _evict_oldest() (gap 3).
    2. OrderedDictLRU: the same cache in eight lines, with collections.OrderedDict, which keeps
       the linked list for you (ready).
    3. TTLCache: an LRU cache whose entries also expire after `ttl` seconds. The clock is a
       setting, so that the tests can move time forward without sleeping (ready).
    4. ThreadSafeLRU: the cache of part 1 behind a lock, so that several threads can use it at
       the same time without breaking the list (ready).
    5. LFUCache: throws out the entry used the FEWEST times instead (least frequently used),
       still in constant time, with one bucket of keys per number of uses (ready).
    6. main() replays a small made-up stream of requests about orders.

Words used below:
    cache           a small, fast memory of answers already computed, so that asking again is
                    cheap. Like the sticky note with the phone numbers you dial most often.
    key, value      a cache stores pairs: the key is what you ask about (an order id), the value
                    the answer (the predicted chance that the order is late)
    hit, miss       a hit: the answer was in the cache; a miss: it was not, and had to be computed
    evict           throw an entry out of the cache to make room for a new one
    LRU             least recently used: the entry whose last use is the oldest is evicted first
    node            one box of a linked list; it holds a key, a value and two arrows (prev, next)
    doubly linked   every node points to the node before it (prev) AND to the node after it
    list            (next), so a node can be taken out from the middle in a few steps, once we
                    hold it, without walking the list
    sentinel        a dummy node at each end (head and tail) that holds no data. Because every
                    real node always has a node before and after it, no line needs an
                    "if this is the first node" special case
    O(1)            constant time: the work does not grow with the number of entries
    TTL             time to live: how many seconds an entry stays valid after it was written
    lock            an object that only one thread can hold at a time (threading.Lock); code
                    inside "with lock:" never runs in two threads at once
    thread          a line of work inside a program; several threads share the same memory
"""

import threading
import time
from collections import OrderedDict

# --- 1. The LRU cache by hand: a dict plus a doubly linked list ----------------------------------


class Node:
    """One entry of the cache: a key, its value, and arrows to its two neighbors. (Ready.)

    __slots__ fixes the four fields, which makes each node smaller in memory than a normal object.
    """

    __slots__ = ("key", "next", "prev", "value")

    def __init__(self, key=None, value=None):
        self.key = key
        self.value = value
        self.prev = None  # the node before this one (towards the newest end)
        self.next = None  # the node after this one (towards the oldest end)


class LRUCache:
    """At most `capacity` entries; when full, put() evicts the least recently used one.

    The picture, newest on the left, oldest on the right:

        head <-> [newest] <-> ... <-> [oldest] <-> tail

    head and tail are sentinels: dummy nodes that never hold data and never leave.
    self.map turns a key into its node in one step (a dict is a hash map: O(1) on average).
    get() and put() both count as a "use": they move the node to the front, right after head.

    Example, capacity 2: put(1, "a"), put(2, "b"), get(1) -> "a" (1 is now the newest),
    put(3, "c") evicts 2 (the oldest), so get(2) -> None.
    """

    def __init__(self, capacity: int):
        if capacity < 1:
            raise ValueError("capacity must be at least 1")
        self.capacity = capacity
        self.map: dict = {}  # key -> Node
        self.head = Node()  # sentinel at the newest end
        self.tail = Node()  # sentinel at the oldest end
        self.head.next = self.tail  # the empty list: head <-> tail
        self.tail.prev = self.head
        self.hits = 0  # get() found the key
        self.misses = 0  # get() did not find it
        self.evictions = 0  # entries thrown out to make room

    def _unlink(self, node: Node) -> None:
        """Take `node` out of the list, joining its two neighbors to each other.

        In:  a node that is in the list (never a sentinel). Out: nothing.
        Before:  A <-> node <-> B     After:  A <-> B
        Thanks to the sentinels, A and B always exist, even for the newest or oldest node.
        Time O(1): no walking, only two arrows change.
        """
        # YOUR CODE (gap 1, 2 lines): make the node before `node` point forward to the node
        #   after it, and the node after it point back to the node before it.
        #   (node.prev and node.next are those two neighbors.)

    def _push_front(self, node: Node) -> None:
        """Put `node` right after head: it becomes the newest entry.

        In:  a node that is NOT in the list (new, or unlinked a moment ago). Out: nothing.
        Before:  head <-> F          After:  head <-> node <-> F
        (F is the old first node, or tail if the list was empty.) Time O(1): four arrows.
        """
        # YOUR CODE (gap 2, 4 lines): set the node's own two arrows first (back to head,
        #   forward to the old first node, which is head.next), then make the old first node
        #   point back to `node`, and head point forward to `node`. Mind the order: once
        #   head.next changes, the old first node can only be reached through node.next.

    def _evict_oldest(self):
        """Throw out the least recently used entry and return its key.

        In:  nothing (the cache holds at least one entry). Out: the key that was evicted.
        The oldest entry is the node right before tail. It must leave BOTH places: the list
        and the dict. A node left in the dict but not in the list (or the other way round)
        is the classic bug of this drill. Time O(1).
        """
        # YOUR CODE (gap 3, 4 lines): the oldest node is self.tail.prev. Unlink it, delete its
        #   key from self.map (this is why every node stores its key), add 1 to
        #   self.evictions, and return the key.

    def get(self, key, default=None):
        """The value of `key`, or `default` on a miss. A hit makes the entry the newest. (Ready.)"""
        node = self.map.get(key)
        if node is None:
            self.misses += 1
            return default
        self.hits += 1
        self._unlink(node)  # a use: move the node to the front
        self._push_front(node)
        return node.value

    def put(self, key, value) -> None:
        """Store `value` under `key` as the newest entry, evicting the oldest if full. (Ready.)"""
        node = self.map.get(key)
        if node is not None:  # the key is there: new value, and it becomes the newest
            node.value = value
            self._unlink(node)
            self._push_front(node)
            return
        if len(self.map) >= self.capacity:  # full: make room first
            self._evict_oldest()
        node = Node(key, value)
        self.map[key] = node
        self._push_front(node)

    def __len__(self) -> int:
        return len(self.map)

    def __contains__(self, key) -> bool:
        """`key in cache`: a look that does NOT count as a use (the order does not change)."""
        return key in self.map

    def keys_newest_first(self) -> list:
        """The keys from the newest to the oldest, by walking the list. O(n): for tests only."""
        keys, node = [], self.head.next
        while node is not self.tail and len(keys) <= len(self.map):
            keys.append(node.key)
            node = node.next
        return keys

    def check_links(self) -> None:
        """Raise AssertionError if the list and the dict disagree. O(n): for tests only.

        Checks: every arrow forward has the matching arrow back, the list holds exactly the
        nodes of the dict, and there are never more entries than `capacity`.
        """
        assert self.head.prev is None and self.tail.next is None, "a sentinel got a neighbor"
        seen, node = 0, self.head
        while node is not self.tail:
            assert node.next is not None, "the list is cut: an arrow forward is missing"
            assert node.next.prev is node, f"the arrows around key {node.next.key!r} disagree"
            node = node.next
            if node is not self.tail:
                assert self.map.get(node.key) is node, f"key {node.key!r} is in the list only"
                seen += 1
            assert seen <= len(self.map), "the list holds more nodes than the dict"
        assert seen == len(self.map), f"the dict holds {len(self.map)} keys, the list {seen}"
        assert len(self.map) <= self.capacity, f"{len(self.map)} entries, capacity {self.capacity}"


# --- 2. The same with collections.OrderedDict -----------------------------------------------------


class OrderedDictLRU:
    """The LRU cache in a few lines. (Ready.)

    An OrderedDict is a dict that remembers the order of its keys and can reorder them in O(1):
    inside, it keeps the same kind of doubly linked list as part 1.
      move_to_end(key)       moves key to the END (here: the newest end)
      popitem(last=False)    removes and returns the FIRST pair (here: the oldest)
    """

    def __init__(self, capacity: int):
        if capacity < 1:
            raise ValueError("capacity must be at least 1")
        self.capacity = capacity
        self.data: OrderedDict = OrderedDict()

    def get(self, key, default=None):
        if key not in self.data:
            return default
        self.data.move_to_end(key)  # a use: now the newest
        return self.data[key]

    def put(self, key, value) -> None:
        if key in self.data:
            self.data.move_to_end(key)
        self.data[key] = value  # a new key goes to the end, the newest place
        if len(self.data) > self.capacity:
            self.data.popitem(last=False)  # evict the oldest

    def __len__(self) -> int:
        return len(self.data)


# --- 3. Entries that expire: time to live ---------------------------------------------------------


class TTLCache:
    """An LRU cache whose entries also expire `ttl` seconds after they were written. (Ready.)

    clock is a function that returns the current time in seconds. By default it is
    time.monotonic (a clock that never jumps back, unlike the wall clock when it is corrected).
    The tests pass a fake clock that they move forward by hand: no test ever sleeps.

    An entry written at time t is valid while clock() < t + ttl; from t + ttl on it is gone.
    Expiry is lazy: an expired entry is removed when someone asks for it (or when it is the
    oldest and room is needed). purge_expired() removes all expired entries at once, in O(n).
    """

    def __init__(self, capacity: int, ttl: float, clock=time.monotonic):
        if capacity < 1 or ttl <= 0:
            raise ValueError("capacity must be at least 1 and ttl above 0")
        self.capacity = capacity
        self.ttl = ttl
        self.clock = clock
        self.data: OrderedDict = OrderedDict()  # key -> (value, expires_at), oldest first

    def get(self, key, default=None):
        item = self.data.get(key)
        if item is None:
            return default
        value, expires_at = item
        if self.clock() >= expires_at:  # too old: forget it, and answer as a miss
            del self.data[key]
            return default
        self.data.move_to_end(key)  # a use (it does NOT extend the time to live)
        return value

    def put(self, key, value, ttl: float | None = None) -> None:
        """Write the entry; a write starts a new time to live (`ttl` here overrides the default)."""
        expires_at = self.clock() + (self.ttl if ttl is None else ttl)
        if key in self.data:
            self.data.move_to_end(key)
        self.data[key] = (value, expires_at)
        if len(self.data) > self.capacity:
            self.data.popitem(last=False)

    def purge_expired(self) -> int:
        """Remove every expired entry; return how many. O(n): run it now and then, not per call."""
        now = self.clock()
        old = [key for key, (_, expires_at) in self.data.items() if now >= expires_at]
        for key in old:
            del self.data[key]
        return len(old)

    def __len__(self) -> int:
        return len(self.data)


# --- 4. Several threads: a lock around every operation --------------------------------------------


class ThreadSafeLRU:
    """The LRU cache of part 1, safe to use from several threads at once. (Ready.)

    Why get() needs the lock too: a hit MOVES the node (unlink + push to front), so get() writes
    to the list as much as put() does. Two threads moving nodes at the same moment can leave
    arrows that point the wrong way, or evict the same node twice (a KeyError).
    """

    def __init__(self, capacity: int):
        self.cache = LRUCache(capacity)
        self.lock = threading.Lock()

    def get(self, key, default=None):
        with self.lock:  # only one thread at a time inside
            return self.cache.get(key, default)

    def put(self, key, value) -> None:
        with self.lock:
            self.cache.put(key, value)

    def get_or_compute(self, key, compute):
        """The value of `key`; on a miss, compute(key) is called and its answer stored.

        compute() runs OUTSIDE the lock, so a slow computation does not block other threads.
        The price: two threads that miss the same key at the same moment may both compute it
        (functools.lru_cache behaves the same way, as its documentation says).
        """
        missing = object()  # a marker that no stored value can be equal to
        value = self.get(key, missing)
        if value is missing:
            value = compute(key)
            self.put(key, value)
        return value

    def __len__(self) -> int:
        with self.lock:
            return len(self.cache)


# --- 5. LFU: evict the least frequently used, in O(1) ---------------------------------------------


class LFUCache:
    """At most `capacity` entries; when full, evict the entry with the fewest uses. (Ready.)

    Among entries with the same, smallest number of uses, the least recently used one goes.

    The O(1) trick: frequency buckets.
      self.values[key]   -> the value
      self.freq[key]     -> how many times the key was used (put and get both count)
      self.buckets[f]    -> an OrderedDict of the keys used exactly f times, oldest use first
      self.min_freq      -> the smallest f that has a key; its bucket's first key is the victim
    A use moves the key from bucket f to bucket f + 1. If bucket f is now empty and f was
    min_freq, min_freq becomes f + 1. A brand-new key has f = 1, so min_freq becomes 1.
    """

    def __init__(self, capacity: int):
        if capacity < 1:
            raise ValueError("capacity must be at least 1")
        self.capacity = capacity
        self.values: dict = {}
        self.freq: dict = {}
        self.buckets: dict = {}  # f -> OrderedDict of keys (the values are not used)
        self.min_freq = 0

    def _touch(self, key) -> None:
        """Count one more use of `key`: move it from its bucket to the next one."""
        f = self.freq[key]
        del self.buckets[f][key]
        if not self.buckets[f]:  # the bucket is empty now: drop it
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

    def put(self, key, value) -> None:
        if key in self.values:
            self.values[key] = value
            self._touch(key)
            return
        if len(self.values) >= self.capacity:  # evict: the oldest key of the lowest bucket
            victim, _ = self.buckets[self.min_freq].popitem(last=False)
            if not self.buckets[self.min_freq]:
                del self.buckets[self.min_freq]
            del self.values[victim]
            del self.freq[victim]
        self.values[key] = value
        self.freq[key] = 1
        self.buckets.setdefault(1, OrderedDict())[key] = None
        self.min_freq = 1

    def __len__(self) -> int:
        return len(self.values)


# --- 6. Kenji's requests --------------------------------------------------------------------------


def main() -> None:
    """Replay made-up requests for the late-delivery chance of a few orders through the cache."""
    calls = []

    def predict(order_id):
        """Stands in for the real model: records each call, so we can count the work saved."""
        calls.append(order_id)
        return round(0.05 + 0.01 * (sum(map(ord, order_id)) % 20), 2)

    cache = LRUCache(capacity=3)
    requests = ["o1", "o2", "o1", "o3", "o1", "o4", "o2", "o1", "o4", "o4"]
    for order_id in requests:
        value = cache.get(order_id)
        if value is None:  # a miss: compute, then remember
            value = predict(order_id)
            cache.put(order_id, value)
        print(f"  {order_id}: {value:.2f}   cache, newest first: {cache.keys_newest_first()}")
    print(
        f"{len(requests)} requests, {cache.hits} hits, {cache.misses} misses, "
        f"{cache.evictions} evictions; the model ran {len(calls)} times"
    )

    clock_now = [0.0]  # a fake clock: a list, so that the lambda below sees changes
    ttl_cache = TTLCache(capacity=10, ttl=60, clock=lambda: clock_now[0])
    ttl_cache.put("o1", 0.12)
    clock_now[0] = 59.9
    print(f"TTL 60 s: at 59.9 s o1 is {ttl_cache.get('o1')}", end="")
    clock_now[0] = 60.0
    print(f"; at 60.0 s o1 is {ttl_cache.get('o1')}")

    lfu = LFUCache(capacity=2)
    lfu.put("o1", 0.12)
    lfu.get("o1")
    lfu.get("o1")
    lfu.put("o2", 0.30)
    lfu.put("o3", 0.07)  # full: o2 (1 use) goes, not o1 (3 uses)
    print(f"LFU: o1 {lfu.get('o1')}, o2 {lfu.get('o2')}, o3 {lfu.get('o3')}")


if __name__ == "__main__":
    main()
