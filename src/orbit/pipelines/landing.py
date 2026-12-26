"""Pick up the files that a partner uploads into a landing folder ('Run it every night: cron').

A partner company sends Orbit one file of orders per day over SFTP (a way to copy files to
another computer over SSH, the encrypted connection used to log in to servers). The files land
in a folder at irregular times, and an upload takes a while: a half-uploaded file looks like a
normal file. This module picks up only the files that are complete, hands each one to the
orders pipeline exactly once, keeps the original, and says when a day's file has not come.

How to run it, from the project folder (~/orbit):

    # 1. Play the partner: upload the file of one day into the landing folder, the way our
    #    partner agreed to (under a temporary name ending in .part, renamed when complete).
    uv run python -m orbit.pipelines.landing upload 2018-08-03

    # 2. The pick-up step of the nightly job: every complete file goes to the pipeline's drop
    #    folder, the original to processed/ (or failed/), one line per file into the manifest.
    uv run python -m orbit.pipelines.landing pickup

    # 3. Has the file of a day arrived? Exit code 0 if yes, 3 if not (the nightly job stops).
    uv run python -m orbit.pipelines.landing expect 2018-08-03

Other code of Orbit uses it like this:

    from orbit.pipelines import landing
    for picked in landing.pick_up(landing.LANDING, landing.DROPS):
        print(picked.name, picked.status, picked.reason)

What pick_up() does with the landing folder data/landing/orders/:
    1. Lists incoming/ and keeps only the files that are COMPLETE (ready_files): not hidden,
       not ending in .part, .tmp or .filepart (names that upload programs use while a file is
       still coming), with a marker file NAME.done next to it when markers are required, and
       not changed for settle_seconds (for partners that write under the final name).
    2. For each complete file, oldest first: computes its SHA-256 checksum and looks in the
       manifest (data/landing/orders/manifest.csv, one line per file ever picked up). The same
       name with the same checksum was already delivered: the copy is a duplicate, and it is
       NOT delivered again.
    3. Checks the file as a whole: a name orders_YYYY-MM-DD.csv, UTF-8 text, the header of the
       orders pipeline. A file that fails goes to failed/ with its reason; rows are checked
       later, by the pipeline itself.
    4. Delivers a good file: copies it into the drop folder data/drops/orders/ under its name,
       atomically (a temporary file in that folder, then one rename: module idempotent), and
       writes its line into the manifest.
    5. Moves the original from incoming/ to processed/ (or failed/), with the first 8
       characters of its checksum in the name, by a rename: atomic, because the three folders
       sit side by side on one file system.
   A crash between two steps is harmless: delivering twice writes the same bytes, and a file
   whose line is already in the manifest is treated as a duplicate.

Words used below:
    SFTP             SSH File Transfer Protocol: copying files to and from another computer
                     over an encrypted SSH connection; the partner logs in with its own account
                     and may only write into the landing folder
    landing folder   the folder where files from outside arrive; nothing else writes there
    complete file    a file whose upload has finished; the three signs used here: its final
                     name (temporary name while uploading), a marker file, or no change for a
                     while (settle time)
    marker file      an empty file NAME.done that the partner uploads AFTER the data file, to
                     say "the file NAME is complete"
    manifest         the list of every file picked up: name, checksum, size, day, what was done
                     with it and why, and when; so a file is never delivered twice
    checksum         a fingerprint of all the bytes of a file (SHA-256): the same bytes give the
                     same 64 characters, one changed byte gives completely different ones
    atomic           all or nothing: a reader sees the whole old file or the whole new one
    exit code        the number a program gives back when it ends: 0 success, anything else a
                     failure; the nightly job stops at the first non-zero one
"""

import argparse
import csv
import logging
import os
import shutil
import sys
import tempfile
import time
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path

from orbit.pipelines import idempotent, orders_pipeline

# Where things live (inside data/, which git ignores).
PROJECT = orders_pipeline.PROJECT
LANDING = PROJECT / "data" / "landing" / "orders"  # the partner's landing folder for orders
DROPS = orders_pipeline.DROPS  # data/drops/orders/: the folder the orders pipeline reads
LOGS = orders_pipeline.LOGS

# The three sub-folders of a landing folder, and the manifest next to them.
INCOMING, PROCESSED, FAILED = "incoming", "processed", "failed"
MANIFEST = "manifest.csv"
MANIFEST_COLUMNS = ("picked_at", "name", "sha256", "bytes", "day", "status", "reason")

# Endings that upload programs give a file while it is still coming: our partner uploads
# orders_2018-08-03.csv.part and renames it when the upload is complete; WinSCP uses .filepart.
PARTIAL_SUFFIXES = (".part", ".tmp", ".filepart")
MARKER_SUFFIX = ".done"  # orders_2018-08-03.csv.done says "orders_2018-08-03.csv is complete"

# What pick_up() did with a file (the column "status" of the manifest).
DELIVERED = "delivered"  # a new file, copied into the drop folder
REPLACED = "replaced"  # a new version of a file delivered before (another checksum)
DUPLICATE = "duplicate"  # the same name and bytes as a file delivered before: not delivered
REFUSED = "failed"  # the file as a whole is wrong: moved to failed/, not delivered

# The exit code of `expect` when the day's file is not there. 1 is taken by "a step failed";
# a separate number lets a script (or a person) tell "the input has not come" apart.
EXIT_MISSING = 3

log = logging.getLogger("orbit.pipelines.landing")


@dataclass
class Picked:
    """What happened to one file of incoming/: its name, status (one of the four above), the
    reason when it failed, its day, checksum, and where its original went."""

    name: str
    status: str
    reason: str
    day: date | None
    sha256: str
    moved_to: Path


# ---------------------------------------------------------------------------------------------
# 1. Which files are complete?
# ---------------------------------------------------------------------------------------------


def is_partial(path: Path) -> bool:
    """True for a name that is not a finished data file: hidden (starts with a dot), still
    uploading (.part, .tmp, .filepart), or a marker file itself (.done)."""
    name = path.name
    return name.startswith(".") or name.endswith((*PARTIAL_SUFFIXES, MARKER_SUFFIX))


def ready_files(
    incoming: Path,
    now: float | None = None,
    settle_seconds: float = 0,
    require_marker: bool = False,
) -> list[Path]:
    """The complete files of the incoming folder, oldest first.

    In:  the folder; now (seconds since 1970, as time.time() gives; None = the clock);
         settle_seconds: a file changed less than this many seconds ago is skipped, because a
         partner that writes under the final name may still be writing it (0 = no wait);
         require_marker: a file counts only when its marker NAME.done is there too.
    Out: the files, sorted by the time they were last changed, then by name.
    A file that is skipped now stays in incoming/ and is looked at again by the next run.
    """
    now = time.time() if now is None else now
    ready = []
    for path in incoming.iterdir() if incoming.is_dir() else []:
        if not path.is_file() or is_partial(path):
            continue
        if require_marker and not path.with_name(path.name + MARKER_SUFFIX).exists():
            continue  # the partner has not said "complete" yet
        if now - path.stat().st_mtime < settle_seconds:
            continue  # changed a moment ago: maybe still being written
        ready.append(path)
    return sorted(ready, key=lambda p: (p.stat().st_mtime, p.name))


# ---------------------------------------------------------------------------------------------
# 2. The manifest: every file ever picked up.
# ---------------------------------------------------------------------------------------------


def read_manifest(path: Path) -> list[dict]:
    """The lines of the manifest as dictionaries (an empty list if there is no manifest yet)."""
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def append_manifest(path: Path, record: dict) -> None:
    """Add one line to the manifest (with the header if the file is new), and put it on the
    disk at once with fsync. The manifest is a history, like a log: lines are only added."""
    new = not path.exists()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=MANIFEST_COLUMNS)
        if new:
            writer.writeheader()
        writer.writerow(record)
        file.flush()  # from Python's buffer to the operating system
        os.fsync(file.fileno())  # from the operating system to the disk


# ---------------------------------------------------------------------------------------------
# 3. Is the file right as a whole?
# ---------------------------------------------------------------------------------------------


def file_problem(path: Path) -> str | None:
    """Why the file cannot be a drop of the orders pipeline, or None if it can.

    Reasons: bad_name (not orders_YYYY-MM-DD.csv with a real date), empty (0 bytes),
    not_utf8 (the first line is not UTF-8 text), wrong_header (not the nine columns of the
    pipeline, in order). Only the name and the first line are read: the rows are the
    pipeline's job, which rejects bad rows one by one.
    """
    if day_of(path.name) is None:
        return "bad_name"
    if path.stat().st_size == 0:
        return "empty"
    try:
        # utf-8-sig also accepts a file that starts with a byte order mark (Excel writes one).
        with path.open(newline="", encoding="utf-8-sig") as file:
            header = next(csv.reader(file), [])
    except UnicodeDecodeError:
        return "not_utf8"
    if tuple(name.strip() for name in header) != orders_pipeline.COLUMNS:
        return "wrong_header"
    return None


def day_of(name: str) -> date | None:
    """The day a file is for, from its name: orders_2018-08-03.csv -> date(2018, 8, 3);
    None for any other name, or a date that does not exist (orders_2018-02-30.csv)."""
    match = orders_pipeline.DROP_NAME.match(name)
    if match is None:
        return None
    try:
        return date.fromisoformat(match.group(1))
    except ValueError:
        return None


# ---------------------------------------------------------------------------------------------
# 4. The pick-up step.
# ---------------------------------------------------------------------------------------------


def _archive_name(path: Path, sha256: str) -> str:
    """orders_2018-08-03.csv with checksum 3f9a1c2e... -> orders_2018-08-03.3f9a1c2e.csv: two
    versions of the same file never overwrite each other in processed/ or failed/."""
    return f"{path.stem}.{sha256[:8]}{path.suffix}"


def pick_up(
    landing: Path = LANDING,
    drops: Path = DROPS,
    now: float | None = None,
    settle_seconds: float = 0,
    require_marker: bool = False,
) -> list[Picked]:
    """Pick up every complete file of landing/incoming/: the five steps at the top.

    In:  the landing folder (with incoming/, processed/, failed/ and manifest.csv inside;
         created if missing), the drop folder to deliver into, and the settings of
         ready_files(). Out: one Picked per file handled, in the order handled.
    Assumes one pick-up at a time (the nightly job holds a run lock while it runs).
    """
    incoming, manifest = landing / INCOMING, landing / MANIFEST
    for folder in (incoming, landing / PROCESSED, landing / FAILED):
        folder.mkdir(parents=True, exist_ok=True)
    # What was delivered before: {(name, checksum)} and the names, from the manifest.
    done = read_manifest(manifest)
    delivered = {(r["name"], r["sha256"]) for r in done if r["status"] in (DELIVERED, REPLACED)}
    names_before = {name for name, _ in delivered}

    results = []
    for path in ready_files(incoming, now, settle_seconds, require_marker):
        sha256 = idempotent.file_checksum(path)
        day = day_of(path.name)
        reason = ""
        if (path.name, sha256) in delivered:
            status = DUPLICATE  # step 2: the same bytes came before; never deliver twice
        else:
            reason = file_problem(path) or ""  # step 3
            if reason:
                status = REFUSED
            else:
                # Step 4: copy into the drop folder under the real name, atomically, so that
                # the pipeline never reads half a drop. A copy, not a move: the original is
                # kept untouched in processed/, as it came.
                with idempotent.atomic_path(drops / path.name) as temp:
                    shutil.copyfile(path, temp)
                status = REPLACED if path.name in names_before else DELIVERED
                delivered.add((path.name, sha256))
                names_before.add(path.name)
        size = path.stat().st_size
        append_manifest(
            manifest,
            {
                # The time of the pick-up (UTC): history, like a log line, never data.
                "picked_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "name": path.name,
                "sha256": sha256,
                "bytes": size,
                "day": day.isoformat() if day else "",
                "status": status,
                "reason": reason,
            },
        )
        # Step 5: the original leaves incoming/ by a rename (atomic on one file system).
        folder = landing / (FAILED if status == REFUSED else PROCESSED)
        target = folder / _archive_name(path, sha256)
        os.replace(path, target)
        path.with_name(path.name + MARKER_SUFFIX).unlink(missing_ok=True)  # its marker, if any
        results.append(Picked(path.name, status, reason, day, sha256, target))
        if status == REFUSED:
            log.error("picked %s: %s (%s) -> %s", path.name, status, reason, target.parent.name)
        else:
            log.info("picked %s: %s bytes=%d sha256=%s", path.name, status, size, sha256[:8])
    log.info(
        "pickup done: landing=%s files=%d delivered=%d replaced=%d duplicate=%d failed=%d",
        landing, len(results), *(sum(r.status == s for r in results) for s in
        (DELIVERED, REPLACED, DUPLICATE, REFUSED)),
    )  # fmt: skip
    return results


def missing_days(drops: Path, days: list[date]) -> list[date]:
    """The days among `days` whose drop orders_YYYY-MM-DD.csv is not in the drop folder."""
    return [day for day in days if not (drops / f"orders_{day.isoformat()}.csv").is_file()]


# ---------------------------------------------------------------------------------------------
# 5. Playing the partner (for practice and tests).
# ---------------------------------------------------------------------------------------------


def upload(
    day: date,
    landing: Path = LANDING,
    raw: Path = orders_pipeline.RAW,
    marker: bool = False,
    source: Path | None = None,
) -> Path:
    """Do what the partner's upload program does: put the file of one day into incoming/.

    In:  the day; the landing folder; the folder of the shop's CSV files; marker: also write the
         marker NAME.done after the file; source: a file to upload instead of making one (it
         is uploaded under its own name).
    Out: the final path in incoming/.
    The file is made by orders_pipeline.make_drop() (the shop's real rows of that day plus the
    made-up broken rows) in a temporary folder, then written into incoming/ under the name
    NAME.part, and renamed to NAME when it is complete: the agreement with our partner.
    """
    incoming = landing / INCOMING
    incoming.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        made = source if source is not None else orders_pipeline.make_drop(day, raw, Path(folder))
        final = incoming / made.name
        partial = final.with_name(final.name + ".part")
        shutil.copyfile(made, partial)  # the upload, while it is going on, has the .part name
        os.replace(partial, final)  # complete: the partner renames it
    if marker:
        final.with_name(final.name + MARKER_SUFFIX).touch()  # "the file above is complete"
    return final


# ---------------------------------------------------------------------------------------------
# The terminal.
# ---------------------------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    """The command line: upload DAY, pickup, or expect DAY.

    Exit codes: 0 when it worked; for expect, EXIT_MISSING (3) when the day's drop has not
    arrived. A file moved to failed/ by pickup does not change pickup's exit code (it is
    logged as ERROR): that file's day then stops at expect, and the other days go on.
    """
    parser = argparse.ArgumentParser(description="Pick up the partner's files from landing.")
    parser.add_argument("--log-file", type=Path, default=LOGS / "landing.log")
    commands = parser.add_subparsers(dest="command", required=True)
    up = commands.add_parser("upload", help="play the partner: upload one day's file")
    up.add_argument("day", type=date.fromisoformat, help="such as 2018-08-03")
    up.add_argument("--landing", type=Path, default=LANDING)
    up.add_argument("--marker", action="store_true", help="also upload NAME.done after it")
    up.add_argument("--file", type=Path, help="upload this file instead of making one")
    pick = commands.add_parser("pickup", help="deliver every complete file of incoming/")
    pick.add_argument("--landing", type=Path, default=LANDING)
    pick.add_argument("--drops", type=Path, default=DROPS)
    pick.add_argument("--settle", type=float, default=0, help="seconds without change")
    pick.add_argument("--require-marker", action="store_true", help="only files with NAME.done")
    expect = commands.add_parser("expect", help="exit 3 if the day's drop has not arrived")
    expect.add_argument("day", type=date.fromisoformat)
    expect.add_argument("--drops", type=Path, default=DROPS)
    args = parser.parse_args(argv)

    orders_pipeline.setup_logging(args.log_file)  # the same format as the pipeline's log

    if args.command == "upload":
        path = upload(args.day, args.landing, marker=args.marker, source=args.file)
        log.info("uploaded %s", path)
        return 0
    if args.command == "pickup":
        pick_up(args.landing, args.drops, None, args.settle, args.require_marker)
        return 0
    if missing_days(args.drops, [args.day]):
        log.error("expected file orders_%s.csv has not arrived in %s", args.day, args.drops)
        return EXIT_MISSING
    log.info("expected file orders_%s.csv is there", args.day)
    return 0


if __name__ == "__main__":
    sys.exit(main())
