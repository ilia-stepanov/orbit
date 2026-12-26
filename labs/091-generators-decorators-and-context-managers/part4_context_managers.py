"""Part 4: context managers and the with statement. Predict each part, then run it.

Run (from the project folder, ~/orbit):

    uv run python labs/091-generators-decorators-and-context-managers/part4_context_managers.py

It needs no database, no graphics card and no network, and takes about a second. It writes
only into temporary folders that it deletes again (in the system's folder for temporary
files, /tmp on our server).

What the script does:
    1. open() in a with block: the file is closed when the block ends, also when the block
       raises an exception.
    2. What `with` does, step by step: a class that prints when __enter__ and __exit__ run,
       and the three arguments __exit__ gets (the kind of exception, the exception, and its
       traceback), for a block that ends well and for one that raises.
    3. A timer block written as a class: it logs the time of the block in every case, also
       when the block fails, and lets the exception through.
    4. Suppressing: an __exit__ that returns True swallows the exception, and the program
       goes on after the block. contextlib.suppress does the same for named exceptions.
    5. contextlib.contextmanager: the same idea written as a generator. A temporary folder
       that is always deleted, thanks to try/finally around the `yield`; and the broken
       version without try/finally, which leaves its folder behind when the block fails.
    6. The pipeline's own context manager: atomic_path() of 'Idempotency: safe to run twice'
       (src/orbit/pipelines/idempotent.py). A write that fails halfway leaves the old file
       exactly as it was, and no temporary file.

Words used below:
    context manager   an object that sets something up when a with block starts (__enter__)
                      and cleans up when it ends (__exit__), however it ends
    with statement    `with manager as name:` calls manager.__enter__(), puts what it returns
                      on `name`, runs the block, then calls manager.__exit__(...)
    exception         Python's way of saying "this cannot go on" ('A small pipeline: read,
                      check, write'); raised, it travels up until something catches it
    traceback         the record of the calls that led to an exception; Python prints it when
                      nobody catches the exception
    suppress          make an exception disappear: the code after the with block runs as if
                      nothing had happened
    try/finally       the `finally` block runs whether the `try` block ended well or raised
    contextlib        Python's module of tools for context managers
    atomic            all or nothing: a reader sees the old file or the new one, never a mix
"""

import contextlib
import logging
import shutil
import sys
import tempfile
import time
from pathlib import Path

# Make `import orbit...` work when this file is run directly: the package lives in src/.
PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "src"))
from orbit.pipelines.idempotent import atomic_path, leftovers

log = logging.getLogger("orbit.labs.context_managers")  # the name written out, as in 081
logging.basicConfig(
    stream=sys.stdout, level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s"
)
WORK = Path(tempfile.mkdtemp(prefix="lab091-"))  # one temporary folder for the whole script

# --- 1. open() in a with block ---------------------------------------------------------------------

print("=== Part 1: open() in a with block ===")
path = WORK / "orders.csv"
with open(path, "w", encoding="utf-8") as file:
    file.write("order_id,price\no1,10.0\n")
    print("inside the block: file.closed =", file.closed)
print("after the block:  file.closed =", file.closed)
try:
    with open(path, encoding="utf-8") as file:
        header = file.readline()
        raise ValueError("a broken row")  # the block fails halfway
except ValueError:
    print("after a block that raised: file.closed =", file.closed)
print()


# --- 2. What `with` does, step by step --------------------------------------------------------------


class Show:
    """A context manager that prints when each of its two methods runs, and with what."""

    def __enter__(self):
        print("    __enter__ runs; what it returns is put on the name after `as`")
        return "the value after as"

    def __exit__(self, exc_type, exc, tb):
        """Runs when the block ends. The three arguments describe the exception, if any.

        exc_type  the kind of exception (a class, such as ValueError), or None
        exc       the exception itself, with its message, or None
        tb        the traceback (where it happened; tb.tb_lineno is the line), or None
        Returns:  a true value to swallow the exception; None or False to let it through.
        """
        line = tb.tb_lineno if tb is not None else None
        print(f"    __exit__(exc_type={exc_type}, exc={exc!r}, tb at line {line})")
        return False  # never swallow


print("=== Part 2: what with does ===")
print("a block that ends well:")
with Show() as value:
    print("    the block runs; value =", repr(value))
print("a block that raises:")
try:
    with Show():
        print("    the block runs and raises KeyError")
        raise KeyError("order_id")
except KeyError as error:
    print("    the KeyError came through, after __exit__:", repr(error))
print()


# --- 3. A timer block, written as a class -----------------------------------------------------------


class TimerBlock:
    """Time a block of code and log the time, in every case.

    In:  a label for the log line. Use:  with TimerBlock("load the day"): ...
    The log line says whether the block failed, and with which exception. The exception is
    not swallowed: the caller still sees it.
    """

    def __init__(self, label):
        self.label = label
        self.seconds = None  # filled in when the block ends

    def __enter__(self):
        self.started = time.perf_counter()  # the stopwatch starts when the block starts
        return self  # so that `with TimerBlock(...) as timer:` can read timer.seconds later

    def __exit__(self, exc_type, exc, tb):
        self.seconds = time.perf_counter() - self.started
        if exc_type is None:
            log.info("%s took %.1f ms", self.label, self.seconds * 1000)
        else:
            log.warning(
                "%s failed after %.1f ms: %s", self.label, self.seconds * 1000, exc_type.__name__
            )
        return False  # let the exception through


print("=== Part 3: a timer block that logs in every case ===")
with TimerBlock("sum the fares") as timer:
    total = sum(range(1_000_000))
print("timer.seconds was kept:", timer.seconds is not None)
try:
    with TimerBlock("load the day"):
        time.sleep(0.02)
        raise FileNotFoundError("orders_2018-08-01.csv")
except FileNotFoundError as error:
    print("the caller still gets the error:", repr(error))
print()


# --- 4. Suppressing an exception ---------------------------------------------------------------------


class IgnoreMissingFile:
    """Swallow FileNotFoundError, and only it: __exit__ returns True for that kind alone."""

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return exc_type is not None and issubclass(exc_type, FileNotFoundError)


print("=== Part 4: suppressing ===")
with IgnoreMissingFile():
    (WORK / "yesterday.tmp").unlink()  # the file does not exist: FileNotFoundError
    print("this line is never reached: the block stops at the exception")
print("after the block: the program goes on, the error is gone")
with contextlib.suppress(FileNotFoundError):  # Python's ready-made version
    (WORK / "yesterday.tmp").unlink()
print("contextlib.suppress(FileNotFoundError): the same")
try:
    with IgnoreMissingFile():
        raise PermissionError("not allowed")  # another kind: not swallowed
except PermissionError:
    print("a PermissionError is not swallowed: only the named kind is")
print()


# --- 5. contextlib.contextmanager --------------------------------------------------------------------


@contextlib.contextmanager
def scratch_folder(parent):
    """Make a new empty folder under `parent`, hand it out, and always delete it afterwards.

    The code before `yield` is the __enter__; the value yielded goes after `as`; the code in
    `finally` is the __exit__. If the block raises, the exception is raised again INSIDE this
    generator, at the `yield` line, so only a try/finally around the yield can clean up.
    """
    folder = Path(tempfile.mkdtemp(dir=parent, prefix="scratch-"))  # a new folder, unique name
    try:
        yield folder
    finally:
        shutil.rmtree(folder)  # delete the folder and everything in it


@contextlib.contextmanager
def scratch_folder_broken(parent):
    """The same WITHOUT try/finally: the cleanup line is skipped when the block raises."""
    folder = Path(tempfile.mkdtemp(dir=parent, prefix="broken-"))
    yield folder
    shutil.rmtree(folder)  # never reached when the block raises


print("=== Part 5: contextlib.contextmanager ===")
with scratch_folder(WORK) as folder:
    (folder / "part-0.csv").write_text("ride,fare\n", encoding="utf-8")
    print(
        "inside: the folder exists:",
        folder.exists(),
        "| files:",
        [p.name for p in folder.iterdir()],
    )
print("after a block that ended well: exists =", folder.exists())
try:
    with scratch_folder(WORK) as folder:
        (folder / "part-0.csv").write_text("ride,fare\n", encoding="utf-8")
        raise ValueError("the job failed halfway")
except ValueError:
    print("after a block that raised:      exists =", folder.exists())
try:
    with scratch_folder_broken(WORK) as folder:
        raise ValueError("the job failed halfway")
except ValueError:
    print(
        "the broken version, after a block that raised: exists =", folder.exists(), "(left behind)"
    )
print()


# --- 6. The pipeline's own context manager: atomic_path() ---------------------------------------------

print("=== Part 6: atomic_path() of 'Idempotency: safe to run twice' ===")
day = WORK / "lake" / "orders" / "day=2018-08-01" / "orders.csv"
with atomic_path(day) as temp:  # a temporary path in the same folder as the real file
    print("we write into:", temp.name)
    temp.write_text("order_id,price\no1,10.0\no2,20.0\n", encoding="utf-8")
print(
    "after the block: the real file holds", day.read_text(encoding="utf-8").count("\n") - 1, "rows"
)
try:
    with atomic_path(day) as temp:
        temp.write_text("order_id,price\no1,10.0\n", encoding="utf-8")  # half the new day
        raise RuntimeError("the job died halfway")
except RuntimeError:
    print(
        "a write that failed halfway: the real file still holds",
        day.read_text(encoding="utf-8").count("\n") - 1,
        "rows",
    )
    print("temporary files left next to it:", leftovers(day))

shutil.rmtree(WORK)  # the script's own temporary folder (scratch_folder_broken's one included)
