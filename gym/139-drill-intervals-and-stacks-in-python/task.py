"""Drill: intervals and stacks in Python. Fill the five gaps marked "# YOUR CODE".

Check your lines (from the project folder, ~/orbit):

    uv run pytest gym/139-drill-intervals-and-stacks-in-python

Then run the whole file, to see Leo's made-up support shifts and the assistant's replies:

    uv run python gym/139-drill-intervals-and-stacks-in-python/task.py

What the file does:
    1. Intervals. merge_intervals() melts overlapping intervals into one: sort by start, then
       one sweep (gap 1). insert_interval() puts a new interval into a sorted list (ready), and
       uncovered() finds the holes between merged intervals (ready).
    2. min_rooms(): the largest number of meetings (or shifts) going on at the same moment, which
       is the number of rooms (or desks) needed: a sweep over +1 and -1 events (gap 2).
    3. intersect(): the common parts of two sorted lists of intervals, with two pointers (gap 3).
    4. Cousins that interviews ask in the same breath (all ready): sessionize() cuts a stream of
       moments into visits, missing_ranges() finds the holes in a sequence of numbers,
       rotate() and is_rotation() turn a text around, merge_sorted() merges two sorted lists.
    5. Stacks. is_balanced() checks that every bracket is closed by the right partner, in the
       right order (gap 4). missing_closers() says which brackets a reply that was cut off in the
       middle still owes, ignoring brackets inside quoted text (ready).
    6. days_until_bigger(): for each day, how many days until a bigger value, with a stack whose
       values only go down (a monotonic stack) (gap 5).
    7. main() runs everything on Leo's cases.

Words used below:
    interval        a stretch with a start and an end, written (start, end): a shift from 08:00 to
                    14:00 is ("08:00", "14:00"). Texts like "08:00" sort in time order, so the
                    functions work on them as on numbers.
    closed          [start, end]: both ends belong to the interval. Two closed intervals that
                    touch, (1, 3) and (3, 5), share the point 3, so they overlap and are merged.
    half-open       [start, end): the start belongs, the end does not. A meeting that ends at
                    10:00 and one that starts at 10:00 do not overlap: one room is enough.
    sweep           walking once through events sorted by time, keeping a running count
    two pointers    two positions, one in each list, each moving only forward
    stack           a pile: you add on top (push, list.append) and take from the top
                    (pop, list.pop()). The last thing put on is the first to come off.
    monotonic stack a stack whose values, from bottom to top, only go one way (here: down)
"""

# --- 1. Merge, insert, and the holes in between ---------------------------------------------------


def merge_intervals(intervals) -> list[tuple]:
    """Melt overlapping intervals into the fewest intervals that cover the same points.

    In:  (start, end) pairs with start <= end, in any order. Intervals are CLOSED: two that touch,
         such as (1, 3) and (3, 5), share the point 3 and are merged.
    Out: a new list of (start, end) tuples, sorted by start, none overlapping or touching.
    Example: [(8, 10), (1, 3), (2, 6), (15, 18), (6, 7)] -> [(1, 7), (8, 10), (15, 18)].
    Time O(n log n) for the sort, then O(n) for the sweep; extra memory O(n) for the answer.
    """
    merged = []
    # YOUR CODE (gap 1, about 5 lines): walk through sorted(intervals) (sorted by start; tuples
    #   compare their first item first). For each (start, end): if merged is not empty and start
    #   <= the end of the LAST merged interval, it overlaps or touches: replace the last one by
    #   (its start, max(its end, end)) (max, because a long interval can swallow a short one).
    #   Otherwise it starts after everything so far has ended: append (start, end).
    return merged


def insert_interval(intervals, new) -> list[tuple]:
    """Insert one interval into a sorted list of intervals that do not overlap, merging as needed.
    (Ready.)

    In:  intervals, sorted by start, none overlapping or touching (what merge_intervals returns);
         new, one (start, end) pair. Out: a new list with the same properties.
    Example: [(1, 2), (3, 5), (6, 7), (8, 10), (12, 16)] with (4, 8) -> [(1, 2), (3, 10), (12, 16)].
    Time O(n): the list is already sorted, so there is no need to sort again. (bisect could find
    the first overlapping interval in O(log n), but building the new list still costs O(n).)
    """
    start, end = new
    out = []
    i, n = 0, len(intervals)
    # Phase 1: the intervals that end before the new one starts stay as they are.
    while i < n and intervals[i][1] < start:
        out.append(intervals[i])
        i += 1
    # Phase 2: the intervals that overlap or touch the new one are melted into it.
    while i < n and intervals[i][0] <= end:
        start = min(start, intervals[i][0])
        end = max(end, intervals[i][1])
        i += 1
    out.append((start, end))
    # Phase 3: the intervals that start after the new one ends stay as they are.
    out.extend(intervals[i:])
    return out


def uncovered(intervals, day_start, day_end) -> list[tuple]:
    """The holes: the parts of [day_start, day_end] that no interval covers. (Ready.)

    Merge first, then the holes are the stretches between one merged interval's end and the
    next one's start. Example: shifts [("00:00", "06:00"), ("08:00", "23:00")] on the day
    ("00:00", "24:00") -> [("06:00", "08:00"), ("23:00", "24:00")].
    """
    holes = []
    edge = day_start  # everything before `edge` is covered (or is before the day)
    for start, end in merge_intervals(intervals):
        if start > edge:
            holes.append((edge, min(start, day_end)))
        edge = max(edge, end)
    if edge < day_end:
        holes.append((edge, day_end))
    return [(a, b) for a, b in holes if a < b]


# --- 2. How many at the same moment: the sweep line ----------------------------------------------


def min_rooms(meetings) -> int:
    """The largest number of meetings going on at the same moment = the rooms needed.

    In:  (start, end) pairs with start < end, HALF-OPEN [start, end): a meeting that ends at 10
         frees its room for a meeting that starts at 10. Out: a whole number, 0 for no meetings.
    Example: [(0, 30), (5, 10), (15, 20)] -> 2; [(9, 10), (10, 11)] -> 1.
    Time O(n log n) for sorting 2n events; extra memory O(n).
    """
    # YOUR CODE (gap 2, about 9 lines): make a list `events` with two events for each meeting,
    #   (start, +1) and (end, -1), and sort it. Tuples compare the time first, and at the same
    #   time -1 comes before +1: a room is freed before the next meeting takes it, which is
    #   exactly the half-open rule. Then walk through the events with a running count `busy`
    #   (add each change) and keep the largest value it reaches. Return that largest value.
    return 0


# --- 3. The common parts of two lists: two pointers -----------------------------------------------


def intersect(a, b) -> list[tuple]:
    """The intervals where both lists are covered.

    In:  two lists of CLOSED intervals, each sorted by start, and inside each list no two
         intervals overlap or touch. Out: the common parts, sorted, as (start, end) tuples.
    Example: a = [(0, 2), (5, 10), (13, 23), (24, 25)], b = [(1, 5), (8, 12), (15, 24), (25, 26)]
             -> [(1, 2), (5, 5), (8, 10), (15, 23), (24, 24), (25, 25)].
    Time O(m + n): each step moves one pointer forward, and never back.
    """
    out = []
    # YOUR CODE (gap 3, about 10 lines): start two pointers, i = j = 0 (i walks through a, j
    #   through b). While i < len(a) and j < len(b): the common part of a[i] and b[j] runs from
    #   the LATER start, max(a[i][0], b[j][0]), to the EARLIER end, min(a[i][1], b[j][1]).
    #   If that start <= that end, append it. Then move the pointer of the interval that ends
    #   FIRST (it cannot meet anything further in the other list); when both end together,
    #   moving either one is fine.
    return out


# --- 4. Cousins: sessions, missing numbers, rotations, merging sorted lists (all ready) -------


def sessionize(moments, gap) -> list[tuple]:
    """Cut one person's moments into sessions: a new session starts after MORE than `gap` of
    silence. (Ready.) Out: (first moment, last moment) of each session, in time order.

    The same idea as merge_intervals, with each moment as a tiny interval stretched by `gap`.
    Example, minutes: [0, 5, 50, 52, 120] with gap 30 -> [(0, 5), (50, 52), (120, 120)].
    Time O(n log n) because of the sort; O(n) if the moments arrive sorted.
    """
    sessions = []
    for moment in sorted(moments):
        if sessions and moment - sessions[-1][1] <= gap:
            sessions[-1] = (sessions[-1][0], moment)  # still the same session: stretch its end
        else:
            sessions.append((moment, moment))  # silence longer than gap: a new session
    return sessions


def missing_ranges(numbers, lo, hi) -> list[tuple]:
    """The runs of whole numbers from lo to hi (both included) that are missing. (Ready.)

    In:  numbers sorted, between lo and hi, repeats allowed. Out: (first, last) of each missing
         run. Example: [1001, 1002, 1003, 1007, 1008, 1012] from 1001 to 1012
         -> [(1004, 1006), (1009, 1011)]. Time O(n), memory O(1) besides the answer.
    """
    gaps = []
    expected = lo  # the smallest number we have not seen yet
    for x in numbers:
        if x > expected:
            gaps.append((expected, x - 1))  # everything from expected up to x - 1 is missing
        expected = max(expected, x + 1)  # max: a repeated number must not move expected back
    if expected <= hi:
        gaps.append((expected, hi))  # the missing tail
    return gaps


def rotate(text: str, k: int) -> str:
    """Turn a text k places to the right: rotate("abcdef", 2) -> "efabcd". (Ready.)

    k may be bigger than the length or negative (to the left): k % len(text) brings it back
    into 0 .. len - 1. Time and memory O(n): Python texts cannot change, so a new one is built.
    """
    if not text:
        return text
    k %= len(text)
    return text[len(text) - k :] + text[: len(text) - k]


def is_rotation(a: str, b: str) -> bool:
    """True if b is a rotated a: is_rotation("waterbottle", "erbottlewat") -> True. (Ready.)

    Every rotation of a is a piece of a + a ("waterbottlewaterbottle" holds "erbottlewat"), so
    check the lengths, then look for b inside a + a. Time O(n) in practice, memory O(n).
    """
    return len(a) == len(b) and b in a + a


def merge_sorted(a, b) -> list:
    """Merge two sorted lists into one sorted list. (Ready.) Time O(m + n), two pointers.

    At a tie the value from a goes first, so equal values keep their order (a stable merge).
    For many sorted lists at once, heapq.merge(*lists) does the same with a heap.
    """
    i = j = 0
    out = []
    while i < len(a) and j < len(b):
        if b[j] < a[i]:
            out.append(b[j])
            j += 1
        else:
            out.append(a[i])
            i += 1
    out.extend(a[i:])  # one of the two lists is used up; the rest of the other is sorted
    out.extend(b[j:])
    return out


# --- 5. Stacks: brackets ----------------------------------------------------------------------------

PAIRS = {")": "(", "]": "[", "}": "{"}  # each closer, and the opener it must close
OPENERS = set(PAIRS.values())  # {"(", "[", "{"}
CLOSER_OF = {opener: closer for closer, opener in PAIRS.items()}  # {"(": ")", ...}


def is_balanced(text: str) -> bool:
    """True if every bracket ( [ { in text is closed by its partner, in the right order.

    Characters that are not brackets are ignored. Examples: "f(a[1], {b})" -> True;
    "(]" -> False (wrong partner); "([)]" -> False (wrong order); "((" -> False (never closed);
    "" -> True. Time O(n), memory O(n) in the worst case (a text of only openers).
    """
    # YOUR CODE (gap 4, about 8 lines): start an empty list `stack`: the openers that wait for
    #   their closer, the newest on top (at the end). For each character: an opener goes on the
    #   stack. A closer must meet its partner on top: take top = stack.pop() if stack else None,
    #   and if top is not PAIRS[ch], return False at once. Other characters are skipped. At
    #   the end, the text is balanced only if nothing is left waiting: return not stack.
    return False


def missing_closers(text: str):
    """What a reply cut off in the middle still owes: the closing characters, newest first.
    (Ready.)

    Brackets inside quoted text ("smile :)") do not count, and \\" inside quotes is a quote
    character, not the end of the text. Returns "" if nothing is open, the missing closers
    (with '"' first if the cut fell inside quoted text), or None if a closer does not match:
    then the reply is broken, not only cut. Example: '{"items": [1, 2' -> ']}'.
    This tells you THAT and WHERE a reply was cut; it does not make it valid JSON ('{"a": 1,'
    plus '}' is still broken). Ask again instead of patching the text.
    """
    stack = []
    in_quotes = escaped = False
    for ch in text:
        if in_quotes:  # inside quoted text only \ and " matter
            if escaped:
                escaped = False  # this character was escaped by the \ before it
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_quotes = False
            continue
        if ch == '"':
            in_quotes = True
        elif ch in OPENERS:
            stack.append(ch)
        elif ch in PAIRS:
            top = stack.pop() if stack else None  # the newest opener, or None if nothing is open
            if top != PAIRS[ch]:
                return None  # a closer with no partner, or the wrong one: broken
    owed = "".join(CLOSER_OF[opener] for opener in reversed(stack))
    return ('"' if in_quotes else "") + owed


# --- 6. A monotonic stack: how long until something bigger ------------------------------------


def days_until_bigger(values) -> list[int]:
    """For each position, how many steps until a strictly bigger value; 0 if none comes.

    Example, daily sales [120, 90, 95, 130, 80, 85, 140] -> [3, 1, 1, 3, 1, 1, 0]: after the
    day of 120, the first bigger day (130) comes 3 days later.
    Time O(n): each position is pushed once and popped at most once. Memory O(n).
    """
    answer = [0] * len(values)
    # YOUR CODE (gap 5, about 6 lines): start an empty list `stack`: the positions still waiting
    #   for a bigger value (their values go DOWN from bottom to top). For i, value in
    #   enumerate(values): while the stack is not empty and the value at the position on top
    #   is smaller than value, that position has found its first bigger value: pop it (call it
    #   j) and set answer[j] = i - j. Then push i.
    #   Positions left on the stack at the end never see a bigger value: they keep 0.
    return answer


# --- 7. Leo's cases -------------------------------------------------------------------------------------


def main() -> None:
    """Print every function's answer on Leo's made-up Sunday of support shifts."""
    shifts = {  # made-up shifts of Leo's team on Sunday, half-open [start, end)
        "Davi": ("00:00", "06:00"),
        "Ana": ("08:00", "14:00"),
        "Eva": ("12:30", "15:00"),
        "Bruno": ("13:00", "19:00"),
        "Carla": ("19:00", "23:00"),
    }
    print("Leo's Sunday:", ", ".join(f"{n} {s}-{e}" for n, (s, e) in shifts.items()))
    covered = merge_intervals(shifts.values())
    print(f"  covered (merged):  {covered}")
    print(f"  nobody on chat:    {uncovered(shifts.values(), '00:00', '24:00')}")
    print(f"  desks needed:      {min_rooms(shifts.values())}")
    print(f"  with Fabio 05:00-09:00 inserted: {insert_interval(covered, ('05:00', '09:00'))}")
    ana_free = [("09:00", "11:00"), ("15:00", "17:00")]
    bruno_free = [("10:00", "12:00"), ("16:30", "18:00")]
    print(f"  Ana and Bruno both free for training: {intersect(ana_free, bruno_free)}")

    print("cousins")
    print(
        f"  one customer's chat messages (minute of the day) into sessions, gap 30: "
        f"{sessionize([600, 605, 650, 652, 720, 721], 30)}"
    )
    tickets = [1001, 1002, 1003, 1007, 1008, 1012]
    print(f"  ticket numbers missing from 1001 to 1012: {missing_ranges(tickets, 1001, 1012)}")
    print(
        f"  rotate('abcdef', 2) = {rotate('abcdef', 2)!r}; "
        f"is_rotation('waterbottle', 'erbottlewat') = {is_rotation('waterbottle', 'erbottlewat')}"
    )
    print(f"  merge_sorted([1, 4, 9], [2, 3, 10]) = {merge_sorted([1, 4, 9], [2, 3, 10])}")

    print("the assistant's replies")
    replies = [
        '{"order_id": "OR-12345", "items": [1, 2]}',
        '{"order_id": "OR-12345", "items": [1, 2',
        '{"note": "we are sorry :)", "refund": true}',
        "Refund (if paid] soon",
    ]
    for reply in replies:
        print(f"  {reply:<46} balanced: {is_balanced(reply)!s:<5} owes: {missing_closers(reply)!r}")

    sales = [120, 90, 95, 130, 80, 85, 140]
    print(f"days until a bigger day, for {sales}: {days_until_bigger(sales)}")


if __name__ == "__main__":
    main()
