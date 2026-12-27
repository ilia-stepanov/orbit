"""Keep the history of every customer's address: a slowly changing dimension of type 2.

How to run it, from the project folder (~/orbit), with the database running, AFTER the keys:

    uv run python -m orbit.star.build      # the star ('A star schema for the shop')
    uv run python -m orbit.star.keys       # our own keys and the key map ('Keys')
    uv run python -m orbit.star.scd        # this file: every address a person had, with dates

The last command loads the addresses day by day, in time order, as a nightly job would: one
batch per day on which the shop took orders (634 days), each batch in its own transaction.
It remembers which days it has loaded, so a second run loads nothing new. Other ways to run it:

    uv run python -m orbit.star.scd --until 2017-09-30   # load only up to that day
    uv run python -m orbit.star.scd --day 2017-11-10     # load (or load again) one day
    uv run python -m orbit.star.scd --rebuild            # throw the history away and make it
                                                         # again from the shop, in one go

The build never deletes the two tables of this file, so the history survives a new build.
To undo what this file adds (its two tables and its rows in the key map):

    docker exec -it orbit-postgres psql -U orbit -d orbit -c "DROP TABLE star.dim_customer_history, star.customer_history_loads; DELETE FROM star.key_map WHERE dimension = 'customer_version';"

What this script does:
    1. Tables. It makes star.dim_customer_history (one row per VERSION of a person's address)
       and star.customer_history_loads (one row per loaded day) if they are missing. The
       history gets one "unknown" row, key -1, as every dimension of the star has.
    2. The feed. Olist writes the person's address on every order (a new customer_id each
       time), so the orders are a history of addresses: one row per order, with its moment of
       purchase. A batch is the rows of one day.
    3. Changes. For each person in the batch, it compares every row with the row before it
       (the window function lag) and the first row with the person's current version. A row
       whose address differs starts a new version. Rows older than the person's current
       version are skipped: they were loaded already (a second run of the same day).
    4. Keys. Every new version gets its own surrogate key from the key map of 'Keys' (the
       next free number), registered under the person's id and the moment the version starts.
       The person keeps the number the key map gave them: the durable key, customer_key.
    5. Close, then open. A MERGE closes each changed person's current version (its valid_to
       becomes the moment of the change, its flag false); then an INSERT adds the new versions.
       Two statements in one transaction: one MERGE cannot do both for the same row.
    6. Checks, after the run: one current version per person, versions that follow each
       other without gap or overlap, every order's address equal to the version valid at its
       moment of purchase, and the same table as a full rebuild from the shop's history.

Words used below:
    slowly changing dimension (SCD)  a dimension whose descriptions change now and then, such
                    as a customer's address, and a rule for what to do with the old value
    type 1          overwrite the old value: no history (the build's dim_customer does this)
    type 2          add a new row (a version) for every change, with the dates it was valid
    type 3          keep one previous value in an extra column
    version         one row of the history: one address of one person, valid from one moment
                    to the next change
    valid_from, valid_to  the moments a version starts and stops being true. Half-open: the
                    version is true from valid_from INCLUDED to valid_to EXCLUDED, so the next
                    version can start at exactly valid_to and every moment has one version.
    open end        the valid_to of the current version: 9999-12-31, "until further notice"
    current flag    is_current: true for the newest version of each person
    surrogate key   our own number for a row; here one per version (customer_version_key)
    durable key     one number per person that stays the same in all their versions
                    (customer_key, the number the key map of 'Keys' gave the person)
    business key    the id the business uses for the person: customer_unique_id
    MERGE           the SQL command that joins a batch to a table and updates, inserts or
                    deletes each row by its case ('Duplicates and upserts')
    idempotent      running it twice leaves the same result as running it once
"""

import argparse
import time
from dataclasses import dataclass
from datetime import date, datetime

from orbit.star import keys

# The table of versions and the table of loaded days. Neither is in build.TABLES, so the build
# never deletes them: in most companies the source overwrites addresses, and this table would
# be the only place where the old ones survive.
HISTORY = "star.dim_customer_history"
LOADS = "star.customer_history_loads"

# The name of the versions in the key map (star.key_map of 'Keys'). The persons themselves are
# there as 'customer'; each of their versions gets its own number as 'customer_version'.
VERSION_DIMENSION = "customer_version"

# The columns whose change makes a new version (type 2 attributes).
TRACKED = ("zip_code_prefix", "city", "state")

# The open end: the valid_to of every current version. Why 9999-12-31 and not NULL:
# - a range condition `valid_from <= t AND t < valid_to` works on every row, also the current
#   one; with NULL, `t < NULL` is "unknown" and the current version silently drops out, unless
#   every query adds COALESCE (and a COALESCE hides the column from an index);
# - it is a real date that Python, pandas 3 and other databases can read. PostgreSQL also has
#   'infinity', but psycopg refuses to turn it into a Python datetime (the page shows it).
END_OF_TIME = datetime(9999, 12, 31)
END_SQL = "'9999-12-31'::timestamp"

# The unknown row: where a fact row points when it finds no version (the rule of 'Keys').
UNKNOWN = keys.UNKNOWN


# ---------------------------------------------------------------------------------------------
# Part 1: the same rules in plain Python, on small lists. The tests run them without a
# database, and the page uses them to show types 1, 2 and 3 side by side.
# ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Version:
    """One version of one thing in a type 2 table.

    key         the business key, such as a customer_unique_id
    attrs       the tracked values, such as ('03533', 'sao paulo', 'SP')
    valid_from  the moment it starts (included)
    valid_to    the moment it stops (excluded); END_OF_TIME for the current version
    number      1 for the first version of this key, 2 for the next, ...
    """

    key: str
    attrs: tuple
    valid_from: datetime
    valid_to: datetime
    number: int

    @property
    def is_current(self) -> bool:
        """The current flag: true when the version has the open end."""
        return self.valid_to == END_OF_TIME


def versions_from_history(rows: list[tuple[str, datetime, tuple]]) -> list[Version]:
    """Make a whole type 2 table at once from a history of snapshots (the full rebuild).

    In:  rows (business key, moment, tracked values), in any order, such as one row per order
         with the address written on it.
    Out: the versions, sorted by key and valid_from.
    The rule (in SQL: lag over the rows of each key): sort the rows of each key by moment; a
    row starts a new version when its values differ from the row before it. Each version ends
    where the next one starts; the last one is open (END_OF_TIME).
    """
    starts: list[tuple[str, datetime, tuple]] = []
    previous: dict[str, tuple] = {}
    for key, at, attrs in sorted(rows, key=lambda r: (r[0], r[1])):
        if previous.get(key) != attrs:  # the first row of a key, or a change
            starts.append((key, at, attrs))
        previous[key] = attrs
    return _close_each_at_the_next(starts, {})


def _close_each_at_the_next(
    starts: list[tuple[str, datetime, tuple]], numbers_so_far: dict[str, int]
) -> list[Version]:
    """Turn the starts of versions into versions: each ends where the next one of its key starts.

    In:  starts (key, valid_from, attrs) sorted by key and moment; numbers_so_far: the highest
         version number each key already has (0 for a new key).
    Out: the versions (the last one of each key is open).
    """
    versions = []
    for i, (key, at, attrs) in enumerate(starts):
        last_of_key = i + 1 == len(starts) or starts[i + 1][0] != key
        valid_to = END_OF_TIME if last_of_key else starts[i + 1][1]
        numbers_so_far[key] = numbers_so_far.get(key, 0) + 1
        versions.append(Version(key, attrs, at, valid_to, numbers_so_far[key]))
    return versions


def load_batch(
    table: list[Version], batch: list[tuple[str, datetime, tuple]]
) -> tuple[list[Version], dict[str, int]]:
    """Load one batch into a type 2 table, the way the SQL of this file does (incremental load).

    In:  the table so far (a list of versions) and a batch of rows (key, moment, values).
    Out: the new table, and what happened: {'skipped', 'closed', 'opened'}.
    1. Each key's current version is found. Rows older than it are skipped: they are known.
    2. The remaining rows of each key are compared one by one, the first with the current
       version: a different value starts a new version.
    3. The current version of a changed key is closed at the first change (type 2's update);
       the new versions are added, each ending where the next starts (type 2's insert).
    Loading the same batch twice changes nothing the second time (idempotent).
    """
    current = {v.key: v for v in table if v.is_current}
    fresh = [r for r in batch if r[0] not in current or r[1] >= current[r[0]].valid_from]
    starts, seen = [], {k: v.attrs for k, v in current.items()}
    for key, at, attrs in sorted(fresh, key=lambda r: (r[0], r[1])):
        if seen.get(key) != attrs:
            starts.append((key, at, attrs))
        seen[key] = attrs
    first_change = {}
    for key, at, _ in starts:
        first_change.setdefault(key, at)
    closed, kept = 0, []
    for v in table:
        if v.is_current and v.key in first_change:  # close it at the moment of the change
            kept.append(Version(v.key, v.attrs, v.valid_from, first_change[v.key], v.number))
            closed += 1
        else:
            kept.append(v)
    numbers = {}
    for v in table:
        numbers[v.key] = max(numbers.get(v.key, 0), v.number)
    opened = _close_each_at_the_next(starts, numbers)
    new_table = sorted(kept + opened, key=lambda v: (v.key, v.valid_from))
    counts = {"skipped": len(batch) - len(fresh), "closed": closed, "opened": len(opened)}
    return new_table, counts


def load_type1(table: dict[str, tuple], batch: list[tuple[str, datetime, tuple]]) -> dict:
    """Type 1: overwrite. In: {key: values} and a batch. Out: the new {key: values}.

    The newest row of each key wins; the old value is gone. This is an upsert ('Duplicates and
    upserts'): INSERT ... ON CONFLICT DO UPDATE, or MERGE ... WHEN MATCHED THEN UPDATE.
    """
    new = dict(table)
    for key, _, attrs in sorted(batch, key=lambda r: (r[0], r[1])):
        new[key] = attrs
    return new


def load_type3(
    table: dict[str, tuple[tuple, tuple | None]], batch: list[tuple[str, datetime, tuple]]
) -> dict:
    """Type 3: keep one previous value. In: {key: (current, previous)} and a batch.

    Out: the new table. A change moves the current value into the "previous" column and writes
    the new one as current. Only one step back survives: a second change pushes the first
    value out for good.
    """
    new = dict(table)
    for key, _, attrs in sorted(batch, key=lambda r: (r[0], r[1])):
        current, _ = new.get(key, (None, None))  # the previous value is replaced below
        if current is None:
            new[key] = (attrs, None)  # a new key: nothing before it
        elif attrs != current:
            new[key] = (attrs, current)  # the old current becomes the previous value
    return new


# ---------------------------------------------------------------------------------------------
# Part 2: the SQL, step by step.
# ---------------------------------------------------------------------------------------------

# Step 1: the two tables, made once and then kept (CREATE TABLE IF NOT EXISTS).
# The rules that guard every load at the door:
# - PRIMARY KEY (customer_version_key): one number per version.
# - UNIQUE (customer_unique_id, valid_from): a person cannot have two versions that start at
#   the same moment. This is the business key of a version.
# - CHECK (valid_from < valid_to): a version lasts a positive time.
# - CHECK (is_current = (valid_to = 9999-12-31)): the flag and the open end always agree.
# - the partial unique index ... WHERE is_current: at most one current version per person.
#   (Partial: it indexes only the rows where the condition holds.)
STEP_TABLES = f"""
CREATE TABLE IF NOT EXISTS {HISTORY} (
    customer_version_key integer PRIMARY KEY,  -- surrogate key: one per version
    customer_key integer NOT NULL,             -- durable key: one per person, in all versions
    customer_unique_id text,                   -- business key (NULL only in the unknown row)
    version smallint NOT NULL,                 -- 1, 2, 3 ... for each person
    zip_code_prefix text NOT NULL,             -- the tracked columns (type 2)
    city text NOT NULL,
    state text NOT NULL,
    valid_from timestamp NOT NULL,             -- included
    valid_to timestamp NOT NULL,               -- excluded; {END_SQL} while current
    is_current boolean NOT NULL,
    UNIQUE (customer_unique_id, valid_from),
    CHECK (valid_from < valid_to),
    CHECK (is_current = (valid_to = {END_SQL}))
);
CREATE UNIQUE INDEX IF NOT EXISTS dim_customer_history_one_current
    ON {HISTORY} (customer_unique_id) WHERE is_current;
INSERT INTO {HISTORY} VALUES
    ({UNKNOWN}, {UNKNOWN}, NULL, 0, 'unknown', 'unknown', 'unknown',
     '1900-01-01', {END_SQL}, true)
ON CONFLICT DO NOTHING;
CREATE TABLE IF NOT EXISTS {LOADS} (
    batch_day date PRIMARY KEY,        -- the day whose orders were loaded
    rows_in integer NOT NULL,          -- rows (orders) in the batch
    rows_skipped integer NOT NULL,     -- rows older than the person's current version
    versions_opened integer NOT NULL,  -- new versions the first run added
    runs integer NOT NULL,             -- how often the day was loaded
    loaded_at timestamptz NOT NULL     -- when it was first loaded
);
"""


def feed_sql(until: date | None = None, only: date | None = None) -> str:
    """The SQL that gathers the history of addresses: one row per order (a staging table).

    In:  until: keep the orders up to this day (None: all); only: keep the orders of one day.
    Out: the SQL for the temporary table stg_feed: the person, the order, its moment of purchase
         and day, and the address written on it. TEMPORARY: only this connection sees it,
         and it is deleted when the connection closes (it must outlive the commit of each
         batch, so no ON COMMIT DROP here). The index on the day makes each batch quick to find.
    """
    where = []
    if until is not None:
        where.append(f"o.order_purchase_timestamp < '{until.isoformat()}'::date + 1")
    if only is not None:
        where.append(f"o.order_purchase_timestamp::date = '{only.isoformat()}'")
    condition = ("WHERE " + " AND ".join(where)) if where else ""
    return f"""
DROP TABLE IF EXISTS stg_feed;
CREATE TEMPORARY TABLE stg_feed AS
SELECT c.customer_unique_id,
       o.order_id,
       o.order_purchase_timestamp AS purchased_at,
       o.order_purchase_timestamp::date AS purchase_day,
       c.customer_zip_code_prefix AS zip_code_prefix,
       c.customer_city AS city,
       c.customer_state AS state
FROM orders AS o
JOIN customers AS c ON c.customer_id = o.customer_id
{condition};
CREATE INDEX ON stg_feed (purchase_day);
ANALYZE stg_feed;
"""


# Step 3: the changes in one day's batch (a staging table, deleted at the commit).
# - current: each person's current version.
# - fresh: the batch's rows, without those older than the person's current version. In a
#   load in time order nothing is skipped; in a second run of the same day every row is
#   older than, or equal to, what the first run stored, so nothing new comes out.
# - compared: lag(x) OVER w is x of the row before, in the same person's rows (PARTITION BY),
#   sorted by moment (ORDER BY); NULL for the person's first row in the batch.
# - changes: the first row is compared with the current version, the others with the row
#   before. IS DISTINCT FROM, not <>: a new person has no current version (NULL), and
#   NULL <> 'SP' would be "unknown" instead of true.
# - the last SELECT: each new version ends where the person's next new version starts
#   (lead: x of the row after), the last one is open; versions are numbered on from the
#   person's current number.
STEP_CHANGES = f"""
CREATE TEMPORARY TABLE stg_changes ON COMMIT DROP AS
WITH current AS (
    SELECT customer_unique_id, valid_from, version, zip_code_prefix, city, state
    FROM {HISTORY}
    WHERE is_current AND customer_key <> {UNKNOWN}
),
fresh AS (
    SELECT b.customer_unique_id, b.order_id, b.purchased_at,
           b.zip_code_prefix, b.city, b.state,
           c.version AS current_version,
           c.zip_code_prefix AS current_zip, c.city AS current_city, c.state AS current_state
    FROM stg_feed AS b
    LEFT JOIN current AS c ON c.customer_unique_id = b.customer_unique_id
    WHERE b.purchase_day = %(day)s
      AND (c.valid_from IS NULL OR b.purchased_at >= c.valid_from)
),
compared AS (
    SELECT *,
           row_number() OVER w AS nth,
           lag(zip_code_prefix) OVER w AS before_zip,
           lag(city) OVER w AS before_city,
           lag(state) OVER w AS before_state
    FROM fresh
    WINDOW w AS (PARTITION BY customer_unique_id ORDER BY purchased_at, order_id)
),
changes AS (
    SELECT * FROM compared
    WHERE CASE WHEN nth = 1
               THEN (current_zip, current_city, current_state)
               ELSE (before_zip, before_city, before_state)
          END IS DISTINCT FROM (zip_code_prefix, city, state)
)
SELECT customer_unique_id,
       purchased_at AS valid_from,
       lead(purchased_at, 1, {END_SQL}) OVER p AS valid_to,
       COALESCE(current_version, 0) + row_number() OVER p AS version,
       current_version IS NOT NULL AS closes_a_version,
       zip_code_prefix, city, state
FROM changes
WINDOW p AS (PARTITION BY customer_unique_id ORDER BY purchased_at, order_id);
"""

# How many rows of the day the batch had, and how many it skipped (for the log).
COUNT_BATCH = f"""
SELECT count(*),
       count(*) FILTER (WHERE b.purchased_at < c.valid_from)
FROM stg_feed AS b
LEFT JOIN {HISTORY} AS c ON c.customer_unique_id = b.customer_unique_id AND c.is_current
WHERE b.purchase_day = %(day)s
"""


def version_business_key(alias: str) -> str:
    """The business key of a version as one text: the person's id and the moment it starts.

    Such as 'd44ccec15f5f86d14d6a2cfa67da1975|2017-09-13 14:55:27'. In the key map, under the
    dimension 'customer_version', this text gets the version's surrogate key.
    """
    return (
        f"{alias}.customer_unique_id || '|' || to_char({alias}.valid_from, 'YYYY-MM-DD HH24:MI:SS')"
    )


def register_sql(source: str) -> str:
    """The SQL that gives new versions (and new persons) their numbers in the key map.

    In:  the name of the table of new versions (stg_changes, or stg_versions for a rebuild).
    Out: two INSERT ... SELECT, the rule of 'Keys': the highest number so far plus
         row_number(), in a fixed order, only for business keys the map does not know yet
         (WHERE NOT EXISTS). Versions are numbered in the order they start (then by id), so a
         load day by day and a rebuild in one go give the same numbers.
         Persons are normally all known (orbit.star.keys registered them); a person that is
         not gets the next 'customer' number, first day then id, as 'Keys' does.
    """
    return f"""
LOCK TABLE star.key_map IN EXCLUSIVE MODE;
INSERT INTO star.key_map (dimension, business_key, surrogate_key)
SELECT 'customer',
       n.customer_unique_id,
       (SELECT COALESCE(max(surrogate_key), 0) FROM star.key_map WHERE dimension = 'customer')
         + row_number() OVER (ORDER BY n.first_day, n.customer_unique_id)
FROM (SELECT customer_unique_id, min(valid_from)::date AS first_day
      FROM {source} GROUP BY customer_unique_id) AS n
WHERE NOT EXISTS (SELECT 1 FROM star.key_map AS m
                  WHERE m.dimension = 'customer' AND m.business_key = n.customer_unique_id);
INSERT INTO star.key_map (dimension, business_key, surrogate_key)
SELECT '{VERSION_DIMENSION}',
       n.business_key,
       (SELECT COALESCE(max(surrogate_key), 0) FROM star.key_map
        WHERE dimension = '{VERSION_DIMENSION}')
         + row_number() OVER (ORDER BY n.valid_from, n.business_key)
FROM (SELECT {version_business_key("s")} AS business_key, s.valid_from FROM {source} AS s) AS n
WHERE NOT EXISTS (SELECT 1 FROM star.key_map AS m
                  WHERE m.dimension = '{VERSION_DIMENSION}' AND m.business_key = n.business_key);
"""


# Step 5a: close. MERGE joins the first change of each person (DISTINCT ON keeps one row per
# person: the earliest) to that person's current version, and updates it: valid_to becomes the
# moment of the change, is_current false. A person who is new has no current version: NOT
# MATCHED, and nothing happens (DO NOTHING). Each current version is matched by at most one
# source row, as MERGE demands.
STEP_CLOSE = f"""
MERGE INTO {HISTORY} AS t
USING (
    SELECT DISTINCT ON (customer_unique_id) customer_unique_id, valid_from
    FROM stg_changes
    WHERE closes_a_version
    ORDER BY customer_unique_id, valid_from
) AS s
ON t.customer_unique_id = s.customer_unique_id AND t.is_current
WHEN MATCHED THEN
    UPDATE SET valid_to = s.valid_from, is_current = false
WHEN NOT MATCHED THEN
    DO NOTHING
"""


def insert_versions_sql(source: str) -> str:
    """Step 5b, open: the SQL that adds the new versions, each with its two keys from the map.

    In:  the table of new versions (stg_changes, or stg_versions for a rebuild).
    Out: one INSERT ... SELECT. The version's surrogate key comes from the key map entry
         'customer_version', the person's durable key from the entry 'customer'.
    """
    return f"""
INSERT INTO {HISTORY}
SELECT mv.surrogate_key, mc.surrogate_key, s.customer_unique_id, s.version,
       s.zip_code_prefix, s.city, s.state, s.valid_from, s.valid_to, s.valid_to = {END_SQL}
FROM {source} AS s
JOIN star.key_map AS mv
  ON mv.dimension = '{VERSION_DIMENSION}' AND mv.business_key = {version_business_key("s")}
JOIN star.key_map AS mc
  ON mc.dimension = 'customer' AND mc.business_key = s.customer_unique_id
ORDER BY 1
"""


# The log of loaded days. A day loaded again keeps its first numbers; only `runs` grows.
STEP_LOG = f"""
INSERT INTO {LOADS} VALUES (%(day)s, %(rows_in)s, %(skipped)s, %(opened)s, 1, now())
ON CONFLICT (batch_day) DO UPDATE SET runs = {LOADS}.runs + 1
"""


def rebuild_sql(until: date | None = None) -> str:
    """The full rebuild: every version at once from the history in stg_feed (a staging table).

    In:  until: the last day to use (None: all days in stg_feed).
    Out: the SQL for the temporary table stg_versions, the same columns as stg_changes. This is
         "a type 2 table from snapshots with lag": sort each person's rows by moment, keep a row
         when its address differs from the row before (lag) or when it is the person's first
         row; each kept row starts a version that ends where the next one starts (lead).
    """
    condition = f"WHERE purchase_day <= '{until.isoformat()}'" if until else ""
    return f"""
DROP TABLE IF EXISTS stg_versions;
CREATE TEMPORARY TABLE stg_versions ON COMMIT DROP AS
WITH compared AS (
    SELECT *,
           row_number() OVER w AS nth,
           lag(zip_code_prefix) OVER w AS before_zip,
           lag(city) OVER w AS before_city,
           lag(state) OVER w AS before_state
    FROM stg_feed
    {condition}
    WINDOW w AS (PARTITION BY customer_unique_id ORDER BY purchased_at, order_id)
),
starts AS (
    SELECT * FROM compared
    WHERE nth = 1 OR (before_zip, before_city, before_state)
                     IS DISTINCT FROM (zip_code_prefix, city, state)
)
SELECT customer_unique_id,
       purchased_at AS valid_from,
       lead(purchased_at, 1, {END_SQL}) OVER p AS valid_to,
       row_number() OVER p AS version,
       zip_code_prefix, city, state
FROM starts
WINDOW p AS (PARTITION BY customer_unique_id ORDER BY purchased_at, order_id);
"""


# ---------------------------------------------------------------------------------------------
# Part 3: running it.
# ---------------------------------------------------------------------------------------------


def prepare(conn) -> None:
    """Make the tables if they are missing, after checking that the keys exist.

    In: a connection. The key map of 'Keys' must hold the persons (run orbit.star.keys first):
    the history takes each person's durable key from there.
    """
    has_map = conn.execute("SELECT to_regclass('star.key_map')").fetchone()[0]
    if (
        has_map is None
        or not conn.execute(
            "SELECT 1 FROM star.key_map WHERE dimension = 'customer' LIMIT 1"
        ).fetchone()
    ):
        raise RuntimeError(
            "no key map with customers: run `uv run python -m orbit.star.keys` first"
        )
    conn.execute(STEP_TABLES)


def load_day(conn, day: date) -> dict[str, int]:
    """Load one day's batch into the history, WITHOUT the commit (the caller commits).

    In:  a connection on which stg_feed holds that day's rows (feed_sql()), and the day.
    Out: {'rows_in', 'skipped', 'closed', 'opened'}. Loading the same day again gives
         closed = opened = 0: nothing changes.
    """
    params = {"day": day}
    rows_in, skipped = conn.execute(COUNT_BATCH, params).fetchone()
    # a statement with parameters must be alone, so the old staging table goes first
    conn.execute("DROP TABLE IF EXISTS stg_changes")
    conn.execute(STEP_CHANGES, params)
    # fresh statistics for the planner: it then knows that the batch is small, and looks the
    # few new versions up in the key map by its index instead of reading the whole key map
    conn.execute("ANALYZE stg_changes")
    conn.execute(register_sql("stg_changes"))
    closed = conn.execute(STEP_CLOSE).rowcount  # rows the MERGE updated
    opened = conn.execute(insert_versions_sql("stg_changes")).rowcount
    conn.execute(STEP_LOG, {**params, "rows_in": rows_in, "skipped": skipped, "opened": opened})
    return {"rows_in": rows_in, "skipped": skipped, "closed": closed, "opened": opened}


def days_to_load(conn, until: date | None = None) -> list[date]:
    """The days with orders in stg_feed that the log does not list yet, in time order."""
    rows = conn.execute(
        f"SELECT DISTINCT purchase_day FROM stg_feed AS f "
        f"WHERE NOT EXISTS (SELECT 1 FROM {LOADS} AS l WHERE l.batch_day = f.purchase_day) "
        + ("AND purchase_day <= %(until)s " if until else "")
        + "ORDER BY 1",
        {"until": until},
    ).fetchall()
    return [r[0] for r in rows]


def catch_up(conn, until: date | None = None, commit_each: bool = False) -> list[dict]:
    """Load every day that is not loaded yet, in time order, one batch per day.

    In:  a connection; until: stop after this day; commit_each=True commits after every day
         (a nightly job does that; the tests keep everything in one transaction).
    Out: one dict per loaded day, as load_day returns it, plus the day and its time in seconds.
    """
    conn.execute(feed_sql(until))
    done = []
    for day in days_to_load(conn, until):
        started = time.perf_counter()
        result = load_day(conn, day)
        if commit_each:
            conn.commit()
        done.append({"day": day, **result, "seconds": time.perf_counter() - started})
    return done


def rebuild(conn, until: date | None = None) -> int:
    """Throw the history away and make it again from the shop in one go, WITHOUT the commit.

    In:  a connection; until: use the orders up to this day only.
    Out: the number of versions (without the unknown row). The key map keeps its numbers, so
         a version that existed before gets the same key again.
    """
    conn.execute(feed_sql(until))
    conn.execute(f"TRUNCATE {HISTORY}, {LOADS}")
    conn.execute(STEP_TABLES)  # puts the unknown row back
    conn.execute(rebuild_sql())
    conn.execute("ANALYZE stg_versions")  # statistics, so the planner joins it well
    conn.execute(register_sql("stg_versions"))
    n = conn.execute(insert_versions_sql("stg_versions")).rowcount
    # the log: every day of the feed counts as loaded, with what a day-by-day load would write
    conn.execute(f"""
        INSERT INTO {LOADS}
        SELECT f.purchase_day, f.rows_in, 0, COALESCE(v.opened, 0), 1, now()
        FROM (SELECT purchase_day, count(*) AS rows_in FROM stg_feed GROUP BY 1) AS f
        LEFT JOIN (SELECT valid_from::date AS day, count(*) AS opened
                   FROM stg_versions GROUP BY 1) AS v ON v.day = f.purchase_day
    """)
    return n


# The checks: (what, the number found, the number it must be). Run after any load, with
# stg_feed holding every loaded day.
CHECKS = (
    (
        "persons in the history = persons in the loaded orders",
        f"SELECT count(DISTINCT customer_unique_id) FROM {HISTORY} WHERE customer_key <> {UNKNOWN}",
        (
            "SELECT count(DISTINCT customer_unique_id) FROM stg_feed "
            f"WHERE purchase_day <= (SELECT max(batch_day) FROM {LOADS})"
        ),
    ),
    (
        "current versions = persons (one each)",
        f"SELECT count(*) FROM {HISTORY} WHERE is_current AND customer_key <> {UNKNOWN}",
        f"SELECT count(DISTINCT customer_unique_id) FROM {HISTORY} WHERE customer_key <> {UNKNOWN}",
    ),
    (
        "gaps or overlaps between versions",
        f"""SELECT count(*) FROM (
                SELECT valid_to, lead(valid_from) OVER (PARTITION BY customer_unique_id
                                                         ORDER BY valid_from) AS next_from,
                       version, row_number() OVER (PARTITION BY customer_unique_id
                                                   ORDER BY valid_from) AS nth
                FROM {HISTORY} WHERE customer_key <> {UNKNOWN}) AS v
            WHERE (next_from IS NOT NULL AND valid_to <> next_from)
               OR (next_from IS NULL AND valid_to <> {END_SQL})
               OR version <> nth""",
        "SELECT 0",
    ),
    (
        "orders whose version has another address",
        f"""SELECT count(*) FROM stg_feed AS f
            LEFT JOIN {HISTORY} AS h
              ON h.customer_unique_id = f.customer_unique_id
             AND h.valid_from <= f.purchased_at AND f.purchased_at < h.valid_to
            WHERE f.purchase_day <= (SELECT max(batch_day) FROM {LOADS})
              AND (h.customer_version_key IS NULL
                   OR (h.zip_code_prefix, h.city, h.state)
                      IS DISTINCT FROM (f.zip_code_prefix, f.city, f.state))""",
        "SELECT 0",
    ),
    (
        "version keys different from the key map",
        f"""SELECT count(*) FROM {HISTORY} AS h
            LEFT JOIN star.key_map AS m
              ON m.dimension = '{VERSION_DIMENSION}' AND m.business_key = {version_business_key("h")}
            WHERE h.customer_key <> {UNKNOWN}
              AND m.surrogate_key IS DISTINCT FROM h.customer_version_key""",
        "SELECT 0",
    ),
    (
        "rows different from a full rebuild",
        f"""SELECT count(*) FROM (
                (SELECT customer_unique_id, version, zip_code_prefix, city, state,
                        valid_from, valid_to FROM stg_versions
                 EXCEPT
                 SELECT customer_unique_id, version, zip_code_prefix, city, state,
                        valid_from, valid_to FROM {HISTORY} WHERE customer_key <> {UNKNOWN})
                UNION ALL
                (SELECT customer_unique_id, version, zip_code_prefix, city, state,
                        valid_from, valid_to FROM {HISTORY} WHERE customer_key <> {UNKNOWN}
                 EXCEPT
                 SELECT customer_unique_id, version, zip_code_prefix, city, state,
                        valid_from, valid_to FROM stg_versions)) AS d""",
        "SELECT 0",
    ),
)

# A fingerprint of the whole history: md5 of all its rows in key order. One changed value
# anywhere changes it completely ('Idempotency: safe to run twice').
FINGERPRINT = f"""
SELECT md5(string_agg(h::text, '|' ORDER BY customer_version_key)) FROM {HISTORY} AS h
"""


def check(conn) -> list[tuple[str, object, object]]:
    """Run every check and raise an error if one fails.

    In:  a connection after a load. It makes stg_feed (all orders) and stg_versions (the full
         rebuild up to the last loaded day) itself, to compare with.
    Out: [(what, found, expected), ...], all equal.
    """
    last = conn.execute(f"SELECT max(batch_day) FROM {LOADS}").fetchone()[0]
    conn.execute(feed_sql())
    conn.execute(rebuild_sql(last))
    results = []
    for what, found_sql, expected_sql in CHECKS:
        found = conn.execute(found_sql).fetchone()[0]
        results.append((what, found, conn.execute(expected_sql).fetchone()[0]))
    wrong = [r for r in results if r[1] != r[2]]
    if wrong:
        raise RuntimeError(f"the customer history does not pass its checks: {wrong}")
    return results


def summary(conn) -> dict[str, object]:
    """A few numbers about the history: rows, persons with several versions, size, fingerprint."""
    rows, persons, changed, most = conn.execute(f"""
        SELECT count(*), count(DISTINCT customer_unique_id),
               count(*) - count(DISTINCT customer_unique_id), max(version)
        FROM {HISTORY} WHERE customer_key <> {UNKNOWN}
    """).fetchone()
    size = conn.execute(f"SELECT pg_total_relation_size('{HISTORY}')").fetchone()[0]
    return {
        "versions": rows,
        "persons": persons,
        "changes": changed,
        "most versions of one person": most,
        "size MB": round(size / 1e6, 1),
        "fingerprint": conn.execute(FINGERPRINT).fetchone()[0],
    }


def main() -> None:
    """Load the customer history (day by day, one day, or a full rebuild) and check it."""
    parser = argparse.ArgumentParser(description="Keep every address of every customer (SCD 2).")
    parser.add_argument("--until", type=date.fromisoformat, help="load only up to this day")
    parser.add_argument("--day", type=date.fromisoformat, help="load (again) only this day")
    parser.add_argument("--rebuild", action="store_true", help="make the history again in one go")
    args = parser.parse_args()

    from orbit.data.shop_db import connect  # here, so that importing this file needs no database

    started = time.perf_counter()
    with connect() as conn:
        prepare(conn)
        conn.commit()
        if args.rebuild:
            print("Full rebuild from the shop's history (one transaction):")
            n = rebuild(conn, args.until)
            conn.commit()
            print(f"  {n:,} versions in {time.perf_counter() - started:.2f} s")
        elif args.day:
            conn.execute(feed_sql(only=args.day))
            r = load_day(conn, args.day)
            conn.commit()
            print(
                f"Loaded {args.day}: {r['rows_in']} rows in the batch, {r['skipped']} skipped "
                f"(already known), {r['closed']} versions closed, {r['opened']} opened."
            )
        else:
            print("Loading the addresses day by day, in time order (one transaction per day):")
            done = catch_up(conn, args.until, commit_each=True)
            if not done:
                print("  every day is loaded already: nothing to do.")
            else:
                seconds = sorted(d["seconds"] for d in done)
                print(
                    f"  {len(done)} days ({done[0]['day']} to {done[-1]['day']}): "
                    f"{sum(d['rows_in'] for d in done):,} rows, "
                    f"{sum(d['closed'] for d in done):,} versions closed, "
                    f"{sum(d['opened'] for d in done):,} opened; "
                    f"{sum(seconds):.1f} s, median {1000 * seconds[len(seconds) // 2]:.0f} ms a day"
                )
        print("Checks:")
        for what, found, expected in check(conn):
            print(f"  {what:<55} {found:>8,}  expected {expected:>8,}  ok")
        for name, value in summary(conn).items():
            print(f"  {name:<30} {value:,}" if isinstance(value, int) else f"  {name:<30} {value}")
        conn.rollback()  # the checks only read; their staging tables go
    print(f"Done in {time.perf_counter() - started:.1f} s.")


if __name__ == "__main__":
    main()
