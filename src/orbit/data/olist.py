"""Get the shop's data: the Olist dataset of a Brazilian online marketplace.

The shop's loader (shop_db.py) calls `fetch()`. You can also run this file alone, to download
and unpack the data without touching the database:

    uv run python -m orbit.data.olist

What this file does:
    1. It downloads one ZIP file (about 45 MB) from Kaggle, a website that hosts public
       datasets. The address below works without an account.
    2. It prints the file's SHA-256 fingerprint and compares it with the one we saw, so that you
       notice when the file on the website has changed.
    3. It unpacks the nine CSV files into data/raw/olist/, safely: it checks every name inside
       the ZIP before it writes anything, and it never runs anything from the download.

Where the data comes from:
    "Brazilian E-Commerce Public Dataset by Olist", published by Olist on Kaggle,
    https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce (version 2, of 2021-10-01).
    About 100,000 real orders from 2016 to 2018, made anonymous. License: CC BY-NC-SA 4.0
    (you may share and change it if you name Olist, do not sell it, and share your changes
    under the same license).

Words used below:
    CSV          "comma-separated values": a text file that holds a table, one row per line,
                 the values separated by commas, the first line naming the columns
    ZIP          one file that holds several files, packed smaller
    SHA-256      a fingerprint of a file: 64 characters computed from its bytes. Change one byte
                 and the fingerprint changes completely
    untrusted    data that came from outside: we read it, but we never run it, and we check
                 file names before writing them (a name like "../../.bashrc" would otherwise
                 write outside our folder; this trick is called "zip slip")
"""

import hashlib
import shutil
import urllib.request
import zipfile
from pathlib import Path

# The public download address of the dataset. Kaggle answers with a redirect (a "go there
# instead") to a file on Google Cloud Storage; urllib follows it by itself.
URL = "https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce"

# The fingerprint of the ZIP file we downloaded on 2026-12-25 (44,717,580 bytes).
EXPECTED_SHA256 = "967e41e04fc306fe604e2a693f488995a8b41e5047418f8a5c8e4abd6deca784"

# The nine files the ZIP must hold, and nothing else.
CSV_FILES = (
    "olist_customers_dataset.csv",
    "olist_geolocation_dataset.csv",
    "olist_order_items_dataset.csv",
    "olist_order_payments_dataset.csv",
    "olist_order_reviews_dataset.csv",
    "olist_orders_dataset.csv",
    "olist_products_dataset.csv",
    "olist_sellers_dataset.csv",
    "product_category_name_translation.csv",
)

# The biggest total size we accept after unpacking. The real files take about 126 MB. A ZIP
# can be made to unpack into terabytes from a few kilobytes (a "zip bomb"); this limit stops it.
MAX_UNPACKED_BYTES = 500 * 1024 * 1024

# The project folder (~/orbit): this file is src/orbit/data/olist.py, three folders below it.
PROJECT = Path(__file__).resolve().parents[3]
# Where the data goes. data/ is listed in .gitignore: data never goes into git.
RAW = PROJECT / "data" / "raw"


def sha256_of(path: Path) -> str:
    """Compute the SHA-256 fingerprint of a file.

    In:  the path of a file.
    Out: the fingerprint as 64 hexadecimal characters (digits 0-9 and letters a-f).
    """
    digest = hashlib.sha256()
    with path.open("rb") as f:  # "rb": read the raw bytes, not text
        # Read 1 MB at a time, so a big file never has to fit into memory at once.
        while chunk := f.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def download(url: str, target: Path) -> None:
    """Download a file from the web to `target`.

    In:  the address, and the path to save to.
    Out: nothing; the file is on disk. It is written under a temporary name first and renamed
         at the end, so a download that breaks halfway never looks like a finished file.
    """
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")
    # A generic name for our program; some servers refuse requests that give none.
    request = urllib.request.Request(url, headers={"User-Agent": "orbit-course"})
    # timeout=60: give up if the server says nothing for 60 seconds.
    with urllib.request.urlopen(request, timeout=60) as response, partial.open("wb") as out:
        shutil.copyfileobj(response, out)  # copy the answer into the file, piece by piece
    partial.rename(target)


def check_zip(archive: zipfile.ZipFile, expected: tuple[str, ...] = CSV_FILES) -> None:
    """Check the list of files inside a ZIP before anything is unpacked.

    In:  an open ZIP file, and the names it must hold.
    Out: nothing if all is well; a ValueError that says what is wrong otherwise.

    The rules: every name is a plain file name (no folder, no "..", no "/" or "\\"), the names
    are exactly the expected ones, and together they unpack to less than MAX_UNPACKED_BYTES.
    """
    names = [info.filename for info in archive.infolist()]
    for name in names:
        if "/" in name or "\\" in name or ".." in name or name.startswith("."):
            raise ValueError(f"unsafe name inside the ZIP: {name!r}")
    if sorted(names) != sorted(expected):
        raise ValueError(f"the ZIP holds {sorted(names)}, expected {sorted(expected)}")
    total = sum(info.file_size for info in archive.infolist())  # sizes after unpacking
    if total > MAX_UNPACKED_BYTES:
        raise ValueError(f"the ZIP would unpack to {total:,} bytes, more than the limit")


def safe_extract(zip_path: Path, folder: Path, expected: tuple[str, ...] = CSV_FILES) -> None:
    """Unpack a ZIP into a NEW, empty folder, after checking it.

    In:  the ZIP file, the folder to create, and the names the ZIP must hold.
    Out: nothing; the files are in `folder`. Fails if `folder` already exists, so that the
         download can never mix with, or overwrite, other files.
    """
    with zipfile.ZipFile(zip_path) as archive:
        check_zip(archive, expected)
        # Unpack into a temporary folder next to the target, and rename it at the end:
        # a half-finished unpack never looks like a finished one.
        temporary = folder.with_name(folder.name + ".unpacking")
        if temporary.exists():
            shutil.rmtree(temporary)  # left over from an earlier run that broke
        temporary.mkdir(parents=True)
        for name in expected:
            # Write each file ourselves, by its checked name, instead of extractall().
            with archive.open(name) as source, (temporary / name).open("wb") as out:
                shutil.copyfileobj(source, out)
    temporary.rename(folder)  # fails if `folder` exists: we never write into an old folder


def fetch(raw: Path = RAW) -> Path:
    """Make sure the nine CSV files are on disk, downloading and unpacking them if needed.

    In:  the folder for raw data (data/raw by default).
    Out: the folder that holds the CSV files, data/raw/olist.
    """
    folder = raw / "olist"
    if all((folder / name).exists() for name in CSV_FILES):
        print(f"The CSV files are already in {folder}")
        return folder
    if folder.exists():
        # Some files are missing: we do not repair a folder by hand, we unpack it again.
        raise SystemExit(f"{folder} exists but misses some files. Delete it and run again.")

    zip_path = raw / "olist.zip"
    if not zip_path.exists():
        print(f"Downloading {URL} ...")
        download(URL, zip_path)
    size = zip_path.stat().st_size
    fingerprint = sha256_of(zip_path)
    print(f"{zip_path.name}: {size:,} bytes, SHA-256 {fingerprint}")
    if fingerprint != EXPECTED_SHA256:
        # Not an error: the publisher may have packed the files again. But look at the
        # row counts after loading, and compare them with the iteration page.
        print("Note: this is not the file the course was written with.")

    safe_extract(zip_path, folder)
    print(f"Unpacked {len(CSV_FILES)} CSV files into {folder}")
    return folder


if __name__ == "__main__":
    fetch()
