"""Tests for the pick-up step of the landing folder ('Run it every night: cron').

What is checked:
    - which files count as complete: not hidden, not .part/.tmp/.filepart, not a marker; with
      require_marker only files with NAME.done; with a settle time only files not changed
      for that long;
    - pick_up(): a good file is copied into the drop folder and its original moved to
      processed/ (with its checksum in the name), one manifest line per file; the same file
      again is a duplicate and is not delivered again; a corrected file replaces the drop; a
      file with a wrong name, no bytes, no UTF-8 or a wrong header goes to failed/ and is not
      delivered; a crash after the manifest line but before the move is harmless;
    - expect: exit code 0 when the day's drop is there, 3 when it is not;
    - upload(): the file appears under its final name, with no .part left, and a marker if
      asked.

How to run it, from the project folder (~/orbit):

    uv run pytest tests/test_pipelines_landing.py

Words used below:
    landing folder  where a partner's files arrive: incoming/, processed/, failed/, manifest.csv
    drop folder     the folder the orders pipeline reads its input from
    tmp_path        a fixture pytest provides: a new empty folder for each test
Nothing here writes into data/, and nothing needs the network or the real Olist files.
"""

import os
import time
from datetime import date
from pathlib import Path

import pytest

from orbit.pipelines import idempotent, landing
from orbit.pipelines import orders_pipeline as op

HEADER = ",".join(op.COLUMNS)
ROW = (
    "9bd46627fb3249657cec3b1320aea004,1,a35d47ce1242f49f967829e717bdade4,delivered,"
    "2018-08-03 00:02:17,e7d5464b94c9a5963f7c686fc80145ad,c60b801f2d52c7f7f91de00870882a75,"
    "149.00,8.30"
)


def put(folder: Path, name: str, text: str = f"{HEADER}\n{ROW}\n") -> Path:
    """Write a file into a folder (created if needed) and return its path."""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / name
    path.write_text(text, encoding="utf-8")
    return path


@pytest.fixture
def where(tmp_path: Path) -> tuple[Path, Path]:
    """A landing folder and a drop folder inside the test's own temporary folder."""
    return tmp_path / "landing", tmp_path / "drops"


def test_only_complete_files_are_ready(tmp_path: Path) -> None:
    incoming = tmp_path / "incoming"
    put(incoming, "orders_2018-08-03.csv")
    for name in ("orders_2018-08-04.csv.part", ".orders_2018-08-05.csv", "x.filepart", "a.tmp"):
        put(incoming, name)
    put(incoming, "orders_2018-08-03.csv.done", "")  # a marker is never a data file
    assert [p.name for p in landing.ready_files(incoming)] == ["orders_2018-08-03.csv"]


def test_require_marker_waits_for_the_done_file(tmp_path: Path) -> None:
    incoming = tmp_path / "incoming"
    put(incoming, "orders_2018-08-03.csv")
    assert landing.ready_files(incoming, require_marker=True) == []
    put(incoming, "orders_2018-08-03.csv.done", "")
    assert len(landing.ready_files(incoming, require_marker=True)) == 1


def test_settle_time_skips_a_file_that_just_changed(tmp_path: Path) -> None:
    path = put(tmp_path / "incoming", "orders_2018-08-03.csv")
    changed = path.stat().st_mtime
    assert landing.ready_files(path.parent, now=changed + 10, settle_seconds=60) == []
    assert len(landing.ready_files(path.parent, now=changed + 61, settle_seconds=60)) == 1


def test_a_good_file_is_delivered_once_and_archived(where: tuple[Path, Path]) -> None:
    land, drops = where
    original = put(land / "incoming", "orders_2018-08-03.csv")
    sha = idempotent.file_checksum(original)
    [picked] = landing.pick_up(land, drops)
    assert (picked.status, picked.day) == (landing.DELIVERED, date(2018, 8, 3))
    assert (drops / "orders_2018-08-03.csv").read_text() == f"{HEADER}\n{ROW}\n"
    assert picked.moved_to == land / "processed" / f"orders_2018-08-03.{sha[:8]}.csv"
    assert picked.moved_to.exists() and not original.exists()
    [line] = landing.read_manifest(land / "manifest.csv")
    assert (line["name"], line["sha256"], line["status"]) == (original.name, sha, "delivered")
    assert landing.pick_up(land, drops) == []  # nothing new: nothing happens


def test_the_same_file_again_is_a_duplicate(where: tuple[Path, Path]) -> None:
    land, drops = where
    put(land / "incoming", "orders_2018-08-03.csv")
    landing.pick_up(land, drops)
    os.utime(drops / "orders_2018-08-03.csv", (1, 1))  # mark the drop to see if it is rewritten
    put(land / "incoming", "orders_2018-08-03.csv")  # the partner uploads it a second time
    [picked] = landing.pick_up(land, drops)
    assert picked.status == landing.DUPLICATE
    assert (drops / "orders_2018-08-03.csv").stat().st_mtime == 1  # not delivered again
    statuses = [r["status"] for r in landing.read_manifest(land / "manifest.csv")]
    assert statuses == ["delivered", "duplicate"]


def test_a_corrected_file_replaces_the_drop(where: tuple[Path, Path]) -> None:
    land, drops = where
    put(land / "incoming", "orders_2018-08-03.csv")
    landing.pick_up(land, drops)
    fixed = ROW.replace("149.00", "99.90")
    put(land / "incoming", "orders_2018-08-03.csv", f"{HEADER}\n{fixed}\n")
    [picked] = landing.pick_up(land, drops)
    assert picked.status == landing.REPLACED
    assert "99.90" in (drops / "orders_2018-08-03.csv").read_text()
    assert len(list((land / "processed").iterdir())) == 2  # both versions kept


@pytest.mark.parametrize(
    ("name", "content", "reason"),
    [
        ("Orders Aug 3.csv", f"{HEADER}\n{ROW}\n", "bad_name"),
        ("orders_2018-02-30.csv", f"{HEADER}\n{ROW}\n", "bad_name"),
        ("orders_2018-08-03.csv", "", "empty"),
        ("orders_2018-08-03.csv", f"{HEADER.replace('price', 'preco')}\n{ROW}\n", "wrong_header"),
    ],
)
def test_a_wrong_file_goes_to_failed(where, name: str, content: str, reason: str) -> None:
    land, drops = where
    put(land / "incoming", name, content)
    [picked] = landing.pick_up(land, drops)
    assert (picked.status, picked.reason) == (landing.REFUSED, reason)
    assert picked.moved_to.parent == land / "failed"
    assert not drops.exists() or not any(drops.iterdir())  # nothing delivered


def test_a_file_that_is_not_utf8_goes_to_failed(where: tuple[Path, Path]) -> None:
    land, drops = where
    path = land / "incoming" / "orders_2018-08-03.csv"
    path.parent.mkdir(parents=True)
    path.write_bytes(HEADER.encode("utf-16"))  # another encoding: not UTF-8
    [picked] = landing.pick_up(land, drops)
    assert picked.reason == "not_utf8"


def test_a_crash_before_the_move_is_harmless(where: tuple[Path, Path]) -> None:
    land, drops = where
    put(land / "incoming", "orders_2018-08-03.csv")
    [picked] = landing.pick_up(land, drops)
    # As if the process had died after the manifest line, before the rename: the original
    # is still in incoming/. The next pick-up must not deliver it again.
    os.replace(picked.moved_to, land / "incoming" / "orders_2018-08-03.csv")
    [again] = landing.pick_up(land, drops)
    assert again.status == landing.DUPLICATE


def test_a_marker_is_removed_with_its_file(where: tuple[Path, Path]) -> None:
    land, drops = where
    put(land / "incoming", "orders_2018-08-03.csv")
    put(land / "incoming", "orders_2018-08-03.csv.done", "")
    landing.pick_up(land, drops, require_marker=True)
    assert list((land / "incoming").iterdir()) == []


def test_expect_says_3_when_the_day_has_not_arrived(where, tmp_path: Path) -> None:
    _, drops = where
    log_file = ["--log-file", str(tmp_path / "landing.log")]
    assert landing.main([*log_file, "expect", "2018-08-03", "--drops", str(drops)]) == 3
    put(drops, "orders_2018-08-03.csv")
    assert landing.main([*log_file, "expect", "2018-08-03", "--drops", str(drops)]) == 0
    assert landing.missing_days(drops, [date(2018, 8, 3), date(2018, 8, 4)]) == [date(2018, 8, 4)]


def test_upload_leaves_the_final_name_and_a_marker(where, tmp_path: Path) -> None:
    land, _ = where
    source = put(tmp_path / "made", "orders_2018-08-03.csv")
    final = landing.upload(date(2018, 8, 3), land, marker=True, source=source)
    names = sorted(p.name for p in (land / "incoming").iterdir())
    assert names == ["orders_2018-08-03.csv", "orders_2018-08-03.csv.done"]
    assert final.read_text() == source.read_text()


def test_files_are_picked_oldest_first(where: tuple[Path, Path]) -> None:
    land, drops = where
    newer = put(land / "incoming", "orders_2018-08-03.csv")
    older = put(
        land / "incoming", "orders_2018-08-04.csv", f"{HEADER}\n{ROW}\n".replace("03", "04")
    )
    os.utime(older, (time.time() - 100, time.time() - 100))
    assert [p.name for p in landing.pick_up(land, drops)] == [older.name, newer.name]
