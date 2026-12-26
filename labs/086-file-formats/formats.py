"""Save one table of taxi rides in five file formats and compare size, write time and read time.

Run (from the project folder, ~/orbit; no database, no graphics card, no internet):

    uv run python labs/086-file-formats/formats.py                         # the page's numbers
    uv run python labs/086-file-formats/formats.py --rows 200000 --runs 3  # quick, ~1.5 min

The full run takes about 9.5 minutes on our server (most of it is Avro, written and read in
Python, and gzip, which is slow to write). It writes about 0.9 GB of trial files into
data/labs/086-file-formats/ (git-ignored, like all of data/) and leaves them there, so that you
can look at them; delete the folder when you are done: rm -r data/labs/086-file-formats

What the script does:
    1. Reads the first 1,000,000 rides of January 2019 from the taxi file and drops the column
       airport_fee, which is empty in every row of 2019.
    2. Writes the same table as CSV, JSON Lines, Avro, Parquet and ORC, each without
       compression and with one or more compression codecs. It times each write (the median of
       several runs) and prints the size of each file.
    3. Reads each file back, whole, and times it.
    4. Reads ONE column (fare_amount) from each file, times it, and counts how many bytes the
       program had to read from the file to get it. This is where row formats and column
       formats differ most.
    5. Prints the results as tables, ready to paste into results.md.

Words used below:
    table          rows and columns, like a sheet of a spreadsheet; here one row is one ride
    CSV            "comma-separated values": a text file, one row per line, values between commas
    JSON Lines     a text file with one JSON object per line: {"VendorID":1,"fare_amount":7.0,...}
                   (JSON is the text format with {"name": value} pairs from 'Structured output')
    Avro           a binary row format: rows one after another, in blocks, with the schema
                   written once at the top of the file
    Parquet, ORC   binary column formats: all values of one column are stored together
    binary         stored as raw bytes, not as readable text: a double takes 8 bytes always
    schema         the list of columns with their types (int64, double, string, timestamp)
    codec          a compression method (coder-decoder): snappy, zstd, gzip, deflate, zlib
    pyarrow        the Python library of Apache Arrow: tables in memory, and readers and writers
                   for CSV, JSON, Parquet and ORC. Added to pyproject.toml for this phase.
    fastavro       a Python library that reads and writes Avro files. Added for this phase.
    pandas         the table library of the earlier phases; here it only writes JSON Lines,
                   because pyarrow can read JSON but not write it
    median         the middle value after sorting: of 0.31, 0.30, 0.52 s it is 0.31 s; one slow
                   run, caused by another program on the shared server, does not move it
    rchar          a counter that Linux keeps for every process, in the file /proc/self/io: how
                   many bytes the process has asked to read so far. Its change during a read
                   says how much of the file the reader really touched.
"""

import argparse
import gzip
import os
import statistics
import time
from pathlib import Path

import fastavro
import pyarrow as pa
import pyarrow.csv as pa_csv
import pyarrow.json as pa_json
import pyarrow.orc as pa_orc
import pyarrow.parquet as pq

# The rides file that the lead downloaded for this phase (NYC TLC yellow taxi trips, Jan 2019).
RIDES = Path("data/raw/taxi/yellow_tripdata_2019-01.parquet")
# Where the trial files go. data/ is in .gitignore, so nothing here ever reaches git.
OUT = Path("data/labs/086-file-formats")
# The one column we read in step 4: the fare of each ride, a number.
ONE_COLUMN = "fare_amount"
# gzip and deflate can work harder (level 9) or faster (level 1). 6 is the default of the
# gzip command and of zlib, the library behind both, so we use it everywhere for a fair match.
GZIP_LEVEL = 6


def load_rides(rows):
    """Read the first `rows` rides from the taxi file and return them as a pyarrow Table.

    In: the number of rows to keep. Out: a Table with 18 columns.
    airport_fee is dropped: it is empty (null) in every row of 2019, and its type is "null",
    which some formats (ORC) cannot store.
    """
    table = pq.read_table(RIDES).slice(0, rows)
    return table.drop_columns(["airport_fee"])


def avro_schema(table):
    """Turn the table's schema into an Avro schema (a dictionary that fastavro understands).

    In: a pyarrow Table. Out: an Avro schema, the description that Avro writes once at the top
    of the file.
    Each Arrow type maps to an Avro type: int64 -> "long", double -> "double", string ->
    "string", timestamp -> a long with the logical type "local-timestamp-micros" (microseconds
    since 1970, read back as a date and time; "local" because the taxi times carry no time zone).
    A column that has empty values gets the type ["null", type]: "either nothing or a value".
    """
    fields = []
    for field in table.schema:
        if pa.types.is_int64(field.type):
            avro_type = "long"
        elif pa.types.is_float64(field.type):
            avro_type = "double"
        elif pa.types.is_string(field.type):
            avro_type = "string"
        elif pa.types.is_timestamp(field.type):
            avro_type = {"type": "long", "logicalType": "local-timestamp-micros"}
        else:
            raise ValueError(f"no Avro type for {field.name}: {field.type}")
        if table[field.name].null_count > 0:
            avro_type = ["null", avro_type]
        fields.append({"name": field.name, "type": avro_type})
    return fastavro.parse_schema({"type": "record", "name": "Ride", "fields": fields})


def bytes_read_so_far():
    """Return the process's rchar counter: how many bytes it has asked to read since it started.

    Linux keeps it in /proc/self/io (a file that the kernel fills in when you read it). It counts
    every read of the process, from all its threads; we look at how much it grows during one read.
    """
    with open("/proc/self/io") as f:
        for line in f:
            if line.startswith("rchar:"):
                return int(line.split()[1])
    raise RuntimeError("no rchar line in /proc/self/io")


def median_time(action, path, runs):
    """Run action(path) once to warm up, then `runs` more times, and return the median in seconds.

    In: a function that takes a file path, the path, and how many timed runs. Out: the median.
    The warm-up run is not counted: it brings the file into the operating system's memory
    cache (so every timed run reads from memory, not from the disk) and lets Python load what
    it needs. So the times below compare the formats, not the speed of our disk.
    """
    action(path)
    times = []
    for _ in range(runs):
        start = time.perf_counter()
        action(path)
        times.append(time.perf_counter() - start)
    return statistics.median(times)


def bytes_touched(action, path):
    """Run action(path) once and return how many bytes it read (the growth of rchar)."""
    before = bytes_read_so_far()
    action(path)
    return bytes_read_so_far() - before


# ---------------------------------------------------------------------------------------------
# The writers and readers. Each format gets three small functions: write the whole table, read
# the whole table, read one column. Every pyarrow reader runs on ONE core (see main()), because
# fastavro has only one, and we want to compare formats, not how many cores a library uses.
# ---------------------------------------------------------------------------------------------


def csv_formats(table, df, records, schema):
    """Return the CSV variants: (name, file name, write, read all, read one column).

    pyarrow writes the header line and then one line per row. The gzip variant sends the same
    text through a gzip compressor while writing. pyarrow's CSV reader sees the .gz ending and
    decompresses while it reads.
    To read one column, include_columns tells the reader to convert only fare_amount into
    numbers. It still has to scan every byte of the file to find where each line and each
    value starts: a text row format has no way to jump to one column.
    """

    def write_plain(path):
        pa_csv.write_csv(table, path)

    def write_gzip(path):
        # gzip.open gives a file that compresses whatever is written into it.
        with gzip.open(path, "wb", compresslevel=GZIP_LEVEL) as stream:
            pa_csv.write_csv(table, stream)

    def read_all(path):
        return pa_csv.read_csv(path)

    def read_one(path):
        only = pa_csv.ConvertOptions(include_columns=[ONE_COLUMN])
        return pa_csv.read_csv(path, convert_options=only)

    return [
        ("CSV", "rides.csv", write_plain, read_all, read_one),
        ("CSV + gzip", "rides.csv.gz", write_gzip, read_all, read_one),
    ]


def json_formats(table, df, records, schema):
    """Return the JSON Lines variants.

    We write JSON Lines (one object per line), not one big JSON array [ {...}, {...} ]: a
    reader can start at any line of JSON Lines, and pyarrow reads only this flavour.
    pandas writes it (orient="records" = one object per row, lines=True = one per line,
    date_format="iso" = dates as text like "2019-01-01T00:46:40.000000", date_unit="us" =
    keep the microseconds, so nothing is lost). JSON has no date type: the date becomes text.
    To read one column, explicit_schema names the only field we want, and
    unexpected_field_behavior="ignore" skips the others. Skipping still means reading them.
    """

    def write_plain(path):
        df.to_json(path, orient="records", lines=True, date_format="iso", date_unit="us")

    def write_gzip(path):
        df.to_json(
            path,
            orient="records",
            lines=True,
            date_format="iso",
            date_unit="us",
            compression={"method": "gzip", "compresslevel": GZIP_LEVEL},
        )

    def read_all(path):
        return pa_json.read_json(path)

    def read_one(path):
        only = pa_json.ParseOptions(
            explicit_schema=pa.schema([(ONE_COLUMN, pa.float64())]),
            unexpected_field_behavior="ignore",
        )
        return pa_json.read_json(path, parse_options=only)

    return [
        ("JSON Lines", "rides.jsonl", write_plain, read_all, read_one),
        ("JSON Lines + gzip", "rides.jsonl.gz", write_gzip, read_all, read_one),
    ]


def avro_formats(table, df, records, schema):
    """Return the Avro variants: no compression ("null" codec) and "deflate".

    fastavro writes Python dictionaries, one per row; `records` was made once in main(), outside
    the timing. It packs them into blocks of about 16,000 bytes and writes a 16-byte "sync
    marker" after each block. With codec="deflate" every block is compressed on its own (deflate
    is the method inside gzip). Avro also knows snappy and zstandard, but fastavro needs extra
    libraries for them, which this project does not install.
    To read one column, reader_schema lists only fare_amount: fastavro then skips the other
    fields, but a row format stores each row's fields one after another, so it still walks
    through every byte of every row to find the next fare.
    """

    def writer(codec):
        def write(path):
            with open(path, "wb") as f:
                fastavro.writer(f, schema, records, codec=codec)

        return write

    def read_all(path):
        with open(path, "rb") as f:
            return [row for row in fastavro.reader(f)]

    one = {"type": "record", "name": "Ride", "fields": [{"name": ONE_COLUMN, "type": "double"}]}

    def read_one(path):
        with open(path, "rb") as f:
            return [row[ONE_COLUMN] for row in fastavro.reader(f, reader_schema=one)]

    return [
        ("Avro", "rides.avro", writer("null"), read_all, read_one),
        ("Avro + deflate", "rides.deflate.avro", writer("deflate"), read_all, read_one),
    ]


def parquet_formats(table, df, records, schema):
    """Return the Parquet variants: none, snappy (pyarrow's default), zstd and gzip.

    The file keeps each column's values together, compressed page by page, and a "footer" at
    the end that says where every column starts. read_table(columns=[...]) reads the footer,
    then only the bytes of that one column. 'Inside a Parquet file' opens these parts up.
    """

    def writer(codec, level=None):
        def write(path):
            pq.write_table(table, path, compression=codec, compression_level=level)

        return write

    def read_all(path):
        return pq.read_table(path)

    def read_one(path):
        return pq.read_table(path, columns=[ONE_COLUMN])

    return [
        ("Parquet", "rides.none.parquet", writer("none"), read_all, read_one),
        ("Parquet + snappy", "rides.snappy.parquet", writer("snappy"), read_all, read_one),
        ("Parquet + zstd", "rides.zstd.parquet", writer("zstd"), read_all, read_one),
        ("Parquet + gzip", "rides.gzip.parquet", writer("gzip", GZIP_LEVEL), read_all, read_one),
    ]


def orc_formats(table, df, records, schema):
    """Return the ORC variants: uncompressed (pyarrow's default for ORC), snappy, zstd and zlib.

    ORC, like Parquet, stores columns together in big pieces called stripes (64 MB by default),
    with a footer. zlib is the same deflate method again, under its library's name.
    """

    def writer(codec):
        def write(path):
            pa_orc.write_table(table, path, compression=codec)

        return write

    def read_all(path):
        return pa_orc.read_table(path)

    def read_one(path):
        return pa_orc.read_table(path, columns=[ONE_COLUMN])

    return [
        ("ORC", "rides.none.orc", writer("uncompressed"), read_all, read_one),
        ("ORC + snappy", "rides.snappy.orc", writer("snappy"), read_all, read_one),
        ("ORC + zstd", "rides.zstd.orc", writer("zstd"), read_all, read_one),
        ("ORC + zlib", "rides.zlib.orc", writer("zlib"), read_all, read_one),
    ]


def main():
    """Read the options, make the table, measure every variant, print the results."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--rows", type=int, default=1_000_000, help="rides to keep")
    parser.add_argument("--runs", type=int, default=5, help="timed runs per measurement")
    parser.add_argument("--out", type=Path, default=OUT, help="folder for the trial files")
    args = parser.parse_args()

    # One core for every pyarrow reader and writer, as fastavro has (see the note above).
    pa.set_cpu_count(1)
    pa.set_io_thread_count(1)
    args.out.mkdir(parents=True, exist_ok=True)

    # Step 1: the table, in the three shapes the writers want. A pandas DataFrame for the JSON
    # writer, a list of dictionaries for fastavro. Making them takes a few seconds; it is not
    # part of any timing.
    table = load_rides(args.rows)
    df = table.to_pandas()
    records = table.to_pylist()
    schema = avro_schema(table)
    print(f"Table: {table.num_rows:,} rides x {table.num_columns} columns")
    print(f"In memory as an Arrow table: {table.nbytes / 1e6:.1f} MB")
    print(f"Every timing is the median of {args.runs} runs after one warm-up run.\n")

    variants = []
    for maker in (csv_formats, json_formats, avro_formats, parquet_formats, orc_formats):
        variants.extend(maker(table, df, records, schema))

    # Steps 2 to 4, for every variant: write, measure the size, read all, read one column.
    results = []
    for name, file_name, write, read_all, read_one in variants:
        path = str(args.out / file_name)
        write_s = median_time(write, path, args.runs)
        size = os.path.getsize(path)
        read_all_s = median_time(read_all, path, args.runs)
        read_one_s = median_time(read_one, path, args.runs)
        touched = bytes_touched(read_one, path)
        results.append((name, size, write_s, read_all_s, read_one_s, touched))
        print(
            f"  {name:18s} {size / 1e6:8.1f} MB   write {write_s:6.2f} s   "
            f"read all {read_all_s:6.2f} s   read one column {read_one_s * 1000:7.1f} ms, "
            f"{touched / 1e6:7.1f} MB read",
            flush=True,
        )

    # Step 5: the same numbers as a Markdown table (the text format of the course pages).
    csv_size = results[0][1]
    print(
        "\n| Format | Size (MB) | Size vs CSV | Write (s) | Read all (s) | "
        "Read one column (ms) | Bytes read for one column (MB) |"
    )
    print("|---|---|---|---|---|---|---|")
    for name, size, write_s, read_all_s, read_one_s, touched in results:
        print(
            f"| {name} | {size / 1e6:.1f} | {size / csv_size:.2f} | {write_s:.2f} | "
            f"{read_all_s:.2f} | {read_one_s * 1000:.1f} | {touched / 1e6:.1f} |"
        )


if __name__ == "__main__":
    main()
