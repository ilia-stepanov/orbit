"""Transactions and isolation: two connections to the shop's database step on each other.

How to run it, from the project folder (~/orbit), with the database container running
(`docker compose -f infra/docker-compose.yml up -d`) and the shop loaded:

    uv run python labs/015-transactions-and-isolation/two_connections.py             # scenes 1-7
    uv run python labs/015-transactions-and-isolation/two_connections.py --scene 4   # one scene
    uv run python labs/015-transactions-and-isolation/two_connections.py --race      # the race

The seven scenes take about 10 seconds together; the race about 15 seconds.

What this script does:
    1. It creates a small schema of its own, `lab015` (a schema is a folder of tables inside a
       database), with two tables made from the shop's real data: `stock` (how many units of
       the two best-selling products are left) and `vouchers` (apology vouchers given to
       customers, with a budget of at most 100 reais in total). The shop's nine tables are only
       read, never changed.
    2. It opens two connections, A and B, as if two people used the shop at the same moment,
       and a third one, W (the watcher), that only looks at what the other two are doing.
    3. It plays seven scenes. In each, A and B send their commands in a fixed order, and the
       script prints every command and what it returned, so you can see what each connection
       sees at each moment:
          1. dirty read: can B see what A has changed but not committed?
          2. non-repeatable read: B reads the same row twice; A changes it in between
          3. phantom read: B counts rows twice; A adds a row in between
          4. lost update: A and B both sell one unit; one sale disappears
          5. two more cures for the lost update: SELECT ... FOR UPDATE, and a retry
          6. write skew: both check the voucher budget, both give a voucher, the budget breaks
          7. deadlock: A waits for B, B waits for A
       Scenes 1-3 run at two isolation levels side by side, to show what each level prevents.
    4. With --race, four connections sell 100 units each of the same product at the same time,
       in four different ways, and the script counts the sales that got lost.
    5. At the end it deletes the schema `lab015` again (unless you add --keep).

Words used below:
    transaction      a group of commands that the database carries out all together or not
                     at all. It starts with BEGIN and ends with COMMIT (save it, and show it to
                     everyone) or ROLLBACK (throw it all away).
    autocommit       a connection mode in which every command outside BEGIN ... COMMIT is a
                     transaction of its own, committed at once. All our connections use it, so
                     that the BEGIN and COMMIT you see printed are exactly what is sent.
    isolation level  how much a transaction is protected from the changes of transactions that
                     run at the same time: READ UNCOMMITTED, READ COMMITTED (PostgreSQL's
                     default), REPEATABLE READ, SERIALIZABLE
    snapshot         the picture of the data that a command or a transaction reads from: all
                     the changes that were committed when the picture was taken, nothing later
    row version      PostgreSQL never overwrites a row in place: an UPDATE writes a new version
                     of the row and marks the old one as replaced. A reader whose snapshot is
                     older still reads the old version. This is called MVCC (multi-version
                     concurrency control). `xmin` is the number of the transaction that wrote
                     a version, and `ctid` the place of the version in the table's file.
    lock             a mark that says "this row is mine until I commit". A second writer of
                     the same row must wait until the first one commits or rolls back.
    deadlock         two transactions that each wait for a lock the other one holds: neither
                     can ever go on, so the database stops one of them
    SQLSTATE         a five-character code that names an error, the same in every PostgreSQL:
                     40001 = serialization failure, 40P01 = deadlock detected
    thread           a second line of work inside the same program. A connection that waits
                     for a lock cannot do anything else, so we let it wait in a thread while
                     the main program goes on with the other connection.
"""

import argparse
import statistics
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import psycopg
from psycopg import errors

from orbit.data.shop_db import connect

SCHEMA = "lab015"  # the schema (folder of tables) this lab works in; deleted at the end

# The four isolation levels, as PostgreSQL spells them after BEGIN ISOLATION LEVEL.
LEVELS = ("READ UNCOMMITTED", "READ COMMITTED", "REPEATABLE READ", "SERIALIZABLE")

# What each level prevents IN POSTGRESQL, from the PostgreSQL 19 documentation, table 13.1
# ("Transaction Isolation"). True = this problem cannot happen at this level. Two cells differ
# from the SQL standard, which only says what must NOT happen and allows more protection:
#   - READ UNCOMMITTED behaves exactly like READ COMMITTED, so dirty reads never happen;
#   - REPEATABLE READ also prevents phantom reads.
# The lost update is not in that table; we add it, because it is the one that loses money.
# At REPEATABLE READ PostgreSQL does not let it happen silently: the second writer gets an
# error (scene 5).
PREVENTS = {
    "READ UNCOMMITTED": {"dirty read": True, "non-repeatable read": False, "phantom read": False,
                         "lost update": False, "write skew": False},
    "READ COMMITTED": {"dirty read": True, "non-repeatable read": False, "phantom read": False,
                       "lost update": False, "write skew": False},
    "REPEATABLE READ": {"dirty read": True, "non-repeatable read": True, "phantom read": True,
                        "lost update": True, "write skew": False},
    "SERIALIZABLE": {"dirty read": True, "non-repeatable read": True, "phantom read": True,
                     "lost update": True, "write skew": True},
}  # fmt: skip

# Errors after which the whole transaction should simply be tried again: nothing was saved,
# and the same work may succeed a moment later.
RETRYABLE_SQLSTATES = {"40001", "40P01"}  # serialization failure, deadlock detected

BUDGET = 100  # the voucher rule of scene 6: all vouchers together at most 100 reais
START_UNITS = 10  # units in stock of each product at the start of every scene

# How long A keeps its transaction open while B waits for a lock, in seconds. This is a
# setting of the script, not a measurement: B waits as long as A takes to commit.
HOLD = 1.0


# ---------------------------------------------------------------------------------------------
# Small helpers: the BEGIN command, retries, and printing.
# ---------------------------------------------------------------------------------------------


def begin_sql(level: str) -> str:
    """Return the command that starts a transaction at `level`, e.g. 'BEGIN ISOLATION LEVEL
    REPEATABLE READ'. Refuses a name that is not one of the four levels, so that a typo fails
    here instead of being sent to the database."""
    if level not in LEVELS:
        raise ValueError(f"unknown isolation level: {level!r}")
    return f"BEGIN ISOLATION LEVEL {level}"


def is_retryable(error: Exception) -> bool:
    """True if `error` says "try the whole transaction again" (SQLSTATE 40001 or 40P01)."""
    return getattr(error, "sqlstate", None) in RETRYABLE_SQLSTATES


def with_retry(work, attempts: int = 10):
    """Run `work()` (a function that does one whole transaction) until it succeeds.

    Goes in: `work`, which must start with BEGIN and end with COMMIT, and roll back itself if
    it fails; the most attempts allowed. Comes out: (what `work` returned, number of retries).
    Only serialization failures and deadlocks are retried; any other error is raised at once,
    because trying the same thing again would fail again (the idea of 'A client that survives
    errors').
    """
    for attempt in range(attempts):
        try:
            return work(), attempt
        except psycopg.Error as error:
            if not is_retryable(error) or attempt == attempts - 1:
                raise
    raise AssertionError("not reached")


def short_error(error: psycopg.Error) -> str:
    """The error's code and its first line, e.g. '40P01 deadlock detected'."""
    return f"{error.sqlstate} {error.diag.message_primary}"


class Printer:
    """Prints what each connection does, A on the left, B further right, W in brackets.

    The time since the scene started is printed in front of every line, so that you can see
    who waited and for how long.
    """

    def __init__(self):
        self.started = time.perf_counter()
        self.lock = threading.Lock()  # two threads may print at the same moment

    def restart(self):
        """Set the scene clock back to 0."""
        self.started = time.perf_counter()

    def say(self, who: str, text: str):
        """Print one line for connection `who` ('A', 'B' or 'W')."""
        indent = {"A": "", "B": " " * 8, "W": " " * 4}[who]
        seconds = time.perf_counter() - self.started
        with self.lock:
            print(f"  {seconds:5.2f}s  {indent}{who} | {text}", flush=True)


OUT = Printer()


# ---------------------------------------------------------------------------------------------
# Connections, and sending one command.
# ---------------------------------------------------------------------------------------------


def open_connection(name: str, schema: str = SCHEMA) -> psycopg.Connection:
    """Open one connection to the shop's database for this lab.

    autocommit=True    no hidden BEGIN: we send BEGIN and COMMIT ourselves
    options            '-c search_path=lab015' makes the lab's tables the default, so that
                       the SQL can say `stock` instead of `lab015.stock`; the shop's tables
                       are reached as public.orders and so on (public is the default schema)
    application_name   the name PostgreSQL shows for this connection in pg_stat_activity
                       (its list of connections), so the watcher can tell A from B
    """
    return connect(
        autocommit=True,
        options=f"-c search_path={schema}",
        application_name=f"lab015-{name}",
    )


def with_values(sql: str, params=None) -> str:
    """The command as it is printed: each %s placeholder replaced by its value.

    Example: with_values("... units = %s ...", [9]) gives "... units = 9 ...". (The command
    itself is sent with the values apart, which is how psycopg keeps them safe.)
    """
    return sql if params is None else sql.replace("%s", "{}").format(*map(repr, params))


def run(conn: psycopg.Connection, who: str, sql: str, params=None, note: str = ""):
    """Send one command on `conn`, print it with its result, and return the rows (or None).

    If the database refuses the command, the error is printed and raised again, so that the
    scene can react to it.
    """
    shown = with_values(sql, params)
    try:
        cur = conn.execute(sql, params)
        rows = cur.fetchall() if cur.description else None  # description: the command returns rows
    except psycopg.Error as error:
        OUT.say(who, f"{shown}   -> ERROR {short_error(error)}")
        raise
    result = ""
    if rows is not None:
        result = "   -> " + ", ".join(str(row[0] if len(row) == 1 else row) for row in rows)
    OUT.say(who, f"{shown}{result}{'   ' + note if note else ''}")
    return rows


class Waiting:
    """Send one command in a thread, because it may have to wait for a lock.

    Use: `w = Waiting(conn, "B", sql)`; the main program goes on (for example, A commits);
    then `w.result()` waits for the command to finish and returns its rows, or raises its error.
    `w.seconds` is how long the command took, waiting included.
    """

    _pool = ThreadPoolExecutor(max_workers=4)  # threads shared by all waiting commands

    def __init__(self, conn, who, sql, params=None):
        self.seconds = None  # how long the command took, waiting included
        self.ended = None  # the clock (time.perf_counter) when it finished
        OUT.say(who, f"{with_values(sql, params)}   (sent; may have to wait)")
        self._future = self._pool.submit(self._go, conn, who, sql, params)

    def _go(self, conn, who, sql, params):
        started = time.perf_counter()
        try:
            return run(conn, who, sql, params, note="(finished)")
        finally:
            self.ended = time.perf_counter()
            self.seconds = self.ended - started

    def done(self) -> bool:
        """True if the command has already finished."""
        return self._future.done()

    def result(self):
        """Wait until the command finishes; return its rows or raise its error."""
        return self._future.result(timeout=30)


def show_waits(watcher: psycopg.Connection, *conns: psycopg.Connection):
    """Ask PostgreSQL what the given connections are doing, and print who waits for whom.

    pg_stat_activity is PostgreSQL's list of connections; wait_event_type 'Lock' means the
    connection waits for a lock. pg_blocking_pids(pid) gives the connections it waits for.
    A pid (process id) is the number of the server process that serves one connection.
    """
    names = {c.info.backend_pid: c.info.parameter_status("application_name") for c in conns}
    rows = watcher.execute(
        "SELECT pid, wait_event_type, wait_event, pg_blocking_pids(pid)"
        " FROM pg_stat_activity WHERE pid = ANY(%s) ORDER BY pid",
        [list(names)],
    ).fetchall()
    for pid, event_type, event, blockers in rows:
        name = names[pid].removeprefix("lab015-")
        if event_type == "Lock":
            by = ", ".join(names.get(p, str(p)).removeprefix("lab015-") for p in blockers)
            OUT.say("W", f"{name} (pid {pid}) waits for a lock ({event}), blocked by {by}")


# ---------------------------------------------------------------------------------------------
# The lab's own tables.
# ---------------------------------------------------------------------------------------------


def create_tables(watcher: psycopg.Connection, schema: str = SCHEMA):
    """Create the schema with its two empty tables (deleting an old copy first)."""
    watcher.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
    watcher.execute(f"CREATE SCHEMA {schema}")
    # stock: the units left of two real products. sku ("stock keeping unit") is a short name,
    # P1 or P2, so that the printed commands stay readable.
    watcher.execute(
        f"CREATE TABLE {schema}.stock (sku text PRIMARY KEY, product_id text NOT NULL,"
        " category text NOT NULL, units integer NOT NULL)"
    )
    # vouchers: apology vouchers for real orders; serial = a number the database counts up.
    watcher.execute(
        f"CREATE TABLE {schema}.vouchers (voucher_id serial PRIMARY KEY,"
        " order_id text NOT NULL, amount numeric(10, 2) NOT NULL)"
    )


def reset(watcher: psycopg.Connection, units: int = START_UNITS):
    """Fill the two tables with the starting data of every scene.

    stock: the two products sold most often in the shop, `units` units each.
    vouchers: 80.00 reais already given (50.00 and 30.00, for two delivered orders), so that
    one more voucher of 15.00 fits into the budget of 100, and two do not.
    The table names have no schema in front: the connection's search_path picks the lab's.
    """
    # TRUNCATE empties the tables; RESTART IDENTITY starts the voucher numbers at 1 again.
    watcher.execute("TRUNCATE stock, vouchers RESTART IDENTITY")
    best = watcher.execute(
        "SELECT i.product_id,"
        "       coalesce(t.product_category_name_english, p.product_category_name, 'unknown')"
        " FROM public.order_items i"
        " JOIN public.products p ON p.product_id = i.product_id"
        " LEFT JOIN public.category_translation t"
        "        ON t.product_category_name = p.product_category_name"
        " GROUP BY 1, 2 ORDER BY count(*) DESC, 1 LIMIT 2"
    ).fetchall()
    for number, (product_id, category) in enumerate(best, start=1):
        watcher.execute(
            "INSERT INTO stock VALUES (%s, %s, %s, %s)",
            [f"P{number}", product_id, category, units],
        )
    orders = watcher.execute(
        "SELECT order_id FROM public.orders WHERE order_status = 'delivered'"
        " ORDER BY order_id LIMIT 2"
    ).fetchall()
    for (order_id,), amount in zip(orders, ["50.00", "30.00"], strict=True):
        watcher.execute(
            "INSERT INTO vouchers (order_id, amount) VALUES (%s, %s)",
            [order_id, amount],
        )


def new_order_id(watcher: psycopg.Connection, n: int) -> str:
    """The id of the n-th delivered order after the two that already have a voucher."""
    return watcher.execute(
        "SELECT order_id FROM public.orders WHERE order_status = 'delivered'"
        " ORDER BY order_id OFFSET %s LIMIT 1",
        [1 + n],
    ).fetchone()[0]


def units_now(watcher, sku="P1") -> int:
    """How many units of `sku` are in stock, as committed right now."""
    return watcher.execute("SELECT units FROM stock WHERE sku = %s", [sku]).fetchone()[0]


# ---------------------------------------------------------------------------------------------
# The seven scenes. Each one gets the three connections, prints what happens, and returns
# what it found as a small dictionary (the database test checks these results).
# ---------------------------------------------------------------------------------------------

P1 = "SELECT units FROM stock WHERE sku = 'P1'"


def scene_dirty_read(a, b, w):
    """Scene 1. A changes a row and does not commit. Does B see the change?

    B asks for the lowest level, READ UNCOMMITTED, which in the SQL standard may see changes
    that are not committed yet (a dirty read). PostgreSQL accepts the name, but behaves as
    READ COMMITTED: B sees only committed data.
    """
    run(a, "A", "BEGIN")
    run(a, "A", "UPDATE stock SET units = 0 WHERE sku = 'P1'", note="(not committed)")
    run(b, "B", begin_sql("READ UNCOMMITTED"))
    run(b, "B", "SHOW transaction_isolation")
    seen = run(b, "B", P1)[0][0]
    run(a, "A", "ROLLBACK", note="(A changes its mind: the 0 never existed)")
    run(b, "B", "COMMIT")
    return {"B saw": seen, "dirty read": seen == 0}


def scene_non_repeatable_read(a, b, w, level):
    """Scene 2. B reads one row twice in one transaction; A changes it in between.

    At READ COMMITTED every command takes a new snapshot, so B's second read sees A's change:
    the same question gives two answers (a non-repeatable read). At REPEATABLE READ the
    snapshot is taken at B's first command and kept to the end: B sees the old value. The
    xmin and ctid columns show that the old version of the row still exists next to the new.
    """
    sql = "SELECT units, xmin, ctid FROM stock WHERE sku = 'P1'"
    run(b, "B", begin_sql(level))
    first = run(b, "B", sql)[0]
    run(a, "A", "UPDATE stock SET units = 9 WHERE sku = 'P1'", note="(autocommit: saved at once)")
    run(w, "W", sql, note="(the newest committed version)")
    second = run(b, "B", sql)[0]
    run(b, "B", "COMMIT")
    return {"first": first[0], "second": second[0], "non-repeatable read": first[0] != second[0]}


def scene_phantom_read(a, b, w, level):
    """Scene 3. B counts the vouchers twice; A gives a new voucher in between.

    A new row that appears in the second answer is a phantom. PostgreSQL's REPEATABLE READ
    prevents it too (the SQL standard would allow it there).
    """
    sql = "SELECT count(*), sum(amount) FROM vouchers"
    run(b, "B", begin_sql(level))
    first = run(b, "B", sql)[0]
    run(
        a,
        "A",
        "INSERT INTO vouchers (order_id, amount) VALUES (%s, 15.00)",
        [new_order_id(w, 1)],
        note="(autocommit: saved at once)",
    )
    second = run(b, "B", sql)[0]
    run(b, "B", "COMMIT")
    return {"first": first[0], "second": second[0], "phantom read": first[0] != second[0]}


def scene_lost_update(a, b, w):
    """Scene 4. Two shoppers each buy one unit of P1, at READ COMMITTED.

    Part 1, read then write: each reads the stock (10), works out 10 - 1 = 9 in Python, and
    writes 9. B's UPDATE waits for A's lock, then overwrites A's 9 with its own 9. Two units
    sold, one taken from the stock: a lost update.
    Part 2, the same with one command, UPDATE ... SET units = units - 1: after the wait, B
    computes from the newest committed version (9), so the stock ends at 8.
    """
    found = {}
    # Part 1: read, compute in Python, write.
    run(a, "A", begin_sql("READ COMMITTED"))
    run(b, "B", begin_sql("READ COMMITTED"))
    a_units = run(a, "A", P1)[0][0]
    b_units = run(b, "B", P1)[0][0]
    run(a, "A", "UPDATE stock SET units = %s WHERE sku = 'P1'", [a_units - 1])
    waiting = Waiting(b, "B", "UPDATE stock SET units = %s WHERE sku = 'P1'", [b_units - 1])
    time.sleep(HOLD / 2)
    show_waits(w, a, b)
    time.sleep(HOLD / 2)
    run(a, "A", "COMMIT")
    waiting.result()
    OUT.say("B", f"(B waited {waiting.seconds:.2f} s for A's lock)")
    run(b, "B", "COMMIT")
    found["read then write"] = units_now(w)
    OUT.say("W", f"two units sold, stock went from 10 to {found['read then write']}")

    # Part 2: one command that reads and writes.
    reset(w)
    OUT.say("W", "stock back to 10; now with SET units = units - 1")
    run(a, "A", begin_sql("READ COMMITTED"))
    run(b, "B", begin_sql("READ COMMITTED"))
    run(a, "A", "UPDATE stock SET units = units - 1 WHERE sku = 'P1' RETURNING units")
    waiting = Waiting(b, "B", "UPDATE stock SET units = units - 1 WHERE sku = 'P1' RETURNING units")
    time.sleep(HOLD)
    run(a, "A", "COMMIT")
    waiting.result()
    run(b, "B", "COMMIT")
    found["units - 1"] = units_now(w)
    OUT.say("W", f"two units sold, stock went from 10 to {found['units - 1']}")
    return found


def scene_two_cures(a, b, w):
    """Scene 5. Two more cures for the lost update, when the program must read before it
    writes (for example to refuse a sale when the stock is 0).

    Part 1, SELECT ... FOR UPDATE: reading the row also locks it, so B's read waits until A
    commits, and then reads 9.
    Part 2, REPEATABLE READ: B's UPDATE waits for A, then fails with SQLSTATE 40001 "could not
    serialize access due to concurrent update", because the row changed after B's snapshot.
    B rolls back and tries the whole transaction again; the second try reads 9 and writes 8.
    """
    found = {}
    # Part 1: lock while reading.
    run(a, "A", begin_sql("READ COMMITTED"))
    run(b, "B", begin_sql("READ COMMITTED"))
    a_units = run(a, "A", P1 + " FOR UPDATE")[0][0]
    waiting = Waiting(b, "B", P1 + " FOR UPDATE")
    time.sleep(HOLD / 2)
    show_waits(w, a, b)
    run(a, "A", "UPDATE stock SET units = %s WHERE sku = 'P1'", [a_units - 1])
    time.sleep(HOLD / 2)
    run(a, "A", "COMMIT")
    b_units = waiting.result()[0][0]
    run(b, "B", "UPDATE stock SET units = %s WHERE sku = 'P1'", [b_units - 1])
    run(b, "B", "COMMIT")
    found["for update"] = units_now(w)
    OUT.say("W", f"two units sold, stock went from 10 to {found['for update']}")

    # Part 2: REPEATABLE READ refuses the second writer; the second writer tries again.
    reset(w)
    OUT.say("W", "stock back to 10; now at REPEATABLE READ")
    run(a, "A", begin_sql("REPEATABLE READ"))
    run(b, "B", begin_sql("REPEATABLE READ"))
    a_units = run(a, "A", P1)[0][0]
    b_units = run(b, "B", P1)[0][0]
    run(a, "A", "UPDATE stock SET units = %s WHERE sku = 'P1'", [a_units - 1])
    waiting = Waiting(b, "B", "UPDATE stock SET units = %s WHERE sku = 'P1'", [b_units - 1])
    time.sleep(HOLD)
    run(a, "A", "COMMIT")
    try:
        waiting.result()
        found["error"] = None
    except psycopg.Error as error:
        found["error"] = error.sqlstate
        run(b, "B", "ROLLBACK", note="(nothing of B's transaction is saved)")
        OUT.say("B", "tries the whole transaction again:")
        run(b, "B", begin_sql("REPEATABLE READ"))
        b_units = run(b, "B", P1)[0][0]
        run(b, "B", "UPDATE stock SET units = %s WHERE sku = 'P1'", [b_units - 1])
    run(b, "B", "COMMIT")
    found["repeatable read + retry"] = units_now(w)
    OUT.say("W", f"two units sold, stock went from 10 to {found['repeatable read + retry']}")
    return found


def give_voucher(conn, who, order_id) -> bool:
    """One voucher of 15.00 if the budget allows it: read the total, then insert.

    Goes in: the connection (inside a transaction), its name, the order. Comes out: True if
    a voucher was given, False if the budget was full. This is the "check, then act" shape
    that write skew breaks: the check reads rows, and the act writes a different row.
    """
    total = run(conn, who, "SELECT sum(amount) FROM vouchers")[0][0]
    if total + 15 > BUDGET:
        OUT.say(who, f"({total} + 15 is more than {BUDGET}: no voucher)")
        return False
    run(conn, who, "INSERT INTO vouchers (order_id, amount) VALUES (%s, 15.00)", [order_id])
    return True


def scene_write_skew(a, b, w, level):
    """Scene 6. A and B each check the voucher budget (80 of 100 used) and each give 15.

    Neither changes a row that the other changes, so no lock stops them. At REPEATABLE READ
    both commit, and the total is 110: the rule is broken although each transaction alone was
    right. This is write skew, one kind of serialization anomaly. At SERIALIZABLE PostgreSQL
    notices that the two transactions read what the other wrote, and refuses one with
    SQLSTATE 40001; tried again, it sees 95 and gives no voucher.
    """
    found = {"error": None}
    run(a, "A", begin_sql(level))
    run(b, "B", begin_sql(level))
    give_voucher(a, "A", new_order_id(w, 1))
    give_voucher(b, "B", new_order_id(w, 2))
    run(a, "A", "COMMIT")
    try:
        run(b, "B", "COMMIT")
    except psycopg.Error as error:
        found["error"] = error.sqlstate
        run(b, "B", "ROLLBACK")
        OUT.say("B", "tries the whole transaction again:")
        run(b, "B", begin_sql(level))
        give_voucher(b, "B", new_order_id(w, 2))
        run(b, "B", "COMMIT")
    found["total"] = w.execute("SELECT sum(amount) FROM vouchers").fetchone()[0]
    OUT.say("W", f"vouchers given in total: {found['total']} (budget {BUDGET})")
    return found


def scene_deadlock(a, b, w):
    """Scene 7. A sells P1 then P2; B sells P2 then P1, at the same time.

    A locks P1, B locks P2, then A waits for P2 (B's) and B waits for P1 (A's). Neither can go
    on. After deadlock_timeout (1 second by default) PostgreSQL looks for such a circle, finds
    it, and stops one of the two with SQLSTATE 40P01 "deadlock detected"; the other goes on.
    The cure: every transaction locks rows in the same order (P1 before P2).
    """
    found = {}
    run(a, "A", "BEGIN")
    run(b, "B", "BEGIN")
    run(a, "A", "UPDATE stock SET units = units - 1 WHERE sku = 'P1'")
    run(b, "B", "UPDATE stock SET units = units - 1 WHERE sku = 'P2'")
    a_waits = Waiting(a, "A", "UPDATE stock SET units = units - 1 WHERE sku = 'P2'")
    time.sleep(0.2)
    b_waits = Waiting(b, "B", "UPDATE stock SET units = units - 1 WHERE sku = 'P1'")
    circle_closed = time.perf_counter()  # from now on, both wait for each other
    time.sleep(0.3)
    show_waits(w, a, b)
    outcome = {}
    for who, conn, waiting in (("A", a, a_waits), ("B", b, b_waits)):
        try:
            waiting.result()
            outcome[who] = "went on"
        except errors.DeadlockDetected as error:
            outcome[who] = "stopped"
            # How long the stopped one had waited, and how long the circle had existed.
            found["stopped one waited"] = round(waiting.seconds, 2)
            found["circle existed"] = round(waiting.ended - circle_closed, 2)
            found["detail"] = error.diag.message_detail
            run(conn, who, "ROLLBACK")
    for who, conn in (("A", a), ("B", b)):
        if outcome[who] == "went on":
            run(conn, who, "COMMIT")
    found["outcome"] = outcome
    if "detail" in found:
        OUT.say(
            "W",
            f"the stopped one had waited {found['stopped one waited']:.2f} s; the circle"
            f" had existed for {found['circle existed']:.2f} s",
        )
    if "detail" in found:
        for line in found["detail"].splitlines():
            OUT.say("W", f"  {line}")

    # The cure: both lock P1 first, then P2. B simply waits for A; no circle, no error.
    reset(w)
    OUT.say("W", "the same sales, both in the order P1, P2:")
    run(a, "A", "BEGIN")
    run(b, "B", "BEGIN")
    run(a, "A", "UPDATE stock SET units = units - 1 WHERE sku = 'P1'")
    b_waits = Waiting(b, "B", "UPDATE stock SET units = units - 1 WHERE sku = 'P1'")
    run(a, "A", "UPDATE stock SET units = units - 1 WHERE sku = 'P2'")
    time.sleep(HOLD / 2)
    run(a, "A", "COMMIT")
    b_waits.result()
    run(b, "B", "UPDATE stock SET units = units - 1 WHERE sku = 'P2'")
    run(b, "B", "COMMIT")
    found["same order, units"] = (units_now(w, "P1"), units_now(w, "P2"))
    OUT.say("W", f"P1 and P2 now: {found['same order, units']} (both 10 - 2)")
    return found


def all_scenes():
    """The scenes as (number, title, function, extra arguments)."""
    return [
        (1, "Dirty read", scene_dirty_read, ()),
        (2, "Non-repeatable read", scene_non_repeatable_read, ("READ COMMITTED",)),
        (2, "Non-repeatable read", scene_non_repeatable_read, ("REPEATABLE READ",)),
        (3, "Phantom read", scene_phantom_read, ("READ COMMITTED",)),
        (3, "Phantom read", scene_phantom_read, ("REPEATABLE READ",)),
        (4, "Lost update", scene_lost_update, ()),
        (5, "Two more cures for the lost update", scene_two_cures, ()),
        (6, "Write skew", scene_write_skew, ("REPEATABLE READ",)),
        (6, "Write skew", scene_write_skew, ("SERIALIZABLE",)),
        (7, "Deadlock", scene_deadlock, ()),
    ]


def play(numbers=None, schema: str = SCHEMA, keep: bool = False) -> list:
    """Create the tables, play the chosen scenes (all if `numbers` is None), clean up.

    Returns a list of (number, title, arguments, what the scene found).
    """
    results = []
    w = open_connection("W", schema)
    a = open_connection("A", schema)
    b = open_connection("B", schema)
    try:
        create_tables(w, schema)
        for number, title, scene, extra in all_scenes():
            if numbers and number not in numbers:
                continue
            reset(w)
            print(f"\nScene {number}. {title}" + (f", at {extra[0]}" if extra else ""))
            OUT.restart()
            found = scene(a, b, w, *extra)
            shown = {key: value for key, value in found.items() if key != "detail"}
            print(f"  => {shown}")  # what the scene found (the deadlock's detail is above)
            results.append((number, title, extra, found))
    finally:
        for conn in (a, b):
            conn.close()  # closing a connection rolls back anything it left open
        if not keep:
            w.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        w.close()
    return results


# ---------------------------------------------------------------------------------------------
# The race: four connections sell from the same stock at the same time.
# ---------------------------------------------------------------------------------------------


def sell_once(conn, method: str) -> int:
    """Sell one unit of P1 on `conn` with one of four methods; return the retries it needed.

    read-write    BEGIN; read the units; write units - 1 computed in Python; COMMIT
    atomic        one command: UPDATE ... SET units = units - 1 (its own transaction)
    for-update    like read-write, but the read locks the row (SELECT ... FOR UPDATE)
    rr-retry      like read-write, at REPEATABLE READ, trying again after a 40001 error
    """
    if method == "atomic":
        conn.execute("UPDATE stock SET units = units - 1 WHERE sku = 'P1'")
        return 0

    level = "REPEATABLE READ" if method == "rr-retry" else "READ COMMITTED"
    lock = " FOR UPDATE" if method == "for-update" else ""

    def one_transaction():
        conn.execute(begin_sql(level))
        try:
            units = conn.execute(P1 + lock).fetchone()[0]
            conn.execute("UPDATE stock SET units = %s WHERE sku = 'P1'", [units - 1])
            conn.execute("COMMIT")
        except psycopg.Error:
            conn.execute("ROLLBACK")  # after an error, PostgreSQL accepts nothing else first
            raise

    _, retries = with_retry(one_transaction, attempts=100)
    return retries


def race(method: str, workers: int = 4, sales: int = 100, schema: str = SCHEMA) -> dict:
    """`workers` connections each sell `sales` units of P1 with `method`, all at once.

    The stock starts at workers x sales, so it must end at exactly 0. Returns the final stock,
    the sales lost (the final stock, since every sale should have taken one unit), the
    retries, and the seconds the whole race took.
    """
    conns = [open_connection(f"race{i}", schema) for i in range(workers)]
    w = conns[0]
    w.execute("UPDATE stock SET units = %s WHERE sku = 'P1'", [workers * sales])
    start_line = threading.Barrier(workers)  # every worker waits here until all are ready
    retries = [0] * workers

    def worker(i):
        start_line.wait()
        for _ in range(sales):
            retries[i] += sell_once(conns[i], method)

    started = time.perf_counter()
    threads = [threading.Thread(target=worker, args=(i,)) for i in range(workers)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    seconds = time.perf_counter() - started
    final = units_now(w)
    for conn in conns:
        conn.close()
    return {"final": final, "lost": final, "retries": sum(retries), "seconds": seconds}


def run_race(runs: int, workers: int, sales: int, schema: str = SCHEMA):
    """Run every method `runs` times and print the median of each number."""
    w = open_connection("W", schema)
    create_tables(w, schema)
    reset(w)
    total = workers * sales
    print(f"\n{workers} connections sell {sales} units each ({total} sales) of one product,")
    print(f"{runs} runs per method; the median of the runs, and the lowest and highest:\n")
    print(f"  {'method':12} {'sales lost':>18} {'retries':>18} {'seconds':>20}")
    try:
        for method in ("read-write", "atomic", "for-update", "rr-retry"):
            results = [race(method, workers, sales, schema) for _ in range(runs)]

            def summary(key, digits=0, results=results):
                values = [r[key] for r in results]
                med = statistics.median(values)
                return f"{med:.{digits}f} ({min(values):.{digits}f}-{max(values):.{digits}f})"

            print(
                f"  {method:12} {summary('lost'):>18} {summary('retries'):>18}"
                f" {summary('seconds', 2):>20}"
            )
    finally:
        w.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        w.close()


def main():
    parser = argparse.ArgumentParser(description="Two connections step on each other.")
    parser.add_argument("--scene", type=int, action="append", help="play only this scene (1-7)")
    parser.add_argument("--race", action="store_true", help="run the race instead of the scenes")
    parser.add_argument("--runs", type=int, default=5, help="runs per method in the race")
    parser.add_argument("--workers", type=int, default=4, help="connections in the race")
    parser.add_argument("--sales", type=int, default=100, help="sales per connection")
    parser.add_argument("--keep", action="store_true", help="keep the schema lab015 at the end")
    args = parser.parse_args()
    if args.race:
        run_race(args.runs, args.workers, args.sales)
    else:
        play(args.scene, keep=args.keep)


if __name__ == "__main__":
    main()
