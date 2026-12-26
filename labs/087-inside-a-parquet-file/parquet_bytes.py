"""Read the raw bytes of a Parquet file by hand: the footer, the page headers, and the levels.

This file is a helper: open_parquet.py imports it. You do not run it on its own. It exists so
that we do not have to trust pyarrow blindly: we read a few parts of the file with our own
50 lines of code, and check that we find what pyarrow reports.

What it does:
    1. read_footer(): finds the footer of a Parquet file from its last 8 bytes and decodes it.
    2. read_struct(): decodes one "Thrift compact" record (the way Parquet writes its footer
       and its page headers) into a Python dict {field number: value}.
    3. page_headers(): walks through the pages of one column chunk and returns their headers.
    4. decode_rle_hybrid(): decodes Parquet's run-length / bit-packed numbers, used for the
       definition and repetition levels and for the codes of a dictionary-encoded column.

Words used below:
    byte, hex     a byte is a number from 0 to 255; hex writes it as two digits 00..ff
    little-endian a number of several bytes stored with its smallest byte first: the four bytes
                  5c 28 00 00 mean 0x285c = 10,332
    footer        the summary at the end of the file: schema, row groups, columns, statistics
    Thrift        a library from Facebook that turns records into bytes and back. Parquet
                  describes its footer and page headers in Thrift's language and stores them
                  with Thrift's "compact protocol". Every field of a record is written with a
                  small number (its field id) instead of its name, so the bytes say "field 3 =
                  7696617", and the Parquet specification says that field 3 of the file's
                  metadata is num_rows.
    varint        a whole number written in as few bytes as it needs: 7 bits per byte, and the
                  top bit of each byte says "another byte follows". 300 takes 2 bytes, 5 takes 1.
    zigzag        a trick that lets varints store negative numbers: 0, -1, 1, -2, 2 ... are
                  written as 0, 1, 2, 3, 4 ...
    page          the smallest piece of a column chunk that is read and decompressed at once;
                  every page starts with a small header (its type, its sizes, its encoding)
    level         a small number stored next to each value of a column: the definition level
                  says how much of a value is present (0 = null), the repetition level says
                  whether a value starts a new row or continues a list (see the page)
"""

import struct

# The names that the Parquet specification gives to the numbers stored in the file.
# (parquet.thrift in the Apache parquet-format project: enum PageType and enum Encoding.)
PAGE_TYPES = {0: "DATA_PAGE", 1: "INDEX_PAGE", 2: "DICTIONARY_PAGE", 3: "DATA_PAGE_V2"}
ENCODINGS = {
    0: "PLAIN",
    2: "PLAIN_DICTIONARY",
    3: "RLE",
    4: "BIT_PACKED",
    5: "DELTA_BINARY_PACKED",
    6: "DELTA_LENGTH_BYTE_ARRAY",
    7: "DELTA_BYTE_ARRAY",
    8: "RLE_DICTIONARY",
    9: "BYTE_STREAM_SPLIT",
}


def varint(buf, pos):
    """Read one varint from buf at position pos. Out: (the number, the position after it)."""
    result, shift = 0, 0
    while True:
        byte = buf[pos]
        pos += 1
        result |= (byte & 0x7F) << shift  # the low 7 bits carry the number
        if byte < 0x80:  # top bit 0: this was the last byte of the number
            return result, pos
        shift += 7


def zigzag(n):
    """Undo the zigzag trick: 0 -> 0, 1 -> -1, 2 -> 1, 3 -> -2, 4 -> 2 ..."""
    return (n >> 1) ^ -(n & 1)


def read_value(buf, pos, kind):
    """Read one value of the Thrift compact type `kind` (a number 1..12). Out: (value, new pos).

    The kinds: 1 and 2 are True and False, 3 a byte, 4/5/6 whole numbers of 16/32/64 bits,
    7 a double, 8 bytes (also text), 9 and 10 a list or set, 11 a map, 12 a nested record.
    """
    if kind in (1, 2):  # a true/false field keeps its value in the kind itself
        return kind == 1, pos
    if kind == 3:
        return struct.unpack_from("b", buf, pos)[0], pos + 1
    if kind in (4, 5, 6):  # all whole numbers are zigzag varints
        n, pos = varint(buf, pos)
        return zigzag(n), pos
    if kind == 7:  # a double: 8 bytes, little-endian
        return struct.unpack_from("<d", buf, pos)[0], pos + 8
    if kind == 8:  # bytes: their length as a varint, then the bytes
        n, pos = varint(buf, pos)
        return bytes(buf[pos : pos + n]), pos + n
    if kind in (9, 10):  # a list: one byte with the size (high 4 bits) and the kind of items
        head = buf[pos]
        pos += 1
        size, item_kind = head >> 4, head & 0x0F
        if size == 15:  # 15 means "the size did not fit: it follows as a varint"
            size, pos = varint(buf, pos)
        items = []
        for _ in range(size):
            if item_kind in (1, 2):  # inside a list, a true/false takes one byte
                items.append(buf[pos] == 1)
                pos += 1
            else:
                item, pos = read_value(buf, pos, item_kind)
                items.append(item)
        return items, pos
    if kind == 11:  # a map: its size, then one byte with the kinds of keys and values
        size, pos = varint(buf, pos)
        if size == 0:
            return {}, pos
        kinds = buf[pos]
        pos += 1
        out = {}
        for _ in range(size):
            key, pos = read_value(buf, pos, kinds >> 4)
            out[key], pos = read_value(buf, pos, kinds & 0x0F)
        return out, pos
    if kind == 12:
        return read_struct(buf, pos)
    raise ValueError(f"unknown Thrift compact type {kind} at byte {pos}")


def read_struct(buf, pos):
    """Decode one Thrift compact record that starts at buf[pos].

    In:  the bytes and the position where the record starts.
    Out: ({field id: value}, the position right after the record).
    Each field starts with one byte: the high 4 bits say how much its id grows over the id of
    the field before it (0 means "the id follows as a zigzag varint"), the low 4 bits say its
    kind. A byte 0 ends the record.
    """
    fields, last_id = {}, 0
    while True:
        head = buf[pos]
        pos += 1
        if head == 0:  # STOP: the record is complete
            return fields, pos
        kind, delta = head & 0x0F, head >> 4
        if delta:
            field_id = last_id + delta
        else:
            n, pos = varint(buf, pos)
            field_id = zigzag(n)
        fields[field_id], pos = read_value(buf, pos, kind)
        last_id = field_id


def read_footer(data):
    """Find and decode the footer of a whole Parquet file held in memory as bytes.

    In:  the bytes of the file.
    Out: (the footer's length in bytes, the decoded footer as {field id: value}).
    The file ends with 4 bytes (the footer's length, little-endian) and the 4 letters PAR1,
    so the footer starts 8 + length bytes before the end.
    """
    if data[:4] != b"PAR1" or data[-4:] != b"PAR1":
        raise ValueError("not a Parquet file: it must start and end with PAR1")
    length = int.from_bytes(data[-8:-4], "little")
    footer, end = read_struct(data, len(data) - 8 - length)
    assert end == len(data) - 8, "the footer must end exactly where the last 8 bytes begin"
    return length, footer


def page_headers(data, chunk):
    """List the pages of one column chunk.

    In:  the bytes of the whole file, and pyarrow's metadata of one column chunk
         (ParquetFile(...).metadata.row_group(i).column(j)), which says where the chunk starts
         and how many bytes it takes.
    Out: a list of dicts, one per page: where it starts, its type, its encoding, how many values
         it holds, its size in the file and its size after decompression, and the header itself.
    A chunk is pages one after another: header, page bytes, header, page bytes ... We read a
    header, jump over the page's bytes (compressed_page_size), and read the next header.
    """
    start = chunk.dictionary_page_offset if chunk.has_dictionary_page else chunk.data_page_offset
    pos, end, pages = start, start + chunk.total_compressed_size, []
    while pos < end:
        header, body = read_struct(data, pos)
        kind = header[1]  # field 1 of a PageHeader: the page type
        # Each page type keeps its details in its own sub-record: field 5 for a data page,
        # 7 for a dictionary page, 8 for a data page of version 2.
        if kind == 0:
            num_values, encoding = header[5][1], header[5][2]
        elif kind == 2:
            num_values, encoding = header[7][1], header[7][2]
        elif kind == 3:
            num_values, encoding = header[8][1], header[8][4]
        else:
            num_values, encoding = None, None
        pages.append(
            {
                "offset": pos,
                "body": body,  # where the page's own bytes start, right after the header
                "type": PAGE_TYPES.get(kind, str(kind)),
                "encoding": ENCODINGS.get(encoding, str(encoding)),
                "num_values": num_values,
                "compressed": header[3],  # field 3: bytes in the file
                "uncompressed": header[2],  # field 2: bytes after decompression
                "header": header,
            }
        )
        pos = body + header[3]
    assert pos == end, "the pages must fill the column chunk exactly"
    return pages


def decode_rle_hybrid(buf, pos, bit_width, count):
    """Decode `count` small whole numbers written with Parquet's RLE / bit-packing hybrid.

    In:  the bytes, where the numbers start, how many bits each number takes (bit_width), and
         how many numbers to read.
    Out: (the list of numbers, the position after the last byte used).
    The numbers come in runs. Each run starts with a varint header:
      - lowest bit 0: a "repeated" run (run-length encoding). header >> 1 says how many times,
        and the value follows in (bit_width + 7) // 8 bytes. "1 repeated 4 times" = 2 bytes.
      - lowest bit 1: a "bit-packed" run. header >> 1 says how many groups of 8 numbers follow,
        each number in bit_width bits, packed one after another from the lowest bit up.
    """
    values, byte_width, mask = [], (bit_width + 7) // 8, (1 << bit_width) - 1
    while len(values) < count:
        header, pos = varint(buf, pos)
        if header & 1 == 0:  # a repeated run
            value = int.from_bytes(buf[pos : pos + byte_width], "little")
            pos += byte_width
            values.extend([value] * (header >> 1))
        else:  # bit-packed groups of 8 values
            groups = header >> 1
            packed = int.from_bytes(buf[pos : pos + groups * bit_width], "little")
            pos += groups * bit_width
            values.extend((packed >> (i * bit_width)) & mask for i in range(groups * 8))
    return values[:count], pos  # the last group of 8 may be padded with extra zeros
