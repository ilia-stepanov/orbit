"""Orbit's handbook as data: load every page of docs/handbook/ into a list of pages.

Use it from Python:

    from orbit.retrieval.handbook import load_handbook

    pages = load_handbook()
    print(len(pages), pages[0].name, pages[0].title, pages[0].meta["Audience"])

What this file does:
    1. It reads every Markdown file of the handbook folder, in the order of their names.
    2. For each file it keeps the name of the file, the title (the first line that starts
       with "# "), the line of facts about the page under the title (who may read it, who
       owns it, when it last changed) and the whole text.
    3. It can find one page by its file name, and glue all pages into one long text (the
       "whole handbook in the prompt" of the theory).

Words used below:
    handbook   Orbit's rules for customers, sellers and staff, invented for the course, one
               Markdown file per topic in docs/handbook/
    Markdown   a plain text format in which "# " starts a title and "**word**" is bold
    page       one file of the handbook, such as returns-and-refunds.md
    metadata   facts about a page rather than its content: its audience, its owner and the
               date of its last change. Written under the title as
               "*Audience: everyone · Owner: Customer support · Last updated: 2026-03-02*"
"""

from dataclasses import dataclass, field
from pathlib import Path

# The handbook folder: three folders up from this file (src/orbit/retrieval/) is the
# project folder, and the handbook is docs/handbook/ inside it.
HANDBOOK_DIR = Path(__file__).resolve().parents[3] / "docs" / "handbook"


@dataclass(frozen=True)
class Page:
    """One page of the handbook.

    name   the file name, such as "returns-and-refunds.md"; it names the page everywhere
    title  the title of the page, such as "Returns and refunds"
    text   the whole text of the file, title included
    meta   the metadata line as a dict, such as {"Audience": "everyone", ...}
    frozen=True: a page cannot be changed after it is loaded.
    """

    name: str
    title: str
    text: str
    meta: dict = field(default_factory=dict)


def parse_meta(line: str) -> dict:
    """Read a metadata line into a dict.

    In:  "*Audience: everyone · Owner: Customer support · Last updated: 2026-03-02*"
    Out: {"Audience": "everyone", "Owner": "Customer support", "Last updated": "2026-03-02"}
    The stars around the line (Markdown for italics) are removed; the parts are split at
    " · ", and each part at its first colon.
    """
    meta = {}
    for part in line.strip().strip("*").split(" · "):
        key, _, value = part.partition(":")  # partition: split at the FIRST ":" only
        if value:
            meta[key.strip()] = value.strip()
    return meta


def parse_page(name: str, text: str) -> Page:
    """Turn the text of one handbook file into a Page.

    In:  the file name and its whole text.
    Out: a Page. The title is the first line that starts with "# "; the metadata is the
         first line after it that starts with "*Audience:". A file without a title gets
         its file name as the title, and a page without a metadata line an empty dict.
    """
    title, meta = name, {}
    for line in text.splitlines():
        if line.startswith("# ") and title == name:
            title = line[2:].strip()
        elif line.startswith("*Audience:"):
            meta = parse_meta(line)
            break  # the metadata line comes right under the title: nothing more to find
    return Page(name=name, title=title, text=text, meta=meta)


def load_handbook(folder: Path = HANDBOOK_DIR, include_index: bool = False) -> list[Page]:
    """Load the pages of the handbook.

    In:  the folder (the real handbook by default), and whether to keep README.md, the
         index page that lists the other pages. It is left out by default: it names every
         topic in a few words, so a search would find it for almost any question while it
         holds none of the rules.
    Out: a list of Pages, sorted by file name, so that every run sees the same order.
    """
    pages = []
    for path in sorted(folder.glob("*.md")):  # glob: every file whose name ends with .md
        if path.name == "README.md" and not include_index:
            continue
        pages.append(parse_page(path.name, path.read_text(encoding="utf-8")))
    return pages


def find_page(pages: list[Page], name: str) -> Page:
    """The page with this file name. Raises KeyError with the known names if there is none."""
    for page in pages:
        if page.name == name:
            return page
    raise KeyError(f"No handbook page {name!r}. Known pages: {[p.name for p in pages]}")


def whole_handbook(pages: list[Page]) -> str:
    """All pages glued into one text, each one inside <page name="..."> ... </page> tags.

    This is what "put the whole handbook into the prompt" means: no search at all, the model
    reads everything. The tags (delimiters) show the model where one page ends and the next
    begins, and which file each part came from.
    """
    return "\n\n".join(f'<page name="{p.name}">\n{p.text.strip()}\n</page>' for p in pages)
