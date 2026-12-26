"""Which file formats can be cut into pieces and read in parallel, and which ones keep their types.

Run (from the project folder, ~/orbit; no database, no graphics card, no internet):

    uv run python labs/086-file-formats/split_and_schema.py

It takes about 2 minutes and writes about 0.6 GB of trial files into
data/labs/086-file-formats/split/ (git-ignored). Delete them afterwards with
rm -r data/labs/086-file-formats

What the script does:
    1. CSV and JSON Lines, uncompressed: cuts each file into byte ranges, lets 1, 2 and 4
       processes read one range each, and checks that together they find exactly the same
       rides and the same total fare as one reader of the whole file. Times each.
    2. The same file compressed with gzip: shows that a reader cannot start in the middle.
    3. A CSV file whose values contain line breaks (the shop's reviews): shows that cutting it
       at a line break gives wrong records.
    4. pyarrow's own CSV reader, with 8 threads, when it may and may not assume that values
       have no line breaks.
    5. Avro: prints the sync marker and the blocks, then lets 4 processes read 4 byte ranges,
       each starting at the first sync marker inside its range.
    6. Parquet and ORC: writes the rides in 4 row groups and in several stripes, and lets one
       process read each. Also shows that the downloaded rides file has only one row group.
    7. Schema: saves a small table of the shop's orders (a zip code with a leading zero, a
       purchase time) in every format, reads it back, and prints which types came back.
    8. Avro schema evolution: reads old Avro records with a newer schema.

Words used below:
    splittable     a file that can be cut into pieces that different processes read at the same
                   time, each piece on its own, without reading the file from the start
    process        a running program; Python's multiprocessing starts several, one per CPU
                   core, so they really work at the same time
    byte range     a stretch of a file from one byte position to another, like pages 100-200
    record         one row of the table, stored in the file
    sync marker    16 random bytes that an Avro file writes after every block; a reader that
                   lands anywhere in the file finds the next block by searching for them
    block          (Avro) a group of records written together, here about 16,000 bytes
    row group      (Parquet) a group of rows stored column by column; stripe is ORC's word
    footer         a small summary at the end of a Parquet or ORC file: where each row group
                   and each column starts
    schema         the list of columns with their types
    gzip, deflate  compression methods; gzip wraps deflate with a small header
"""

import argparse
import csv
import gzip
import io
import multiprocessing
import statistics
import time
import zlib
from pathlib import Path

import fastavro
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.csv as pa_csv
import pyarrow.json as pa_json
import pyarrow.orc as pa_orc
import pyarrow.parquet as pq
from fastavro.read import SchemaResolutionError

RIDES = Path("data/raw/taxi/yellow_tripdata_2019-01.parquet")
REVIEWS = Path("data/raw/olist/olist_order_reviews_dataset.csv")
ORDERS = Path("data/raw/olist/olist_orders_dataset.csv")
CUSTOMERS = Path("data/raw/olist/olist_customers_dataset.csv")
OUT = Path("data/labs/086-file-formats/split")
ROWS = 1_000_000
RUNS = 5


def median_seconds(action, *args, runs=RUNS):
    """Run action(*args) once to warm up, then `runs` times; return the median time in seconds.

    The warm-up brings the file into the operating system's memory cache, so the timed runs
    compare ways of reading, not the speed of the disk.
    """
    action(*args)
    times = []
    for _ in range(runs):
        start = time.perf_counter()
        action(*args)
        times.append(time.perf_counter() - start)
    return statistics.median(times)


def answer(rows, fare_sum):
    """The answer every reader must give: rows found and the total fare, rounded to cents."""
    return rows, round(fare_sum, 2)


# ---------------------------------------------------------------------------------------------
# Part 1: line-based text files (CSV, JSON Lines) cut at line breaks
# ---------------------------------------------------------------------------------------------


def whole_lines_in_range(path, start, end):
    """Find the whole lines whose FIRST byte lies in [start, end); return their (begin, stop).

    In: a file path and a byte range. Out: the byte position where this piece's first line
    begins and where its last line ends.
    This is the rule that Hadoop and Spark use for text files: a line belongs to the piece in
    which it starts. A reader that jumps to byte `start` cannot know whether it landed at the
    start of a line, so it steps back one byte and skips to the end of that line: if byte
    start-1 is a line break, the line at `start` is ours; otherwise we landed in the middle of
    a line that belongs to the piece before us, and we skip it. The end works the same way:
    we finish the line that holds byte end-1, which started inside our range.
    The first piece of a CSV file also skips the header line (the column names).
    """
    size = Path(path).stat().st_size
    with open(path, "rb") as f:
        if start == 0:
            begin = 0 if path.endswith(".jsonl") else len(f.readline())  # skip a CSV header
        else:
            f.seek(start - 1)
            f.readline()  # skip the rest of a line that started in the piece before
            begin = f.tell()
        if end >= size:
            stop = size
        else:
            f.seek(end - 1)
            f.readline()  # finish the line that holds byte end-1
            stop = f.tell()
        return begin, max(begin, stop)


def read_csv_piece(job):
    """Read one byte range of the rides CSV and return (rides found, sum of fare_amount).

    In: (path, start, end). Runs inside a worker process.
    The bytes of the whole lines are handed to pyarrow's CSV reader together with the column
    names, because only the first piece has the header line.
    """
    path, start, end = job
    begin, stop = whole_lines_in_range(path, start, end)
    with open(path, "rb") as f:
        header = f.readline().decode().strip().replace('"', "").split(",")
        f.seek(begin)
        data = f.read(stop - begin)
    table = pa_csv.read_csv(
        io.BytesIO(data),
        read_options=pa_csv.ReadOptions(column_names=header),
        convert_options=pa_csv.ConvertOptions(include_columns=["fare_amount"]),
    )
    return table.num_rows, pc.sum(table["fare_amount"]).as_py() or 0.0


def read_jsonl_piece(job):
    """Read one byte range of the rides JSON Lines file; return (rides, sum of fare_amount)."""
    path, start, end = job
    begin, stop = whole_lines_in_range(path, start, end)
    with open(path, "rb") as f:
        f.seek(begin)
        data = f.read(stop - begin)
    only_fare = pa_json.ParseOptions(
        explicit_schema=pa.schema([("fare_amount", pa.float64())]),
        unexpected_field_behavior="ignore",
    )
    table = pa_json.read_json(io.BytesIO(data), parse_options=only_fare)
    return table.num_rows, pc.sum(table["fare_amount"]).as_py() or 0.0


def byte_ranges(size, pieces):
    """Cut `size` bytes into `pieces` ranges of nearly equal length: [(0, a), (a, b), ...]."""
    step = size // pieces
    return [(i * step, size if i == pieces - 1 else (i + 1) * step) for i in range(pieces)]


def read_in_pieces(pool, reader, path, pieces):
    """Let `pieces` worker processes read one byte range each; add up their answers."""
    size = Path(path).stat().st_size
    jobs = [(path, start, end) for start, end in byte_ranges(size, pieces)]
    parts = pool.map(reader, jobs)
    return answer(sum(p[0] for p in parts), sum(p[1] for p in parts))


def part1_text_files(pool, table, out):
    """Part 1: write the rides as CSV and JSON Lines, read them in 1, 2 and 4 pieces, time it.

    In: the pool of worker processes, the rides table, the output folder.
    Out: the path of the CSV file, which part 4 reads again.
    """
    print("=== Part 1: CSV and JSON Lines, cut into byte ranges at line breaks ===")
    expected = answer(table.num_rows, pc.sum(table["fare_amount"]).as_py())
    print(f"  the answer to find: {expected[0]:,} rides, total fare {expected[1]:,.2f}")
    csv_path = str(out / "rides.csv")
    jsonl_path = str(out / "rides.jsonl")
    pa_csv.write_csv(table, csv_path)
    table.to_pandas().to_json(
        jsonl_path, orient="records", lines=True, date_format="iso", date_unit="us"
    )
    for name, reader, path in (
        ("CSV", read_csv_piece, csv_path),
        ("JSON Lines", read_jsonl_piece, jsonl_path),
    ):
        for pieces in (1, 2, 4):
            got = read_in_pieces(pool, reader, path, pieces)
            seconds = median_seconds(read_in_pieces, pool, reader, path, pieces)
            same = "same answer" if got == expected else f"WRONG: {got}"
            print(f"  {name:10s} {pieces} process(es): {seconds:5.2f} s (median of {RUNS}), {same}")
    return csv_path


# ---------------------------------------------------------------------------------------------
# Part 2: gzip has no place to start in the middle
# ---------------------------------------------------------------------------------------------


def part2_gzip(table, out):
    """Part 2: write the CSV with gzip and try to decompress it from its middle byte."""
    print("\n=== Part 2: the same CSV compressed with gzip ===")
    gz_path = out / "rides.csv.gz"
    # gzip at level 6, as in formats.py, so the file is the same as there.
    with gzip.open(gz_path, "wb", compresslevel=6) as stream:
        pa_csv.write_csv(table, stream)
    data = gz_path.read_bytes()
    middle = len(data) // 2
    print(f"  rides.csv.gz: {len(data):,} bytes; try to decompress from byte {middle:,}")
    # wbits=31: expect a gzip header (as at the start of the file); -15: raw deflate data.
    for wbits, what in ((31, "as gzip"), (-15, "as raw deflate")):
        try:
            text = zlib.decompressobj(wbits=wbits).decompress(data[middle : middle + 65536])
            print(f"  {what}: no error, but {len(text)} bytes of {text[:40]!r}...")
        except zlib.error as error:
            print(f"  {what}: zlib.error: {error}")
    # From the start it works, but only by decompressing everything before the middle.
    start = time.perf_counter()
    whole = zlib.decompress(data, wbits=31)
    seconds = time.perf_counter() - start
    print(f"  from byte 0: {len(whole):,} bytes of text in {seconds:.2f} s, one core, in order")


# ---------------------------------------------------------------------------------------------
# Part 3: line breaks inside values break the cut
# ---------------------------------------------------------------------------------------------


def count_records_in_piece(job):
    """Parse one byte range of a CSV file with Python's csv reader.

    In: (path, start, end). Out: (records found, broken records, the first broken record).
    csv.reader understands quotes, so a comment in quotes with a line break counts as one
    record. A record is "broken" if it does not have exactly 7 fields, the number of columns
    of the reviews file: that happens when the piece starts in the middle of a comment.
    """
    path, start, end = job
    begin, stop = whole_lines_in_range(path, start, end)
    with open(path, "rb") as f:
        f.seek(begin)
        text = f.read(stop - begin).decode("utf-8", errors="replace")
    records = list(csv.reader(io.StringIO(text)))
    broken = [r for r in records if len(r) != 7]
    return len(records), len(broken), broken[0] if broken else None


def part3_newlines_in_values(pool):
    """Part 3: cut the shop's reviews file (comments with line breaks) into 2 to 256 pieces.

    Counts the records each way and the broken ones, and prints one broken record.
    """
    print("\n=== Part 3: a CSV file whose values contain line breaks (the shop's reviews) ===")
    path = str(REVIEWS)
    with open(path, newline="", encoding="utf-8") as f:
        true_count = sum(1 for _ in csv.reader(f)) - 1  # minus the header line
    with open(path, "rb") as f:
        lines = sum(1 for _ in f) - 1
    print(f"  {path}: {lines:,} lines after the header, but {true_count:,} records")
    size = Path(path).stat().st_size
    example = None
    for pieces in (2, 8, 64, 256):
        jobs = [(path, start, end) for start, end in byte_ranges(size, pieces)]
        parts = pool.map(count_records_in_piece, jobs)
        found = sum(p[0] for p in parts)
        broken = sum(p[1] for p in parts)
        bad_pieces = sum(1 for p in parts if p[1])
        print(
            f"  cut into {pieces:3d}: {found:,} records, {broken:,} broken, in {bad_pieces} "
            f"of the {pieces} pieces"
        )
        example = example or next((p[2] for p in parts if p[2]), None)
    if example:
        print(f"  a broken record: {[field[:40] for field in example][:4]}")


def part4_pyarrow_threads(csv_path):
    """Part 4: time pyarrow's CSV reader with 8 threads, with and without newlines_in_values."""
    print("\n=== Part 4: pyarrow's CSV reader with 8 threads ===")
    pa.set_cpu_count(8)
    for newlines in (False, True):
        # newlines_in_values: may a value (in quotes) contain a line break? With False, the
        # reader may cut the file at any line break and give the pieces to its threads.
        options = pa_csv.ParseOptions(newlines_in_values=newlines)
        seconds = median_seconds(
            pa_csv.read_csv, csv_path, None, options
        )  # None: default read options
        print(f"  newlines_in_values={newlines!s:5s}: {seconds:.2f} s (median of {RUNS})")
    pa.set_cpu_count(1)
    seconds = median_seconds(pa_csv.read_csv, csv_path)
    print(f"  one thread, for comparison:  {seconds:.2f} s (median of {RUNS})")


# ---------------------------------------------------------------------------------------------
# Part 5: Avro blocks and sync markers
# ---------------------------------------------------------------------------------------------


def avro_schema_for_rides(table):
    """The Avro schema of the rides (the same mapping as in formats.py)."""
    fields = []
    for field in table.schema:
        if pa.types.is_int64(field.type):
            avro_type = "long"
        elif pa.types.is_float64(field.type):
            avro_type = "double"
        elif pa.types.is_string(field.type):
            avro_type = "string"
        else:
            avro_type = {"type": "long", "logicalType": "local-timestamp-micros"}
        if table[field.name].null_count > 0:
            avro_type = ["null", avro_type]
        fields.append({"name": field.name, "type": avro_type})
    return fastavro.parse_schema({"type": "record", "name": "Ride", "fields": fields})


def read_avro_piece(job):
    """Read the Avro blocks that START inside one byte range; return (rides, sum of fares).

    In: (path, header length, sync marker, start, end). Runs inside a worker process.
    How: search for the sync marker from `start`; the next block begins right after it. Keep
    taking blocks (each ends with the sync marker) until a block would begin at or after `end`.
    The file's header (schema + sync marker) followed by those whole blocks is again a valid
    Avro file, so fastavro can read it.
    """
    path, header_length, sync, start, end = job
    with open(path, "rb") as f:
        data = f.read()  # fine for a lab; a real reader would read only its range
    header = data[:header_length]
    first = data.find(sync, max(start - len(sync), header_length - len(sync)))
    if first == -1:
        return 0, 0.0
    begin = first + len(sync)  # the first block that starts in our range
    if begin >= end:
        return 0, 0.0
    stop = begin
    while stop < end and stop < len(data):  # take blocks while they start inside the range
        stop = data.find(sync, stop) + len(sync)
    rows = 0
    fare = 0.0
    for record in fastavro.reader(io.BytesIO(header + data[begin:stop])):
        rows += 1
        fare += record["fare_amount"]
    return rows, fare


def part5_avro(pool, table, out):
    """Part 5: write the rides as Avro with deflate, show its blocks, read it in 1 and 4 pieces."""
    print("\n=== Part 5: Avro: blocks, sync markers, and 4 processes ===")
    path = str(out / "rides.deflate.avro")
    schema = avro_schema_for_rides(table)
    with open(path, "wb") as f:
        fastavro.writer(f, schema, table.to_pylist(), codec="deflate")
    with open(path, "rb") as f:
        blocks = list(fastavro.block_reader(f))
    with open(path, "rb") as f:
        sync = fastavro.reader(f)._header["sync"]
    header_length = blocks[0].offset  # the first block starts right after the header
    print(f"  {path}: {Path(path).stat().st_size:,} bytes, header {header_length:,} bytes")
    print(
        f"  sync marker (16 random bytes, written after the header and every block): {sync.hex()}"
    )
    print(
        f"  {len(blocks):,} blocks; the first three: "
        + ", ".join(f"{b.num_records} rides at byte {b.offset:,}" for b in blocks[:3])
    )
    print("  every block is compressed with deflate on its own, so the file stays splittable")
    expected = answer(table.num_rows, pc.sum(table["fare_amount"]).as_py())
    for pieces in (1, 4):
        size = Path(path).stat().st_size
        jobs = [(path, header_length, sync, s, e) for s, e in byte_ranges(size, pieces)]

        def run(jobs=jobs):
            """Let the workers read their pieces; add up their (rides, fare) answers."""
            parts = pool.map(read_avro_piece, jobs)
            return answer(sum(p[0] for p in parts), sum(p[1] for p in parts))

        got = run()
        seconds = median_seconds(run, runs=3)
        same = "same answer" if got == expected else f"WRONG: {got} vs {expected}"
        print(f"  {pieces} process(es): {seconds:5.2f} s (median of 3), {same}")


# ---------------------------------------------------------------------------------------------
# Part 6: Parquet row groups and ORC stripes
# ---------------------------------------------------------------------------------------------


def read_row_group(job):
    """Read one row group of a Parquet file (only the column fare_amount): (rides, fare sum)."""
    path, index = job
    part = pq.ParquetFile(path).read_row_group(index, columns=["fare_amount"])
    return part.num_rows, pc.sum(part["fare_amount"]).as_py()


def read_stripe(job):
    """Read one stripe of an ORC file (only the column fare_amount): (rides, fare sum)."""
    path, index = job
    part = pa_orc.ORCFile(path).read_stripe(index, columns=["fare_amount"])
    return part.num_rows, pc.sum(part.column("fare_amount")).as_py()


def part6_parquet_orc(pool, table, out):
    """Part 6: write Parquet with 4 row groups and ORC with several stripes; one process each."""
    print("\n=== Part 6: Parquet row groups and ORC stripes ===")
    source = pq.ParquetFile(RIDES).metadata
    print(
        f"  the downloaded rides file: {source.num_rows:,} rows in {source.num_row_groups} "
        f"row group: one piece, so one reader"
    )
    expected = answer(table.num_rows, pc.sum(table["fare_amount"]).as_py())
    parquet_path = str(out / "rides.4groups.parquet")
    # row_group_size: the most rows per row group; 250,000 gives 4 groups for 1,000,000 rides.
    pq.write_table(table, parquet_path, row_group_size=250_000)
    meta = pq.ParquetFile(parquet_path).metadata
    for i in range(meta.num_row_groups):
        group = meta.row_group(i)
        first = group.column(0)  # the first column chunk of this row group
        offset = first.dictionary_page_offset or first.data_page_offset
        print(f"  row group {i}: {group.num_rows:,} rows, starts at byte {offset:,}")
    parts = pool.map(read_row_group, [(parquet_path, i) for i in range(meta.num_row_groups)])
    got = answer(sum(p[0] for p in parts), sum(p[1] for p in parts))
    print(
        f"  {meta.num_row_groups} processes, one row group each: "
        f"{'same answer' if got == expected else got}"
    )
    orc_path = str(out / "rides.stripes.orc")
    # stripe_size: the most bytes per stripe before compression; 8 MB gives several stripes.
    pa_orc.write_table(table, orc_path, stripe_size=8 * 1024 * 1024, compression="zstd")
    stripes = pa_orc.ORCFile(orc_path).nstripes
    parts = pool.map(read_stripe, [(orc_path, i) for i in range(stripes)])
    got = answer(sum(p[0] for p in parts), sum(p[1] for p in parts))
    print(
        f"  ORC with 8 MB stripes: {stripes} stripes of {[p[0] for p in parts]} rows; "
        f"{stripes} processes: {'same answer' if got == expected else got}"
    )


# ---------------------------------------------------------------------------------------------
# Part 7: which formats keep the types
# ---------------------------------------------------------------------------------------------


def shop_orders():
    """A small table of the shop: order id, the customer's zip code, purchase time, status.

    Read from the original Olist CSV files with every column as text, then the purchase time is
    turned into a real timestamp. The zip code stays text, because "01037" must keep its 0.
    Out: a pyarrow Table of 99,441 orders.
    """
    as_text = {"customer_zip_code_prefix": str}
    orders = pd.read_csv(ORDERS, dtype=str)
    customers = pd.read_csv(CUSTOMERS, dtype=as_text)
    df = orders.merge(customers, on="customer_id")[
        ["order_id", "customer_zip_code_prefix", "order_purchase_timestamp", "order_status"]
    ]
    df["order_purchase_timestamp"] = pd.to_datetime(df["order_purchase_timestamp"])
    table = pa.Table.from_pandas(df, preserve_index=False)
    # pandas hands its text over as "large_string" (text with room for more than 2 GB);
    # plain "string" is enough and is what the other formats give back.
    return table.cast(
        pa.schema(
            [(name, pa.string()) for name in table.column_names[:2]]
            + [table.schema.field(2), (table.column_names[3], pa.string())]
        )
    )


def part7_schema(out):
    """Part 7: save the shop's orders in every format, read them back, print the types."""
    print("\n=== Part 7: which formats keep the types (the shop's orders) ===")
    table = shop_orders()
    zip_col, time_col = "customer_zip_code_prefix", "order_purchase_timestamp"
    # One order whose zip code starts with 0, to watch it on the round trip.
    first_zero = pc.index(pc.starts_with(table[zip_col], "0"), True).as_py()
    print(
        f"  {table.num_rows:,} orders; written: {zip_col} = {table[zip_col][first_zero]} "
        f"({table.schema.field(zip_col).type}), {time_col} ({table.schema.field(time_col).type})"
    )
    paths = {
        name: str(out / f"orders.{name}") for name in ("csv", "jsonl", "avro", "parquet", "orc")
    }
    pa_csv.write_csv(table, paths["csv"])
    table.to_pandas().to_json(paths["jsonl"], orient="records", lines=True, date_format="iso")
    schema = fastavro.parse_schema(
        {
            "type": "record",
            "name": "Order",
            "fields": [
                {"name": "order_id", "type": "string"},
                {"name": zip_col, "type": "string"},
                {
                    "name": time_col,
                    "type": {"type": "long", "logicalType": "local-timestamp-micros"},
                },
                {"name": "order_status", "type": "string"},
            ],
        }
    )
    with open(paths["avro"], "wb") as f:
        fastavro.writer(f, schema, table.to_pylist())
    pq.write_table(table, paths["parquet"])
    pa_orc.write_table(table, paths["orc"])

    def show(reader, zip_value, zip_type, time_value, time_type):
        """Print one line: which reader, the zip code it gave back and its type, the time."""
        zip_value = zip_value.item() if hasattr(zip_value, "item") else zip_value  # NumPy -> int
        print(
            f"  {reader:34s} zip {zip_value!r:9s} {zip_type:8s} | time {time_value!r:30s} "
            f"{time_type}"
        )

    df = pd.read_csv(paths["csv"])
    show(
        "CSV, pandas.read_csv",
        df[zip_col][first_zero],
        str(df[zip_col].dtype),
        df[time_col][first_zero],
        str(df[time_col].dtype),
    )
    t = pa_csv.read_csv(paths["csv"])
    show(
        "CSV, pyarrow.csv.read_csv",
        t[zip_col][first_zero].as_py(),
        str(t[zip_col].type),
        str(t[time_col][first_zero].as_py()),
        str(t[time_col].type),
    )
    with open(paths["csv"], newline="") as f:
        rows = list(csv.DictReader(f))
    row = rows[first_zero]
    show("CSV, Python's csv module", row[zip_col], "str", row[time_col], "str")
    t = pa_json.read_json(paths["jsonl"])
    show(
        "JSON Lines, pyarrow.json.read_json",
        t[zip_col][first_zero].as_py(),
        str(t[zip_col].type),
        t[time_col][first_zero].as_py(),
        str(t[time_col].type),
    )
    with open(paths["avro"], "rb") as f:
        avro_reader = fastavro.reader(f)
        records = list(avro_reader)
    record = records[first_zero]
    show(
        "Avro, fastavro",
        record[zip_col],
        type(record[zip_col]).__name__,
        str(record[time_col]),
        type(record[time_col]).__name__,
    )
    for name, t in (
        ("Parquet, pyarrow", pq.read_table(paths["parquet"])),
        ("ORC, pyarrow", pa_orc.read_table(paths["orc"])),
    ):
        show(
            name,
            t[zip_col][first_zero].as_py(),
            str(t[zip_col].type),
            str(t[time_col][first_zero].as_py()),
            str(t[time_col].type),
        )
    print(
        f"  the schema at the top of the Avro file: {avro_reader.metadata['avro.schema'][:150]}..."
    )


# ---------------------------------------------------------------------------------------------
# Part 8: Avro schema evolution
# ---------------------------------------------------------------------------------------------


def part8_avro_evolution():
    """Part 8: read three old Avro records with a newer reader schema, then with a bad one."""
    print("\n=== Part 8: Avro schema evolution (three made-up orders) ===")
    old = {
        "type": "record",
        "name": "Order",
        "fields": [
            {"name": "order_id", "type": "string"},
            {"name": "price", "type": "double"},
        ],
    }
    buffer = io.BytesIO()
    fastavro.writer(
        buffer,
        fastavro.parse_schema(old),
        [{"order_id": f"o{i}", "price": 10.0 * i} for i in (1, 2, 3)],
    )
    # Version 2 of the schema adds a field WITH a default value, for records that lack it.
    new = {
        "type": "record",
        "name": "Order",
        "fields": [
            {"name": "order_id", "type": "string"},
            {"name": "price", "type": "double"},
            {"name": "currency", "type": "string", "default": "BRL"},
        ],
    }
    buffer.seek(0)
    print(f"  old file, read with the new schema: {list(fastavro.reader(buffer, new))}")
    # Version 3 adds a field WITHOUT a default: old records cannot be filled in.
    bad = {
        "type": "record",
        "name": "Order",
        "fields": [
            *old["fields"],
            {"name": "seller_id", "type": "string"},
        ],
    }
    buffer.seek(0)
    try:
        list(fastavro.reader(buffer, bad))
    except SchemaResolutionError as error:
        print(f"  a new field without a default: {type(error).__name__}: {error}")


def main():
    """Read the rides once, start 4 worker processes, and run the eight parts in order."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=OUT, help="folder for the trial files")
    out = parser.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    pa.set_cpu_count(1)  # one thread inside each process: the parallel work is the processes'
    table = pq.read_table(RIDES).slice(0, ROWS).drop_columns(["airport_fee"])
    print(f"{table.num_rows:,} rides, {table.num_columns} columns\n")
    # A pool of 4 worker processes, started once ("fork": a copy of this process, which starts
    # in milliseconds). Each warms up with a tiny task, so the timings do not include start-up.
    with multiprocessing.get_context("fork").Pool(4) as pool:
        pool.map(abs, range(4))
        csv_path = part1_text_files(pool, table, out)
        part2_gzip(table, out)
        part3_newlines_in_values(pool)
        part4_pyarrow_threads(csv_path)
        part5_avro(pool, table, out)
        part6_parquet_orc(pool, table, out)
    part7_schema(out)
    part8_avro_evolution()


if __name__ == "__main__":
    main()
