"""Open a real Parquet file and print every part of it as a table.

Run (from the project folder, ~/orbit; no database, no graphics card, no internet; about 2 s):

    uv run python labs/087-inside-a-parquet-file/open_parquet.py

It reads the downloaded rides file data/raw/taxi/yellow_tripdata_2019-01.parquet (110 MB) and
writes a few small trial files into data/labs/087-inside-a-parquet-file/ (git-ignored, like
all of data/; about 37 MB). Delete them when you are done: rm -r data/labs/087-inside-a-parquet-file

What the script does:
    1. Prints the first 4 and the last 8 bytes of the file: the magic word PAR1 and the length
       of the footer.
    2. Decodes the footer by hand (parquet_bytes.py) and checks it against pyarrow.
    3. Prints the schema: for every column its physical type (how the bytes are stored) and its
       logical type (what the bytes mean).
    4. Prints the row groups and, for every column chunk, its codec, its encodings, its size
       before and after compression, and its pages (counted by reading every page header).
    5. Prints the statistics of every column chunk: min, max, number of nulls.
    6. Shows the pages of the pickup time: a dictionary page that filled up, and the fall back
       to plain encoding.
    7. Rewrites the first million rides with today's pyarrow and its default settings, to see
       what changed since the file was written (pages of version 2, 20,000 rows per page, the
       page index).
    8. Writes a tiny made-up file without compression and decodes its pages byte by byte: the
       dictionary, the codes, and the definition and repetition levels of Dremel.
    9. Shows physical and logical types on a small made-up table (decimals, dates, times).
   10. Shows where min/max statistics stop helping (one wrong ride, text, long text).

Words used below:
    Parquet          a columnar file format: the values of each column are stored together
    pyarrow          the Python library of Apache Arrow, which reads and writes Parquet; it was
                     added to pyproject.toml for this phase ('File formats')
    footer           the summary at the end of the file (also called the file metadata)
    row group        a block of rows (here: all 7,696,617 rides in one block)
    column chunk     the values of one column inside one row group
    page             a piece of a column chunk, about 1 MB or 20,000 values; the unit that is
                     decompressed and decoded at once
    encoding         how values are written before compression: PLAIN (one after another),
                     dictionary (a list of the different values + a small code per row), RLE
                     (run-length: "this value, so many times")
    codec            the compression method applied to each page: GZIP, SNAPPY, ZSTD
    statistics       the min, max and number of nulls that the writer stores for each column
                     chunk (and, in older files, for each page)
    physical type    how the bytes are stored: INT32, INT64, DOUBLE, BYTE_ARRAY (bytes of any
                     length), FIXED_LEN_BYTE_ARRAY, BOOLEAN
    logical type     what the bytes mean: a timestamp in microseconds, a date, a text, a decimal
    definition level per value: how much of it is there (0 = null); repetition level: does
                     the value start a new row, or continue a list
"""

import argparse
import datetime
import decimal
from collections import Counter
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
from parquet_bytes import decode_rle_hybrid, page_headers, read_footer

# The month of taxi rides that the lead downloaded for this phase ('Files bigger than memory').
RIDES = Path("data/raw/taxi/yellow_tripdata_2019-01.parquet")
# Our own trial files go here (data/ is git-ignored).
OUT = Path("data/labs/087-inside-a-parquet-file")


def show(headers, rows):
    """Print a Markdown table (ready to paste into results.md). In: column names, list of rows."""
    print("| " + " | ".join(headers) + " |")
    print("|" + "---|" * len(headers))
    for row in rows:
        print("| " + " | ".join(str(cell) for cell in row) + " |")
    print()


def mb(n):
    """Bytes as megabytes with one decimal (1 MB = 1,000,000 bytes)."""
    return f"{n / 1e6:.1f}"


def part1_the_two_ends(data):
    """Print the first 4 and the last 8 bytes, and what they mean. In: the file's bytes."""
    print("=== 1. The two ends of the file ===")
    print(f"size of the file: {len(data):,} bytes")
    print(f"first 4 bytes: {data[:4]!r}")
    last8 = data[-8:]
    # The last 8 bytes: 4 bytes of the footer's length (little-endian), then b"PAR1" again.
    length = int.from_bytes(last8[:4], "little")
    print(f"last 8 bytes: {last8.hex(' ')}  ->  footer length {length:,} bytes, then {last8[4:]!r}")
    print(f"so the footer is bytes {len(data) - 8 - length:,} to {len(data) - 9:,}\n")


def part2_footer_by_hand(data, meta):
    """Decode the footer with our own Thrift reader and compare it with pyarrow's metadata."""
    print("=== 2. The footer, decoded by hand, against pyarrow ===")
    length, footer = read_footer(data)
    # Field numbers of FileMetaData in the Parquet specification (parquet.thrift):
    # 1 version, 2 schema (a flat list of elements), 3 num_rows, 4 row_groups,
    # 5 key_value_metadata, 6 created_by.
    rows = [
        ("footer length (bytes)", length, meta.serialized_size),
        ("format version", footer[1], meta.format_version),
        ("number of rows", f"{footer[3]:,}", f"{meta.num_rows:,}"),
        ("number of row groups", len(footer[4]), meta.num_row_groups),
        ("schema elements (root + columns)", len(footer[2]), 1 + meta.num_columns),
        ("written by", footer[6].decode(), meta.created_by),
        (
            "extra keys (key-value metadata)",
            ", ".join(kv[1].decode() for kv in footer[5]),
            ", ".join(k.decode() for k in meta.metadata),
        ),
    ]
    show(["what", "our decoder", "pyarrow"], rows)


def part3_schema(pfile):
    """Print every column with its physical type, its logical type and the Arrow type."""
    print("=== 3. The schema: physical and logical types ===")
    schema, arrow = pfile.metadata.schema, pfile.schema_arrow
    rows = []
    for j in range(len(schema)):
        col = schema.column(j)
        rows.append(
            (
                col.name,
                col.physical_type,
                short_logical(col.logical_type),
                arrow.field(col.name).type,
                col.max_definition_level,
            )
        )
    show(["column", "physical type", "logical type", "Arrow type", "max definition level"], rows)


def short_logical(logical_type):
    """Shorten pyarrow's long Timestamp(...) text to the two settings that matter here."""
    text = str(logical_type)
    if text.startswith("Timestamp"):
        unit = text.split("timeUnit=")[1].split(",")[0]
        utc = "isAdjustedToUTC=true" in text
        return f"Timestamp(unit={unit}, UTC={str(utc).lower()})"
    return text


def count_pages(pages):
    """Summarize a list of page headers as 'n x TYPE/ENCODING' parts, in order of appearance."""
    counts = Counter((p["type"], p["encoding"]) for p in pages)
    return ", ".join(f"{n} {t.replace('_PAGE', '').lower()}/{e}" for (t, e), n in counts.items())


def part4_row_groups_and_chunks(data, meta):
    """Print the row groups, and for every column chunk its codec, encodings, sizes, pages."""
    print("=== 4. Row groups and column chunks ===")
    groups = []
    for i in range(meta.num_row_groups):
        rg = meta.row_group(i)
        in_file = sum(rg.column(j).total_compressed_size for j in range(rg.num_columns))
        groups.append((i, f"{rg.num_rows:,}", mb(rg.total_byte_size), mb(in_file)))
    show(["row group", "rows", "MB before compression", "MB in the file"], groups)

    rows = []
    rg = meta.row_group(0)
    for j in range(rg.num_columns):
        chunk = rg.column(j)
        pages = page_headers(data, chunk)
        rows.append(
            (
                chunk.path_in_schema,
                chunk.compression,
                "/".join(chunk.encodings),
                mb(chunk.total_compressed_size),
                mb(chunk.total_uncompressed_size),
                f"{chunk.total_uncompressed_size / chunk.total_compressed_size:.1f}",
                f"{chunk.dictionary_page_offset:,}" if chunk.has_dictionary_page else "-",
                f"{chunk.data_page_offset:,}",
                count_pages(pages),
            )
        )
    show(
        [
            "column",
            "codec",
            "encodings (footer)",
            "MB in file",
            "MB before codec",
            "ratio",
            "dictionary page at byte",
            "first data page at byte",
            "pages (from their headers)",
        ],
        rows,
    )


def part5_statistics(meta):
    """Print min, max and null count of every column chunk of row group 0."""
    print("=== 5. Statistics of each column chunk (row group 0) ===")
    rg, rows = meta.row_group(0), []
    for j in range(rg.num_columns):
        chunk = rg.column(j)
        st = chunk.statistics
        if st is None or not st.has_min_max:
            rows.append(
                (chunk.path_in_schema, "-", "-", st.null_count if st else "-", "no min/max")
            )
            continue
        rows.append(
            (chunk.path_in_schema, st.min, st.max, f"{st.null_count:,}", f"{st.num_values:,}")
        )
    show(["column", "min", "max", "nulls", "values that are not null"], rows)


def part6_dictionary_fallback(data, meta):
    """Show the pages of the pickup time: a full dictionary, then plain pages."""
    print("=== 6. The pickup time: a dictionary that fills up, then PLAIN ===")
    chunk = meta.row_group(0).column(1)  # tpep_pickup_datetime
    pages = page_headers(data, chunk)
    rows = []
    for k, p in enumerate(pages[:4] + pages[-1:]):
        number = k if k < 4 else len(pages) - 1
        rows.append(
            (
                number,
                f"{p['offset']:,}",
                p["type"],
                p["encoding"],
                f"{p['num_values']:,}",
                f"{p['compressed']:,}",
                f"{p['uncompressed']:,}",
            )
        )
    show(
        [
            "page",
            "starts at byte",
            "type",
            "encoding",
            "values",
            "bytes in file",
            "bytes before codec",
        ],
        rows,
    )
    dict_page = pages[0]
    print(
        f"{len(pages)} pages. The dictionary page holds {dict_page['num_values']:,} different pickup "
        f"times = {dict_page['uncompressed']:,} bytes (8 bytes each), a little over the writer's limit "
        f"of 1 MB, so the writer stopped adding to it and wrote the rest of the column PLAIN.\n"
    )


def part7_todays_writer(table):
    """Rewrite the first million rides with pyarrow 27's defaults and look at the pages."""
    print("=== 7. The same rides written by today's pyarrow (defaults) ===")
    print(f"pyarrow {pa.__version__}")
    rows = []
    for name, settings in [("defaults", {}), ("write_page_index=True", {"write_page_index": True})]:
        path = OUT / f"million_{'index' if settings else 'default'}.parquet"
        pq.write_table(table, path, **settings)
        data = path.read_bytes()
        meta = pq.ParquetFile(path).metadata
        for j in (0, 1, 10):  # VendorID, tpep_pickup_datetime, fare_amount
            chunk = meta.row_group(0).column(j)
            pages = page_headers(data, chunk)
            first_data = next(p for p in pages if p["type"].startswith("DATA"))
            v2 = first_data["header"].get(8, {})  # the version-2 data page header, if any
            rows.append(
                (
                    name,
                    chunk.path_in_schema,
                    "/".join(chunk.encodings),
                    count_pages(pages),
                    f"{first_data['num_values']:,}",
                    "yes" if 8 in v2 else "no",  # field 8: statistics in the page header
                    "yes" if chunk.has_column_index else "no",
                    mb(chunk.total_compressed_size),
                )
            )
    show(
        [
            "written with",
            "column",
            "encodings",
            "pages",
            "values in the first data page",
            "min/max in page headers",
            "page index",
            "MB",
        ],
        rows,
    )


def part8_tiny_file_by_hand():
    """Write a tiny made-up file without compression and decode its pages byte by byte."""
    print("=== 8. A tiny made-up file, decoded byte by byte ===")
    tiny = pa.table(
        {
            # 8 made-up rides. vendor repeats a lot: a dictionary column.
            "vendor": pa.array([1, 1, 2, 2, 2, 2, 1, 2], pa.int64()),
            # The tip is missing (null) for three rides: definition levels.
            "tip": pa.array([1.65, None, 0.0, None, None, 2.0, 1.0, None], pa.float64()),
        }
    )
    path = OUT / "tiny.parquet"
    # compression="none": the page bytes are the encoded values themselves, so we can read them.
    # use_dictionary=["vendor"]: dictionary-encode vendor only; tip is written PLAIN.
    pq.write_table(tiny, path, compression="none", use_dictionary=["vendor"])
    data = path.read_bytes()
    meta = pq.ParquetFile(path).metadata

    # vendor: a dictionary page (the different values, PLAIN, 8 bytes each), then a data page
    # with the codes: one byte = how many bits per code, then the codes as RLE/bit-packed runs.
    dict_page, data_page = page_headers(data, meta.row_group(0).column(0))
    n_dict = dict_page["num_values"]
    body = dict_page["body"]
    dictionary = [
        int.from_bytes(data[body + 8 * k : body + 8 * k + 8], "little", signed=True)
        for k in range(n_dict)
    ]
    v2 = data_page["header"][8]  # version-2 data page: levels first, lengths in the header
    pos = data_page["body"] + v2[6] + v2[5]  # skip repetition and definition levels
    bit_width = data[pos]
    codes, _ = decode_rle_hybrid(data, pos + 1, bit_width, v2[1])
    print(f"vendor written:    {tiny['vendor'].to_pylist()}")
    print(f"dictionary page:   {dictionary}  ({dict_page['uncompressed']} bytes)")
    print(
        f"data page codes:   {codes}  (bit width {bit_width}, {data_page['uncompressed']} bytes in all)"
    )
    print(f"decoded back:      {[dictionary[c] for c in codes]}\n")

    # tip: no dictionary. The page starts with the definition levels (1 = a value, 0 = null),
    # then only the values that are not null, PLAIN: 8 bytes each.
    (page,) = page_headers(data, meta.row_group(0).column(1))
    v2 = page["header"][8]
    levels, _ = decode_rle_hybrid(data, page["body"] + v2[6], 1, v2[1])
    start = page["body"] + v2[6] + v2[5]
    n_present = v2[1] - v2[2]  # field 1: values counted with nulls, field 2: number of nulls
    # memoryview(...).cast("d") reads the bytes as 8-byte doubles, the way PLAIN stores them
    present = list(memoryview(data[start : start + 8 * n_present]).cast("d"))
    print(f"tip written:       {tiny['tip'].to_pylist()}")
    print(f"definition levels: {levels}  (header says {v2[2]} nulls)")
    print(f"values stored:     {present}  (nulls take no room among the values)\n")

    # A list column: repetition levels say where a new row starts, definition levels say how far
    # down the nesting a value is present.
    extras = pa.table(
        {
            "extras": pa.array(
                [["toll", "airport"], [], None, ["night", None]], pa.list_(pa.string())
            )
        }
    )
    lpath = OUT / "tiny_list.parquet"
    pq.write_table(extras, lpath, compression="none", use_dictionary=False)
    ldata = lpath.read_bytes()
    lmeta = pq.ParquetFile(lpath).metadata
    col = lmeta.schema.column(0)
    (page,) = page_headers(ldata, lmeta.row_group(0).column(0))
    v2 = page["header"][8]
    rep_bits = col.max_repetition_level.bit_length()
    def_bits = col.max_definition_level.bit_length()
    reps, _ = decode_rle_hybrid(ldata, page["body"], rep_bits, v2[1])
    defs, _ = decode_rle_hybrid(ldata, page["body"] + v2[6], def_bits, v2[1])
    # PLAIN text values: 4 bytes of length, then the bytes, for each value that is present.
    pos, end, texts = page["body"] + v2[6] + v2[5], page["body"] + page["compressed"], []
    while pos < end:
        n = int.from_bytes(ldata[pos : pos + 4], "little")
        texts.append(ldata[pos + 4 : pos + 4 + n].decode())
        pos += 4 + n
    print(f"extras written:    {extras['extras'].to_pylist()}")
    print(
        f"column path:       {col.path}, max repetition level {col.max_repetition_level}, max definition level {col.max_definition_level}"
    )
    print(f"repetition levels: {reps}")
    print(f"definition levels: {defs}")
    print(f"values stored:     {texts}\n")


def part9_types():
    """Show physical and logical types on a small made-up table."""
    print("=== 9. Physical and logical types (a small made-up table) ===")
    table = pa.table(
        {
            "price": pa.array(
                [decimal.Decimal("897.00"), decimal.Decimal("12.50")], pa.decimal128(10, 2)
            ),
            "day": pa.array([datetime.date(2018, 8, 1)] * 2),
            "pickup_us": pa.array([datetime.datetime(2019, 1, 15, 8, 30)] * 2, pa.timestamp("us")),
            "pickup_ns": pa.array([datetime.datetime(2019, 1, 15, 8, 30)] * 2, pa.timestamp("ns")),
            "pickup_ny": pa.array(
                [datetime.datetime(2019, 1, 15, 13, 30)] * 2,
                pa.timestamp("us", tz="America/New_York"),
            ),
            "passengers": pa.array([1, 2], pa.int8()),
            "paid_cash": pa.array([True, False]),
            "zone": pa.array(["JFK Airport", "Midtown Center"]),
        }
    )
    rows = []
    for name, settings in [
        ("default", {}),
        ("store_decimal_as_integer=True", {"store_decimal_as_integer": True}),
    ]:
        path = OUT / "types.parquet"
        pq.write_table(table, path, **settings)
        pfile = pq.ParquetFile(path)
        for j, col in enumerate(pfile.metadata.schema):
            if name != "default" and col.name != "price":
                continue  # the second write only changes the decimal
            st = pfile.metadata.row_group(0).column(j).statistics
            raw = st.min_raw if st.physical_type in ("INT32", "INT64") else "-"
            rows.append(
                (
                    name,
                    col.name,
                    col.physical_type,
                    short_logical(col.logical_type),
                    pfile.schema_arrow.field(j).type,
                    raw,
                )
            )
    show(
        [
            "written with",
            "column",
            "physical type",
            "logical type",
            "read back as",
            "the stored number (min)",
        ],
        rows,
    )


def part10_limits(meta):
    """Where min/max statistics stop helping."""
    print("=== 10. Where min/max statistics stop helping ===")
    st = meta.row_group(0).column(1).statistics
    print(f"the pickup times of the whole month span {st.min} .. {st.max}")
    print("  one wrong ride in 2001 and one in 2088 make the range 87 years wide: a filter on any")
    print("  day between them must read the row group\n")
    rows = []
    cases = [
        ("short texts", ["10", "9", "100"]),
        ("a text of 4,096 bytes", ["a" * 4096]),
        ("a text of 4,097 bytes", ["a" * 4097]),
    ]
    for label, values in cases:
        path = OUT / "limits.parquet"
        pq.write_table(pa.table({"s": values}), path)
        s = pq.ParquetFile(path).metadata.row_group(0).column(0).statistics
        shown = (f"{s.min[:12]!r}", f"{s.max[:12]!r}") if s.has_min_max else ("none", "none")
        rows.append(
            (
                label,
                values if len(values[0]) < 20 else f"1 text of {len(values[0]):,} bytes",
                *shown,
            )
        )
    show(["case", "values written", "min stored", "max stored"], rows)


def main():
    """Run the ten parts in order."""
    global OUT  # --out replaces the folder that every part writes into
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=OUT, help="folder for the trial files")
    args = parser.parse_args()
    OUT = args.out
    OUT.mkdir(parents=True, exist_ok=True)

    data = RIDES.read_bytes()  # the whole file in memory: 110 MB, fine for this server
    pfile = pq.ParquetFile(RIDES)
    meta = pfile.metadata

    part1_the_two_ends(data)
    part2_footer_by_hand(data, meta)
    part3_schema(pfile)
    part4_row_groups_and_chunks(data, meta)
    part5_statistics(meta)
    part6_dictionary_fallback(data, meta)
    # read_table(...).slice(0, n) keeps the first million rides without copying them
    part7_todays_writer(pq.read_table(RIDES).slice(0, 1_000_000))
    part8_tiny_file_by_hand()
    part9_types()
    part10_limits(meta)


if __name__ == "__main__":
    main()
