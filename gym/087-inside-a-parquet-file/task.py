"""Inside a Parquet file. Fill the six gaps marked "# YOUR CODE".

Check your lines (from the project folder, ~/orbit):

    uv run pytest gym/087-inside-a-parquet-file

Then run the whole file, to see your functions at work on a few made-up rides and, if you ran
the lab's skipping.py before, on the sorted copy of the January rides:

    uv run python gym/087-inside-a-parquet-file/task.py

What the file does:
    1. rle_encode() / rle_decode(): run-length encoding, the way Parquet stores long runs of
       the same value: [2, 2, 2, 1] becomes [(2, 3), (1, 1)] and back (gaps 1 and 2).
    2. dictionary_encode() / dictionary_decode(): a list of the different values, in the order
       they first appear, plus one small code per row: ["N", "Y", "N"] becomes
       (["N", "Y"], [0, 1, 0]) and back (gaps 3 and 4).
    3. definition_levels(): for a column with missing values, the level of each row (1 = a
       value is there, 0 = null) and the list of the values that are there (gap 5).
    4. groups_to_read(): given the min and max of every row group, the row groups that a filter
       "low <= value < high" cannot skip (gap 6).
    5. read_min_max(): reads those min and max values from a real file's footer with pyarrow
       (written for you).
    6. main() runs everything.

Words used below:
    run               a stretch of equal values one after another: in [2, 2, 2, 1] the 2 makes a
                      run of length 3
    run-length encoding (RLE)  storing each run as (value, how many times)
    dictionary encoding  storing the different values once (the dictionary) and, for every row,
                      the position of its value in that list (its code)
    None              Python's "no value", which pyarrow turns into a null in a Parquet file
    definition level  the number stored for each row of a column that may be null: 1 when the
                      row has a value, 0 when it is null; nulls are not stored among the values
    row group         a block of rows in a Parquet file; its footer keeps the min and max of every
                      column of every row group (the statistics)
    filter            here "low <= value < high": low is included, high is not, like a day that
                      starts at midnight and ends right before the next midnight
"""

from pathlib import Path

import pyarrow.parquet as pq  # pyarrow reads Parquet; added to pyproject.toml for this phase

# --- 1. Run-length encoding -------------------------------------------------------------------


def rle_encode(values):
    """Turn a list into runs: [(value, how many times), ...].

    In:  a list, for example [2, 2, 2, 1, 1, 2].
    Out: [(2, 3), (1, 2), (2, 1)]. An empty list gives []. A value that comes back later
         starts a new run (the last 2 above), because RLE only merges neighbours.
    """
    runs = []
    # YOUR CODE (gap 1, about 5 lines): walk through the values. If runs is not empty and the
    #   value equals the value of the last run, make that run one longer (a tuple cannot be
    #   changed, so replace it: runs[-1] = (value, count + 1)). Otherwise start a new run
    #   (value, 1).
    return runs


def rle_decode(runs):
    """Turn runs back into the list: [(2, 3), (1, 1)] -> [2, 2, 2, 1]."""
    # YOUR CODE (gap 2, 1 line): repeat each value `count` times, in order. [v] * n is a list
    #   of n copies of v.
    return []


# --- 2. Dictionary encoding -------------------------------------------------------------------


def dictionary_encode(values):
    """Split a list into (dictionary, codes).

    In:  a list, for example ["N", "Y", "N", "N"].
    Out: (["N", "Y"], [0, 1, 0, 0]): the dictionary lists each different value once, in the
         order it first appears; the codes give, for every row, the position of its value in
         the dictionary. This order is the one pyarrow uses too.
    """
    dictionary, codes = [], []
    # YOUR CODE (gap 3, about 5 lines): make an empty dict `position` (value -> its position in
    #   the dictionary, so that each lookup is fast). Then for each value: if it is not in
    #   `position` yet, give it the next position (the current length of the dictionary) and
    #   append it to the dictionary. Then append its position to codes.
    return dictionary, codes


def dictionary_decode(dictionary, codes):
    """Turn (dictionary, codes) back into the list: (["N", "Y"], [0, 1, 0]) -> ["N", "Y", "N"]."""
    # YOUR CODE (gap 4, 1 line): look up every code in the dictionary.
    return []


# --- 3. Definition levels ---------------------------------------------------------------------


def definition_levels(values):
    """Split a column with missing values into (levels, present values).

    In:  a list with None for the missing values, for example [1.65, None, 0.0, None].
    Out: ([1, 0, 1, 0], [1.65, 0.0]): level 1 where a value is there, 0 where it is None, and
         only the values that are there. This is what the page of an optional column stores.
    """
    # YOUR CODE (gap 5, 2 lines): build both lists. Test with `is None`, not with `not value`:
    #   a tip of 0.0 is a real value, and `not 0.0` is True.
    levels, present = [], []
    return levels, present


# --- 4. Which row groups can a filter skip? -------------------------------------------------


def groups_to_read(min_max, low, high):
    """Return the positions of the row groups that may hold a value v with low <= v < high.

    In:  min_max, one (min, max) pair per row group, for example [(1, 5), (6, 9), (10, 20)];
         low and high, the ends of the filter (low included, high not).
    Out: the positions of the groups that cannot be skipped, in order: for low=5, high=7 that
         is [0, 1]. A group can be skipped when its max is below low, or its min is high or
         more: then no value in it can pass the filter. Every other group must be read, even
         if, in the end, none of its rows passes (min/max says "maybe", never "surely").
    """
    # YOUR CODE (gap 6, 1 or 2 lines): keep the position i of every group whose range overlaps
    #   [low, high). enumerate(min_max) gives (i, (lo, hi)) pairs.
    return []


# --- 5. Read the min and max from a real file (written for you) -------------------------------


def read_min_max(path, column):
    """Read the (min, max) of one column for every row group from a Parquet file's footer.

    In:  the path of a Parquet file and a column name. Out: a list of (min, max) pairs.
    pq.ParquetFile(path).metadata is the footer; row_group(i).column(j).statistics holds the
    min, max and null count of column j in row group i. Nothing but the footer is read.
    """
    meta = pq.ParquetFile(path).metadata
    j = meta.schema.names.index(column)
    pairs = []
    for i in range(meta.num_row_groups):
        st = meta.row_group(i).column(j).statistics
        pairs.append((st.min, st.max))
    return pairs


def main():
    """Run the functions on made-up rides, then on the lab's sorted copy if it exists."""
    vendors = [2, 2, 2, 1, 1, 2, 2, 2, 2, 1]  # made-up VendorIDs of ten rides
    runs = rle_encode(vendors)
    print(f"vendors {vendors}\n  runs {runs}\n  back {rle_decode(runs)}")
    flags = ["N", "N", "Y", "N", "N", "N"]  # made-up store_and_fwd_flag values
    dictionary, codes = dictionary_encode(flags)
    print(
        f"flags {flags}\n  dictionary {dictionary}, codes {codes}\n  back {dictionary_decode(dictionary, codes)}"
    )
    tips = [1.65, None, 0.0, None, None, 2.0]  # made-up tips, None = missing
    print(f"tips {tips}\n  levels and values {definition_levels(tips)}")
    groups = [(1, 5), (6, 9), (10, 20)]
    print(f"groups {groups}: for 5 <= v < 7 read {groups_to_read(groups, 5, 7)}")

    # The lab's sorted copy of January (labs/087-inside-a-parquet-file/skipping.py writes it).
    sorted_copy = Path("data/labs/087-inside-a-parquet-file/rides_d.parquet")
    if sorted_copy.exists():
        import datetime

        pairs = read_min_max(sorted_copy, "tpep_pickup_datetime")
        day = datetime.datetime(2019, 1, 15)
        keep = groups_to_read(pairs, day, day + datetime.timedelta(days=1))
        print(f"{sorted_copy}: {len(pairs)} row groups; for 15 January read {keep}")
    else:
        print(f"({sorted_copy} not found: run labs/087-inside-a-parquet-file/skipping.py first)")


if __name__ == "__main__":
    main()
