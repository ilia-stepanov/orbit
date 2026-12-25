"""The simplest search there is: the page that shares the most words with the question wins.

Use it from Python:

    from orbit.retrieval.handbook import load_handbook
    from orbit.retrieval.keyword_search import keyword_search

    hits = keyword_search("How long do I have to report a broken item?", load_handbook())
    for hit in hits:
        print(hit.score, hit.page.name, hit.matched)

What this file does:
    1. It cuts a text into words: lower case, letters and digits only, and a final "s"
       removed, so that "refunds" and "refund" become the same word.
    2. It throws away stop words: words such as "the", "how" and "my" that appear in almost
       every question and every page, and so say nothing about which page is meant.
    3. For each page it counts how many of the question's remaining words appear in the page.
       A word that appears in the page's title counts twice, because a title says what the
       whole page is about.
    4. It returns the pages with the highest counts, best first.

Words used below:
    retrieval    finding the pieces of text that answer a question, before the model writes
    keyword      a word of the question that is used to search
    stop word    a very common word that is left out of the search, such as "the" or "is"
    stemming     cutting words down to a common root, so that forms of one word match. Here
                 it is the crudest kind: remove one final "s".
    score        the number that decides the order of the results; here, matched words
    top-k        the k results with the highest scores (k = 3 gives the best three)

This search counts every matched word the same, a rare word such as "boleto" no more than a
common one such as "order", and it only sees exact words: "money back" does not match
"refund". 'Embeddings: meaning as numbers' and 'Search by meaning in NumPy' fix the second
problem; 'Keyword search from scratch: BM25' fixes the first one.
"""

import re
from dataclasses import dataclass

from orbit.retrieval.handbook import Page

# Very common words that appear in almost every question or page. Leaving them out keeps
# "How do I ... my ...?" from matching every page equally. The list is short on purpose:
# every word on it is a word the search can never use.
STOP_WORDS = frozenset(
    [
        "a",
        "an",
        "the",
        "and",
        "or",
        "but",
        "if",
        "of",
        "to",
        "in",
        "on",
        "at",
        "by",
        "for",
        "from",
        "with",
        "without",
        "into",
        "about",
        "as",
        "than",
        "then",
        "is",
        "are",
        "was",
        "were",
        "be",
        "been",
        "being",
        "am",
        "do",
        "does",
        "did",
        "done",
        "have",
        "has",
        "had",
        "having",
        "can",
        "could",
        "will",
        "would",
        "should",
        "may",
        "might",
        "must",
        "shall",
        "i",
        "me",
        "my",
        "mine",
        "you",
        "your",
        "yours",
        "we",
        "our",
        "us",
        "it",
        "its",
        "they",
        "them",
        "their",
        "he",
        "she",
        "his",
        "her",
        "this",
        "that",
        "these",
        "those",
        "there",
        "here",
        "what",
        "which",
        "who",
        "whom",
        "whose",
        "when",
        "where",
        "why",
        "how",
        "not",
        "no",
        "yes",
        "so",
        "too",
        "very",
        "also",
        "just",
        "only",
        "any",
        "all",
        "some",
        "each",
        "every",
        "other",
        "more",
        "most",
        "get",
        "got",
        "make",
        "made",
        "want",
        "need",
        "please",
        "hi",
        "hello",
        "thank",
        "thanks",
    ]
)

# A word is a run of letters or digits. \w also matches letters with accents (São Paulo)
# and the underscore; [^\W_] means "a \w character that is not the underscore".
WORD = re.compile(r"[^\W_]+")


def words(text: str) -> list[str]:
    """Cut a text into search words.

    In:  any text, such as "How many days for Refunds?"
    Out: its words in lower case, stop words removed, one final "s" removed from words longer
         than 3 letters: ["many", "day", "refund"]. ("was" keeps its "s": it is too short.)
    """
    found = []
    for word in WORD.findall(text.lower()):
        if word in STOP_WORDS:
            continue
        if len(word) > 3 and word.endswith("s"):
            word = word[:-1]  # the crude stemming: "refunds" -> "refund", "days" -> "day"
        found.append(word)
    return found


@dataclass(frozen=True)
class Hit:
    """One search result: the page, its score, and the question words found in it."""

    page: Page
    score: int
    matched: tuple[str, ...]


def score_page(question_words: set[str], page: Page) -> Hit:
    """Score one page for a question.

    In:  the set of the question's search words (from words()), and a page.
    Out: a Hit. The score is the number of question words that appear anywhere in the page,
         plus one more for each of them that also appears in the page's title.
    Example: the question words {"broken", "item", "report", "day"}; all four appear in
    damaged-and-wrong-items.md, and "item" also in its title "Damaged, faulty or wrong
    items": 4 + 1 = 5.
    """
    page_words = set(words(page.text))  # a set: each word once, and fast to look up
    title_words = set(words(page.title))
    matched = sorted(question_words & page_words)  # &: the words that are in both sets
    score = len(matched) + len(question_words & title_words)
    return Hit(page=page, score=score, matched=tuple(matched))


def keyword_search(question: str, pages: list[Page], k: int = 3) -> list[Hit]:
    """Find the k pages that share the most words with the question.

    In:  the question, the pages to search, and how many results to return.
    Out: up to k Hits, best first. Pages with a score of 0 are left out, so a question that
         shares no word with the handbook gets an empty list. Equal scores are ordered by
         the page name, so that the result is the same on every run.
    """
    question_words = set(words(question))
    hits = [score_page(question_words, page) for page in pages]
    hits = [hit for hit in hits if hit.score > 0]
    # sort by score from high to low (the minus sign), then by name from A to Z
    hits.sort(key=lambda hit: (-hit.score, hit.page.name))
    return hits[:k]
