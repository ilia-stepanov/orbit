"""Tests for the lab of iteration 015 (transactions and isolation).

Most tests need no database: they check the small helpers of the lab script.
    begin_sql()      builds the BEGIN ISOLATION LEVEL ... command and refuses typos
    is_retryable()   says which errors mean "try the whole transaction again"
    with_retry()     runs a transaction again after such an error, and only then
    PREVENTS         the table of what each isolation level prevents in PostgreSQL

The last test plays all seven scenes against the real database and checks what each one
found. It is skipped when PostgreSQL cannot be reached. It works in a schema of its own,
lab015_test_<process id>, which it deletes at the end; the shop's tables are only read.
"""

import os
import sys
from pathlib import Path

import psycopg
import pytest
from psycopg import errors

LAB = Path(__file__).parent.parent / "labs" / "015-transactions-and-isolation"
sys.path.insert(0, str(LAB))  # so that "import two_connections" finds the lab's file

# This import must come after the line above.
import two_connections as lab


def test_begin_sql_names_the_level():
    assert lab.begin_sql("REPEATABLE READ") == "BEGIN ISOLATION LEVEL REPEATABLE READ"


def test_begin_sql_refuses_a_typo():
    with pytest.raises(ValueError):
        lab.begin_sql("REPEATABLE READS")


def test_retryable_errors_are_serialization_failures_and_deadlocks():
    assert lab.is_retryable(errors.SerializationFailure())  # SQLSTATE 40001
    assert lab.is_retryable(errors.DeadlockDetected())  # SQLSTATE 40P01
    assert not lab.is_retryable(errors.UniqueViolation())  # 23505: a retry fails again
    assert not lab.is_retryable(ValueError("not a database error"))


def test_with_retry_tries_again_after_a_serialization_failure():
    calls = []

    def work():  # fails twice, then succeeds, like a busy row
        calls.append(1)
        if len(calls) < 3:
            raise errors.SerializationFailure()
        return "sold"

    assert lab.with_retry(work) == ("sold", 2)  # the result, and 2 retries


def test_with_retry_does_not_retry_other_errors():
    calls = []

    def work():
        calls.append(1)
        raise errors.UniqueViolation()

    with pytest.raises(errors.UniqueViolation):
        lab.with_retry(work)
    assert len(calls) == 1


def test_with_retry_gives_up_after_the_last_attempt():
    def work():
        raise errors.DeadlockDetected()

    with pytest.raises(errors.DeadlockDetected):
        lab.with_retry(work, attempts=3)


def test_read_uncommitted_is_read_committed_in_postgres():
    assert lab.PREVENTS["READ UNCOMMITTED"] == lab.PREVENTS["READ COMMITTED"]
    assert lab.PREVENTS["READ UNCOMMITTED"]["dirty read"]


def test_each_level_prevents_at_least_what_the_level_below_prevents():
    for lower, higher in zip(lab.LEVELS, lab.LEVELS[1:], strict=False):
        for problem, prevented in lab.PREVENTS[lower].items():
            assert prevented <= lab.PREVENTS[higher][problem], (lower, higher, problem)
    assert all(lab.PREVENTS["SERIALIZABLE"].values())


def database_reachable() -> bool:
    """True if the shop's database answers within two seconds."""
    try:
        with lab.connect(connect_timeout=2) as conn:
            conn.execute("SELECT count(*) FROM orders")
        return True
    except (psycopg.Error, SystemExit):  # SystemExit: no password in .env
        return False


@pytest.mark.skipif(not database_reachable(), reason="PostgreSQL with the shop is not reachable")
def test_the_seven_scenes_against_postgres():
    # One schema per test process, so two test runs at the same time do not collide.
    results = lab.play(schema=f"lab015_test_{os.getpid()}")
    found = {(number, extra[0] if extra else None): f for number, _, extra, f in results}
    assert found[(1, None)]["dirty read"] is False
    assert found[(2, "READ COMMITTED")]["non-repeatable read"] is True
    assert found[(2, "REPEATABLE READ")]["non-repeatable read"] is False
    assert found[(3, "READ COMMITTED")]["phantom read"] is True
    assert found[(3, "REPEATABLE READ")]["phantom read"] is False
    assert found[(4, None)] == {"read then write": 9, "units - 1": 8}
    assert found[(5, None)] == {"for update": 8, "error": "40001", "repeatable read + retry": 8}
    assert found[(6, "REPEATABLE READ")]["total"] == 110
    assert found[(6, "SERIALIZABLE")]["error"] == "40001"
    assert found[(6, "SERIALIZABLE")]["total"] == 95
    deadlock = found[(7, None)]
    assert sorted(deadlock["outcome"].values()) == ["stopped", "went on"]
    assert deadlock["same order, units"] == (8, 8)
