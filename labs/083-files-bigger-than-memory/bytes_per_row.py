"""How many bytes one ride takes in the file, and in a few Python structures.

Iteration 'Files bigger than memory'. Run from the project folder (~/orbit), after
`uv run python -m orbit.pipelines.rides_stream make-csv`:

    uv run python labs/083-files-bigger-than-memory/bytes_per_row.py

What the script does:
    1. Reads the first 100,000 rows of the CSV month and counts their characters: the bytes
       per row in the file.
    2. Reads the same rows again as lists, as tuples and as dictionaries, and measures the new
       memory with tracemalloc (Python's tool that counts the bytes of the objects Python
       makes), divided by 100,000.
    3. Does the same for one column, the fares: a list of floats, array.array("d") (Python's
       own packed array of 8-byte numbers) and NumPy arrays of 8 and 4 bytes per number; and
       the zone numbers in 2 bytes each.

Words used below:
    tracemalloc    counts the memory of Python objects made while it runs (not the memory of
                   the Python program itself)
    float          Python's number with a decimal point: an object of 24 bytes, plus 8 bytes
                   for the reference to it that a list keeps
"""

import array
import csv
import itertools
import tracemalloc
from pathlib import Path

import numpy as np

CSV = Path(__file__).resolve().parents[2] / "data/raw/taxi/yellow_tripdata_2019-01.csv"
N = 100_000


def traced(make):
    """The bytes of the objects that make() creates and keeps (what is still alive at the end)."""
    tracemalloc.start()
    kept = make()  # keep the result alive until it has been measured
    current, _peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    del kept
    return current


def rows_as(kind: str):
    """The first N rows of the file as lists, tuples or dictionaries (fresh objects)."""
    with open(CSV, newline="", encoding="utf-8") as file:
        if kind == "dict":
            return list(itertools.islice(csv.DictReader(file), N))
        reader = csv.reader(file)
        next(reader)  # skip the header
        rows = itertools.islice(reader, N)
        return [tuple(row) for row in rows] if kind == "tuple" else list(rows)


with open(CSV, encoding="utf-8") as file:
    lines = list(itertools.islice(file, 1, N + 1))  # the raw lines, without the header
print(f"a row in the file: {sum(len(line) for line in lines) / N:.0f} bytes")

for kind in ("list", "tuple", "dict"):
    print(f"a row as a {kind}: {traced(lambda kind=kind: rows_as(kind)) / N:.0f} bytes")

rows = rows_as("list")
fares = [float(row[10]) for row in rows]  # column 10 is fare_amount
zones = [int(row[7]) for row in rows]  # column 7 is PULocationID
for name, make in (
    ("list of floats", lambda: [float(row[10]) for row in rows]),
    ('array.array("d")', lambda: array.array("d", fares)),
    ("NumPy float64", lambda: np.array(fares, dtype=np.float64)),
    ("NumPy float32", lambda: np.array(fares, dtype=np.float32)),
):
    print(f"a fare in a {name}: {traced(make) / N:.1f} bytes")
print(f"a zone in a NumPy uint16: {traced(lambda: np.array(zones, dtype=np.uint16)) / N:.1f} bytes")
