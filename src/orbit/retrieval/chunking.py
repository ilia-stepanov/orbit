"""Cut handbook pages into chunks: small pieces of text that a search can find one by one.

Use it from Python:

    from orbit.retrieval.handbook import load_handbook
    from orbit.retrieval.chunking import fixed_size_chunks, section_chunks, qwen_token_spans

    pages = load_handbook()
    spans = qwen_token_spans()  # count tokens the way our models do (no graphics card needed)
    chunks = [c for page in pages for c in section_chunks(page, max_tokens=256, spans=spans)]
    print(len(chunks), chunks[0].id, chunks[0].headings, chunks[0].tokens)
    print(chunks[0].search_text())

Or look at the chunks of one page from the command line:

    uv run python -m orbit.retrieval.chunking returns-and-refunds.md --strategy fixed --size 64
    uv run python -m orbit.retrieval.chunking returns-and-refunds.md --strategy sections --size 256

What this file does:
    1. It finds where every token of a text starts and ends (its "span"), with the tokenizer of
       our Qwen3 models, or with a rough word splitter when no tokenizer is wanted (tests).
    2. Fixed-size chunking: it cuts the body of a page into windows of N tokens. With overlap,
       each window starts a few tokens before the previous one ended, so a sentence cut at
       the end of one chunk appears whole at the start of the next.
    3. Structure-aware chunking: it cuts the page at its Markdown headings, so that each chunk
       is one section. A section longer than the size cap is split at blank lines (between
       paragraphs, lists and tables), then at line ends, and only as a last resort in the
       middle of a line.
    4. Every chunk keeps its metadata: the page it came from, the page title, the path of
       headings above it, its position in the page, and the facts line of the page header
       (who may read the page, who owns it, when it last changed).

Words used below:
    chunk          one piece of a document, small enough to search and to paste into a prompt
    chunk size     the most tokens a chunk may have
    overlap        how many tokens two neighbouring fixed-size chunks share
    token          a small piece of text (a word or part of one) that a language model reads
                   as one unit; "refunds" may be one token, "2026" is four (one per digit)
    span           where a token starts and ends in the text, as two character positions:
                   (0, 5) is the first five characters
    heading path   the headings above a piece of text, from the page title down, for example
                   ("Returns and refunds", "Change-of-mind returns", "The time limit")
    metadata       facts about a chunk rather than its text: its page, headings, position,
                   audience and date. A search can show them, filter by them, or add them
                   to the text it searches
    body           the page without its title line and its facts line
"""

import argparse
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import lru_cache
from itertools import pairwise
from pathlib import Path

from orbit.retrieval.handbook import Page, find_page, load_handbook

# A tokenizer as this file uses it: text in, list of (start, end) character positions out,
# one pair per token. Taking a function makes the chunker work with any tokenizer, and lets
# the tests use a simple one that needs no model files.
TokenSpans = Callable[[str], list[tuple[int, int]]]

# The tokenizer of our models: Qwen3-Embedding-0.6B and Qwen3-8B share it (151,669 tokens).
DEFAULT_TOKENIZER = Path.home() / "models" / "Qwen3-Embedding-0.6B"

# A Markdown heading: one to six "#" at the start of a line, a space, then the heading text.
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$")

# A rough token: a run of letters and digits, or one other visible character (".", "$", "|").
ROUGH_TOKEN = re.compile(r"[^\W_]+|[^\w\s]|_")


# ------------------------------------------------------------------ counting tokens


def simple_token_spans(text: str) -> list[tuple[int, int]]:
    """Rough tokens: every word and every punctuation mark counts as one token.

    In:  any text, such as "Day 30 still counts."
    Out: the spans [(0, 3), (4, 6), (7, 12), (13, 19), (19, 20)]: "Day", "30", "still",
         "counts", ".". It needs no model files, so the tests use it. Real tokenizers cut
         differently (Qwen3 makes "2026" four tokens), so real sizes come from
         qwen_token_spans().
    """
    return [match.span() for match in ROUGH_TOKEN.finditer(text)]


@lru_cache(maxsize=4)  # load each tokenizer once, however often this is called
def qwen_token_spans(folder: str | Path = DEFAULT_TOKENIZER) -> TokenSpans:
    """The tokenizer of our Qwen3 models, as a TokenSpans function.

    In:  the model folder that holds tokenizer.json (the embedding model by default).
    Out: a function from text to token spans. Only the tokenizer is loaded: no model, no
         graphics card, about a second.
    return_offsets_mapping=True asks the tokenizer for the character span of each token;
    add_special_tokens=False leaves out markers such as <|endoftext|>, which are not text.
    """
    from transformers import AutoTokenizer  # imported here: tests never need it

    tokenizer = AutoTokenizer.from_pretrained(str(folder))

    def spans(text: str) -> list[tuple[int, int]]:
        found = tokenizer(text, add_special_tokens=False, return_offsets_mapping=True)
        return [tuple(pair) for pair in found["offset_mapping"]]

    return spans


def count_tokens(text: str, spans: TokenSpans = simple_token_spans) -> int:
    """How many tokens the text has, for the given tokenizer."""
    return len(spans(text))


# ------------------------------------------------------------------ the chunk


@dataclass(frozen=True)
class Chunk:
    """One piece of a handbook page, with its metadata.

    page      the file name of the page, such as "returns-and-refunds.md"
    title     the title of the page, such as "Returns and refunds"
    headings  the heading path above the chunk's first character, title first
    position  0 for the first chunk of the page, 1 for the next, and so on
    start     where the chunk starts in the page's text, in characters
    end       where it ends (the character at `end` is no longer part of it)
    text      the chunk's own text: page.text[start:end]
    tokens    how many tokens the text has, for the tokenizer used to cut it
    meta      the facts line of the page header, such as {"Audience": "everyone", ...}
    """

    page: str
    title: str
    headings: tuple[str, ...]
    position: int
    start: int
    end: int
    text: str
    tokens: int
    meta: dict = field(default_factory=dict)

    @property
    def id(self) -> str:
        """A name for the chunk that is unique in the handbook: "returns-and-refunds.md#3"."""
        return f"{self.page}#{self.position}"

    def search_text(self, with_headings: bool = True) -> str:
        """The text that a search reads for this chunk.

        With headings (the default), the heading path comes first, on its own line:
            "Returns and refunds > Change-of-mind returns > What a return costs"
        so that a chunk which says "It costs R$ 19.90" still carries the words "return"
        and "refunds" for the search. Without, only the chunk's own text.
        """
        if not with_headings:
            return self.text
        return " > ".join(self.headings) + "\n" + self.text


# ------------------------------------------------------------------ reading a page


def body_start(page: Page) -> int:
    """Where the body of the page starts: after the title line and the facts line.

    In:  a page. Out: a character position in page.text. The title and the facts line are
    kept as metadata of every chunk, so they are not cut into the chunks themselves. A page
    without them starts at 0.
    """
    position = 0
    for line in page.text.splitlines(keepends=True):
        stripped = line.strip()
        if stripped.startswith(("# ", "*Audience:")) or not stripped:
            position += len(line)  # skip the title, the facts line and empty lines before
            continue
        break
    return position


def heading_marks(page: Page) -> list[tuple[int, int, str]]:
    """Every heading of the page with its position: (character position, level, text).

    In:  a page. Out: for "## Change-of-mind returns" at character 812, (812, 2, "Change-of-
    mind returns"). Level 1 is the title. Lines inside fenced code blocks (between two lines
    that start with three backticks) are skipped: a "#" there is code, not a heading.
    """
    marks, position, in_code = [], 0, False
    for line in page.text.splitlines(keepends=True):
        if line.lstrip().startswith("```"):
            in_code = not in_code
        elif not in_code and (match := HEADING.match(line.rstrip("\n"))):
            marks.append((position, len(match.group(1)), match.group(2)))
        position += len(line)
    return marks


def path_at(marks: list[tuple[int, int, str]], at: int, title: str) -> tuple[str, ...]:
    """The heading path in force at a character position.

    In:  the headings from heading_marks(), a position, and the page title.
    Out: the title followed by the headings above that position, one per level. A "###"
         heading replaces an earlier "###" and keeps the "##" above it; a new "##" drops
         the "###" below the old one, as in a table of contents.
    """
    stack: list[tuple[int, str]] = []  # (level, text) from the top level down
    for position, level, text in marks:
        if position > at:
            break
        if level == 1:
            continue  # the title is always first anyway
        stack = [(lv, tx) for lv, tx in stack if lv < level] + [(level, text)]
    return (title, *(text for _, text in stack))


def make_chunk(page: Page, marks, position: int, start: int, end: int, spans) -> Chunk:
    """Build one Chunk from a stretch of a page, trimming empty space at both ends."""
    while start < end and page.text[start].isspace():
        start += 1
    while end > start and page.text[end - 1].isspace():
        end -= 1
    text = page.text[start:end]
    return Chunk(
        page=page.name,
        title=page.title,
        headings=path_at(marks, start, page.title),
        position=position,
        start=start,
        end=end,
        text=text,
        tokens=count_tokens(text, spans),
        meta=dict(page.meta),  # a copy, so that changing one chunk's meta changes no other
    )


# ------------------------------------------------------------------ fixed-size chunking


def token_windows(n_tokens: int, size: int, overlap: int) -> list[tuple[int, int]]:
    """Which tokens go into each fixed-size chunk.

    In:  the number of tokens, the chunk size and the overlap, all in tokens.
    Out: (first token, one past the last token) for every window. The step from one window
         to the next is size - overlap. Example: 10 tokens, size 4, overlap 1 gives a step
         of 3 and the windows (0, 4), (3, 7), (6, 10): tokens 3 and 6 are in two chunks.
         The last window ends at the last token; no window lies wholly inside the one before.
    """
    if size <= 0:
        raise ValueError("size must be at least 1 token")
    if not 0 <= overlap < size:
        raise ValueError("overlap must be at least 0 and smaller than size")
    step = size - overlap
    windows = []
    for first in range(0, max(n_tokens, 1), step):
        last = min(first + size, n_tokens)
        windows.append((first, last))
        if last == n_tokens:
            break  # this window reached the end: another one would only repeat its tail
    return [(a, b) for a, b in windows if b > a]


def fixed_size_chunks(
    page: Page, size: int, overlap: int = 0, spans: TokenSpans = simple_token_spans
) -> list[Chunk]:
    """Cut the body of a page into chunks of `size` tokens, sharing `overlap` tokens.

    In:  a page, the chunk size and the overlap in tokens, and the tokenizer.
    Out: the chunks, in page order. The cut ignores the meaning of the text: it can fall in
         the middle of a sentence, a table row or a rule. Overlap repeats the last `overlap`
         tokens of each chunk at the start of the next one, so a sentence of up to that
         many tokens that was cut in two is whole in one of the chunks.
    Each chunk still gets its metadata, including the heading path at its first character.
    """
    start = body_start(page)
    body = page.text[start:]
    token_spans = spans(body)
    marks = heading_marks(page)
    chunks = []
    for first, last in token_windows(len(token_spans), size, overlap):
        a = start + token_spans[first][0]  # the first character of the first token
        b = start + token_spans[last - 1][1]  # one past the last character of the last one
        chunks.append(make_chunk(page, marks, len(chunks), a, b, spans))
    return chunks


# ------------------------------------------------------------------ structure-aware chunking


def sections(page: Page) -> list[tuple[int, int]]:
    """The sections of a page: from one heading to the next, as (start, end) characters.

    In:  a page. Out: one stretch per heading of level 2 or deeper, from the heading line to
    the next heading of any level, plus the text between the facts line and the first
    heading (the page's introduction). Stretches that hold only a heading and no text are
    left out: "## Change-of-mind returns" directly followed by "### The time limit" adds
    nothing on its own, and it lives on in the heading path of the chunks below it.
    """
    start = body_start(page)
    cuts = [start] + [pos for pos, level, _ in heading_marks(page) if level > 1 and pos >= start]
    cuts = sorted(set(cuts)) + [len(page.text)]
    found = []
    for a, b in pairwise(cuts):  # pairwise: (cut 0, cut 1), (cut 1, cut 2), ...
        lines = [ln for ln in page.text[a:b].splitlines() if ln.strip()]
        if any(not HEADING.match(ln) for ln in lines):  # some line that is not a heading
            found.append((a, b))
    return found


def split_points(text: str, separator: str) -> list[int]:
    """The positions just after each separator in the text (where a new piece may start)."""
    return [match.end() for match in re.finditer(separator, text)]


def pack(page: Page, a: int, b: int, max_tokens: int, spans: TokenSpans) -> list[tuple[int, int]]:
    """Split the stretch a..b of a page into pieces of at most max_tokens tokens.

    In:  the page, the stretch, the size cap and the tokenizer.
    Out: (start, end) pieces that cover the stretch. It tries the gentlest cut first:
         1. at blank lines (between paragraphs, lists and tables),
         2. then at line ends (between rows of a table, items of a list),
         3. and only for a single line that is still too long, at fixed token windows.
         Neighbouring small parts are joined while they fit, so the pieces are as large
         as the cap allows: few pieces, each cut at a natural boundary.
    """
    text = page.text[a:b]
    if count_tokens(text, spans) <= max_tokens:
        return [(a, b)]
    for separator in (r"\n\s*\n", r"\n"):
        cuts = [0] + split_points(text, separator) + [len(text)]
        # the parts between the cuts; parts that are only empty space are dropped
        parts = [(a + x, a + y) for x, y in pairwise(cuts) if text[x:y].strip()]
        if len(parts) > 1:
            break
    else:
        # one long line: no gentle cut is left, so cut it into token windows
        token_spans = spans(text)
        windows = token_windows(len(token_spans), max_tokens, 0)
        return [(a + token_spans[x][0], a + token_spans[y - 1][1]) for x, y in windows]
    # pieces that are still too long are split again, one level gentler cut lower
    small = [piece for x, y in parts for piece in pack(page, x, y, max_tokens, spans)]
    # join neighbours while the joined piece still fits under the cap
    joined = [small[0]]
    for x, y in small[1:]:
        if count_tokens(page.text[joined[-1][0] : y], spans) <= max_tokens:
            joined[-1] = (joined[-1][0], y)
        else:
            joined.append((x, y))
    return joined


def section_chunks(
    page: Page, max_tokens: int = 256, spans: TokenSpans = simple_token_spans
) -> list[Chunk]:
    """Cut a page at its headings: one chunk per section, split further only when too long.

    In:  a page, the size cap in tokens, and the tokenizer.
    Out: the chunks, in page order. A section that fits under the cap is one chunk, whatever
         its length, so the chunks have different sizes: a two-line section is a small chunk.
         A longer section is split by pack() at the gentlest boundary that works. Each chunk
         starts with its own heading line when it is the first piece of its section, and
         carries the full heading path in its metadata.
    """
    if max_tokens <= 0:
        raise ValueError("max_tokens must be at least 1")
    marks = heading_marks(page)
    chunks = []
    for a, b in sections(page):
        pieces = [(a, b)]
        if count_tokens(page.text[a:b], spans) > max_tokens:
            # Too long. Keep the heading line out of the packing and glue it to the first
            # piece afterwards, so that a heading never ends up alone in a chunk of its own.
            line_end = page.text.find("\n", a, b)
            head_end = a if line_end < 0 or not HEADING.match(page.text[a:line_end]) else line_end
            room = max_tokens - count_tokens(page.text[a:head_end], spans)
            pieces = pack(page, head_end, b, max(room, 1), spans)
            # A tokenizer may count the joined text one token differently from its two
            # parts (it can merge the characters at the seam), so shrink until it fits.
            while room > 1 and count_tokens(page.text[a : pieces[0][1]], spans) > max_tokens:
                room -= 1
                pieces = pack(page, head_end, b, room, spans)
            pieces[0] = (a, pieces[0][1])
        for x, y in pieces:
            chunk = make_chunk(page, marks, len(chunks), x, y, spans)
            if chunk.text:
                chunks.append(chunk)
    return chunks


# ------------------------------------------------------------------ the whole handbook


def chunk_pages(
    pages: list[Page],
    strategy: str = "sections",
    size: int = 256,
    overlap: int = 0,
    spans: TokenSpans = simple_token_spans,
) -> list[Chunk]:
    """Chunk every page with one strategy. The defaults are the product's choice.

    The defaults ("sections", cap 256 tokens, searched with the heading path) won the
    measurement of 'Chunking' (labs/031-chunking/): with search by meaning, the right page
    came first for 30 of 30 questions, and the five best chunks cost about 650 tokens instead
    of about 3,400 for five whole pages.

    In:  the pages; the strategy, "fixed" (fixed-size windows) or "sections" (structure-
         aware, with `size` as the cap); the size and overlap in tokens (overlap is used by
         "fixed" only); and the tokenizer.
    Out: all chunks of all pages, page after page.
    """
    if strategy == "fixed":
        return [c for p in pages for c in fixed_size_chunks(p, size, overlap, spans)]
    if strategy == "sections":
        return [c for p in pages for c in section_chunks(p, size, spans)]
    raise ValueError(f"Unknown strategy {strategy!r}: use 'fixed' or 'sections'")


def main() -> None:
    """Print the chunks of one page, with their metadata, so you can see where the cuts fall."""
    parser = argparse.ArgumentParser(description="Show the chunks of one handbook page.")
    parser.add_argument("page", help="a file name such as returns-and-refunds.md")
    parser.add_argument("--strategy", choices=["fixed", "sections"], default="sections")
    parser.add_argument("--size", type=int, default=256, help="chunk size or cap, in tokens")
    parser.add_argument("--overlap", type=int, default=0, help="shared tokens (fixed only)")
    parser.add_argument("--rough", action="store_true", help="count words, not Qwen3 tokens")
    args = parser.parse_args()

    page = find_page(load_handbook(), args.page)
    spans = simple_token_spans if args.rough else qwen_token_spans()
    chunks = chunk_pages([page], args.strategy, args.size, args.overlap, spans)
    for chunk in chunks:
        print(f"=== {chunk.id}  {chunk.tokens} tokens  {' > '.join(chunk.headings)}")
        print(chunk.text, "\n")
    print(f"{len(chunks)} chunks; facts of the page: {page.meta}")


if __name__ == "__main__":
    main()
